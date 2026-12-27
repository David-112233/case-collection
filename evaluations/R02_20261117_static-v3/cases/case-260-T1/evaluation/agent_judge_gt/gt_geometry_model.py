"""Independent check used by the GT self-check: draw what input.json describes and compare it with the GT capture (0 API).

Six three-armed corner pieces and one six-armed centre piece from square bars (arms 3 bar widths long including the joint,
gaps 0.4 bar widths), seen from above onto one corner without perspective. At every gap the nearer end covers the other:
upper over lower, lower-left over upper-right, lower-right over upper-left. Prints the differing pixels, before and
after removing one-pixel edge differences (antialiasing).
Running: python agent_judge_gt/gt_geometry_model.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

CAPTURE = Path(__file__).resolve().parent.parent / "paid_runs/GT/collection-01/assets/s0000-document-context.png"
RIGHT, LEFT, TOP = (255, 99, 71), (153, 59, 43), (204, 79, 57)
S, C30, CENTRE = 418 / 12.8, 3 ** 0.5 / 2, (639.75, 470.0)      # bar width in px, cos 30, frame centre
AXES = {"x": (C30, .5), "y": (-C30, .5), "z": (0, -1)}          # towards lower right, lower left, up
PIECES = {"C": (None, ["+x", "-x", "+y", "-y", "+z", "-z"]), "T": ("+z", ["+x", "+y", "-z"]), "UR": ("-y", ["-x", "+y", "-z"]),
          "LR": ("+x", ["-x", "+y", "+z"]), "B": ("-z", ["-x", "-y", "+z"]), "LL": ("+y", ["+x", "-y", "+z"]),
          "UL": ("-x", ["+x", "-y", "-z"])}
COVERS = [("T", "C"), ("C", "B"), ("UL", "LL"), ("UR", "LR"), ("UL", "T"), ("LL", "C"), ("C", "UR"), ("B", "LR"),
          ("UR", "T"), ("C", "UL"), ("LR", "C"), ("B", "LL")]


def compare():
    gt = np.array(Image.open(CAPTURE).convert("RGB")).astype(int)
    h, w = gt.shape[:2]
    y, x = np.mgrid[0:h, 0:w] + .5

    def faces(origin, arms):
        u, v = (x - origin[0]) / S, (y - origin[1]) / S
        p = np.stack([v + u / (2 * C30) + 1, v - u / (2 * C30) + 1, np.ones_like(u)])
        best, face = np.full((h, w), -1e9), np.full((h, w), -1)
        for arm in [None, *arms]:
            lo, hi = [0, 0, 0], [1, 1, 1]
            if arm:
                i = "xyz".index(arm[1])
                lo[i], hi[i] = (1, 3) if arm[0] == "+" else (-2, 0)
            near = np.stack([hi[i] - p[i] for i in range(3)])
            far = np.stack([lo[i] - p[i] for i in range(3)])
            t = near.min(0)
            hit = (t > far.max(0)) & (t > best)
            best[hit], face[hit] = t[hit], near.argmin(0)[hit]
        return face
    drawn = {}
    for name, (d, arms) in PIECES.items():
        shift = np.zeros(2) if d is None else np.array(AXES[d[1]]) * (5.4 * S if d[0] == "+" else -5.4 * S)
        drawn[name] = faces(np.array(CENTRE) + shift, arms)
    model = np.zeros_like(gt) + gt[0, 0]
    for name, face in drawn.items():
        covered = np.zeros((h, w), bool)
        for over, under in COVERS:
            if under == name:
                covered |= drawn[over] >= 0
        for number, colour in enumerate((RIGHT, LEFT, TOP)):
            model[(face == number) & ~covered] = colour
    different = abs(model - gt).sum(2) > 90
    inner = np.array(Image.fromarray(different.astype("uint8") * 255).filter(ImageFilter.MinFilter(3))) > 0
    return {"different_px": int(different.sum()), "beyond_edge_antialiasing_px": int(inner.sum())}


if __name__ == "__main__":
    print(compare())
