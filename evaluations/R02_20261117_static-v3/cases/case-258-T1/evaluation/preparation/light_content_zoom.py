"""Case-258 opt-in: attach one enlarged detail image of the boxes to the Judge requests on the wide state.

Structure copied from case-249 (it wraps `light_judge_v1_2_2._image_sources`, installed by run_paid_evaluation.py,
case-local; shared runtime files untouched). detail_render.py renders the same subject file separately at up to device
scale 6 and crops the coloured pixels; see its docstring. Settings: frozen Judge config `case_detail_render`, written
before any case-258 output existed. Requests that compare several viewports get no detail image (they ask about size,
centring and scrolling only). The page image is the viewport screenshot when a person cannot scroll the page in that
state (detail_render.py `scrollable`); otherwise the collector's full-document image. The page screenshot is always sent as well; a failed render is recorded on the
sample and never removes evidence. Each subject is rendered once.
"""
from __future__ import annotations

import copy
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
    work = Path(tempfile.mkdtemp(prefix="case258_detail_"))
    request = {**settings, "html": str(html), "out": str(destination)}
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
                   "crop_source": response["crop_source"], "scrollable": response["scrollable"],
                   "boundary": "separate high-scale render of the same subject file; supplementary zoom"}, "ADDED")
    _CACHE[key] = result
    return result


def seen_page_only(request, before, scrollable):
    """Swap a full-document image for the same sample's viewport image where the page cannot be scrolled."""
    chosen = {a["asset_id"]: a for a in request["assets"]}
    for sample in request["samples"]:
        states = sample.get("state_templates", [])
        documents = [a for a in sample["asset_ids"] if chosen.get(a, {}).get("kind") == "document_context"]
        viewport = next((a for a in before["assets"] if a["kind"] == "viewport" and a["asset_id"] in before["ids"][sample["sample_id"]]), None)
        if not documents or not viewport or any(scrollable.get(s) is not False for s in states):
            continue
        viewport = dict(viewport)
        if not {"width", "height"} <= viewport.keys():
            from PIL import Image
            with Image.open(light.base._source_path(viewport, before["directory"])) as image:
                viewport.update(width=image.width, height=image.height)
        sample["asset_ids"] = [viewport["asset_id"] if a in documents else a for a in sample["asset_ids"]]
        sample["page_image"] = "VIEWPORT_NOT_SCROLLABLE"
        chosen[viewport["asset_id"]] = viewport
    used = {a for sample in request["samples"] for a in sample["asset_ids"]}
    request["assets"] = [a for key, a in chosen.items() if key in used]
    return request["assets"]


def image_sources(request, directory, config):
    settings = config.get("case_detail_render")
    if not settings:
        return _ORIGINAL(request, directory, config)
    before = {"assets": copy.deepcopy(request["assets"]), "directory": directory,
              "ids": {s["sample_id"]: list(s["asset_ids"]) for s in request["samples"]}}
    chosen = _ORIGINAL(request, directory, config)
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    detail, _ = render(SUBJECT_HTML, settings["states"][0], settings, crop_directory)
    if detail:
        chosen = seen_page_only(request, before, detail["scrollable"])
    if len(request.get("samples", [])) != 1:
        for sample in request.get("samples", []):
            sample["detail_render_status"] = "MULTI_VIEWPORT_NOT_DETAILED"
        return chosen
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    for sample in request.get("samples", []):
        states = [s for s in sample.get("state_templates", []) if s in settings["states"]]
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
