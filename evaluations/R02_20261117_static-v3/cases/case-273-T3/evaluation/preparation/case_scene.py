"""Case-273 geometry of one screenshot: the green ground grid, the camera that sees it, and where its nine chests are.

Used by the capture operations (case_actions.py), the program probe (case_page_facts.py) and the detail renders
(detail_render.py), the same way for GT and every model output. Only screenshot pixels are read: no class, id or DOM.

How the ground is found: its lowest, leftmost and rightmost line pixels are the near, left and right corner; the far
corner, which a chest may hide, is the one for which a three by three grid in perspective lies best on the line pixels;
all four corners are then refined against the lines. A square seen in perspective fixes the camera (principal point:
middle of the scene; a wrong guess moves a chest by a few pixels only), so heights above the ground can be projected.

Ground coordinates, one unit per cell: u runs from the near corner to the right corner (the chests' long side, as the
input says), w from the near corner to the left corner, z is up. Chest (column 0-2 from the left, row 0-2 from the near
side) stands in the middle of its cell with the proportions the input gives: length 0.8, depth 0.4, body height 0.4,
lid 0.2. Written 2026-12-28 before any case-273 model output existed.
"""
import io

import numpy as np
from PIL import Image, ImageDraw

VERSION = "case273-scene/1.0"
CONTENT, CHANGE = 22, 12              # channel difference from the background / between two screenshots
LENGTH, DEPTH, BODY, LID = 0.8, 0.4, 0.4, 0.2
CHESTS = [(column, row) for column in range(3) for row in range(3)]
NEAR, LEFT = (2, 0), (0, 0)          # nearest chest of all / nearest chest of the left column
# From far to near along both sides of the ground: a chest opened later never stands behind the raised lid of an
# earlier one, however the camera looks at the near corner.
ORDER = [(0, 2), (1, 2), (0, 1), (2, 2), (1, 1), (0, 0), (2, 1), (1, 0), (2, 0)]


def load(png):
    with Image.open(io.BytesIO(png)) as image:
        return np.asarray(image.convert("RGB")).astype(np.int16)


def grow(mask, n=1):
    for _ in range(n):
        out = mask.copy()
        out[1:] |= mask[:-1]; out[:-1] |= mask[1:]; out[:, 1:] |= mask[:, :-1]; out[:, :-1] |= mask[:, 1:]
        mask = out
    return mask


def shrink(mask, n=1):
    return ~grow(~mask, n)


def box_of(mask):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return None if not len(ys) else [int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1]


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())


def background(a):
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    return np.median(ring, axis=0)


# ---- plane and camera -----------------------------------------------------------------------------------------
def homography(corners):
    """Ground (u, w) to page for the near, right, far and left corner."""
    rows = []
    for (x, y), (p, q) in zip([(0, 0), (3, 0), (3, 3), (0, 3)], corners):
        rows += [[x, y, 1, 0, 0, 0, -p * x, -p * y, -p], [0, 0, 0, x, y, 1, -q * x, -q * y, -q]]
    return np.linalg.svd(np.array(rows, float))[2][-1].reshape(3, 3)


def grid_points(n=61):
    """Samples of the eight grid lines: (points, unit direction)."""
    t = np.linspace(0.02, 2.98, n)
    out = [np.column_stack([t, np.full(n, k)]) for k in range(4)] + [np.column_stack([np.full(n, k), t]) for k in range(4)]
    return np.concatenate(out)


GRID = grid_points()


def on_page(H, points):
    q = np.column_stack([points, np.ones(len(points))]) @ H.T
    return q[:, :2] / q[:, 2:3]


def hits(mask, xy):
    h, w = mask.shape
    x, y = np.round(xy[:, 0]).astype(int), np.round(xy[:, 1]).astype(int)
    inside = (x >= 0) & (y >= 0) & (x < w) & (y < h)
    out = np.zeros(len(xy), bool)
    out[inside] = mask[y[inside], x[inside]]
    return out


