"""case-244-T1 GT check (2026-12-22): ring boxes, colour at the 8 crossings, and overflow at 1280/768/500/375.

    python cases/case-244-T1/review_20261222/check_crossings.py [out_dir]

Crossing points are computed from the ring geometry (ring outer 230, stroke 15, stroke mid radius 107.5,
lower ring centres offset (+-125, +100) from the upper ones) and scaled by the rendered ring width.
Uses the ANGLE SwiftShader flags used by the other cloud checks.
"""
import asyncio, pathlib, sys, tempfile
from playwright.async_api import async_playwright
from PIL import Image

GT = (pathlib.Path(__file__).resolve().parents[1] / "ground_truth.html").as_uri()
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="case244_"))
# crossing: (upper ring, offset from its centre at scale 1, ring expected on top)
REL = {
    "blue/yellow upper": ("b", (107.1, -5.8), "blue"),
    "blue/yellow lower": ("b", (17.9, 105.8), "yellow"),
    "yellow/black left": ("k", (-107.1, -5.8), "yellow"),
    "yellow/black lower": ("k", (-17.9, 105.8), "black"),
    "black/green right": ("k", (107.1, -5.8), "black"),
    "black/green lower": ("k", (17.9, 105.8), "green"),
    "green/red left": ("r", (-107.1, -5.8), "green"),
    "green/red lower": ("r", (-17.9, 105.8), "red"),
}
REF = {"blue": (0, 133, 199), "yellow": (244, 195, 0), "black": (0, 0, 0),
       "green": (0, 159, 61), "red": (223, 0, 36), "white": (255, 255, 255)}


def near(c):
    return min(REF, key=lambda k: sum((a - b) ** 2 for a, b in zip(REF[k], c)))


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = await b.new_page(viewport={"width": 1280, "height": 800})
        await pg.goto(GT)
        for w in (1280, 768, 500, 375):
            await pg.set_viewport_size({"width": w, "height": 800})
            boxes = await pg.evaluate("[...document.querySelectorAll('.ring1,.ring3,.ring5')]"
                                      ".map(e=>{const b=e.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2,b.width]})")
            sw = await pg.evaluate("document.documentElement.scrollWidth")
            shot = OUT / f"gt_{w}.png"
            await pg.screenshot(path=str(shot))
            im = Image.open(shot).convert("RGB")
            c = dict(zip("bkr", boxes)); s = boxes[0][2] / 230
            print(f"{w}px: scale {s:.3f}, scrollWidth {sw} ({'no overflow' if sw <= w else 'OVERFLOW'})")
            bad += sw > w
            for k, (r, (dx, dy), want) in REL.items():
                x, y = c[r][0] + dx * s, c[r][1] + dy * s
                got = near(im.getpixel((round(x), round(y))))
                bad += got != want
                print(f"  {k}: want {want}, got {got} {'OK' if got == want else 'BAD'}")
        await b.close()
    print("screenshots in", OUT)
    sys.exit(1 if bad else 0)


asyncio.run(main())
