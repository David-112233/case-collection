from scripts.eval_rules_generation.preparation.browser_policy import javascript_enabled, install_resource_observer
from scripts.eval_rules_generation.preparation.policy import resolve_policy
"""Reference initial capture: freeze document-time animations, retain scroll timelines."""
from pathlib import Path
from typing import Any
from ..gt_reference import wait_stable
SNAPSHOT_SCRIPT=Path(__file__).with_name('reference_snapshot.js')

def capture_reference(case: Path, manifest: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    baseline = policy["environment"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=baseline["browser_channel"], headless=True)
        try:
            if browser.version != baseline["browser_version"]:
                raise ValueError("GT rendering browser differs from approved baseline")
            context = browser.new_context(
                viewport=baseline["viewport"], device_scale_factor=baseline["device_scale_factor"],
                reduced_motion=baseline["reduced_motion"], locale=baseline["locale"],
                timezone_id=baseline["timezone_id"], java_script_enabled=javascript_enabled(policy))
            try:
                requests = []
                install_resource_observer(context, case / "ground_truth.html", policy, requests)
                page = context.new_page()
                page.goto((case / "ground_truth.html").resolve().as_uri(), wait_until="load")
                page.mouse.move(-10, -10)
                page.evaluate("async()=>{await document.fonts.ready; for(const a of document.getAnimations()){if(a.timeline===document.timeline){a.pause();a.currentTime=0;}} }")
                # First paint can lazily initialize platform font fallback metrics.
                # Warm the full document before taking the bound reference snapshot;
                # the subsequent strict before/after stability check remains intact.
                warming_progress = page.evaluate("()=>document.getAnimations().some(a=>a.timeline!==document.timeline)")
                page.screenshot(full_page=not warming_progress, scale=baseline["screenshot_scale"])
                stability = wait_stable(page)
                snap = page.evaluate(SNAPSHOT_SCRIPT.read_text(encoding="utf-8"), manifest["targets"])
                before = page.evaluate("()=>({x:scrollX,y:scrollY,focus:document.activeElement.tagName})")
                progress_timeline = page.evaluate("()=>document.getAnimations().some(a=>a.timeline!==document.timeline)")
                # A full-page screenshot can temporarily expand the layout
                # viewport and therefore alter scroll/view-timeline effects.
                # Preserve the actual baseline for these references.
                png = page.screenshot(full_page=not progress_timeline, scale=baseline["screenshot_scale"])
                after = page.evaluate("()=>({x:scrollX,y:scrollY,focus:document.activeElement.tagName})")
                final_stability = wait_stable(page)
                if before != after or stability["layout_style_sha256"] != final_stability["layout_style_sha256"]:
                    raise ValueError("reference capture changed initial state/layout")
                snap["capture"] = {"browser_version": browser.version, "stability": stability,
                                   "after_capture_stability": final_stability,
                                   "external_requests_blocked": [r["url"] for r in requests if r["blocked"]],
                                   "resource_requests": requests,
                                   "state_preserved_after_screenshot": True,
                                   "reference_image_scope": "baseline_viewport" if progress_timeline else "full_document",
                                   "progress_timeline_retained": progress_timeline}
                blocked = [r for r in requests if r["blocked"]]
                if blocked:
                    snap["errors"].append({"reason": "GT_RESOURCE_BLOCKED", "count": len(blocked)})
                snap["png_bytes"] = png
                return snap
            finally:
                context.close()
        finally:
            browser.close()

