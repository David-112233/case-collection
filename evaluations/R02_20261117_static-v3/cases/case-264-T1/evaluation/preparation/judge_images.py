"""Case-264 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. Per request:
1. Shared code cuts overflow that the page hides from the page images (evaluation_common/visible_page.py).
2. The 1280x900 sample of a condition about outlines, texture, shadows or the look of the brand text also gets the enlarged view it needs
   (VIEWS, detail_views.py). Conditions about places, sizes, counts, several page sizes or movement get the page images alone.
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
# Which enlarged view answers a condition: by requirement, single conditions override. The page image is always there.
VIEWS = {"SR-05": ("edges",), "SR-07": ("brand",), "SR-08": ("brand",), "SR-09": ("brand",),
         "SR-04.C5": ("edges",), "SR-04.C6": ("edges",), "SR-06.C1": ("brand",), "SR-06.C6": ("brand",), "SR-06.C8": ("brand",), "SR-06.C9": ("brand",), "SR-06.C10": ("brand",)}


def views_for(evidence_id):
    return VIEWS.get(evidence_id, VIEWS.get(evidence_id.split(".")[0], ()))


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case264_views_"))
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
