"""Case-259 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or DOM structure is read. The page is
a plain weave of light bands, so the picture itself gives a grid, at 1280x900, 1920x1080 and 500x800:
- bands: rows (columns) of pixels that run along a band are much lighter than the rows between two bands; their centres
  give the number of bands, the spacing and how even it is;
- holes: the open square between four bands shows only the background. Its colour is read in a small window in the
  middle, which makes a map with one colour per hole: this is where the shade behind the figure is measured, because the
  difference is far too small to be read off a screenshot by eye;
- shade: the largest connected group of holes darker than the outer ring of holes, with its outline per row;
- band width: length of the light-and-outline run between two holes; band colours inside and outside the shade;
- edges: share of band pixels in a strip along each page edge and in each corner, against the whole page;
- scroll: how far real mouse wheel and keyboard input move the window (evaluation_common/visible_page.py) and whether a
  wheel changes the view. The document is a few px taller than the window in GT but cannot be scrolled.
The picture is a capture of the window, taken before anything else: this weave (SVG mask and pattern) is now and then
drawn wrong by software rendering when the page is resized for a full-page capture (found 2026-12-27 with a variant).
Only a page that scrolls is measured on its full-page image, cut to the part a person can reach. Written 2026-12-27 before any case-259 model output existed;
GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case259-page-facts/1.0"
LIGHT, OUTLINE = 150, 60      # every channel above LIGHT: band; every channel below OUTLINE: black outline


def centres(share):
    """Centres of the bands along one axis from the share of band pixels per row; [] when there is no clear alternation."""
    import numpy as np
    low, high = np.percentile(share, 15), np.percentile(share, 85)
    if high - low < 0.15:
        return []
    on, runs, start = share > (low + high) / 2, [], None
    for i, value in enumerate([*on, False]):
        if value and start is None:
            start = i
        if not value and start is not None:
            runs.append((start, i))
            start = None
    if runs and runs[0][0] == 0:       # cut by the page edge: the centre is unknown
        runs = runs[1:]
    if runs and runs[-1][1] == len(share):
        runs = runs[:-1]
    return [(a + b - 1) / 2 for a, b in runs]


def spacing(c):
    import numpy as np
    if len(c) < 3:
        return None
    gaps = np.diff(c)
    return {"count": len(c), "pitch": round(float((c[-1] - c[0]) / (len(c) - 1)), 3), "median": round(float(np.median(gaps)), 3),
            "spread": round(float((gaps.max() - gaps.min()) / np.median(gaps)), 3)}


def widths(band, lines, between):
    """Band run lengths along the lines through the holes, one per crossed band."""
    import numpy as np
    out = []
    for line in lines:
        row = band[int(round(line))]
        for a, b in zip(between, between[1:]):
            out.append(int(row[int(round(a)):int(round(b)) + 1].sum()))
    return [float(np.percentile(out, q)) for q in (10, 50, 90)] if out else None


def shade_facts(colour, soft, luma, xs, ys, pitch, size):
    """Darker holes as a group: outline per row in px, and how colour behaves inside, outside and across the edge."""
    import numpy as np
    rows, cols = luma.shape
    ring = np.zeros_like(luma, bool)
    ring[[0, -1]] = ring[:, [0, -1]] = True
    keys, counts = np.unique(colour[ring], axis=0, return_counts=True)
    outside = keys[counts.argmax()]
    drop = float(outside @ [0.299, 0.587, 0.114]) - luma
    fact = {"outside": outside.tolist(), "largest_difference": int(abs(colour - outside).max())}
    dark = drop > 2
    if dark.sum() < 8:
        return {**fact, "group": None}
    level = float(np.percentile(drop[dark], 80))
    inside, seen, best = drop > level / 2, np.zeros_like(dark), []
    for start in zip(*np.nonzero(inside)):
        if seen[start]:
            continue
        stack, group = [start], []
        seen[start] = True
        while stack:
            r, c = stack.pop()
            group.append((r, c))
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < rows and 0 <= cc < cols and inside[rr, cc] and not seen[rr, cc]:
                    seen[rr, cc] = True
                    stack.append((rr, cc))
        if len(group) > len(best):
            best = group
    member = np.zeros_like(dark)
    member[tuple(zip(*best))] = True
    outline = []
    for r in np.nonzero(member.any(1))[0]:
        cs = np.nonzero(member[r])[0]
        outline.append([round(float(ys[r]), 1), round(float(xs[cs[0]] - pitch / 2), 1), round(float(xs[cs[-1]] + pitch / 2), 1)])

    def grown(mask, steps):
        for _ in range(steps):
            p = np.pad(mask, 1)
            mask = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        return mask
    core, far = ~grown(~member, 2), ~grown(member, 3)
    core_colour = np.median(colour[core], axis=0) if core.any() else np.median(colour[member], axis=0)
    # across the edge, row by row: holes that are neither the outside colour nor the full shade
    between, crossings = (drop > 0.08 * level) & (drop < 0.92 * level), []
    for r in np.nonzero(member.any(1))[0]:
        cs = np.nonzero(member[r])[0]
        for edge, step in ((cs[0], -1), (cs[-1], 1)):
            n, c = 0, edge
            while 0 <= c < cols and member[r, c]:          # inwards
                n += int(between[r, c])
                if not between[r, c]:
                    break
                c -= step
            c = edge + step
            while 0 <= c < cols and between[r, c]:         # outwards
                n += 1
                c += step
            crossings.append(n)
    return {**fact, "group": {
        "holes": int(member.sum()), "share": round(float(member.mean()), 4), "outline": outline,
        "touches_last_row": bool(member[-1].any()), "touches_sides_or_top": bool(member[0].any() or member[:, 0].any() or member[:, -1].any()),
        "other_dark_holes": int((inside & ~member).sum()), "core": core_colour.astype(int).tolist(), "core_holes": int(core.sum()),
        "core_range": int(np.ptp(colour[core], axis=0).max()) if core.any() else None,
        "outside_range": int(abs(colour[far] - outside).max()) if far.any() else None,
        "outside_holes": int(far.sum()), "hole_noise": round(float(np.percentile(soft[far | core], 95)), 2) if (far | core).any() else None,
        "difference": int(abs(core_colour - outside).max()),
        "edge_steps_median": float(np.median(crossings)), "edge_steps_max": int(max(crossings)),
        "soft_crossings_share": round(float(np.mean([n > 0 for n in crossings])), 3)}, "member": member}


def picture(image):
    import numpy as np
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    light, dark = a.min(2) > LIGHT, a.max(2) < OUTLINE
    fact = {"size": [w, h], "light_share": round(float(light.mean()), 4)}
    across, down = centres(light.mean(1)), centres(light.mean(0))
    fact["horizontal"], fact["vertical"] = spacing(across), spacing(down)
    if not fact["horizontal"] or not fact["vertical"] or min(len(across), len(down)) < 6:
        return fact
    pitch = (fact["horizontal"]["pitch"] + fact["vertical"]["pitch"]) / 2
    ys = [(p + q) / 2 for p, q in zip(across, across[1:])]
    xs = [(p + q) / 2 for p, q in zip(down, down[1:])]
    if across[0] - fact["horizontal"]["pitch"] / 2 > 2:
        ys.insert(0, across[0] - fact["horizontal"]["pitch"] / 2)
    if across[-1] + fact["horizontal"]["pitch"] / 2 < h - 2:
        ys.append(across[-1] + fact["horizontal"]["pitch"] / 2)
    band = light | dark
    # the outer strips and corners hold as much band as the page as a whole
    n, whole = max(4, int(round(pitch))), light.mean()
    strips = [light[:n], light[-n:], light[:, :n], light[:, -n:]]
    corners = [light[:2 * n, :2 * n], light[:2 * n, -2 * n:], light[-2 * n:, :2 * n], light[-2 * n:, -2 * n:]]
    fact["edge_ratio"] = [round(float(s.mean() / whole), 3) for s in strips]
    fact["corner_ratio"] = [round(float(s.mean() / whole), 3) for s in corners]
    k = max(1, int(pitch * 0.12))
    colour, soft = np.zeros((len(ys), len(xs), 3), int), np.zeros((len(ys), len(xs)))
    clean = np.zeros((len(ys), len(xs)), bool)
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            yy, xx = int(round(y)), int(round(x))
            part = (slice(max(0, yy - k), yy + k + 1), slice(max(0, xx - k), xx + k + 1))
            window = a[part].reshape(-1, 3)
            colour[i, j], soft[i, j] = np.median(window, axis=0), window.std(0).max()
            clean[i, j] = not band[part].any()
    fact["clean_holes"] = round(float(clean.mean()), 4)
    if fact["clean_holes"] < 0.98:      # something else lies in the holes: no colour map
        return fact
    # band width with its outline: everything on the line through the holes that is not a hole colour
    grounds = np.unique(colour[clean], axis=0)       # holes with something in them say nothing about the ground
    grounds = grounds[np.linspace(0, len(grounds) - 1, min(len(grounds), 9)).astype(int)]
    solid = np.min([abs(a - g).max(2) for g in grounds], axis=0) > 45
    fact["band_width_vertical"], fact["band_width_horizontal"] = widths(solid, ys[1:-1], xs), widths(solid.T, xs, ys[1:-1])
    shade = shade_facts(colour, soft, colour @ np.array([0.299, 0.587, 0.114]), np.array(xs), np.array(ys), pitch, (w, h))
    member = shade.pop("member", None)
    if member is not None:
        zone = np.zeros((h, w), bool)
        for i, j in zip(*np.nonzero(member)):
            y, x, r = int(ys[i]), int(xs[j]), int(pitch / 2)
            zone[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1] = True
        fact["band_colour"] = {name: [np.percentile(a[light & z], q, axis=0).astype(int).tolist() for q in (10, 50, 90)]
                               for name, z in (("inside", zone), ("outside", ~zone))}
    fact["shade"] = shade
    return fact


def changed(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        return ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **request.get("environment", {}))
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                before = page.screenshot()
                page.wait_for_timeout(400)
                moving = changed(before, page.screenshot())     # the page changes by itself: a wheel test proves nothing
                page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                page.mouse.wheel(0, 600)
                page.wait_for_timeout(400)
                wheel = changed(before, page.screenshot())
                extent = visible_page.reach(page)
                full = before
                if extent != [vp["width"], vp["height"]]:
                    page.evaluate("()=>window.scrollTo(0,0)")
                    full = page.screenshot(full_page=True)
                with Image.open(io.BytesIO(full)) as image:
                    seen = visible_page.cut(image.convert("RGB"), extent)
                facts["viewports"][name] = {"viewport": vp, "max_scroll": [extent[0] - vp["width"], extent[1] - vp["height"]],
                                            "wheel_changed": wheel, "moving": moving, **picture(seen)}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
