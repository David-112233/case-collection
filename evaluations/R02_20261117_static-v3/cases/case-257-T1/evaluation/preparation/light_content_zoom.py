"""Case-257 images for each Judge request (wraps `light_judge_v1_2_2._image_sources`; shared runtime files untouched).

Installed by run_paid_evaluation.py only when the frozen Judge config carries `case_detail_views`. Per request:
1. Shared code cuts overflow that the page hides from the page image (evaluation_common/visible_page.py).
2. On the wide state, the enlarged views that this condition's Requirement needs are added (detail_views.py). Conditions
   that compare viewports ask about position, size and shrinking only and get no enlarged view.
The enlarged views are rendered once per subject file. If that render fails, the run stops before anything is sent.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import sha

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "scripts/case_tools/evaluation_common"))
import visible_page
import detail_views

KIND = "detail_view"
_ORIGINAL = light._image_sources
HERE = Path(__file__).resolve().parent
SUBJECT_HTML = None          # set by run_paid_evaluation.py before evaluate.run
_CACHE = {}


def render():
    """(response, folder) of detail_views.py for the current subject, once per subject file."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _CACHE:
        work = Path(tempfile.mkdtemp(prefix="case257_view_"))
        (work / "request.json").write_text(json.dumps({"html": str(SUBJECT_HTML), "out": str(work)}), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(HERE / "detail_views.py"), str(work / "request.json"), str(work / "response.json")],
                       check=True, timeout=180, capture_output=True)
        _CACHE[key] = (json.loads((work / "response.json").read_text(encoding="utf-8")), work)
    return _CACHE[key]


def view_asset(name, sample_id, crop_directory):
    response, work = render()
    view = response["views"].get(name)
    if view is None:
        return None
    digest = sha(work / view["file"])
    destination = Path(crop_directory) / (name + "-" + digest + ".png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        destination.write_bytes((work / view["file"]).read_bytes())
    return {"asset_id": name + "-" + digest[:16], "kind": KIND, "sample_id": sample_id, "path": destination.name,
            "absolute_path": str(destination.resolve()), "sha256": digest, "width": view["width"], "height": view["height"],
            "crop_box_css_px": view["crop_box_css_px"], "device_scale_factor": view["scale"], "probe_version": response["version"],
            "boundary": "separate native render of the same subject file; supplementary enlarged view"}


def image_sources(request, directory, config):
    chosen = _ORIGINAL(request, directory, config)
    if not config.get("case_detail_views"):
        return chosen
    crop_directory = config.get("light_asset_directory")
    if not crop_directory or SUBJECT_HTML is None:
        raise ValueError("case_detail_views requires light_asset_directory and the subject HTML path")
    visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
    samples = [s for s in request.get("samples", []) if s.get("page_image")]
    if len(samples) != 1 or detail_views.STATE not in samples[0].get("state_templates", []):
        return request["assets"]
    sample, = samples
    names = detail_views.views_for(request["evidence_id"])
    views = [asset for asset in (view_asset(name, sample["sample_id"], crop_directory) for name in names) if asset]
    sample["detail_views"] = len(views) if len(views) == len(names) else "NO_CONTENT"
    sample["asset_ids"] = list(sample["asset_ids"]) + [a["asset_id"] for a in views if a["asset_id"] not in sample["asset_ids"]]
    known = {a["asset_id"] for a in request["assets"]}
    request["assets"] = list(request["assets"]) + [a for a in views if a["asset_id"] not in known]
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_detail_views"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True
