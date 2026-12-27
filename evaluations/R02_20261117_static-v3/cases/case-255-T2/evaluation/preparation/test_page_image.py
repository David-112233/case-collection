"""Directed check of the page image sent to the Judge (0 API): GT and two synthetic overflow variants of GT."""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, ROOT = HERE.parents[1], HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import swiftshader_launch
swiftshader_launch.install()
import light_content_zoom as zoom
from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime.common import sha

GT = (CASE / "ground_truth.html").read_text(encoding="utf-8")
EXTRA = '<div style="position:absolute;left:1250px;top:1100px;width:300px;height:200px;background:#c00"></div></body>'
CASES = {"gt": (GT, [1280, 900]), "hidden_overflow": (GT.replace("</body>", EXTRA, 1), [1280, 900]),
         "scrolls": (GT.replace("</body>", EXTRA, 1).replace("</style>", "body{overflow:visible !important;height:auto;min-height:1400px}</style>", 1), [1550, 1400])}
config = json.loads((HERE.parent / "runtime/judge_config.json").read_text(encoding="utf-8"))
report, ok = {}, True
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    for name, (html, expected) in CASES.items():
        work = Path(tempfile.mkdtemp(prefix="c255i_"))
        (work / "s.html").write_text(html, encoding="utf-8")
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto((work / "s.html").as_uri()); page.wait_for_timeout(300)
        page.screenshot(path=str(work / "v.png")); page.screenshot(path=str(work / "d.png"), full_page=True); page.close()
        assets = [{"asset_id": k, "kind": kind, "path": k + ".png", "sha256": sha(work / (k + ".png"))} for k, kind in (("v", "viewport"), ("d", "document_context"))]
        request = {"evidence_id": "SR-01.C1", "assets": assets, "samples": [{"sample_id": "s0", "state_templates": ["wide"], "asset_ids": ["v", "d"], "snapshot": {"targets": {}}}]}
        zoom.install(config, work / "s.html")
        sent = zoom.image_sources(request, work, dict(config, light_asset_directory=str(work / "crops")))
        got = [[a["width"], a["height"]] for a in sent]
        report[name] = {"sent": got, "page_image": request["samples"][0].get("page_image"), "expected": expected, "match": got == [expected]}
        ok &= got == [expected]
    browser.close()
report["all_match"] = ok
(HERE / "technical_tests_page_image.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
sys.exit(0 if ok else 1)
