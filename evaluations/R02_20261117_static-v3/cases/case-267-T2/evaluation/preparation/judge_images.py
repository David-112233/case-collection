"""Case-267 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. Per request:
1. shared code cuts overflow that the page hides from the page images (evaluation_common/visible_page.py);
2. a condition about a part also gets the enlarged views that show that part (views_for, rendered by detail_views.py):
   closed views go with the closed picture, the spread view with the spread picture. Conditions about the page, about
   sizes and places, about several page sizes and about timing get the page images alone.
The page image is always sent. The views are rendered once per subject file; if that fails, the run stops before anything is sent.
Written 2026-12-28 before any case-267 model output existed.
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
STATES = {"closed": ("wide", "dr_closed"), "spread": ("dr_spread",)}      # captured states an enlarged view belongs to
REQUIREMENTS = {                                                          # by requirement; the few conditions below override it
    "SR-02": ("bubble",), "SR-03": ("bubble",), "SR-04": ("closed",), "SR-06": ("closed", "spread"), "SR-07": ("closed", "spread"), "SR-08": ("closed", "spread"),
    "SR-09": ("closed", "spread"), "SR-10": ("closed", "spread"), "DR-03": ("closed", "spread"), "DR-04": ("closed", "spread"), "DR-05": ("spread",),
    "DR-06": ("spread",), "DR-07": ("spread",),
}
CONDITIONS = {
    "SR-02.C1": (), "SR-02.C2": (), "SR-02.C3": (), "SR-02.C4": (), "SR-07.C9": ("closed", "closed_rear"),
    "SR-07.C15": ("closed", "closed_left", "closed_right"), "SR-07.C16": ("closed", "closed_left", "closed_right"),
    "SR-08.C1": ("closed", "closed_left", "closed_right"), "SR-10.C6": ("closed", "closed_right"), "SR-10.C8": ("closed", "closed_left"),
    "SR-10.C9": ("closed", "closed_left"), "SR-10.C10": ("closed", "closed_left"), "SR-10.C11": ("closed", "closed_left"), "SR-10.C12": ("closed", "closed_left"),
}


def views_for(evidence_id):
    return CONDITIONS.get(evidence_id, REQUIREMENTS.get(evidence_id.split(".")[0], ()))


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case267_views_"))
        (work / "request.json").write_text(json.dumps({"html": str(SUBJECT_HTML), "out": str(work)}), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(HERE / "detail_views.py"), str(work / "request.json"), str(work / "response.json")],
                       check=True, timeout=240, capture_output=True)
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
    captured = {s for sample in request.get("samples", []) for s in sample.get("state_templates", [])}
    if captured & {"xwide", "narrow"}:
        return request["assets"]
    for name in views_for(request.get("evidence_id") or request["criterion"]["evidence_id"]):
        states = STATES["spread" if name == "spread" else "closed"]
        for sample in request["samples"]:
            if not set(states) & set(sample.get("state_templates", [])):
                continue
            view = view_asset(name, sample["sample_id"], crop_directory)
            if view["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"] = [*sample["asset_ids"], view["asset_id"]]
                if view["asset_id"] not in {a["asset_id"] for a in request["assets"]}:
                    request["assets"] = [*request["assets"], view]
            sample.setdefault("detail_views", []).append(name)
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_detail_views"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
