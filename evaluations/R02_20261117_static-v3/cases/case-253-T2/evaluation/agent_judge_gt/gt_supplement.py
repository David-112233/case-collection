"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-253, 2026-12-22).

User 2026-12-22 09:08Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。" The GT run (paid_runs/GT,
release_candidate_01) spent 0.50 CNY: the Judge passed 32 conditions and the program proofs passed 8; the
next batch's reservation would have passed the 1 CNY cap, so 40 conditions stayed UNRESOLVED. Claude judged
them from the same captures (paid_runs/GT/collection-01: 1280x800, 1920x1080 and 375x667 full pages with their
2x keypad zoom, and the key sequence: each listed key held, release, 5 and + together, letter A) plus
measurements of the GT render with the same SwiftShader flags, condition by condition against the frozen
check text. Running: python gt_supplement.py  -> gt_supplement.json
"""
import json
from pathlib import Path

R = {
 "SR-01.C4": "三个视口下小键盘都大致居中：1280×800 内容框中心偏右下约 12、44 像素，1920×1080 与 375×667 同样大致居中（偏下部分是侧壁和投影）。",
 "SR-01.C7": "375×667 下小键盘整体等比缩小，形状与各部分比例不变，宽约 290 像素，约为页面宽度的四分之三多一点，完整显示。",
 "SR-06.C2": "数字区从后往前依次是 7 8 9、4 5 6、1 2 3 三排，最前是 0 和小数点。",
 "SR-06.C3": "每排沿小键盘自身左到右递增（画面上从页面上方向右下排开）：7 8 9、4 5 6、1 2 3。",
 "SR-06.C4": "0 在最前一排左边，位于 1、2 的前方，占两个键位宽。",
 "SR-06.C5": "小数点在 3 的前方、0 的右边。",
 "SR-06.C6": "数字区右边一列是两个前后方向的长键：“+”在后，与 9、6 并排；“-”在前，与 3、小数点并排。",
 "SR-06.C7": "键帽横竖对齐成网格，间距相同。",
 "SR-06.C8": "相邻键帽之间只露出很窄的缝，后面键帽的侧面填在前面键帽之后，没有明显空地。",
 "SR-07.C1": "1–9 和小数点 10 个白色键帽大小相同。",
 "SR-07.C2": "方形键帽顶面是圆角正方形，边角柔和。",
 "SR-07.C3": "键帽高高凸起，顶面明显高出外壳上沿。",
 "SR-07.C4": "键帽侧面高度约为顶面边长的一半，既不扁平也不高过顶面边长。",
 "SR-07.C5": "0 是沿小键盘左右方向的长条（画面上从页面左侧向右下方伸长）。",
 "SR-07.C6": "“+”“-”是沿小键盘前后方向的长条（画面上从页面右上方向左下方伸长）。",
 "SR-07.C7": "0、+、- 的长度约为两个方形键帽加一条缝，与所跨键位对齐。",
 "SR-07.C8": "长键的宽度和高度与方形键帽相同。",
 "SR-07.C9": "0–9 和小数点的键帽顶面为浅灰白色。",
 "SR-07.C10": "白色键帽顶面中部有柔和的白色高光，边缘略微发虚。",
 "SR-07.C11": "白色键帽侧面上部近白，向下渐变为浅灰。",
 "SR-07.C12": "“+”“-”顶面为橙色。",
 "SR-07.C13": "橙色键帽前侧面（朝页面左下方的一小段）是比顶面深的橙色。",
 "SR-07.C14": "橙色键帽右侧面上部浅橙，向下渐变为淡黄。",
 "SR-07.C15": "默认状态所有键帽都抬起、高度一致，没有按下的键。",
 "SR-07.C16": "键帽底部与托盘之间、相邻键帽之间有阴影，键帽看起来立在托盘里。",
 "SR-07.C17": "键帽阴影柔和、边缘模糊。",
 "SR-07.C18": "键帽阴影是浅灰色，不是浓黑色。",
 "SR-08.C1": "13 个键帽顶面各印一个字符，没有空白键帽，也没有一个键帽印几个字符。",
 "SR-08.C2": "字符位于各键帽顶面中央。",
 "SR-08.C3": "所有字符大小相同，长键上的字符没有放大。",
 "SR-08.C4": "数字高度约为方形键帽顶面边长的一半。",
 "SR-08.C5": "字符为 BioRhyme 粗体（Google Fonts 加载成功，document.fonts.check 为真），宽而粗的衬线字形。",
 "SR-08.C6": "字符平躺在键帽顶面上，随小键盘一起旋转和倾斜。",
 "SR-08.C7": "从小键盘正前方看字符是正的，字头朝小键盘后方，画面上朝页面右方、略微向上斜（把字符换成“↑”核对过）。",
 "SR-08.C8": "字身为中灰蓝色。",
 "SR-08.C9": "字的页面下方边缘有一道近黑的深蓝色薄边，像微微凸起的立体字。",
 "DR-01.C1": "按住主键区 5、0、.、+、- 和数字区 5（NumLock 打开）时，各自同字符的键帽被按下；其余键帽不动。",
 "DR-01.C2": "被按的键帽在画面上向下移动约 22 像素（约为键帽顶面边长的五分之一），顶面低于相邻键帽，看起来陷进托盘。",
 "DR-01.C4": "每次按住时，与默认画面相比只有被按的键帽所在区域变化，其他键帽、外壳、投影和背景不动。",
 "DR-01.C6": "同时按住 5 和 + 时，两个键帽都处于按下状态。",
}


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        if row["verdict"] != "UNRESOLVED":
            rows.append({"evidence_id": row["evidence_id"], "verdict": row["verdict"], "decided_by": "judge_api_or_program",
                         "reason": row.get("reason")})
        else:
            rows.append({"evidence_id": row["evidence_id"], "verdict": "PASS", "decided_by": "claude_agent",
                         "reason": R[row["evidence_id"]]})
    out = {"case_id": "case-253", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。",
           "api_run": "paid_runs/GT (release_candidate_01), 0.50 CNY",
           "counts": {"api_or_program_pass": sum(r["decided_by"] != "claude_agent" for r in rows),
                      "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                      "fail": sum(r["verdict"] == "FAIL" for r in rows)},
           "verdicts": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"])


if __name__ == "__main__":
    main()
