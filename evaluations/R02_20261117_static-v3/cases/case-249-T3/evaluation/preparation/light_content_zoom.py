"""Case-249 opt-in: attach one 2x detail image of the walkman to the Judge requests that need it.

Structure copied from case-246's light_content_zoom.py (it wraps `light_judge_v1_2_2._image_sources`, installed by
run_paid_evaluation.py, case-local; shared runtime files untouched). Case-249 difference: the zoom is not an
upscale of the 1x screenshot. Rules measure_policy.detail_crops ask for the top face, the left side face and the
door window rendered at device scale 2, because the side-face words are 5-7 px high at 1x. The collector captures
at CSS scale only, so detail_render.py renders the same subject file separately at 1280x800, device scale 2,
replays the declared steps to the default, playing or back state, and crops one fixed region (fractions of the
viewport, the same for GT and every output; no DOM, selector or output-specific location).

Settings (frozen Judge config `case_detail_render`, written before any case-249 output was read):
- `states`: which capture states get the detail image, and which rendered state it is.
- `skip_evidence`: program-first rows (scroll, idle, drag, sound, switching speed, repeated toggle) need no detail.
- `region_fraction`, `scale`, `viewport`.
The full-page screenshot is always sent as well; a failed render is recorded on the sample and never removes
evidence. Requests are de-duplicated: each state gets one detail image, rendered once per subject and state.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, sha

KIND = "detail_render"
HERE = Path(__file__).resolve().parent
_ORIGINAL = light._image_sources
SUBJECT_HTML = None          # set by run_paid_evaluation.py before evaluate.run
_CACHE = {}


def render(html, state, settings, crop_directory):
    key = (sha(Path(html)), state, json.dumps(settings, sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    identity = fingerprint({"subject": key[0], "state": state, "settings": settings})
    destination = Path(crop_directory) / ("detail-" + identity + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="case249_detail_"))
    request = {"html": str(html), "state": state, "region_fraction": settings["region_fraction"],
               "scale": settings["scale"], "viewport": settings["viewport"],
               "locator": str(HERE / "locators/locate_play.js"), "out": str(destination)}
    (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-I", str(HERE / "detail_render.py"), str(work / "request.json"),
                        str(work / "response.json")], check=True, timeout=180, capture_output=True)
        response = json.loads((work / "response.json").read_text(encoding="utf-8"))
    except Exception as error:
        response = {"status": "UNRESOLVED", "reason": "RENDER_ERROR: " + type(error).__name__}
    if response.get("status") != "RENDERED" or not destination.exists():
        result = (None, response.get("reason", "UNRESOLVED"))
    else:
        from PIL import Image
        with Image.open(destination) as image:
            width, height = image.size
        result = ({"asset_id": "detail-" + identity[:20], "kind": KIND, "path": destination.name,
                   "absolute_path": str(destination.resolve()), "sha256": sha(destination),
                   "width": width, "height": height, "rendered_state": state,
                   "device_scale_factor": settings["scale"], "crop_box_device_px": response.get("crop_box_device_px"),
                   "boundary": "separate device-scale-2 render of the same subject file; supplementary zoom"}, "ADDED")
    _CACHE[key] = result
    return result


def _evidence_id(request):
    for key in ("evidence_id",):
        if request.get(key):
            return request[key]
    criterion = request.get("criterion") or {}
    return criterion.get("evidence_id")


def image_sources(request, directory, config):
    chosen = _ORIGINAL(request, directory, config)
    settings = config.get("case_detail_render")
    if not settings:
        return chosen
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    eid = _evidence_id(request)
    if eid in set(settings.get("skip_evidence", [])):
        for sample in request.get("samples", []):
            sample["detail_render_status"] = "EVIDENCE_NOT_DETAILED"
        return chosen
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    for sample in request.get("samples", []):
        states = [settings["states"][s] for s in sample.get("state_templates", []) if s in settings["states"]]
        if not states:
            sample["detail_render_status"] = "STATE_NOT_DETAILED"
            continue
        asset, status = render(SUBJECT_HTML, states[0], settings, crop_directory)
        sample["detail_render_status"] = status
        if asset:
            asset = dict(asset, sample_id=sample.get("sample_id"))
            if asset["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"].append(asset["asset_id"])
            if asset["asset_id"] not in by_id:
                by_id[asset["asset_id"]] = asset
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
