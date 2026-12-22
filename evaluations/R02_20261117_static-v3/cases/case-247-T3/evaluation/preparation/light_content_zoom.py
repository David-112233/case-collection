"""Case-local opt-in (copied from case-243, which carried case-230/236's static zoom and `region_fraction`;
case-237's `case_dynamic_zoom` added): add one zoomed view of the page content to each Judge request.

Case-247: the room sits in the middle of a plain light-blue page and the two small buttons sit in the bottom-right
corner, so the background-difference box would span from the room to the corner and could pass the area limit. The
frozen settings therefore use `region_fraction` (left, top, right, bottom) for both zooms: 20%-80% x 5%-85% of the
image, widened from the input's "正中间略偏上放着一间立体的小工作室". It is the same for GT and every model output
and uses no DOM, selector or output-specific location.

`case_dynamic_zoom` (as case-237): the action-sequence states (night, zoom, back) have no document image, only one
viewport crop each; with `case_dynamic_zoom` in the frozen Judge config each such state also gets one zoom of the
same fixed region of its crop. The crop itself is still sent, so the zoom never removes information.

With `light_document_context_only` the shared runtime sends exactly one image per static state. This module wraps
`light_judge_v1_2_2._image_sources` (installed by run_paid_evaluation.py, case-local, shared runtime files untouched)
and appends the zooms. The content-box method (pixels differing from the top-left pixel by more than a tolerance)
stays available for settings without `region_fraction`.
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


def region_box(image, settings):
    """Fixed fraction of the image (case-243 `region_fraction`)."""
    l, t, r, b = settings["region_fraction"]
    return (round(l * image.width), round(t * image.height), round(r * image.width), round(b * image.height))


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
    by_id = {a["asset_id"]: a for a in request["assets"]}
    added = []
    for sample in request.get("samples", []):
        documents = [by_id[a] for a in sample.get("asset_ids", []) if by_id.get(a, {}).get("kind") == "document_context"]
        if len(documents) != 1:
            continue
        asset, status = zoom_asset(documents[0], directory, crop_directory, settings)
        sample["content_zoom_status"] = status
        if asset and asset["asset_id"] not in sample["asset_ids"]:
            sample["asset_ids"].append(asset["asset_id"])
            if asset["asset_id"] not in by_id:
                by_id[asset["asset_id"]] = asset
                added.append(asset)
    dynamic = config.get("case_dynamic_zoom")
    if dynamic:
        for sample in request.get("samples", []):
            ids = sample.get("asset_ids", [])
            if any(by_id.get(a, {}).get("kind") == "document_context" for a in ids):
                continue
            regions = [by_id[a] for a in ids if by_id.get(a, {}).get("kind") in {"target_region", "target_context", "viewport"}]
            if len(regions) != 1:
                continue
            asset, status = zoom_asset(regions[0], directory, crop_directory, dynamic)
            sample["dynamic_zoom_status"] = status
            if asset and asset["asset_id"] not in ids:
                ids.append(asset["asset_id"])
                if asset["asset_id"] not in by_id:
                    by_id[asset["asset_id"]] = asset
                    added.append(asset)
    request["assets"] = list(request["assets"]) + added
    return request["assets"]


def install(config):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    if not (config.get("case_content_zoom") or config.get("case_dynamic_zoom")):
        return False
    light._image_sources = image_sources
    return True

