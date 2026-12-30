"""Case-273 opt-in: attach enlarged images of the chests to the Judge requests that need them.

Interface as in the other R02 cases (wraps `light_judge_v1_2_2._image_sources`, installed by run_paid_evaluation.py,
case-local; shared runtime files untouched). For case-273 the frozen Judge config `case_detail_render` names, for each
state that gets images, the operations that lead there and the views to cut (detail_render.py): two chests for the
closed page, the opened chest for the two opened states, the whole scene for all nine open. `skip_evidence` are
conditions for which the page screenshots suffice. Static requests that compare page sizes get none. Overflow that the
page hides is cut first (evaluation_common/visible_page.py). The page screenshot is always sent as well; a failed
render is recorded on the sample and never removes evidence. Written 2026-12-28 before any case-273 model output.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "scripts/case_tools/evaluation_common"))
import visible_page
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, sha

KIND = "detail_render"
HERE = Path(__file__).resolve().parent
_ORIGINAL = light._image_sources
SUBJECT_HTML = None          # set by run_paid_evaluation.py before evaluate.run
_CACHE = {}


def render(html, state, settings, crop_directory):
    """(assets, status) of one state: one image per view."""
    key = (sha(Path(html)), state, json.dumps(settings, sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    plan = settings["states"][state]
    identity = {view: fingerprint({"subject": key[0], "state": state, "view": view, "settings": settings}) for view in plan["views"]}
    out = {view: Path(crop_directory) / ("detail-" + identity[view] + ".png") for view in plan["views"]}
    Path(crop_directory).mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="case273_detail_"))
    request = {"html": str(html), "operations": plan["operations"], "views": plan["views"], "viewport": settings["viewport"],
               "settings": settings, "out": {view: str(path) for view, path in out.items()}}
    (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-I", str(HERE / "detail_render.py"), str(work / "request.json"),
                        str(work / "response.json")], check=True, timeout=240, capture_output=True)
        response = json.loads((work / "response.json").read_text(encoding="utf-8"))
    except Exception as error:
        response = {"status": "UNRESOLVED", "reason": "RENDER_ERROR: " + type(error).__name__}
    if response.get("status") != "RENDERED" or not all(path.exists() for path in out.values()):
        result = ([], response.get("reason", "UNRESOLVED"))
    else:
        from PIL import Image
        assets = []
        for view, path in out.items():
            with Image.open(path) as image:
                width, height = image.size
            assets.append({"asset_id": "detail-" + identity[view][:20], "kind": KIND, "path": path.name,
                           "absolute_path": str(path.resolve()), "sha256": sha(path), "width": width, "height": height,
                           "rendered_state": state, "view": view, **response["views"][view],
                           "boundary": "separate higher-scale render of the same subject file; supplementary zoom"})
        result = (assets, "ADDED")
    _CACHE[key] = result
    return result


def wanted(states, evidence_id, settings):
    """States of this request that get enlarged images."""
    if evidence_id in settings["skip_evidence"] or len(states) > 1 and not all(s.startswith("dr_") for s in states):
        return []
    return [s for s in states if s in settings["states"]]


def whole_viewports(request, viewports):
    """Interaction states: the whole viewport picture instead of the shared code's cut to the page body.

    A scene that is positioned absolutely gives the body no height (the GT's is 0 px), so that cut can be a black strip
    of a few pixels. Found in the first GT run, 2026-12-30. The same for every subject, whatever its body measures."""
    kept = {}
    for sample in request["samples"]:
        if not any(s.startswith("dr_") for s in sample.get("state_templates", [])):
            continue
        whole = viewports.get(sample["sample_id"])
        if whole is None:
            continue                 # nothing better at hand: keep what the shared code chose
        sample["asset_ids"] = [whole["asset_id"]]
        kept[whole["asset_id"]] = whole
    used = {a for sample in request["samples"] for a in sample["asset_ids"]}
    request["assets"] = [a for a in request["assets"] if a["asset_id"] in used and a["asset_id"] not in kept] + list(kept.values())


def viewport_pictures(request, directory):
    """{sample_id: its viewport asset with width and height}, taken before the shared selection."""
    from PIL import Image
    from scripts.eval_rules_generation.runtime.light_judge import _source_path
    by_id = {a["asset_id"]: a for a in request["assets"]}
    found = {}
    for sample in request["samples"]:
        asset = next((by_id[a] for a in sample["asset_ids"] if a in by_id and by_id[a]["kind"] == "viewport"), None)
        if asset:
            asset = dict(asset)
            with Image.open(_source_path(asset, directory)) as image:
                asset.update(width=image.width, height=image.height)
            found[sample["sample_id"]] = asset
    return found


def image_sources(request, directory, config):
    settings = config.get("case_detail_render")
    if not settings:
        return _ORIGINAL(request, directory, config)
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    viewports = viewport_pictures(request, directory)
    _ORIGINAL(request, directory, config)
    whole_viewports(request, viewports)
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    samples = request.get("samples", [])
    evidence_id = request.get("evidence_id") or (request.get("criterion") or {}).get("evidence_id")
    chosen = wanted([s for sample in samples for s in sample.get("state_templates", [])], evidence_id, settings)
    known = {a["asset_id"] for a in request["assets"]}
    added = []
    for sample in samples:
        states = [s for s in sample.get("state_templates", []) if s in chosen]
        if not states:
            sample["detail_render_status"] = "NOT_DETAILED"
            continue
        assets, status = render(SUBJECT_HTML, states[0], settings, crop_directory)
        sample["detail_render_status"] = status
        for asset in assets:
            asset = dict(asset, sample_id=sample.get("sample_id"))
            if asset["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"].append(asset["asset_id"])
            if asset["asset_id"] not in known:
                known.add(asset["asset_id"])
                added.append(asset)
    request["assets"] = list(request["assets"]) + added
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_detail_render"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
