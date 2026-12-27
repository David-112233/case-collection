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
"""
from __future__ import annotations

import copy
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, sha

KIND = "content_zoom"
_ORIGINAL = light._image_sources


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
    for sample in request.get("samples", []):
        documents = [by_id[a] for a in sample.get("asset_ids", []) if by_id.get(a, {}).get("kind") == "document_context"]
        if len(documents) != 1:
            continue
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


def install(config):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    if not config.get("case_content_zoom"):
        return False
    light._image_sources = image_sources
    return True

