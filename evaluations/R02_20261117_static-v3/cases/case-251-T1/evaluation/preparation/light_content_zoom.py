"""Case-local opt-in (adapted from case-244/case-230): add one zoomed view of the card column to each Judge request.

The fold triangles, slanted-edge shadows, dots and font weights of case-251 are a few CSS
pixels, so the full-page image alone is coarse for them. With `light_document_context_only`
the shared runtime sends exactly one document image per state. This module wraps
`light_judge_v1_2_2._image_sources` (installed by run_paid_evaluation.py, case-local, shared
runtime files untouched) and, when the frozen Judge config carries `case_content_zoom`,
appends to each wide state (document image at least `min_width` px wide) one crop of the
horizontally centred column `band_px` wide, full height, upscaled by a fixed factor.

Case-251 change from case-244: the page background is a photo, so the "differs from the
top-left pixel" box would cover the whole page; the crop is instead a fixed centred band
taken from input F3 (wide cards about 39 times the body font size, centred). No DOM,
selector, class name or model-specific location is used. Narrow states get no zoom (the
cards already fill the page); the full-page image is always sent as well.
"""
from __future__ import annotations

import copy
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, sha

KIND = "content_zoom"
_ORIGINAL = light._image_sources


def content_box(image, settings):
    """Fixed, horizontally centred band of the document image (case-251)."""
    if image.width < settings["min_width"]:
        return None
    half = settings["band_px"] // 2
    centre = image.width // 2
    return (max(0, centre - half), 0, min(image.width, centre + half), min(image.height, settings["max_height_px"]))


def zoom_asset(source, directory, crop_directory, settings):
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before content zoom")
    with Image.open(path) as image:
        box = content_box(image, settings)
        if box is None:
            return None, "NARROW_PAGE"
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
    request["assets"] = list(request["assets"]) + added
    return request["assets"]


def install(config):
    """Install only for a config that opts in; returns whether the wrapper is active."""
    if not config.get("case_content_zoom"):
        return False
    light._image_sources = image_sources
    return True

