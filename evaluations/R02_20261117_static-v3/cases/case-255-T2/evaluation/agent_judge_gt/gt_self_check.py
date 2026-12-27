"""Claude's verdicts on the case-255 GT conditions that the program proofs leave to the Judge (2026-12-27).

User 2026-12-27 09:39Z: "GT自检不需要调用接口，而是直接由你来评分即可". No Judge API call was made. Verdicts come from the
captures of paid_runs/GT (release_candidate_01): 1280x900, 1920x1080, 1280x640 and 500x800 pages, the enlarged
panel/feed/fold images, and the Open button default/hover/left/pressed/released images, against the frozen check
text, plus pixel measurements on the 1280x900 image. Running: python gt_self_check.py -> gt_self_check.json
"""
import json
from pathlib import Path

R = {
 "SR-01.C1": "整页背景取样处处为 rgb(238,238,238)，均匀浅灰。",
 "SR-01.C2": "只有设置栏和信息流两栏，没有别的标题、导航或第三栏。",
 "SR-01.C3": "设置栏在左，信息流在右。",
 "SR-01.C4": "x=342 处有一条竖线把两栏隔开。",
 "SR-01.C5": "竖线在 y=1、450、899 处都在，从顶到底。",
 "SR-01.C6": "竖线 1 像素宽，灰色 rgb(188,188,188)，右侧有 1 像素白色高光。",
 "SR-01.C7": "设置栏从页面左边缘开始，没有外边距或卡片边框。",
 "SR-01.C8": "342/1280 = 0.267，约四分之一。",
 "SR-01.C9": "卡片 502 宽，设置栏 342 宽，约 1.47 倍。",
 "SR-01.C10": "卡片中心 x=811，右侧区域中心 811.5，居中。",
 "SR-01.C12": "500×800 下两栏仍左右并排，没有遮挡。",
 "SR-01.C13": "500×800 下两栏一起缩到约 0.56 倍，正文换行和各部分比例与宽屏一致。",
 "SR-01.C15": "1280×640 下卡片宽度、文字大小和排布不变，第二条帖子从页面底边切断。折叠区内部的折线位置随视线高度略有移动，总高度不变。",
 "SR-02.C1": "从上到下：大标题、Open 按钮、Settings、三组滑杆、复选框、提示文字。",
 "SR-02.C2": "左边缘在 x=21 到 24 之间，大致对齐。",
 "SR-03.C2": "Show Helpers 右边约 10 像素处有一个 13 像素见方的复选框。",
 "SR-04.C2": "按钮宽 100，设置栏宽 342，约 0.29，略小于三分之一。",
 "SR-04.C3": "按钮 100×40，高为宽的五分之二。",
 "SR-04.C4": "四角为 3 像素的小圆角。",
 "SR-04.C5": "底色均匀紫红 rgb(191,64,159)，没有明显渐变。",
 "SR-04.C6": "放大图里四周有一圈更深的紫红细边框。",
 "SR-04.C9": "按钮下方和四周有柔和的浅灰阴影。",
 "SR-05.C1": "三组滑杆，每组上面是标签和数值，下面是滑杆。",
 "SR-05.C9": "60、200、1000 都紧跟在各自标签右边，间隔 8 像素左右。",
 "SR-05.C13": "三条滑槽都是 300×40，占设置栏宽度的 88%。",
 "SR-05.C14": "40/300 = 0.133，约八分之一。",
 "SR-05.C15": "滑槽四角为 5 像素小圆角。",
 "SR-05.C16": "滑槽有 1 像素灰色边框。",
 "SR-05.C17": "滑槽内上端比下端略深，灰色渐变，没有彩色进度。",
 "SR-05.C18": "滑槽上沿内侧有一道内阴影，看起来凹进去。",
 "SR-05.C19": "滑块 35×34，接近正方形，比 40 高的滑槽矮。",
 "SR-05.C20": "滑块浅灰色。",
 "SR-05.C21": "滑块有灰色细边框。",
 "SR-05.C22": "放大图里滑块下沿有一条很细的阴影。",
 "SR-06.C6": "内容放在一张竖长的白色卡片上。",
 "SR-06.C7": "卡片四周有 1 像素浅灰色边框（折叠区两侧沿斜边走）。",
 "SR-06.C8": "卡片四角为 5 像素小圆角。",
 "SR-06.C9": "卡片上沿 87/900 = 0.097，约十分之一。",
 "SR-06.C10": "卡片 502×632，高为宽的 1.26 倍。",
 "SR-06.C11": "同一张卡片里上下相接两条帖子。",
 "SR-06.C12": "两条帖子之间有一条贯穿卡片宽度的浅灰细线。",
 "SR-06.C13": "第一条帖子依次为主帖、折叠区、折叠条、Gero 和 Betty 的评论、输入框。",
 "SR-06.C14": "第二条帖子只有主帖和输入框。",
 "SR-07.C1": "四条平铺内容都是头像在左，文字在右。",
 "SR-07.C2": "名字都在头像右边第一行。",
 "SR-07.C5": "地点与名字同一行，相隔约 5 像素。",
 "SR-07.C8": "时间与名字同一行，在最右端。",
 "SR-07.C10": "正文都在名字那一行下面。",
 "SR-07.C14": "头像为正方形，50×50 和 40×40。",
 "SR-07.C15": "头像四角为 2 到 3 像素的小圆角。",
 "SR-07.C16": "主帖头像 50/502，约十分之一。",
 "SR-07.C17": "评论头像 40，为主帖头像的五分之四。",
 "SR-07.C19": "Gero 和 Betty 之间没有分隔线。",
 "SR-07.C20": "头像都是人物照片。",
 "SR-07.C21": "两条主帖和折叠区最下面一条 Vera 用的是同一张照片。",
 "SR-09.C1": "两条帖子最下方各有一个输入框。",
 "SR-09.C4": "输入框左侧空着，没有头像。",
 "SR-09.C5": "输入框 411×28，单行高。",
 "SR-09.C6": "输入框四角为直角。",
 "SR-09.C8": "输入框有 1 像素浅灰色边框。",
 "SR-10.C1": "折叠区与 Gero 的评论之间有一条横向折叠条。",
 "SR-10.C2": "折叠条左右边缘与卡片一致，都是 560 到 1062。",
 "SR-10.C3": "折叠条高约 24，24/502 约二十一分之一。",
 "SR-10.C4": "四条横向窄条叠成，每条约 6 像素；最下面一条在放大图里少约 1 像素，看上去等高。",
 "SR-10.C5": "窄条之间是灰色细线。",
 "SR-10.C6": "放大图里每条由白色过渡到很浅的灰色。",
 "SR-10.C7": "折叠条正中有一块白色小标签。",
 "SR-10.C8": "标签约 109 宽，109/502 = 0.217，约五分之一。",
 "SR-10.C9": "标签上方两角为很小的圆角。",
 "SR-10.C10": "标签下端与折叠条下沿齐平。",
 "SR-11.C1": "主帖和折叠条之间是一张前后折叠的纸，五条评论印在上面。",
 "SR-11.C2": "折叠区高 189，摊平 309 到 315，约五分之三。",
 "SR-11.C3": "上下四段折面。",
 "SR-11.C4": "四段摊平都是 78.75 像素高，画面上的高矮差别来自透视。",
 "SR-11.C5": "第一、三段越往下越窄，向页面里面退。",
 "SR-11.C6": "第二、四段越往下越宽，向外伸出。",
 "SR-11.C7": "各段之间以及与主帖、折叠条之间紧密相接；中间折线处一个像素的浅线是抗锯齿，规则里写明不算缝隙。",
 "SR-12.C1": "上沿、凸出的折线和下沿都从 560 到 1062，与卡片同宽。",
 "SR-12.C2": "两条凹进的折线较短，两侧轮廓内凹，露出背景。",
 "SR-12.C3": "左端收进约 18 像素，右端约 37 像素，约 2 倍。",
 "SR-12.C4": "右端收进 37/502，约十四分之一。",
 "SR-12.C5": "第一段约 60 像素、第二段约 34 像素，约 1.75 倍。",
 "SR-12.C6": "第三段约 55 像素、第四段约 40 像素，约 1.36 倍。",
 "SR-12.C7": "放大图里两侧斜边有浅灰色细线；第四段最下端几个像素处变淡，不影响整条轮廓。",
 "SR-13.C1": "第一、三段大部分灰度 220 到 223，明显比白色卡片暗。",
 "SR-13.C2": "第一段到约三分之二处开始变暗，折线处约 188；第三段相同。",
 "SR-13.C3": "第二、四段上端约 188 到 190，与折线上方接得上。",
 "SR-13.C4": "第二、四段向下很快变亮，下沿约 244 到 250，接近白色。",
 "SR-14.C1": "五条评论依次为 Mona、Verena、Sebastian、Tom、Vera，没有多出或重复。",
 "SR-14.C2": "每条都是头像在左，名字、地点一行，时间在同一行最右端，正文在下面。",
 "SR-14.C8": "五个头像都是人物照片（Mona 是远景人物背影）。",
 "SR-14.C9": "头像摊平后为 40×40 的正方形，小圆角。",
 "SR-14.C10": "评论没有白色底块，文字之间看得到折面的灰色和明暗。",
 "SR-15.C1": "文字和头像随折面一起被压扁。",
 "SR-15.C2": "第一、三段的文字和头像越往下越向中间收，右侧文字明显倾斜。",
 "SR-15.C3": "第二、四段的文字和头像越往下越向两边散开。",
 "SR-15.C4": "四段上都有内容，Verena 和 Sebastian 的评论各跨两段。",
 "SR-15.C5": "Verena、Sebastian 的头像和文字落在折线上，在折线处转折。",
 "SR-15.C6": "跨折线的头像和文字上下接得上，没有切掉或重复的部分。",
 "DR-02.C1": "悬停时上端更亮，上亮下暗的紫红渐变。",
 "DR-02.C4": "按住时上端深紫，向下变浅。",
 "DR-02.C5": "按住时四周的阴影消失。",
}


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        eid = row["evidence_id"]
        if row["verdict"] == "UNRESOLVED":
            rows.append({"evidence_id": eid, "verdict": "PASS", "decided_by": "claude_agent", "reason": R.pop(eid)})
        else:
            rows.append({"evidence_id": eid, "verdict": row["verdict"], "decided_by": "program",
                         "reason": (row.get("atoms") or [{}])[0].get("reason") or row.get("reason")})
    if R:
        raise SystemExit("verdicts for conditions the program already decided: " + ", ".join(R))
    counts = {who: {v: sum(r["decided_by"] == who and r["verdict"] == v for r in rows) for v in ("PASS", "FAIL")}
              for who in ("program", "claude_agent")}
    gates = json.loads((here.parent / "paid_runs/GT/gate_results.json").read_text(encoding="utf-8"))
    out = {"case_id": "case-255", "subject": "GT", "date": "2026-12-27", "api_calls": 0,
           "user_words": "GT自检不需要调用接口，而是直接由你来评分即可", "release": "runtime/release_candidate_01.json",
           "counts": counts, "gates": {g["gate_id"]: g["verdict"] for g in gates}, "conditions": rows}
    (here / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(rows), counts, out["gates"])


if __name__ == "__main__":
    main()