def camera(H, middle):
    """(focal length, 3x4 pose, principal point); None when the four corners are no square seen in perspective."""
    M = np.array([[1, 0, -middle[0]], [0, 1, -middle[1]], [0, 0, 1.0]]) @ H
    p, q = M[:, 0], M[:, 1]
    a, b = np.array([p[0] * q[0] + p[1] * q[1], p[0] ** 2 + p[1] ** 2 - q[0] ** 2 - q[1] ** 2]), np.array([p[2] * q[2], p[2] ** 2 - q[2] ** 2])
    if b @ b < 1e-30 or -(a @ b) <= 0:
        return None
    f = float((-(a @ b) / (b @ b)) ** 0.5)
    r1, r2, t = (np.diag([1 / f, 1 / f, 1]) @ M).T
    size = (np.linalg.norm(r1) + np.linalg.norm(r2)) / 2 * (1 if t[2] > 0 else -1)
    r1, r2, t = r1 / size, r2 / size, t / size
    up = np.cross(r1, r2)
    return f, np.column_stack([r1, r2, up if up[1] < 0 else -up, t]), middle


def project(cam, points):
    f, pose, middle = cam
    q = np.column_stack([np.atleast_2d(points), np.ones(len(np.atleast_2d(points)))]) @ pose.T
    return q[:, :2] / q[:, 2:3] * f + np.array(middle), q[:, 2]


def ground(a, bg):
    """The ground's corners and the share of its grid lines that lie on line pixels where nothing hides them."""
    content = np.abs(a - bg).max(2) > CONTENT
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = content & (g > 45) & (g - b > 0.4 * g) & (g >= r)
    other = content & ~((b > g + 20) & (b > r + 20))            # lines of a wrong colour, as long as they are not blue
    best = None
    for name, lines in (("green", green), ("not_blue", other)):
        if lines.sum() < 300:
            continue
        ys, xs = np.nonzero(lines)
        near, left, right = ([float(xs[i]), float(ys[i])] for i in (ys.argmax(), xs.argmin(), xs.argmax()))
        width = right[0] - left[0]
        if width < 60 or near[1] - max(left[1], right[1]) < 5:
            continue
        thick = grow(lines, 2)
        guess = np.array(left) + np.array(right) - np.array(near)            # far corner of a parallelogram
        found = (0, None)
        for step, centre in ((0.03, None), (0.006, "best")):
            centre = guess if centre is None else found[1]
            for i in range(-12, 13):
                for j in range(-12, 13):
                    far = centre + np.array([i, j]) * step * width
                    if far[1] >= min(left[1], right[1]):
                        continue
                    score = hits(thick, on_page(homography([near, right, far, left]), GRID)).mean()
                    if score > found[0]:
                        found = (score, far)
        if found[1] is None:
            continue
        corners = refine(lines, [near, right, list(found[1]), left])
        score = hits(thick, on_page(homography(corners), GRID)).mean()
        if best is None or score > best["score"] + 0.1:
            best = {"mask": name, "corners": [[round(float(v), 2) for v in c] for c in corners], "score": float(score)}
    return best, content


