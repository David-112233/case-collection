"""Case-272 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. For every request:
1. Shared code cuts overflow that the page hides from the page image (evaluation_common/visible_page.py).
2. A 1280x900 condition also gets the enlarged views that show its parts: VIEWS by requirement, ONLY where one condition needs fewer or others.
Sky (SR-01), several page sizes and movement (DR-01) are judged on the page images alone.
All views of a subject are rendered once. If the render fails, the run stops before anything is sent.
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
VIEWS = {
    "SR-02": ("moon",), "SR-03": ("outside_left", "outside_right"), "SR-04": ("outside_right",), "SR-05": ("outside_left",), "SR-06": ("outside_left", "outside_right"),
    "SR-07": ("outside_right",), "SR-08": ("outside_left",), "SR-09": ("house",), "SR-10": ("house", "round_window"), "SR-11": ("door",),
    "SR-12": ("house", "door", "right_window", "high_window"), "SR-13": ("house", "right_window"), "SR-14": ("house", "high_window"), "SR-15": ("balcony",), "SR-16": ("house", "monster"),
}
ONLY = {
    "SR-12.C3": ("door", "right_window", "high_window", "round_window"),       # figures and ghosts behind the bars
    "SR-12.C8": ("house", "monster"), "SR-12.C9": ("house", "monster"),        # the two small caps: chimney and bent pipe
}


def views_for(evidence_id):
    return ONLY.get(evidence_id, VIEWS.get(evidence_id.split(".")[0], ()))


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case272_views_"))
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
    samples = request.get("samples", [])
    if len(samples) != 1 or "wide" not in samples[0].get("state_templates", []):
        return request["assets"]                       # several page sizes, or the still sequence
    sample, known = samples[0], {a["asset_id"] for a in request["assets"]}
    for name in views_for(request["evidence_id"]):
        asset = view_asset(name, sample["sample_id"], crop_directory)
        if asset["asset_id"] in sample["asset_ids"]:
            continue
        sample["asset_ids"] = [*sample["asset_ids"], asset["asset_id"]]
        sample.setdefault("detail_views", []).append(name)
        if asset["asset_id"] not in known:
            request["assets"] = [*request["assets"], asset]
            known.add(asset["asset_id"])
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_detail_views"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
