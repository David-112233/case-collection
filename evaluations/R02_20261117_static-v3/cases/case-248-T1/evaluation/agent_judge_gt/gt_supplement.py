"""Claude's verdicts for the GT conditions the GT Judge API run left open (user 2026-12-22 08:49Z:
"GT自测环节花费不超过1元。如果超过，你就亲自担任Judge，完成剩余条件和判档").

The API run (paid_runs/GT, release_candidate_01) stopped at the 1 CNY cap after one batch: the
next reservation (about 0.75 CNY) would have passed the cap. Every condition it left UNRESOLVED is
judged here on the same GT captures (collection-01 document images, 375 and 1280 wide) and on the
3x crops and pixel measurements made at step 4 (rules_drafts/manual_v1/consistency_review.md).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
R = {
    "SR-01.C12": "375x812 document image is 670 wide: both columns kept at full size, left column fully inside 375, poster column starts at x≈365 and runs past the right edge.",
    "SR-02.C7": "Originals are sharp right-angle rectangles; no corner rounding at 3x.",
    "SR-02.C8": "Originals sit directly on the salmon background; no border or white margin.",
    "SR-02.C9": "No shadow around the originals: background pixels next to their edges equal the page colour.",
    "SR-02.C10": "Originals keep the image colours (no filter); compared with the poster copies they are clearly more saturated.",
    "SR-03.C1": "Right column has three folded posters: a paper sheet with the image printed on it, each.",
    "SR-03.C2": "Each poster prints the same image as the original in its row (Schitt’s Creek, New Found Glory, Paper Heart).",
    "SR-03.C3": "All three sheets are 300 px wide.",
    "SR-03.C4": "Paper 300 px against original 250 px: wider by one fifth.",
    "SR-03.C5": "Portrait sheets, flat and facing the viewer, no rotation or perspective.",
    "SR-03.C6": "Sheet corners are right angles.",
    "SR-03.C7": "Margins equal on all four sides (≈22 px).",
    "SR-03.C8": "Margin ≈22 px of a 300 px sheet, about one fourteenth.",
    "SR-04.C1": "Poster images are visibly paler and greyer than the originals (saturation 70 %), not black and white.",
    "SR-04.C2": "Margin renders as very light grey (236,236,236), not pure white.",
    "SR-04.C3": "Darkest image pixels on the posters are about 19, lighter than the originals' black; contrast lowered.",
    "SR-05.C1": "One vertical and two horizontal creases on every sheet.",
    "SR-05.C2": "Vertical crease at the horizontal middle (x = 50 %), from top edge to bottom edge.",
    "SR-05.C3": "Horizontal creases at 1/3 and 2/3 of the sheet height, edge to edge.",
    "SR-05.C4": "Creases continue across the white margin to the paper edge.",
    "SR-05.C5": "Each crease is a hairline grey dark line (about 1-2 px), not thick, dashed, white or black.",
    "SR-05.C6": "Over the images a 1 px brighter line precedes the dark line: left-light/right-dark on the vertical crease, top-light/bottom-dark on the horizontal ones.",
    "SR-06.C1": "Dark bands present along creases on five panels.",
    "SR-06.C2": "Bands fade softly into the panel; no hard edge.",
    "SR-06.C3": "Bands at: top-left right and bottom edges, top-right bottom, middle-left bottom, middle-right left and bottom, bottom-left right; bottom-right none (paper-only render, step 4).",
    "SR-06.C4": "Taper as stated: the three crease-side bands wide at top; top-left and middle-left bottoms wide at left; top-right and middle-right bottoms wide at right.",
    "SR-06.C5": "Top-left (two), middle-right (two) and bottom-left bands clearly darker (down to ≈197 on 236 paper); top-right and middle-left bottom bands faint (≈217).",
    "SR-06.C6": "Top-left right-edge band ≈15 px at its widest on a 150 px panel, about one tenth.",
    "SR-06.C7": "Top-left bottom band ≈21 px at its widest on a 143 px panel, about one seventh.",
    "SR-07.C1": "A shadow surrounds every sheet.",
    "SR-07.C2": "Shadow edge is blurred, no hard outline.",
    "SR-07.C3": "Shadow is a faint grey on the salmon page (≈242→233 near the paper).",
    "SR-07.C4": "Shadow is offset downwards: stronger below the sheet than above.",
    "SR-08.C1": "A separate band shadow lies under every sheet's bottom edge.",
    "SR-08.C2": "Band starts right at the bottom edge, no gap.",
    "SR-08.C3": "Band ends inset ≈1 % of the sheet width on each side; shorter than the sheet.",
    "SR-08.C4": "Band ≈10 px at the ends for a ≈430 px sheet, about one fortieth.",
    "SR-08.C5": "Band ≈6 px in the middle, about 60 % of the ends.",
    "SR-08.C6": "Band colour is a darker orange of the page colour (≈229,145,111), not grey or black.",
    "SR-08.C7": "Darkest right under the paper, fading into the background downwards.",
    "SR-08.C8": "Ends darker than the middle (≈178-186 against ≈203 at the start row).",
}
verdicts = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
rows = []
for v in verdicts:
    eid = v["evidence_id"]
    if v["verdict"] == "UNRESOLVED":
        rows.append({"evidence_id": eid, "verdict": "PASS", "decided_by": "claude_agent", "reason": R[eid]})
    else:
        rows.append({"evidence_id": eid, "verdict": v["verdict"], "decided_by": "judge_api_or_program", "reason": v["reason"]})
missing = [v["evidence_id"] for v in verdicts if v["verdict"] == "UNRESOLVED" and v["evidence_id"] not in R]
assert not missing, missing
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
cost = sum(a.get("cost_cny", 0) for a in budget["attempts"])
out = {"case_id": "case-248", "subject": "GT", "date": "2026-12-22",
       "user_words": "GT自测环节花费不超过1元。如果超过，你就亲自担任Judge，完成剩余条件和判档。",
       "api_run": f"paid_runs/GT (release_candidate_01), {cost:.3f} CNY, stopped by the 1 CNY cap after one batch",
       "counts": {"api_or_program_pass": sum(r["decided_by"] != "claude_agent" and r["verdict"] == "PASS" for r in rows),
                  "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                  "fail": sum(r["verdict"] == "FAIL" for r in rows)},
       "verdicts": rows}
(HERE / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(out["counts"])
