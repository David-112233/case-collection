"""Minimal shared baseline preflight. Uses only a synthetic page, never a case GT/output."""
from __future__ import annotations

import json
import os
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

POLICY_PATH = Path(__file__).with_name("evaluation_policy.json")
ROOT = Path(__file__).resolve().parents[3]


def resolve_policy(config, root=None):
    root = (root or ROOT).resolve()
    if not config.get('policy_path'):
        if config.get('policy_id') not in (None, read_json(POLICY_PATH)['policy_id']):
            raise ValueError('nonlegacy policy requires explicit policy_path')
        return POLICY_PATH
    path = (root / config['policy_path']).resolve()
    if not path.is_relative_to(root):
        raise ValueError('policy path escapes repository')
    policy = read_json(path)
    if not config.get('policy_id') or policy['policy_id'] != config['policy_id']:
        raise ValueError('policy identity mismatch')
    return path


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preflight(policy: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    from scripts.eval_rules_generation.preparation.browser_policy import javascript_enabled
    if policy.get('output_contract', {}).get('contract_version') not in (None, 'frontend-output/2.0'):
        return {"contract_version": "preparation-environment-check/1.0",
                "case_id": config.get("case_id"), "policy_id": policy["policy_id"],
                "status": "NOT_READY", "formal_score": None, "capabilities": {},
                "checks": {"output_contract_support": {
                    "pass": False, "observed": policy['output_contract']['contract_version'],
                    "expected": "supported output contract"}}}
    baseline = policy["environment"]
    checks: dict[str, Any] = {}
    capabilities: dict[str, Any] = {}

    def check(key: str, observed: Any, expected: Any) -> None:
        checks[key] = {"observed": observed, "expected": expected, "pass": observed == expected}

    check("host_platform", platform.platform(), baseline["host_platform"])
    check("playwright_version", version("playwright"), baseline["playwright_version"])
    for filename in config.get("baseline_font_files", []):
        check("font_file:" + filename,
              (Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / filename).is_file(), True)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=baseline["browser_channel"], headless=True)
            try:
                check("browser_version", browser.version, baseline["browser_version"])
                context = browser.new_context(
                    viewport=baseline["viewport"], device_scale_factor=baseline["device_scale_factor"],
                    reduced_motion=baseline["reduced_motion"], locale=baseline["locale"],
                    timezone_id=baseline["timezone_id"], java_script_enabled=javascript_enabled(policy))
                try:
                    page = context.new_page()
                    page.set_content("""<!doctype html><html><head><style>
                    body{font-family:Arial,Helvetica,sans-serif}
                    #hover{width:100px;height:40px;border:1px solid transparent}
                    #hover:hover{border-color:white}
                    </style></head><body><select><option>short</option><option>long label</option></select>
                    <div id=hover>probe</div><script>document.documentElement.dataset.scriptProbe='executed'</script></body></html>""")
                    check('javascript_execution', page.locator('html').get_attribute('data-script-probe') == 'executed', javascript_enabled(policy))
                    page.evaluate("async () => { await document.fonts.ready; }")
                    observed = page.evaluate("""() => ({
                      viewport:{width:innerWidth,height:innerHeight}, dpr:devicePixelRatio,
                      reduced:matchMedia('(prefers-reduced-motion:reduce)').matches,
                      locale:navigator.language, timezone:Intl.DateTimeFormat().resolvedOptions().timeZone,
                      root_font_px:parseFloat(getComputedStyle(document.documentElement).fontSize),
                      field_sizing:CSS.supports('field-sizing','content')})""")
                    for key, observed_key in (("viewport", "viewport"), ("device_scale_factor", "dpr"),
                                               ("locale", "locale"), ("timezone_id", "timezone")):
                        check(key, observed[observed_key], baseline[key])
                    check("reduced_motion", observed["reduced"], baseline["reduced_motion"] == "reduce")
                    page.locator("select").select_option(index=1)
                    check("native_select_action", page.locator("select").input_value(), "long label")
                    page.mouse.move(-10, -10)
                    before = page.locator("#hover").evaluate("el => getComputedStyle(el).borderTopColor")
                    page.locator("#hover").hover()
                    after = page.locator("#hover").evaluate("el => getComputedStyle(el).borderTopColor")
                    page.mouse.move(-10, -10)
                    restored = page.locator("#hover").evaluate("el => getComputedStyle(el).borderTopColor")
                    check("hover_then_leave_action", before != after and restored == before, True)
                    screenshot = page.screenshot(scale=baseline["screenshot_scale"])
                    check("browser_screenshot", screenshot.startswith(b"\x89PNG"), True)
                    capabilities = {"root_font_px_observed": observed["root_font_px"],
                                    "css_field_sizing_supported": observed["field_sizing"],
                                    "screenshot_bytes": len(screenshot),
                                    "native_popup_capture": "NOT_TESTED",
                                    "subject": "in-memory synthetic page; not GT or model output"}
                finally:
                    context.close()
            finally:
                browser.close()
    except Exception as exc:
        checks["browser_probe"] = {"observed": type(exc).__name__ + ": " + str(exc),
                                   "expected": "successful synthetic-page probe", "pass": False}
    return {"contract_version": "preparation-environment-check/1.0", "case_id": config["case_id"],
            "policy_id": policy["policy_id"], "captured_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "PASS" if all(c["pass"] for c in checks.values()) else "EVAL-BASELINE",
            "checks": checks, "capabilities": capabilities, "formal_score": None}
