"""Case-268 opt-in: attach the enlarged image of the envelope to the Judge requests that need it.

Interface as in the other R02 cases (wraps `light_judge_v1_2_2._image_sources`, installed by run_paid_evaluation.py,
case-local; shared runtime files untouched). For case-268 the frozen Judge config `case_detail_render` names the states
that get an image and the operations that lead there: the closed envelope with the hint and the opened one with the
letter (detail_render.py). `only_with` keeps the closed view's image out of requests that are only about pointing;
`skip_evidence` are conditions about staying open or coming back, for which the page screenshots suffice. Requests that
compare viewports get none. Overflow that the page hides is cut first (evaluation_common/visible_page.py). The page
screenshot is always sent as well; a failed render is recorded on the sample and never removes evidence.
Written 2026-12-28 before any case-268 model output existed.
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
    key = (sha(Path(html)), state, json.dumps(settings, sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    identity = fingerprint({"subject": key[0], "state": state, "settings": settings})
    destination = Path(crop_directory) / ("detail-" + identity + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="case268_detail_"))
    request = {"html": str(html), "operations": settings["states"][state], "viewport": settings["viewport"],
               "settings": settings, "out": str(destination)}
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
                   "device_scale_factor": response["device_scale_factor"], "crop_box_css_px": response["crop_box_css_px"],
                   "crop_source": response["crop_source"],
                   "boundary": "separate higher-scale render of the same subject file; supplementary zoom"}, "ADDED")
    _CACHE[key] = result
    return result


def wanted(states, evidence_id, settings):
    """States of this request that get an enlarged image."""
    if evidence_id in settings["skip_evidence"] or len(states) > 1 and not all(s.startswith("dr_") for s in states):
        return []
    return [s for s in states if s in settings["states"] and settings["only_with"].get(s, s) in states]


def image_sources(request, directory, config):
    settings = config.get("case_detail_render")
    if not settings:
        return _ORIGINAL(request, directory, config)
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    _ORIGINAL(request, directory, config)
    chosen = visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    samples = request.get("samples", [])
    evidence_id = request.get("evidence_id") or (request.get("criterion") or {}).get("evidence_id")
    chosen_states = wanted([s for sample in samples for s in sample.get("state_templates", [])], evidence_id, settings)
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    for sample in samples:
        states = [s for s in sample.get("state_templates", []) if s in chosen_states]
        if not states:
            sample["detail_render_status"] = "NOT_DETAILED"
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
