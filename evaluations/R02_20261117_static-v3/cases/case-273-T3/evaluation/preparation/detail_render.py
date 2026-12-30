"""Case-273 enlarged images, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: a chest is one to two hundred pixels wide and its lines only a few, so the Judge
gets images rendered at a higher device scale from the same subject file at 1280x900 (not an upscale). The operations
of case_actions.py are run at 1x up to the requested state, then replayed with the same click points at 3x. Views:
- near: the nearest chest with its cell of the ground; left: the nearest chest of the left column with its cell - both
  with room for a raised lid, at the places the ground grid gives (case_scene.py);
- scene: everything drawn on the page.
The same procedure for GT and every model output, no DOM or output-specific location. Without a ground grid every view
is the drawn part of the page. The page screenshot stays the primary evidence.
Written 2026-12-28 before any case-273 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case273-detail-render/1.0"


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import numpy as np
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions
    import case_scene as cs
    from playwright.sync_api import sync_playwright
    from PIL import Image
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    vp, settings = request["viewport"], request["settings"]
    env = {"locale": "zh-CN", "timezone_id": "America/New_York"}

    def opened(browser, scale):
        page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
        page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        case_actions.outside(page)
        page.wait_for_timeout(1000)
        return page

    def view_box(name, scene, after):
        """[x1, y1, x2, y2] of a view in CSS px, and where it came from."""
        drawn = cs.box_of(scene.content | cs.changed(scene.image, after))
        if name != "scene" and scene.facts["ok"]:
            chest = cs.NEAR if name == "near" else cs.LEFT
            u, w = cs.centre(chest)
            cell = cs.on_page(scene.H, np.array([[u + a, w + b] for a in (-0.5, 0.5) for b in (-0.5, 0.5)]))
            points = np.concatenate([cell, np.array(scene.hull(chest, open_=True))])
            return [*points.min(0), *points.max(0)], "ground_grid"
        return (drawn, "drawn") if drawn else ([vp["width"] / 4, vp["height"] / 6, vp["width"] * 3 / 4, vp["height"] * 5 / 6], "fallback")

    made = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            page = opened(browser, 1)
            scene = case_actions.scene(page)
            for operation in request["operations"]:
                case_actions.OPS[operation](page)
            after = case_actions.shot(page)
            page.close()
            points = [u[2] for u in case_actions.USED]
            case_actions._REPLAY = list(points) if points else None
            pictures = {}
            for name in request["views"]:
                box, source = view_box(name, scene, after)
                m = settings["margin_px"]
                box = [max(0, int(box[0]) - m), max(0, int(box[1]) - m), min(vp["width"], int(box[2]) + m), min(vp["height"], int(box[3]) + m)]
                scale = min(settings["scale"], settings["max_side_px"] / max(box[2] - box[0], box[3] - box[1]))
                if scale not in pictures:
                    case_actions._REPLAY = list(points) if points else None
                    page = opened(browser, scale)
                    for operation in request["operations"]:
                        case_actions.OPS[operation](page)
                    pictures[scale] = page.screenshot(scale="device")
                    page.close()
                with Image.open(io.BytesIO(pictures[scale])) as image:
                    image.convert("RGB").crop([round(v * scale) for v in box]).save(request["out"][name])
                made[name] = {"crop_box_css_px": box, "crop_source": source, "device_scale_factor": scale}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps({"version": VERSION, "status": "RENDERED", "views": made}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
