"""Case-255 opt-in: attach the enlarged detail image a condition needs to its Judge request.

Structure from case-249's light_content_zoom.py (wraps `light_judge_v1_2_2._image_sources`, installed by
run_paid_evaluation.py, case-local; shared runtime files untouched). Case-255 difference: several named regions
(settings panel, feed, fold, Open button; detail_render.py) chosen per condition by the frozen Judge config
`case_detail_render`, and dynamic states replayed with case_actions.py. The full-page screenshot is always sent as
well; a failed render is recorded on the sample and never removes evidence. Conditions of one batch that need the
same region share one image. Where a person cannot scroll the page at a size (page_scroll.py), the collector's
full-document image is replaced by the viewport image, so hidden overflow is never shown to the Judge. Written 2026-12-27 before any case-255 model output existed.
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


def render(html, region_name, state, settings, crop_directory):
    region = settings["regions"][region_name]
    key = (sha(Path(html)), region_name, state, json.dumps(settings, sort_keys=True))
    if key in _CACHE:
        return _CACHE[key]
    identity = fingerprint({"subject": key[0], "region": region_name, "state": state, "settings": settings})
    destination = Path(crop_directory) / ("detail-" + identity + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="case255_detail_"))
    request = {"html": str(html), "operations": settings["states"][state], "region_fraction": region["fraction"],
               "scale": region["scale"], "viewport": settings["viewport"], "out": str(destination)}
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
                   "width": width, "height": height, "rendered_state": state, "region": region_name,
                   "device_scale_factor": region["scale"], "crop_box_device_px": response.get("crop_box_device_px"),
                   "boundary": "separate higher-scale render of the same subject file; supplementary zoom"}, "ADDED")
    _CACHE[key] = result
    return result


def scrollable(html, settings):
    """Per static state, whether real input scrolls the page; {} when it cannot be measured (images stay as captured)."""
    key = ("scroll", sha(Path(html)))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case255_scroll_"))
        (work / "request.json").write_text(json.dumps({"html": str(html), "viewports": settings["state_viewports"]}), encoding="utf-8")
        try:
            subprocess.run([sys.executable, "-I", str(HERE / "page_scroll.py"), str(work / "request.json"), str(work / "response.json")],
                           check=True, timeout=180, capture_output=True)
            _CACHE[key] = json.loads((work / "response.json").read_text(encoding="utf-8"))
        except Exception:
            _CACHE[key] = {}
    return _CACHE[key]


def seen_page_only(request, before, moves):
    """Swap a full-document image for the same sample's viewport image where the page cannot be scrolled."""
    chosen = {a["asset_id"]: a for a in request["assets"]}
    for sample in request["samples"]:
        documents = [a for a in sample["asset_ids"] if chosen.get(a, {}).get("kind") == "document_context"]
        viewport = next((a for a in before["assets"] if a["kind"] == "viewport" and a["asset_id"] in before["ids"][sample["sample_id"]]), None)
        states = sample.get("state_templates", [])
        if not documents or not viewport or not states or any(moves.get(s) is not False for s in states):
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


def _evidence_id(request):
    for key in ("evidence_id",):
        if request.get(key):
            return request[key]
    criterion = request.get("criterion") or {}
    return criterion.get("evidence_id")


def image_sources(request, directory, config):
    settings = config.get("case_detail_render")
    if not settings:
        return _ORIGINAL(request, directory, config)
    if SUBJECT_HTML is None:
        raise ValueError("case_detail_render requires the subject HTML path")
    before = {"assets": copy.deepcopy(request["assets"]), "directory": directory,
              "ids": {s["sample_id"]: list(s["asset_ids"]) for s in request["samples"]}}
    _ORIGINAL(request, directory, config)
    chosen = seen_page_only(request, before, scrollable(SUBJECT_HTML, settings))
    eid = _evidence_id(request)
    region = settings["evidence_regions"].get(eid, settings["evidence_regions"].get(str(eid).split(".")[0]))
    if not region:
        for sample in request.get("samples", []):
            sample["detail_render_status"] = "EVIDENCE_NOT_DETAILED"
        return chosen
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_detail_render requires light_asset_directory")
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    for sample in request.get("samples", []):
        states = [s for s in sample.get("state_templates", []) if s in settings["states"]]
        if not states:
            sample["detail_render_status"] = "STATE_NOT_DETAILED"
            continue
        asset, status = render(SUBJECT_HTML, region, states[0], settings, crop_directory)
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
