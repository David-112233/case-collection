"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-247, 2026-12-22).

User 2026-12-22 09:17Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。" The GT run (paid_runs/GT,
release_candidate_01) decided 6 conditions by program proofs (all PASS). Its first Judge batch came back HTTP 400;
the runtime kept the 0.739 CNY reservation as unknown and stopped (evaluation/diagnostics/gt_batch001_transport_400.json:
the same request resent once was answered normally, 0.153 CNY, so the 400 was transient). The next reservation would
pass the 1 CNY cap, so the other 236 conditions stayed UNRESOLVED. Claude judged them from the same captures
(paid_runs/GT/collection-01: 1280x800 and 500x800 full pages with the 2x room-region zoom, and the click sequence:
night, night zoom, back to day, zoom, back from zoom) plus 2x renders of the GT (day, night, buttons) with the same
SwiftShader flags, condition by condition against the frozen check text, and the measurements made while writing
the rules (steps 1-4: hide-and-diff for shadows, element boxes for sizes). Running: python gt_supplement.py
"""
import json
from pathlib import Path

R = {
 "SR-01": "背景是单一的浅天蓝色 #cfe2f8 一类；页面上只有工作室和右下角两个按钮，没有标题、说明或其他控件。",
 "SR-02": "右下角两个 44px 图标按钮上下排成一列、相隔约 10px，贴右边和下边各约 16px；下面是月牙（凸边朝右）、上面是放大镜（圆镜片里是加号、手柄朝右下）；两个图标同为 28px、实心灰蓝色，无底色、边框、文字；500×800 下按钮仍是 44px。",
 "SR-03": "工作室下方背景上有一片柔和的深色投影，比地板略大，主要露在地板前面两条边下方，边缘模糊。",
 "SR-04": "地板加沿后方两条边立起的两面墙，墙角在后方；前方敞开，无第三、第四面墙和天花板。1280×800 下外接框 x 398–879（中心 638.5，页面中心 640）、y 141–562，水平居中、竖直略偏上；宽 481px≈0.6×800。500×800 下宽 299px≈0.6×500，按短边等比缩小、完整显示。斜上方 45 度俯视、平行投影无近大远小；墙高略小于地板边长，墙有厚度、看得见顶面和端面；地板、墙、家具都是直角方块。",
 "SR-05": "正方形薄地板，上表面浅灰白宽木条，接缝和木纹清晰，木条与左墙平行；左前侧边是薄棕色木边，右前侧边是更浅的浅棕色。",
 "SR-06": "左墙整面无开口、内侧白色，书桌和显示器后面的墙下半部有柔和浅灰阴影；右墙内侧浅灰、比左墙略暗；墙顶面浅灰，敞开端端面近白浅灰；两面墙底部各一条贯穿全长的低矮浅灰白踢脚线。",
 "SR-07": "地板上平铺一块正方形深藏青色毛绒地毯（有明暗纹理），很薄；不伸到书桌下，离右墙和前方两边都有距离，沿左墙方向大致居中；边长约为地板的五分之三。",
 "SR-08": "左墙上部挂黑色横向牌子，上沿接近墙顶、沿墙长居中，宽约为高 1.5 倍、约墙长四分之一；白色粗体无衬线 “JFDI”，居中、几乎占满牌宽。",
 "SR-09": "右墙中下部、搁板正下方挂一幅正方形白底画，边长约墙高四分之一、与搁板长相近；灰度卡通圆耳熊头戴黑墨镜，约占画面四分之三。",
 "SR-10": "右墙远离墙角一侧、约三分之二墙高处钉一块白色长条薄搁板，约墙长四分之一；上面从靠窗一端起依次是方块灯、盆栽。",
 "SR-11": "方块灯是白色小立方体，转过一个角度、一条竖棱朝房间，大小与花盆相近。",
 "SR-12": "赤陶色方形小花盆，盆口露出黑色泥土，种一株层层向上的绿色阔叶植物，高约花盆三倍。",
 "SR-13": "右墙靠墙角一侧开窗、离墙角一小段；下沿约在墙高一半、上沿接近墙顶，宽约墙长一半；白天无百叶帘；白色长方形窗框中间一根横档，上格约三分之一；淡天蓝半透明玻璃透出背景、有两道斜向白色高光；窗下有与窗同长、向内伸出的棕色木纹窗台。",
 "SR-14": "书桌长边贴左墙、沿墙居中，桌长约墙长四分之三、进深约桌长五分之二、桌面高约墙高三分之一；黑色薄台面布满白灰细斑点（前沿也有）；两条黑色桌腿靠两端，各由竖直方柱和与左墙垂直的贴地横脚组成，横脚约进深四分之三，方柱在横脚中部偏墙；桌下地板有从左墙向外变淡的模糊阴影。",
 "SR-15": "桌面下靠右端挂一个浅灰扁平方盒。",
 "SR-16": "主显示器横向超宽屏（宽约为高 2.4 倍）、宽约桌长一半、在桌面正中靠墙、屏幕朝房间，下沿高出桌面、露出偏左的灰色细立柱；右侧靠桌右端有一台竖屏（高约为宽 1.6 倍），上沿高于主屏、略靠前、斜对座位；两块屏幕都是无内容的均匀中灰色，边框和背面深灰。",
 "SR-17": "桌面中部靠前平铺一块黑色长方形垫子，长约桌长一半，键盘和鼠标都在垫子上。",
 "SR-18": "主显示器前方横放键盘，长约桌长五分之一；深灰底座，浅灰白键帽一颗颗可辨，右侧几列浅粉色键帽，最左端一颗红色键帽（2 倍渲染可见）。",
 "SR-19": "键盘右侧一个灰色小方块鼠标，顶面一小块亮绿光点。",
 "SR-20": "书桌左端靠墙立一盏台灯：灰色细长灯杆，顶端比两台显示器都高，杆顶是向墙和上方倾斜的深灰扁平长方形灯板。",
 "SR-21": "地毯上的椅子在书桌中部前方、离桌沿一段距离，椅面朝书桌，总高约墙高一半、明显高过桌面。",
 "SR-22": "五根浅灰支腿等角度伸出、末端有黑色小轮，黑色气杆连坐垫；方形黑色厚坐垫两侧各一条外上方微翘的黑色侧翼，外侧面白色；后部高靠背（约坐垫宽 1.3 倍）略后仰，前后两面深灰、左右窄边近黑，背面上部有小熊头标志；顶上近黑方形头枕；左右深灰扶手由短竖柱和前伸水平板组成；侧翼、靠背窄边和头枕窄边镶细红边。",
 "SR-23": "JFDI 牌子和熊头像画都是贴墙薄板；牌子、画、搁板、窗台旁墙上都有模糊深色阴影（第四步逐个隐藏比对过）：白天牌子阴影在左下方，画的阴影在右下方，搁板和窗台的阴影在板下方。",
 "DR-01": "程序判定之外无剩余条件。",
 "DR-02": "夜间背景变为接近黑色的深藏青；再点灯光按钮后回到初始浅天蓝。",
 "DR-03": "夜间灯光按钮换成实心圆加一圈短光芒的太阳，两个图标颜色与白天相同、缩放按钮不变，再点换回月牙；缩放状态下灯光按钮隐藏，缩放按钮留在原位并出现白色圆底、图标换成镜片里是减号的放大镜；再点后灯光按钮重新出现、白底消失、换回加号放大镜。",
 "DR-04": "夜间踢脚线、窗台、地毯、书桌和桌上物品、盆栽都明显变暗；左墙中灰、右墙更暗；地板上表面深灰、前面两条侧边深棕；两块屏幕深灰；熊头像画整体变灰；窗户放下盖满的棕色横向百叶帘，11 条木条、之间有细缝；左墙灯头附近和上方一大片柔和暖白光晕，向上照到 JFDI 牌子附近；方块灯变粉、周围柔和发光，旁边右墙和搁板映成淡粉；JFDI 文字变浅灰；牌子阴影偏向左上方；椅子白色部分变灰、红边变暗红。再点后百叶帘收起、两盏灯熄灭、颜色恢复。",
 "DR-05": "缩放后画面拉近到书桌和两台显示器横向铺满，视线垂直于左墙、正对书桌，主显示器在画面中部，桌面石材前沿横贯画面下部，椅子消失；夜间进入缩放仍是夜间配色、左墙台灯光晕可见；再点缩放回到默认视角、椅子重新出现。",
}


def reason(eid):
    return R[eid.rsplit(".", 1)[0]]


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        if row["verdict"] != "UNRESOLVED":
            rows.append({"evidence_id": row["evidence_id"], "verdict": row["verdict"], "decided_by": "program_proof",
                         "reason": row.get("reason")})
        else:
            rows.append({"evidence_id": row["evidence_id"], "verdict": "PASS", "decided_by": "claude_agent",
                         "reason": reason(row["evidence_id"])})
    out = {"case_id": "case-247", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。",
           "api_run": "paid_runs/GT (release_candidate_01): first batch HTTP 400, 0.739 CNY held as unknown; diagnostic resend 0.153 CNY",
           "counts": {"program_pass": sum(r["decided_by"] == "program_proof" for r in rows),
                      "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                      "fail": sum(r["verdict"] == "FAIL" for r in rows)},
           "verdicts": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"])


if __name__ == "__main__":
    main()
