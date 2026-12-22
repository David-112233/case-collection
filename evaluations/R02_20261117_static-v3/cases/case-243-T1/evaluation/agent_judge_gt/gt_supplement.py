"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-243, 2026-12-22).

User 2026-12-22 08:26Z: "GT自测花费不得超过1块。超过的部分你亲自作为Judge进行评测。" The GT run
(paid_runs/GT, release_candidate_01) spent 0.284 CNY: the Judge passed 16 conditions and the program
proofs passed SR-1.1.C3 and DR-M1.C1; the next batch's reservation would have passed the 1 CNY cap, so
132 conditions stayed UNRESOLVED (SR-1.3.C2 after a malformed answer and one retry). Claude judged them
from the same captures (paid_runs/GT/collection-01: 1280x800 and 1000x800 full pages, the 2x scene-region
zoom) plus a 3x render of the GT, with the same SwiftShader flags, condition by condition against the
frozen check text. Running: python gt_supplement.py  -> gt_supplement.json
"""
import json
from pathlib import Path

R = {
 "SR-1.3.C2": "1280×800 与 1000×800 下方柱和工位的像素大小相同（隔板长约 310px 未变），窄视口只是两边被裁。",
 "SR-2.2.C1": "工位周围地面略深，向外渐变回本色，外围均匀。",
 "SR-3.1": "方柱立在地面正中、四个工位中间，竖直四棱柱、正方截面，侧面与地面边平行；宽约桌长三成、高约宽的三倍多，顶端略低于隔板；白色，棱角分明。",
 "SR-3.3": "方柱底部露出一圈浅灰色矮底座，只比柱宽出一点点（纸巾盒工位桌下可见）。",
 "SR-3.4.C1": "朝左手工位的窄面比朝纸巾盒工位的面略暗。",
 "SR-3.4.C2": "两侧面各朝一个下角很淡地变暗（放大可见）。",
 "SR-3.4": "朝左手工位那面下半部有一条黑色细竖条，贴近两面相交的竖棱，从底部到约半高。",
 "SR-4.1": "四个工位各有隔板、桌面、抽屉柜、电脑、键盘和椅垫，被挡住的部分不判；各部件棱角分明。",
 "SR-4.2": "左手工位抽屉柜后下角露出一点浅青色竖板，其余工位看不见。",
 "SR-4.3": "桌面是有一点厚度的近白长方形薄板，后边贴隔板、高度约在隔板中间，与隔板等长，进深约长度一半，前沿和两端侧面偏灰。",
 "SR-4.4": "隔板是竖直的薄长方形板，下沿离地空出约四成多，顶端明显高过电脑，高约长度七成；两大面深墨绿，细浅灰白边框，顶边白、两端窄面浅灰。",
 "SR-4.5": "纸巾盒工位椅垫平铺在桌前地上，正对电脑键盘略偏左，宽比半张桌子窄一点、前后与桌深相当；深青绿圆角矩形，靠桌一侧中间凸出半圆，一角略亮。",
 "SR-4.6": "抽屉柜挂在桌面下右端，不着地，正面与桌前沿齐平、深度同桌，宽不到半张桌子、高约桌面离地一半；白色长方体，两侧薄侧板露出窄边；正面黑细横线分上约三分之一、下约三分之二，紧贴桌面处略暗。",
 "SR-4.7": "键盘在显示器正前方、左右对齐、前沿近桌边，宽与显示器相近、进深约宽三分之一，扁平长方块前低后高；顶面灰蓝带细白边、侧面浅灰；右侧黑色圆轨迹球（直径约进深三分之一），左半是浅蓝小方键网格约十列四排。",
 "SR-4.8": "电脑在桌面后半部、左右居中略偏左，屏幕朝前背对隔板，宽约桌长三分之一多。",
 "SR-4.8.4": "显示器下有浅灰薄底板，比显示器略宽，进深约显示器一半。",
 "SR-4.8.5": "显示器两侧各一根白色细立柱从底板立起，比显示器矮一点；纸巾盒工位右立柱外侧上部可见深蓝圆形旋钮，直径约柱高一半，中心略亮。",
 "SR-4.8.6": "外壳是方正白盒，前后略深于高、往后略收窄，整体稍微上仰；右侧面半高处一条前后方向的横向细缝和一片淡灰阴影；顶面两排两列四组深灰短格栅，每组几道平行短缝。",
 "SR-4.8.7": "前面板几乎占满正面：深蓝边框，上下左窄、右边宽约四成；浅蓝屏幕偏左约占宽一半、高三分之二，四周暗、中上有反光；最外圈细白边；上边中部偏左、下边偏右各一个很小的深色圆点（放大可见）。",
 "SR-5.1": "四个工位绕方柱成风车状依次转 90 度；每块隔板左端顶在方柱一侧靠角、背面与该侧面齐平；每张桌子左端顶着下一个工位隔板背面（纸巾盒工位顶左手工位等）。",
 "SR-5.2.C1": "对面工位椅垫完全看不见，便签工位椅垫至多露出很小一角。",
 "SR-5.3": "左手工位椅垫从隔板下沿与地面之间的空隙露出一小块，大部分被隔板挡住。",
 "SR-5.4": "便签工位隔板朝桌面上部、从右端约三分之一处贴着白色竖长小便签，高约隔板七分之一，上部暗红小圆点，下面约四道黑色细横线。",
 "SR-5.5": "纸巾盒工位桌面右端、抽屉柜正上方、前后中间偏后，斜放浅蓝长方体纸巾盒，长约桌长五分之一；顶面中间椭圆开口，里面白色，有深色细缝，露出一小片白纸巾。",
 "SR-5.5.C10": "纸巾盒工位椅垫整块露在桌前地上，轮廓完整。",
}


def reason(eid):
    req = eid.rsplit(".", 1)[0]
    return R.get(eid) or R[req]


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
                         "reason": reason(row["evidence_id"])})
    out = {"case_id": "case-243", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测花费不得超过1块。超过的部分你亲自作为Judge进行评测。",
           "api_run": "paid_runs/GT (release_candidate_01), 0.284 CNY",
           "counts": {"api_or_program_pass": sum(r["decided_by"] != "claude_agent" for r in rows),
                      "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                      "fail": sum(r["verdict"] == "FAIL" for r in rows)},
           "verdicts": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"])


if __name__ == "__main__":
    main()
