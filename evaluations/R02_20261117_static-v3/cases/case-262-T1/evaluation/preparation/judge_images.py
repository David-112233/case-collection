"""Case-262 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_letters_view`. Per request:
1. Shared code cuts overflow that the page hides from the page image (evaluation_common/visible_page.py).
2. On the wide state the conditions about the letters (SR-02 to SR-06) also get the enlarged view of the letters (letters_view.py).
   SR-01 asks about the page and the poster, SR-07 and SR-08 about the small text, which the view does not show: page image alone.
The view is rendered once per subject file. If the render fails, the run stops before anything is sent.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[5] / "scripts/case_tools/evaluation_common")]
import letters_view
import visible_page

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import sha

KIND = "letters_view"
LETTER_REQUIREMENTS = {"SR-02", "SR-03", "SR-04", "SR-05", "SR-06"}
_ORIGINAL = light._image_sources
SUBJECT_HTML = None          # set by install()
_CACHE = {}


def render():
    """(response, folder) of letters_view.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case262_view_"))
        (work / "request.json").write_text(json.dumps({"html": str(SUBJECT_HTML), "out": str(work)}), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(HERE / "letters_view.py"), str(work / "request.json"), str(work / "response.json")],
                       check=True, timeout=180, capture_output=True)
        _CACHE[key] = (json.loads((work / "response.json").read_text(encoding="utf-8")), work)
    return _CACHE[key]


def view_asset(sample_id, crop_directory):
    response, work = render()
    view = response["view"]
    if view is None:
        return None
    digest = sha(work / view["file"])
    destination = Path(crop_directory) / ("letters-" + digest + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        destination.write_bytes((work / view["file"]).read_bytes())
    return {"asset_id": "letters-" + digest[:16], "kind": KIND, "sample_id": sample_id, "path": destination.name,
            "absolute_path": str(destination.resolve()), "sha256": digest, "width": view["width"], "height": view["height"],
            "crop_box_css_px": view["crop_box_css_px"], "device_scale_factor": view["scale"], "probe_version": response["version"],
            "boundary": "separate native render of the same subject file; supplementary enlarged view"}


def image_sources(request, directory, config):
    _ORIGINAL(request, directory, config)
    crop_directory = config.get("light_asset_directory")
    if not crop_directory or SUBJECT_HTML is None:
        raise ValueError("case_letters_view requires light_asset_directory and the subject HTML path")
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    if request["evidence_id"].split(".")[0] not in LETTER_REQUIREMENTS:
        return request["assets"]
    for sample in request.get("samples", []):
        if not sample.get("page_image") or letters_view.STATE not in sample.get("state_templates", []):
            continue
        view = view_asset(sample["sample_id"], crop_directory)
        sample["letters_view"] = "ADDED" if view else "NO_LETTERS_ON_PAGE"
        if view and view["asset_id"] not in sample["asset_ids"]:
            sample["asset_ids"] = [*sample["asset_ids"], view["asset_id"]]
            if view["asset_id"] not in {a["asset_id"] for a in request["assets"]}:
                request["assets"] = [*request["assets"], view]
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_letters_view"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
