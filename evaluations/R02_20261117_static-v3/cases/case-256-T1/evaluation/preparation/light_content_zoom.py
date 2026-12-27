"""Case-local opt-in (copied from case-230/236 via case-243): add one zoomed view of the page content to each Judge request.

Case-256: `region_fractions` in the frozen settings lists fixed fractions of the document image
(left, top, right, bottom); each gives one zoom. The border fills the page edge, so a background-difference box would
cover the page. Regions, from the input: (1) 38%-100% x 38%-64%, where the two letter rows meet (bottom of O, K stem corner,
gap between O and A, Y over O, Y and K, Y cut by the right edge); (2) 46%-100% x 2%-24%, the top of K at the top and
right border. The same for GT and every model output; no DOM, selector or output-specific location.

With `light_document_context_only` the shared runtime sends exactly one image per state. This module wraps
`light_judge_v1_2_2._image_sources` (installed by run_paid_evaluation.py, case-local, shared runtime files
untouched) and appends the zooms. The full-page image is always sent as well.

Implementation neutral: the crop box is the bounding box of pixels that differ
from the document image's top-left pixel by more than a fixed tolerance. No DOM,
selector, class name or model-specific location is used. The zoom is skipped
(recorded, not a failure) when no content is found or when the content already
covers most of the page, so it can never remove information: the full-page image
is always sent as well.

Before zooming, a full-page image that also shows overflow hidden by the page is cut to the part a person can reach
(visible_page.py, real wheel and keyboard input; needs `visible_page_viewports` in the settings and the subject HTML).
If that probe fails the uncut image is sent and the failure is recorded on the sample.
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


def content_box(image, tolerance, margin):
    """Bounding box of pixels differing from the top-left pixel, padded by margin."""
    from PIL import Image, ImageChops
    rgb = image.convert("RGB")
    background = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
    mask = ImageChops.difference(rgb, background).convert("L").point(lambda v: 255 if v > tolerance else 0)
    box = mask.getbbox()
    if box is None:
        return None
    return (max(0, box[0] - margin), max(0, box[1] - margin),
            min(rgb.width, box[2] + margin), min(rgb.height, box[3] + margin))


def region_box(image, region):
    """Fixed fraction of the image (one entry of case-256 `region_fractions`)."""
    l, t, r, b = region
    return (round(l * image.width), round(t * image.height), round(r * image.width), round(b * image.height))


def zoom_asset(source, directory, crop_directory, settings, region=None):
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before content zoom")
    with Image.open(path) as image:
        if region:
            box = region_box(image, region)
        else:
            box = content_box(image, settings["tolerance"], settings["margin_px"])
            if box is None:
                return None, "NO_CONTENT"
            area = (box[2] - box[0]) * (box[3] - box[1])
            if area > settings["max_area_share"] * image.width * image.height:
                return None, "CONTENT_COVERS_PAGE"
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