def refine(lines, corners):
    """Move the corners so that the predicted grid runs through the middle of the line pixels (Gauss-Newton)."""
    corners = np.array(corners, float)
    h, w = lines.shape
    for _ in range(8):
        H = homography(corners)
        xy = on_page(H, GRID)
        ahead = on_page(H, GRID + np.where(np.arange(len(GRID))[:, None] < len(GRID) // 2, [[0.01, 0]], [[0, 0.01]]))
        d = ahead - xy
        normal = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        reach = np.arange(-7, 8)
        table = np.array([hits(lines, xy + normal * k) for k in reach])
        count = table.sum(0)
        good = (count > 0) & (count <= 9) & ~table[0] & ~table[-1]
        if good.sum() < 40:
            return corners
        offset = (table * reach[:, None]).sum(0)[good] / count[good]
        J = np.zeros((good.sum(), 8))
        for k in range(8):
            moved = corners.copy(); moved[k // 2, k % 2] += 0.5
            J[:, k] = ((on_page(homography(moved), GRID[good]) - xy[good]) * normal[good]).sum(1) / 0.5
        weight = 1 / (1 + (offset / 2) ** 2)
        step = np.linalg.lstsq(J * weight[:, None], offset * weight, rcond=None)[0]
        corners = corners + np.clip(step, -4, 4).reshape(4, 2)
        if np.abs(step).max() < 0.02:
            break
    return corners


# ---- chests ---------------------------------------------------------------------------------------------------
def centre(chest):
    return chest[1] + 0.5, 2.5 - chest[0]


def solid(chest, top, back=0.0, front=0.0):
    u, w = centre(chest)
    us, ws = (u - LENGTH / 2, u + LENGTH / 2), (w - DEPTH / 2 - front, w + DEPTH / 2 + back)
    return [(x, y, z) for x in us for y in ws for z in (0, top)]


def closed_solid(chest):
    """Corners of the closed chest: the body and the arch of the lid in six flat strips."""
    u, w = centre(chest)
    arch = [(w - DEPTH / 2 * np.cos(t), BODY + LID * np.sin(t)) for t in np.linspace(0, np.pi, 7)]
    return [p for p in solid(chest, BODY)] + [(x, y, z) for x in (u - LENGTH / 2, u + LENGTH / 2) for y, z in arch]


def hull(points):
    pts = sorted(set(map(tuple, np.round(np.asarray(points, float), 3).tolist())))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def fill(polygon, shape, margin=0):
    image = Image.new("1", (shape[1], shape[0]))
    if len(polygon) >= 3:
        ImageDraw.Draw(image).polygon([tuple(p) for p in polygon], fill=1)
    mask = np.asarray(image).astype(bool).copy()
    return grow(mask, margin) if margin > 0 else shrink(mask, -margin) if margin < 0 else mask


class Scene:
    """Everything the operations and the probe need about one screenshot of the closed scene."""

    def __init__(self, a):
        self.image, self.shape, self.bg = a, a.shape[:2], background(a)
        found, self.content = ground(a, self.bg)
        self.box = box_of(self.content)
        self.cam, self.facts = None, {"size": [a.shape[1], a.shape[0]], "background": [int(v) for v in self.bg], "content_box": self.box, "ok": False}
        if found:
            H = homography(found["corners"])
            self.H = H
            self.cam = camera(H, [(self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2])
            self.facts["ground"] = {**found, "score": round(found["score"], 3)}
        if self.cam:
            hidden = np.zeros(self.shape, bool)
            for chest in CHESTS:
                hidden |= fill(self.hull(chest), self.shape, 3)
            xy = on_page(H, GRID)
            free = ~hits(hidden, xy)
            self.hidden = hidden
            seen = hits(grow(np.abs(a - self.bg).max(2) > CONTENT, 2), xy[free])
            self.facts["ground"]["free_line_share"] = round(float(seen.mean()), 3) if free.sum() else 0.0
            self.facts["ground"]["focal_length"] = round(self.cam[0], 1)
            self.facts["ok"] = bool(free.sum() >= 60 and self.facts["ground"]["free_line_share"] >= 0.8 and found["score"] >= 0.3)
        if not self.facts["ok"]:
            self.blobs = self._blobs()

    def hull(self, chest, open_=False):
        """Outline on the page of a closed chest, or of the space an open one may take."""
        points = closed_solid(chest) + (solid(chest, 0.95, back=0.25) if open_ else [])
        return hull(project(self.cam, points)[0])

    def distance(self, chest):
        u, w = centre(chest)
        return float(project(self.cam, [(u, w, BODY / 2)])[1][0])

    def points(self, chest, part):
        """Page points on the closed chest's body or lid that no nearer closed chest hides, the best first."""
        if not self.facts["ok"]:
            return self._blob_points(chest, part)
        u, w = centre(chest)
        if part == "body":
            spots = [(u + d, w - DEPTH / 2, z) for z in (0.2, 0.12, 0.3) for d in (0, -0.2, 0.2, 0.3)] + [(u - LENGTH / 2, w + d, 0.2) for d in (0, -0.08, 0.08)]
        else:
            spots = [(u + d, w - DEPTH / 2 * np.cos(t), BODY + LID * np.sin(t)) for t in (np.pi / 4, np.pi / 2.4, np.pi / 12) for d in (0, -0.2, 0.2, 0.3)]
        xy = project(self.cam, spots)[0]
        nearer = np.zeros(self.shape, bool)
        for other in CHESTS:
            if other != chest and self.distance(other) < self.distance(chest):
                nearer |= fill(self.hull(other), self.shape, 3)
        keep = [[round(float(x), 1), round(float(y), 1)] for x, y in xy if 0 <= x < self.shape[1] and 0 <= y < self.shape[0] and not nearer[int(y), int(x)]]
        return keep or [[round(float(xy[0][0]), 1), round(float(xy[0][1]), 1)]]

    def blank_ground(self):
        """A black spot of the ground far from every line and chest."""
        if not self.facts["ok"]:
            return None
        best = (0, None)
        blocked = grow(self.content, 1)
        for u in np.arange(0.05, 3, 0.05):
            for w in np.arange(0.05, 3, 0.05):
                x, y = on_page(self.H, np.array([[u, w]]))[0]
                if self.hidden[int(np.clip(y, 0, self.shape[0] - 1)), int(np.clip(x, 0, self.shape[1] - 1))]:
                    continue
                clear = 0
                for r in range(3, 40, 3):
                    ring = np.array([[x + r * np.cos(t), y + r * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 16)])
                    if hits(blocked | self.hidden, ring).any():
                        break
                    clear = r
                if clear > best[0]:
                    best = (clear, [round(float(x), 1), round(float(y), 1)])
        return best[1]

    def blank_background(self):
        """A black spot of the page far from everything drawn (the middle of the emptiest corner region)."""
        h, w = self.shape
        spots = [[w * 0.05, h * 0.92], [w * 0.95, h * 0.92], [w * 0.05, h * 0.06], [w * 0.95, h * 0.06]]
        reach = grow(self.content, 12)
        return next((s for s in spots if not reach[int(s[1]), int(s[0])]), spots[0])

    # Without a ground grid the drawn bodies themselves are the targets.
    def _blobs(self):
        lab, area = label(grow(self.content, 3))
        boxes = [box_of(lab == k) for k, n in sorted(area.items(), key=lambda e: -e[1])[:9] if n >= 300]
        return sorted(boxes, key=lambda b: -b[3])

    def _blob_points(self, chest, part):
        if not self.blobs:
            return [[self.shape[1] / 2, self.shape[0] / 2]]
        ranked = {NEAR: 0, LEFT: min(1, len(self.blobs) - 1)}
        index = ranked.get(chest, CHESTS.index(chest) % len(self.blobs))
        x1, y1, x2, y2 = self.blobs[index]
        return [[(x1 + x2) / 2 + d * (x2 - x1), y1 + (y2 - y1) * (0.7 if part == "body" else 0.25)] for d in (0, -0.15, 0.15)]


def label(mask):
    """Connected components (run based, 8-neighbour); returns the label image and {label: area}."""
    parent, rows = [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    previous = []
    for y in range(mask.shape[0]):
        edge = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].view(np.int8), [0]))))
        current = []
        for a, b in zip(edge[::2], edge[1::2]):
            parent.append(len(parent)); me = len(parent) - 1
            for (c, d, other) in previous:
                if c <= b and a <= d:
                    parent[find(other)] = find(me)
            current.append((a, b, me)); rows.append((y, a, b, me))
        previous = current
    out, area = np.zeros(mask.shape, np.int32), {}
    for y, a, b, me in rows:
        root = find(me) + 1
        out[y, a:b] = root; area[root] = area.get(root, 0) + int(b - a)
    return out, area


def raised_lid_point(scene, chest, before, after):
    """A point on what the click added above the closed chest: the inside of its largest filled part, else None."""
    added = changed(before, after)
    if scene.facts["ok"]:
        added &= ~fill(scene.hull(chest), scene.shape, 2)
    filled = shrink(grow(added, 14), 14)
    if filled.sum() < 80:
        return None
    lab, area = label(filled)
    rest = lab == max(area, key=area.get)
    while True:
        smaller = shrink(rest, 1)
        if not smaller.any():
            break
        rest = smaller
    ys, xs = np.nonzero(rest)
    i = int(np.argmin((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2))
    return [float(xs[i]), float(ys[i])]
