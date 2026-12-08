"""Case-local opt-in (copied from case-230; case-237 adds `case_dynamic_zoom`): add one zoomed view of the page content to each Judge request.

Case-237 addition (2026-12-08, after the first GT self-test, before any model run):
the action-sequence states have no document image, only one viewport crop each,
and the GT volume indicator (a few CSS pixels) was too small there for the Judge
to see it move (DR-02.C1). With `case_dynamic_zoom` in the frozen Judge config,
each such state also gets one zoom of its crop's non-background area, made the
same way as the static zoom below. The crop itself is still sent.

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


def zoom_asset(source, directory, crop_directory, settings):
    from PIL import Image
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before content zoom")
    with Image.open(path) as image:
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

