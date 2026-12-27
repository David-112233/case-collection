"""Case-259 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. Per request:
1. Shared code cuts overflow that the page hides from the page images (evaluation_common/visible_page.py): GT's document
   is 4 px taller than the window although nobody can scroll there.
2. A page image that differs from a plain capture of the window (more than 1 pixel in 200 by more than 45 of 255) is
   replaced by that capture: the full-page capture sometimes comes out with misdrawn tiles (see detail_views.py). Only
   for a page that cannot be scrolled; the replacement is recorded in the sample's `page_image`.
3. The enlarged views that the condition needs (views_for), out of detail_views.py. SR-01 asks about the page as a
   whole and gets the page images alone.
The views are rendered once per subject file. If the render fails, the run stops before anything is sent.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[5] / "scripts/case_tools/evaluation_common")]
import visible_page

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import sha

_ORIGINAL = light._image_sources
SUBJECT_HTML = None          # set by install()
_CACHE = {}
GAPS = ("gap_top", "gap_nape", "gap_chest")


def views_for(evidence_id):
    """Which enlarged views answer the question of this condition."""
    requirement, number = evidence_id.split(".C")
    if requirement in ("SR-02", "SR-03"):
        return ("weave",)                                   # bands and ordinary crossings
    if requirement == "SR-04":
        return ("lower_part",) if number in ("11", "12") else ("portrait",)
    if requirement == "SR-05":
        return ("portrait",)
    if requirement == "SR-06":                             # C1, C3, C4: where gaps are; the rest: how one gap looks
        return ("portrait",) if number in ("1", "3", "4") else ("weave", "portrait", *GAPS) if number == "12" else ("portrait", *GAPS)
    if requirement == "SR-07":
        return ("portrait",)
    return ()


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case259_views_"))
        (work / "request.json").write_text(json.dumps({"html": str(SUBJECT_HTML), "out": str(work)}), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(HERE / "detail_views.py"), str(work / "request.json"), str(work / "response.json")],
                       check=True, timeout=180, capture_output=True)
        _CACHE[key] = (json.loads((work / "response.json").read_text(encoding="utf-8")), work)
    return _CACHE[key]


def view_asset(name, sample_id, crop_directory):
    response, work = render()
    view = response["views"][name]
    digest = sha(work / view["file"])
    destination = Path(crop_directory) / (name + "-" + digest + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        destination.write_bytes((work / view["file"]).read_bytes())
    return {"asset_id": name + "-" + digest[:16], "kind": name + "_view", "sample_id": sample_id, "path": destination.name,
            "absolute_path": str(destination.resolve()), "sha256": digest, "width": view["width"], "height": view["height"],
            "crop_box_css_px": view["crop_box_css_px"], "device_scale_factor": view["scale"], "probe_version": response["version"],
            "boundary": "separate native render of the same subject file; supplementary enlarged view"}


def misdrawn(path, clean):
    """True when the page image shows clearly other pixels than the plain capture of the window."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as a, Image.open(clean) as b:
        if a.size != b.size:            # a page that scrolls: nothing to compare with
            return False
        a, b = (np.asarray(im.convert("RGB")).astype(int) for im in (a, b))
    return bool((abs(a - b).max(2) > 45).mean() > 0.005)


def replace_misdrawn_pages(request, directory, crop_directory):
    from scripts.eval_rules_generation.runtime import light_judge as legacy
    by_id = {a["asset_id"]: a for a in request["assets"]}
    for sample in request.get("samples", []):
        states = [s for s in sample.get("state_templates", []) if "page_" + s in render()[0]["views"]]
        pages = [a for a in sample["asset_ids"] if by_id[a]["kind"] == "document_context"]
        if len(states) != 1 or len(pages) != 1:
            continue
        name, old = "page_" + states[0], by_id[pages[0]]
        response, work = render()
        if misdrawn(legacy._source_path(old, directory), work / response["views"][name]["file"]):
            new = {**view_asset(name, sample["sample_id"], crop_directory), "kind": old["kind"], "replaces_asset_id": old["asset_id"]}
            sample["asset_ids"] = [new["asset_id"] if a == old["asset_id"] else a for a in sample["asset_ids"]]
            sample["page_image"], by_id[new["asset_id"]] = "MISDRAWN_REPLACED", new
    used = {a for sample in request["samples"] for a in sample["asset_ids"]}
    request["assets"] = [a for key, a in by_id.items() if key in used]


def image_sources(request, directory, config):
    _ORIGINAL(request, directory, config)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory or SUBJECT_HTML is None:
        raise ValueError("case_detail_views requires light_asset_directory and the subject HTML path")
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    replace_misdrawn_pages(request, directory, crop_directory)
    for name in views_for(request["evidence_id"]):
        state, added = render()[0]["views"][name]["state"], False
        for sample in request.get("samples", []):
            if not sample.get("page_image") or state not in sample.get("state_templates", []):
                continue
            view = view_asset(name, sample["sample_id"], crop_directory)
            if view["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"] = [*sample["asset_ids"], view["asset_id"]]
                if view["asset_id"] not in {a["asset_id"] for a in request["assets"]}:
                    request["assets"] = [*request["assets"], view]
            sample.setdefault("detail_views", []).append(name)
            added = True
        if not added:
            raise ValueError("No sample for view " + name + " in " + request["evidence_id"])
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_detail_views"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
