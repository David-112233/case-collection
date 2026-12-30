"""Case-271: read the open cardboard box from a screenshot (no selector, class name or DOM fact).

locate(image)      background colour, the box as one connected shape on it, and what else is on the page.
read_box(image)    the named corners of an open box seen edge-on from above, or None when the outline is not such a box.

The outline of that box is a 14-corner polygon with one fixed order of outward (+) and inward (-) corners. Going clockwise in
the picture from the lowest corner:
    bottom +, bottom_left +, joint_left - (front-left flap leaves the wall), tip_left +, mouth_left -, outer_left +, peak_left +,
    mouth_back -, peak_right +, outer_right +, mouth_right -, tip_right +, joint_right -, bottom_right +
Only this exact order is read; a box drawn otherwise gives None and its conditions stay with the Judge. The front mouth corner lies
inside the outline: it is the upper end of the vertical colour boundary that starts at the bottom corner.
Written 2026-12-28 before any case-271 model output existed; GT was used only to check the reading.
"""
from collections import Counter

CLEAR, SLIGHT = 40, 6    # per-channel difference: surely not background / not exactly background
CELL, REACH = 4, 2       # grouping cell in px, and how many cells apart still counts as one shape
NAMES = ("bottom", "bottom_left", "joint_left", "tip_left", "mouth_left", "outer_left", "peak_left", "mouth_back",
         "peak_right", "outer_right", "mouth_right", "tip_right", "joint_right", "bottom_right")
SIGNS = "++-+-++-++-+-+"


def pixels(image):
    import numpy as np
    return np.asarray(image.convert("RGB")).astype(int)


def locate(image):
    """{background, box (x0,y0,x1,y1) or None, mask, other_share}; the box is the largest shape that differs from the background."""
    import numpy as np
    a = pixels(image)
    h, w = a.shape[:2]
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    background = Counter(map(tuple, ring.tolist())).most_common(1)[0][0]
    differs = abs(a - np.array(background)).max(2)
    mask = differs > CLEAR
    rows, cols = -(-h // CELL), -(-w // CELL)
    padded = np.zeros((rows * CELL, cols * CELL), bool)
    padded[:h, :w] = mask
    count = padded.reshape(rows, CELL, cols, CELL).sum((1, 3))
    label, groups = np.zeros((rows, cols), int), []
    for start in zip(*np.nonzero(count >= 3)):
        if label[start]:
            continue
        number, stack, total = len(groups) + 1, [start], 0
        label[start] = number
        while stack:
            r, c = stack.pop()
            total += int(count[r, c])
            for rr in range(max(0, r - REACH), min(rows, r + REACH + 1)):
                for cc in range(max(0, c - REACH), min(cols, c + REACH + 1)):
                    if not label[rr, cc] and count[rr, cc] >= 3:
                        label[rr, cc] = number
                        stack.append((rr, cc))
        groups.append(total)
    if not groups:
        return {"background": background, "box": None, "mask": mask, "other_share": 0.0, "stray_share": float((differs > SLIGHT).mean())}
    best = groups.index(max(groups)) + 1
    shape = mask & np.kron(label == best, np.ones((CELL, CELL), bool))[:h, :w]
    ys, xs = np.nonzero(shape)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    away = differs > SLIGHT
    away[max(0, box[1] - 6):box[3] + 6, max(0, box[0] - 6):box[2] + 6] = False
    return {"background": background, "box": box, "mask": shape, "other_share": (sum(groups) - max(groups)) / max(groups),
            "stray_share": float(away.mean())}


def outline(mask):
    """Outer boundary pixels of the shape, clockwise in the picture (Moore neighbour tracing)."""
    import numpy as np
    m = np.pad(mask, 2)
    ys, xs = np.nonzero(m)
    start = (int(ys[0]), int(xs[0]))
    ring = [(0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1)]
    path, here, came = [start], start, 0
    for _ in range(8 * int(m.sum() ** 0.5) * 20):
        for k in range(1, 9):
            d = (came + k) % 8
            y, x = here[0] + ring[d][0], here[1] + ring[d][1]
            if m[y, x]:
                back = (here[0] + ring[(d - 1) % 8][0] - y, here[1] + ring[(d - 1) % 8][1] - x)
                came, here = ring.index(back), (y, x)
                break
        else:
            return []
        if here == start:
            break
        path.append(here)
    return [(x - 2, y - 2) for y, x in path]


def simplify(path, tolerance):
    """Closed Douglas-Peucker: the corner points of the outline."""
    import numpy as np
    p = np.array(path, float)
    a = int(np.argmax(p[:, 1]))
    p = np.roll(p, -a, axis=0)
    b = int(np.argmax(((p - p[0]) ** 2).sum(1)))
    keep = set()

    def split(i, j):
        keep.update((i, j % len(p)))
        if j - i < 2:
            return
        s, e = p[i], p[j % len(p)]
        d = e - s
        q = p[i + 1:j] - s
        far = abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / max(1e-9, float((d ** 2).sum()) ** 0.5)
        k = int(far.argmax())
        if far[k] > tolerance:
            split(i, i + 1 + k)
            split(i + 1 + k, j)
    split(0, b)
    split(b, len(p))
    return [tuple(p[i]) for i in sorted(keep)]


def turns(corners):
    signs = ""
    for i in range(len(corners)):
        (ax, ay), (bx, by), (cx, cy) = corners[i - 1], corners[i], corners[(i + 1) % len(corners)]
        signs += "+" if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) > 0 else "-"
    return signs


def front_corner(a, bottom, top_limit):
    """Upper end of the vertical colour boundary above the bottom corner, or None when there is no such boundary."""
    import numpy as np
    x, y = int(round(bottom[0])), int(round(bottom[1]))
    unit = max(1, round((y - top_limit) / 190))
    rows = range(y - 8 * unit, int(top_limit), -1)
    seen, missed = None, 0
    for r in rows:
        left, right = a[r, x - 5 * unit:x - 2 * unit].mean(0), a[r, x + 2 * unit + 1:x + 5 * unit + 1].mean(0)
        if abs(left - right).max() >= 24:
            seen, missed = r, 0
        else:
            missed += 1
            if missed > 4 * unit:
                break
    return None if seen is None or y - seen < 20 * unit else (float(x), float(seen))


def read_box(image, found=None):
    """{corner name: (x, y)} including mouth_front, or None."""
    found = found or locate(image)
    if not found["box"]:
        return None
    x0, y0, x1, y1 = found["box"]
    size = max(x1 - x0, y1 - y0)
    if size < 60:
        return None
    path = outline(found["mask"])
    if len(path) < 100:
        return None
    for share in (0.008, 0.011, 0.015):
        corners = simplify(path, max(1.6, share * size))
        if len(corners) != len(NAMES):
            continue
        low = max(range(len(corners)), key=lambda i: corners[i][1])
        corners = corners[low:] + corners[:low]
        if turns(corners) == SIGNS:
            c = dict(zip(NAMES, corners))
            if not (c["mouth_left"][0] < c["mouth_back"][0] < c["mouth_right"][0] and c["bottom_left"][0] < c["bottom"][0] < c["bottom_right"][0]):
                return None
            c["mouth_front"] = front_corner(pixels(image), c["bottom"], c["mouth_back"][1])
            return c
    return None
