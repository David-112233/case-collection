"""Case-270 opt-in: attach the 3x images of the ornament and of the button to the Judge requests that need them.

Interface as in the other R02 cases (wraps `light_judge_v1_2_2._image_sources`, installed by run_paid_evaluation.py,
case-local; shared runtime files untouched). For case-270 the frozen Judge config `case_detail_render` names per state
the operations that lead there and the crops it has, and per Requirement the crops its conditions need: the button for
SR-09, DR-01 and DR-02, the ornament for the solid parts and the wire frame, none for the page background and for
conditions about stillness or coming back. Requests that compare viewports get none. Overflow that the page hides is cut
first (evaluation_common/visible_page.py). The page screenshot is always sent as well; a failed render is recorded on the
sample and never removes evidence. Written 2026-12-28 before any case-270 model output existed.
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
    """All crops of one state: {crop: (asset or None, status)}."""
    key = (sha(Path(html)), state, json.dumps(settings, sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    crops = settings["states"][state]["crops"]
    identity = {crop: fingerprint({"subject": key[0], "state": state, "crop": crop, "settings": settings}) for crop in crops}
    directory = Path(crop_directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = {crop: directory / ("detail-" + identity[crop] + ".png") for crop in crops}
    work = Path(tempfile.mkdtemp(prefix="case270_detail_"))
    request = {"html": str(html), "operations": settings["states"][state]["operations"], "viewport": settings["viewport"],
               "settings": settings, "out": {crop: str(path) for crop, path in paths.items()}}
    (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-I", str(HERE / "detail_render.py"), str(work / "request.json"),
                        str(work / "response.json")], check=True, timeout=180, capture_output=True)
        response = json.loads((work / "response.json").read_text(encoding="utf-8"))
    except Exception as error:
        response = {"crops": {}, "reason": "RENDER_ERROR: " + type(error).__name__}
    from PIL import Image
    result = {}
    for crop in crops:
        done, path = response["crops"].get(crop), paths[crop]
        if not done or not path.exists():
            result[crop] = (None, response.get("reason", "UNRESOLVED"))
            continue
        with Image.open(path) as image:
            width, height = image.size
        result[crop] = ({"asset_id": "detail-" + identity[crop][:20], "kind": KIND, "path": path.name,
                         "absolute_path": str(path.resolve()), "sha256": sha(path), "width": width, "height": height,
                         "rendered_state": state, "crop": crop, "device_scale_factor": done["device_scale_factor"],
                         "crop_box_css_px": done["crop_box_css_px"], "crop_source": done["crop_source"],
                         "boundary": "separate higher-scale render of the same subject file; supplementary zoom"}, "ADDED")
    _CACHE[key] = result
    return result


def wanted(states, evidence_id, settings):
    """{state: crops} of this request."""
    if evidence_id in settings["skip_evidence"] or len(states) > 1 and not all(s.startswith("dr_") for s in states):
        return {}
    crops = settings["crops_by_requirement"].get(evidence_id.split(".")[0], settings["default_crops"])
    return {s: [c for c in settings["states"][s]["crops"] if c in crops] for s in states if s in settings["states"]}


def image_sources(request, directory, config):
    settings = config.get("case_detail_render")
    if not settings:
        return _ORIGINAL(request, directory, config)
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    _ORIGINAL(request, directory, config)
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    samples = request.get("samples", [])
    evidence_id = request.get("evidence_id") or (request.get("criterion") or {}).get("evidence_id")
    chosen = wanted([s for sample in samples for s in sample.get("state_templates", [])], evidence_id, settings)
    known, added = {a["asset_id"] for a in request["assets"]}, []
    for sample in samples:
        jobs = [(s, crop) for s in sample.get("state_templates", []) for crop in chosen.get(s, [])]
        status = {}
        for state, crop in jobs:
            asset, status[crop] = render(SUBJECT_HTML, state, settings, crop_directory)[crop]
            if not asset:
                continue
            if asset["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"].append(asset["asset_id"])
            if asset["asset_id"] not in known:
                known.add(asset["asset_id"])
                added.append(dict(asset, sample_id=sample.get("sample_id")))
        sample["detail_render_status"] = status or "NOT_DETAILED"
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
