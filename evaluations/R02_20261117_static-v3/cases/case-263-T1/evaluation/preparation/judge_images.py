"""Case-263 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. Per request:
1. Shared code cuts overflow that the page hides from the page images (evaluation_common/visible_page.py).
2. The 1280x900 sample of a building condition also gets the enlarged views its requirement needs (VIEWS, detail_views.py). Conditions about
   several page sizes or about movement get the page images alone.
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
VIEWS = {   # which enlarged views answer the questions of a requirement; the page image is always there
    "SR-02": ("building",), "SR-03": ("portico",), "SR-04": ("building", "left_end"), "SR-05": ("building", "left_end"), "SR-06": ("building", "left_end", "portico"),
    "SR-07": ("building", "left_end"), "SR-08": ("left_end", "building"), "SR-09": ("portico",), "SR-10": ("portico",), "SR-11": ("portico",), "SR-12": ("portico",),
    "SR-13": ("building", "portico"), "SR-14": ("building",),
}


def views_for(evidence_id):
    """SR-01 asks about the page as a whole, DR-01 about its movement: page images alone."""
    return VIEWS.get(evidence_id.split(".")[0], ())


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case263_views_"))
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


def image_sources(request, directory, config):
    _ORIGINAL(request, directory, config)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory or SUBJECT_HTML is None:
        raise ValueError("case_detail_views requires light_asset_directory and the subject HTML path")
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    if len(request.get("samples", [])) != 1:
        return request["assets"]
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
