"""Case-256 opt-in: enlarged views of the places where the case-256 rules need detail, added to each Judge request.

`region_fractions` in the frozen Judge config lists fixed fractions of the page image (left, top, right, bottom); each
gives one 2x zoom. They cover the places named in the rules' render_baseline.detail_crops, with a margin for a layout
that differs a little from the GT:
1. the inside of O: its hole and inner wall (SR-06.C5-C11);
2. the top of K at the top and right border (SR-07.C2, SR-10.C2);
3. the band where the two letter rows meet: bottom of O, foot of K's stem, gap between O and A, both Y arms, Y's
   cut corner at the right edge (SR-07.C4, SR-08.C2, SR-09.C7, SR-10.C3-C6);
4. the lower left: A's triangular hole and inner wall, A's right foot on the border, Y's stem over A's side
   (SR-08.C4, C6, C7, C9, SR-10.C1, C4).
The same for GT and every model output; no DOM, selector or output-specific location. The full-page image is always
sent as well.

Before zooming, a full-page image that also shows overflow hidden by the page is cut to the part a person can reach
(visible_page.py, real wheel and keyboard input; needs `visible_page_viewports` in the settings and the subject HTML).
If that probe fails the uncut image is sent and the failure is recorded on the sample.

It wraps `light_judge_v1_2_2._image_sources` (installed by run_paid_evaluation.py); shared runtime files are untouched.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, sha

KIND = "content_zoom"
_ORIGINAL = light._image_sources
SUBJECT_HTML = None          # set by install() from run_paid_evaluation.py
_SCROLL = {}


def reachable(html, viewports):
    """{state: [x, y]} window scroll a person can reach, or None when the probe failed. Once per subject."""
    key = (sha(Path(html)), json.dumps(viewports, sort_keys=True))
    if key not in _SCROLL:
        work = Path(tempfile.mkdtemp(prefix="case256_visible_"))
        (work / "request.json").write_text(json.dumps({"html": str(html), "viewports": viewports}), encoding="utf-8")
        try:
            subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "visible_page.py"),
                            str(work / "request.json"), str(work / "response.json")],
                           check=True, timeout=180, capture_output=True)
            _SCROLL[key] = json.loads((work / "response.json").read_text(encoding="utf-8"))["scroll"]
        except Exception:
            _SCROLL[key] = None
    return _SCROLL[key]


def visible_asset(source, directory, crop_directory, viewport, scroll):
    """The full-page image cut to the reachable part; the same asset when nothing is hidden."""
    from PIL import Image
    from visible_page import visible_crop
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before visible-page crop")
    with Image.open(path) as image:
        cut = visible_crop(image, viewport, scroll)
        if cut.size == image.size:
            return source, "WHOLE_IMAGE_REACHABLE"
        identity = fingerprint({"source": source["sha256"], "visible": list(cut.size)})
        destination = Path(crop_directory) / ("visible-" + identity + ".png")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            cut.convert("RGB").save(destination)
    return dict(source, asset_id="visible-" + identity[:20], path=destination.name,
                absolute_path=str(destination.resolve()), sha256=sha(destination),
                width=cut.size[0], height=cut.size[1], crop_source_asset_id=source["asset_id"]), "HIDDEN_OVERFLOW_CUT"


def region_box(image, region):
    """Fixed fraction of the image (one entry of case-256 `region_fractions`)."""
    l, t, r, b = region
    return (round(l * image.width), round(t * image.height), round(r * image.width), round(b * image.height))


def zoom_asset(source, directory, crop_directory, settings, region):
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before content zoom")
    with Image.open(path) as image:
        box = region_box(image, region)
        scale = settings["scale"]
        size = ((box[2] - box[0]) * scale, (box[3] - box[1]) * scale)
        if max(size) > settings["max_side_px"]:
            return None, "ZOOM_TOO_LARGE"
        identity = fingerprint({"source": source["sha256"], "box": list(box), "settings": settings})
        destination = Path(crop_directory) / (identity + ".png")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            image.convert("RGB").crop(box).resize(size, Image.LANCZOS).save(destination)
    return {"asset_id": "zoom-" + identity[:20], "kind": KIND, "sample_id": source.get("sample_id"),
            "path": destination.name, "absolute_path": str(destination.resolve()), "sha256": sha(destination),
            "width": size[0], "height": size[1], "crop_source_asset_id": source["asset_id"],
            "crop_box": list(box), "zoom_scale": scale}, "ADDED"


def image_sources(request, directory, config):
    chosen = _ORIGINAL(request, directory, config)
    settings = config.get("case_content_zoom")
    if not settings:
        return chosen
    crop_directory = config.get("light_asset_directory")
    if not crop_directory:
        raise ValueError("case_content_zoom requires light_asset_directory")
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    viewports = settings["visible_page_viewports"]
    if SUBJECT_HTML is None:
        raise ValueError("visible_page_viewports requires the subject HTML path")
    scroll = reachable(SUBJECT_HTML, viewports)
    for sample in request.get("samples", []):
        documents = [by_id[a] for a in sample.get("asset_ids", []) if by_id.get(a, {}).get("kind") == "document_context"]
        if len(documents) != 1:
            continue
        state = next((s for s in sample.get("state_templates", []) if s in viewports), None)
        if scroll is None or state is None:
            sample["visible_page_status"] = "PROBE_FAILED" if scroll is None else "STATE_NOT_DECLARED"
        else:
            page, sample["visible_page_status"] = visible_asset(documents[0], directory, crop_directory,
                                                                viewports[state], scroll[state])
            if page["asset_id"] != documents[0]["asset_id"]:
                sample["asset_ids"] = [page["asset_id"] if a == documents[0]["asset_id"] else a for a in sample["asset_ids"]]
                request["assets"] = [a for a in request["assets"] if a["asset_id"] != documents[0]["asset_id"]]
                if page["asset_id"] not in by_id:
                    by_id[page["asset_id"]] = page
                    added.append(page)
                documents = [page]
        statuses = []
        for region in settings["region_fractions"]:
            asset, status = zoom_asset(documents[0], directory, crop_directory, settings, region)
            statuses.append(status)
            if asset and asset["asset_id"] not in sample["asset_ids"]:
                sample["asset_ids"].append(asset["asset_id"])
                if asset["asset_id"] not in by_id:
                    by_id[asset["asset_id"]] = asset
                    added.append(asset)
        sample["content_zoom_status"] = ",".join(statuses)
    request["assets"] = list(request["assets"]) + added
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    if not config.get("case_content_zoom"):
        return False
    global SUBJECT_HTML
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True

