"""Case-local opt-in (copied from case-230/236 via case-243/254): add one zoomed view of the page content to each Judge request.

Case-257 uses the content-box mode (no region_fraction): the page background is a flat colour, so the box holds the
whole house, whatever the layout.

The console's small buttons, ports and the screen's narrow bezel are only a few
CSS pixels wide, so the full-page image alone is too coarse for them. With
`light_document_context_only` the shared runtime sends exactly that one image per
state. This module wraps `light_judge_v1_2_2._image_sources` (installed by
run_paid_evaluation.py, case-local, shared runtime files untouched) and, when
the frozen Judge config carries `case_content_zoom`, appends to each state one
crop of the document image's non-background area, upscaled by a fixed factor.

Implementation neutral: the crop box is the bounding box of pixels that differ
from the document image's top-left pixel by more than a fixed tolerance. No DOM,
selector, class name or model-specific location is used. The zoom is skipped
(recorded, not a failure) when no content is found or when the content already
covers most of the page, so it can never remove information: the full-page image
is always sent as well.

Before that, the full-page image is cut to the part a person can reach (visible_extent.py): a full-page screenshot
also shows overflow that the page hides (found in case-258), which could shift or shrink the house in the picture.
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
HERE = Path(__file__).resolve().parent
SUBJECT_HTML = None          # set by run_paid_evaluation.py before evaluate.run
_EXTENT = {}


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


def region_box(image, settings):
    """Fixed fraction of the image (case-254 `region_fraction`)."""
    l, t, r, b = settings["region_fraction"]
    return (round(l * image.width), round(t * image.height), round(r * image.width), round(b * image.height))


def visible_extent(settings):
    """Reachable page size per state of the current subject (visible_extent.py), measured once per subject."""
    key = sha(Path(SUBJECT_HTML))
    if key not in _EXTENT:
        work = Path(tempfile.mkdtemp(prefix="case257_extent_"))
        (work / "request.json").write_text(json.dumps({"html": str(SUBJECT_HTML), "viewports": settings["state_viewports"]}), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(HERE / "visible_extent.py"), str(work / "request.json"),
                        str(work / "response.json")], check=True, timeout=180, capture_output=True)
        _EXTENT[key] = json.loads((work / "response.json").read_text(encoding="utf-8"))["extent"]
    return _EXTENT[key]


def seen_part(source, directory, crop_directory, extent):
    """The document image cut to what a person can reach; the same asset when nothing is hidden."""
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before cutting hidden overflow")
    with Image.open(path) as image:
        size = (min(image.width, extent[0]), min(image.height, extent[1]))
        if size == image.size:
            return source
        identity = fingerprint({"source": source["sha256"], "visible_size": list(size)})
        destination = Path(crop_directory) / ("page-" + identity + ".png")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            image.convert("RGB").crop((0, 0, *size)).save(destination)
    return {"asset_id": "page-" + identity[:20], "kind": source["kind"], "sample_id": source.get("sample_id"),
            "path": destination.name, "absolute_path": str(destination.resolve()), "sha256": sha(destination),
            "width": size[0], "height": size[1], "crop_source_asset_id": source["asset_id"], "crop_box": [0, 0, *size],
            "boundary": "full-document image without the overflow that the page hides"}


def zoom_asset(source, directory, crop_directory, settings):
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before content zoom")
    with Image.open(path) as image:
        if settings.get("region_fraction"):
            box = region_box(image, settings)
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
    if SUBJECT_HTML is None:
        raise ValueError("case_content_zoom requires the subject HTML path")
    extent = visible_extent(settings)
    by_id = {a["asset_id"]: a for a in request["assets"]}
    for sample in request.get("samples", []):
        documents = [by_id[a] for a in sample.get("asset_ids", []) if by_id.get(a, {}).get("kind") == "document_context"]
        if len(documents) != 1:
            continue
        states = [s for s in sample.get("state_templates", []) if s in extent]
        if len(states) != 1:
            raise ValueError("Sample without exactly one static state")
        page = seen_part(documents[0], directory, crop_directory, extent[states[0]])
        sample["page_image"] = "AS_CAPTURED" if page is documents[0] else "HIDDEN_OVERFLOW_CUT"
        by_id[page["asset_id"]] = page
        sample["asset_ids"] = [page["asset_id"] if a == documents[0]["asset_id"] else a for a in sample["asset_ids"]]
        asset, status = zoom_asset(page, directory, crop_directory, settings)
        sample["content_zoom_status"] = status
        if asset and asset["asset_id"] not in sample["asset_ids"]:
            sample["asset_ids"].append(asset["asset_id"])
            by_id[asset["asset_id"]] = asset
    used = {a for sample in request.get("samples", []) for a in sample.get("asset_ids", [])}
    request["assets"] = [a for key, a in by_id.items() if key in used]
    return request["assets"]


def install(config, subject_html=None):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    global SUBJECT_HTML
    if not config.get("case_content_zoom"):
        return False
    SUBJECT_HTML = str(subject_html) if subject_html else None
    light._image_sources = image_sources
    return True

