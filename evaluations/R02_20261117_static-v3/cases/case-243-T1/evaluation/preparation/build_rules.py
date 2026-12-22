"""Builds cases/case-243-T1/rules_drafts/manual_v1/ from input_full.json (2026-12-22, step 2 of the case-construction flow, DEC-054).

Rules come from the full requirement list (input_full.json), one condition per fact that can fail on its own; the same check on
parallel objects (four workstations, two posts, two knobs, two tower faces, two dots) is one condition. Requirement ids follow the
input numbering (SR-1.1 = input 1.1). Modules follow the layer-2 parts. Draft only: not frozen, no GT self-test, no Judge, no API.
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build, REPO

INP = json.loads((REPO / 'cases/case-243-T1/input_full.json').read_text())

VIS = "被挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
ST = "四个工位分别判，任一看得见的工位不满足即不满足，按出错的工位数在档内取值；被挡住、看不见的工位或部分不因此判不满足。"
SIDE = "左右以坐在桌前、面对电脑的人为准（方柱在桌子左端）。"
D2 = ["desktop"]

def g(cid, quote, target, check, kind="visual", decider="judge", fields=F, refs=None, **kw):
    for part in quote.split("……"):
        if part and part not in "".join(INP[f] if isinstance(INP[f], str) else "".join(INP[f]) for f in ([fields] if isinstance(fields, str) else fields)):
            raise SystemExit(f"quote not in input_full: {cid} {part}")
    e = ev(cid, fields, quote, target, check, kind, decider, **kw)
    if refs:
        e["_refs"] = refs
    return e

S = [
# ---------------- 1 页面整体 ----------------
req("SR-1.1", "static", "背景与界面", "page", [
  g("C1", "背景为浅灰色", "page.background",
    "视口中地面以外露出的背景是浅灰色（中性灰，明度较高）。白色、深灰、彩色或带渐变、图案的不满足。",
    "computed_color", "program+judge", objs=["page.background"], note="“页面铺满视口”并入本条：背景铺满整个视口。"),
  g("C2", "页面上只有一个立体场景，没有文字、按钮或其他界面元素", "page.ui",
    "页面上没有明显多出来的内容：标题、说明文字、按钮等界面控件。场景本身多出的小装饰（如桌上多一件小物件）不影响本条。",
    "visual", "program+judge", objs=["page"]),
  g("C3", "不出现滚动条", "page.scroll",
    "在 1280×800 和 1000×800 两个视口下，页面都没有横向或纵向滚动条，文档宽高不超过视口。",
    "geometry", "program", objs=["page"], viewport=["desktop", "narrow"]),
]),
req("SR-1.2", "static", "组成", "scene", [
  g("C1", "一块绿色地面；地面正中一根白色方柱（带底座）；围绕方柱的四个工位", "scene.parts",
    "场景里有一块地面、一根方柱和四个工位，数量都对。缺任一部分、方柱不止一根、工位不是四个的，不满足，按缺多的部分数在档内取值。颜色和位置由其他条件判。",
    objs=["floor", "tower", "workstations"], note="地面、方柱、工位的存在合为一条（并列对象、同一检查），第 2、3、4 部分不再写存在。"),
]),
req("SR-1.3", "static", "场景位置与尺寸", "scene", [
  g("C1", "场景位于视口中央，方柱底部中心大致在视口正中", "scene.center",
    "在 1280×800 视口中，方柱底部中心大致落在视口正中（水平、竖直都没有明显偏移）。明显靠向一侧或一角的不满足。",
    "geometry", "program+judge", objs=["tower"]),
  g("C2", "场景尺寸固定，不随视口宽高缩放，视口变窄时两边被裁掉", "scene.fixed_size",
    "比较 1280×800 与 1000×800 两个视口：方柱、工位的像素大小基本相同，没有随视口变窄而缩小；窄视口下两边被裁掉不算错。随视口缩放的不满足。",
    "geometry", "program+judge", objs=["tower", "workstations"], viewport=["desktop", "narrow"]),
  g("C3", "四个工位和方柱合起来占视口中部约一半宽、上部约三分之二高的范围", "scene.extent",
    "在 1280×800 视口中，四个工位和方柱合起来的包围盒宽约为视口宽度的一半、水平居中，竖直方向在视口上部约三分之二的范围内。明显过大（超出视口或占满）、过小（不到三分之一宽）或落在视口下半部的，不满足。",
    "geometry", "program+judge", objs=["tower", "workstations"]),
  g("C4", "地面向四周延伸，铺满视口的大部分", "floor.coverage",
    "地面向四周延伸，绿色区域占视口面积的大部分（超过一半）。地面只是视口里的一小块的，不满足。",
    "geometry", "program+judge", objs=["floor"]),
]),
req("SR-1.4", "static", "视角", "view", [
  g("C1", "从斜上方约 30 度俯视", "view.elevation",
    "视线从斜上方向下看，俯视角约 30 度（能同时看到桌面等物体的顶面和竖直侧面，地面明显向远处倾斜）。正俯视的平面图、平视（看不到顶面）或接近正俯视（看不到竖直侧面）的，不满足。",
    objs=["scene"]),
  g("C2", "带透视，近大远小", "view.perspective",
    "画面带透视：同样大小的物体近处的比远处的大，地面平行的边向远处收拢。正投影（平行线不收拢、远近一样大）的不满足。",
    objs=["scene"]),
  g("C3", "观者在有纸巾盒的工位四的右前方（以坐在工位四桌前的人为准），大致沿地面方块的一条对角线看过去", "view.direction",
    "有纸巾盒的工位离观者最近，观者从它的右前方看（以坐在这个工位桌前、面对电脑的人为准：能看到它的桌面、抽屉柜正面和右侧面、电脑和键盘的正面）；视线大致沿地面方块的对角线，地面呈斜放的菱形而不是正对观者的梯形。纸巾盒工位不是最近的、从它的左侧或背后看的、正对地面一条边看的，不满足，按出错的项数在档内取值。" + VIS,
    objs=["workstation4", "floor"], refs=["1.4", "5.5.1"], note="5.5.1“离观者最近，观者从它的右前方斜上方看”是同一事实，由本条判定。各工位离观者远近、正对还是背对观者（5.2.1–5.5.1）由本条和 SR-5.1 推出，不另立条件。"),
  g("C4", "地面离观者最近的角在视口下边之外，最远的角藏在工位后面", "floor.corners",
    "地面离观者最近的角在视口下边之外（看不到），最远的角被工位挡住。近角落在视口内或远角露在工位外面的，不满足，按出错的项数在档内取值。",
    objs=["floor"]),
]),
req("SR-1.5", "static", "光照与投影", "lighting", [
  g("C1", "没有明确的光源方向。各物体顶面最亮，竖直侧面略暗，不同朝向的侧面深浅略有不同", "lighting.faces",
    "各物体的顶面最亮，竖直侧面略暗，朝向不同的侧面深浅略有差别；没有强烈的高光或明确的光源方向。所有面一样亮看不出立体、或有很强的单向光照（一侧很亮一侧很黑）的，不满足。",
    objs=["scene"], note="3.2“顶面比侧面亮”、4.6.5“侧面略暗”等各部件的同一明暗规律并入本条。"),
  g("C2", "物体不在地面上投出影子", "lighting.shadow",
    "方柱、隔板、桌子等物体都不在地面上投出影子。出现明显的投影的不满足。椅垫是地上的物体，不算影子。",
    objs=["scene"]),
]),
# ---------------- 2 地面 ----------------
req("SR-2.1", "static", "地面整体", "floor", [
  g("C1", "一块很大的方形平面，水平铺开，透视下呈斜放的菱形", "floor.shape",
    "地面是一块方形的水平平面，透视下呈斜放的菱形；只看得到顶面，没有可见的厚度侧面。圆形、竖立、明显有厚度的，不满足。" + VIS,
    objs=["floor"], note="“只看得到顶面”并入本条；“很大”由 SR-1.3.C4 判。"),
  g("C2", "方柱和四个工位都立在它上面", "floor.support",
    "方柱、四个工位的隔板、抽屉柜和椅垫都在这块地面上方或平铺在地面上，没有悬在地面外。任一部分落在地面以外的，不满足。",
    "geometry", objs=["floor", "tower", "workstations"]),
  g("C3", "颜色为略带灰的中绿色", "floor.color",
    "地面主色是略带灰的中绿色（明度中等、不鲜艳的绿）。深绿、墨绿、鲜绿、黄绿、蓝绿或其他色相的不满足。",
    "computed_color", objs=["floor"]),
  g("C4", "地面远处的两条边在视口上部可见，边外露出浅灰背景；视口下方两角各露出一小块浅灰背景", "floor.edges",
    "在 1280×800 视口中，地面远处的两条边在视口上部可见，边外是浅灰背景；视口左下角和右下角各露出一小块浅灰背景。远边看不见、背景露出很大一片或下方两角没有露出背景的，不满足，按出错的项数在档内取值。",
    "geometry", objs=["floor", "page.background"]),
]),
req("SR-2.2", "static", "地面顶面", "floor.surface", [
  g("C1", "露出的部分看起来是工位周围的地面略深一些，向外渐渐变回地面本色", "floor.center_shade",
    "工位周围（地面中心一带）的地面颜色略深一些，向外逐渐过渡到地面本色；外围颜色均匀。整块地面一样亮、或深色区不在中心一带、或外围有明显图案的，不满足。",
    objs=["floor"], note="“两条十字交叉的宽暗带”大部分被挡住，露出部分的样子就是本条；“外围颜色均匀”并入本条。"),
  g("C2", "这一带还有极淡的斜向交叉细纹，几乎看不出", "floor.hatch",
    "地面中心一带有极淡的斜向交叉细纹（放大可见、颜色只比地面深一点点）。没有细纹、或细纹明显粗重、或铺满整块地面的，不满足。",
    objs=["floor"], note="GT 中亮度差不到 4%，1 倍截图里几乎看不出；第四步自测时可能判不了。"),
]),
# ---------------- 3 中央方柱 ----------------
req("SR-3.1", "static", "方柱整体", "tower", [
  g("C1", "立在地面正中、四个工位中间", "tower.position",
    "方柱立在地面正中，四个工位围在它四周。偏到一边或不在四个工位中间的，不满足。", "geometry", objs=["tower", "floor"]),
  g("C2", "横截面为正方形……竖直立着", "tower.shape",
    "方柱是竖直立着的四棱柱，横截面为正方形。圆柱、扁长方截面、倾斜的不满足。", objs=["tower"]),
  g("C3", "侧面与地面的边平行", "tower.orientation",
    "方柱的侧面与地面的边平行（俯视时方柱的边与地面菱形的边同向）。方柱相对地面转了一个角度的，不满足。", objs=["tower", "floor"]),
  g("C4", "宽约为桌面长度的三成", "tower.width",
    "方柱宽约为桌面长度的三成（大约在四分之一到三分之一多一点之间）。明显更粗（接近桌长一半）或更细（不到桌长的六分之一）的，不满足。",
    "geometry", objs=["tower", "workstations"]),
  g("C5", "高约为宽度的三倍多", "tower.height",
    "方柱高约为宽度的三倍多。明显更矮（不到宽度的两倍半）或更高（超过宽度的五倍）的，不满足。", "geometry", objs=["tower"]),
  g("C6", "顶端比隔板顶端略低一点", "tower.top_vs_panel",
    "方柱顶端比隔板顶端略低一点，两者高度相近。方柱比隔板高、或明显矮很多（低于隔板高度的四分之三）的，不满足。",
    "geometry", objs=["tower", "workstations"], refs=["3.1", "4.4.2"], note="4.4.2“顶端略高于方柱顶端”是同一事实，由本条判定。"),
  g("C7", "白色", "tower.color",
    "方柱是白色（侧面因明暗略带灰仍算白）。灰色、米色或其他颜色的不满足。", "computed_color", objs=["tower"],
    note="3.2 顶面“白色”、3.4 侧面“白色”是同一事实，由本条判定。"),
  g("C8", "横截面为正方形，棱角分明，没有圆角", "tower.corners",
    "方柱棱角分明，竖棱和顶面的边都是直角，没有圆角。明显倒圆的不满足。", objs=["tower"], refs=["3.1"]),
]),
req("SR-3.3", "static", "方柱底座", "tower.base", [
  g("C1", "方柱底部一圈浅灰色底座", "tower.base.presence",
    "方柱底部有一圈底座，贴着地面、围住方柱底部。没有底座的不满足。" + VIS, objs=["tower"]),
  g("C2", "每边比方柱宽出一点点（约为柱宽的百分之三）", "tower.base.width",
    "底座只比方柱宽出一点点，四周形成一道窄边。与方柱一样宽、或明显宽出一大圈的，不满足。" + VIS,
    "geometry", objs=["tower"]),
  g("C3", "高约为柱高的十二分之一", "tower.base.height",
    "底座是矮矮的一圈。高得像一截台座、或薄得看不出高度的，不满足。" + VIS, "geometry", objs=["tower"]),
  g("C4", "浅灰色", "tower.base.color",
    "底座是浅灰色，比白色的方柱略深。与方柱同为纯白、深灰或彩色的，不满足。" + VIS, "computed_color", objs=["tower"]),
]),
req("SR-3.4", "static", "方柱侧面", "tower.faces", [
  g("C1", "朝工位二的侧面略暗，朝工位四的侧面略亮", "tower.faces.shade",
    "方柱两个看得见的侧面中，朝工位二（纸巾盒工位左边那个工位）的侧面略暗，朝工位四（纸巾盒工位）的侧面略亮。两面一样亮或明暗相反的，不满足。", objs=["tower"]),
  g("C2", "每个侧面向一个下角很淡地渐暗", "tower.faces.gradient",
    "每个看得见的侧面从上到一个下角很淡地渐暗。侧面完全均匀、或渐变很重的，不满足。", objs=["tower"], note="很淡，可能难判。"),
  g("C3", "默认画面里只露出朝工位二侧面上的那一条", "tower.slots.position",
    "方柱朝左手工位的侧面下半部有一条细竖条，靠近两个看得见的侧面相交的那条竖棱。没有竖条、或竖条在这个侧面的另一边、或在上半部的，不满足。朝纸巾盒工位那面有没有竖条不判。" + VIS,
    objs=["tower"], refs=["3.4"], note="GT 里朝纸巾盒工位那面的竖条被桌子挡住，最终 input 只写看得见的这一条（用户 2026-12-22 第四步同意）。"),
  g("C4", "宽约为侧面宽度的十分之一，从底部往上约到柱高的一半", "tower.slots.size",
    "竖条是细的一条，从方柱底部往上约到柱高的一半。宽得像一块板、或明显更短更长（不到柱高三分之一、超过三分之二）的，不满足。" + VIS,
    "geometry", objs=["tower"]),
  g("C5", "黑色细竖条", "tower.slots.color",
    "竖条是黑色（或接近黑的深色）。灰色、彩色的不满足。" + VIS, "computed_color", objs=["tower"]),
]),
# ---------------- 4 工位的共同构造 ----------------
req("SR-4.1", "static", "工位组成", "workstations", [
  g("C1", "每个工位由一块竖立的隔板、一张贴着隔板的桌面、桌下挂着的抽屉柜、桌上的电脑和键盘、地上的椅垫组成", "workstations.parts",
    "每个工位都有一块隔板、一张桌面、一个抽屉柜、一台电脑、一块键盘和一块椅垫，各一个。" + ST + " 缺或多的部件按个数在档内取值。",
    objs=["workstations"], refs=["4.1", "4.3.1", "4.4.1", "4.5.1", "4.6.1", "4.7.1", "4.8.1"], note="六种部件的“存在和数量”（4.3.1–4.8.1）合为一条：并列对象、同一检查。浅青色薄板几乎看不见，单列 SR-4.2，不并入本条。"),
  g("C2", "棱角分明，没有圆角", "workstations.corners",
    "桌面、隔板、抽屉柜、键盘、显示器外壳和纸巾盒都棱角分明，没有圆角。" + ST + " 六种部件一并判，出现明显圆角的部件越多，档内扣得越多。",
    objs=["workstations"], refs=["4.3.4", "4.4.4", "4.6.4", "4.7.4", "4.8.6", "5.5.3"],
    note="同一要求作用在六种部件上，同属工位模块，合为一条。椅垫本来就是圆角矩形，不在此列。"),
]),
req("SR-4.2", "static", "浅青色薄板", "workstation.holder", [
  g("C1", "竖放在抽屉柜内的后下部，几乎完全被抽屉柜包住，只在柜子后下角露出一小点", "holder.position",
    "抽屉柜后下角露出一小点竖放的薄板。" + ST, objs=["workstations"], note="GT 中只在工位二露出约 86 像素，可能判不了。"),
  g("C2", "浅青色", "holder.color", "露出的薄板是浅青色。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.3", "static", "桌面", "workstation.desk", [
  g("C1", "后边贴着隔板朝前的一面", "desk.against_panel",
    "桌面的后边贴着隔板朝前的一面，两者长边平行、没有明显的缝或错位。" + ST,
    "geometry", objs=["workstations"], refs=["4.3.2", "4.4.2"], note="4.4.2“竖立在工位后边，长边与桌子长边平行”是同一事实，由本条判定。"),
  g("C2", "离地高度约为隔板顶端高度的三分之二，大约在隔板高度的中间", "desk.height",
    "桌面离地高度约为隔板顶端高度的三分之二，落在隔板高度的中间一带。明显贴地、或接近隔板顶端的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "长度与隔板相同", "desk.length",
    "桌面长度与隔板长度相同（两端基本对齐）。明显长于或短于隔板的，不满足。" + ST, "geometry", objs=["workstations"],
    note="4.4.3“长度与桌面长度相同”是同一事实，由本条判定。"),
  g("C4", "前后深度约为长度的一半", "desk.depth",
    "桌面前后深度约为长度的一半。明显更窄（不到长度的三分之一）或更深（超过长度的四分之三）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C5", "厚度很薄", "desk.thickness",
    "桌面是薄板，看得出一点厚度。厚得像一块厚木块的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C6", "长方形板，有厚度", "desk.shape",
    "桌面是长方形的板，有看得见的厚度。圆角很大、L 形、圆形或完全没有厚度的，不满足。" + ST, objs=["workstations"]),
  g("C7", "顶面接近纯白，略带一点绿", "desk.top_color",
    "桌面顶面接近纯白（可略带一点绿）。灰色、木色或其他颜色的不满足。" + ST, "computed_color", objs=["workstations"]),
  g("C8", "前沿和左右两端的侧面明显偏灰", "desk.edge_color",
    "桌面的前沿和两端侧面明显比顶面偏灰。与顶面一样白的不满足。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.4", "static", "隔板", "workstation.panel", [
  g("C1", "下沿离地约为隔板高度的四成多", "panel.gap",
    "隔板下沿离地有一段空隙，约为隔板高度的四成多。贴地、或空隙明显更大（超过隔板高度）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C2", "明显高于桌上的电脑", "panel.above_computer",
    "隔板顶端明显高于桌上电脑的顶端。与电脑差不多高或更低的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "高约为长度的七成", "panel.height",
    "隔板高约为长度的七成。明显更矮（不到长度的一半）或更高（与长度相当或更高）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C4", "厚度很薄，约为高度的十八分之一", "panel.thickness",
    "隔板是薄薄的一块板。厚得像一堵墙的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C5", "竖直的长方形板，有厚度", "panel.shape",
    "隔板是竖直立着的长方形板。倾斜、弯曲或非长方形的不满足。" + ST, objs=["workstations"]),
  g("C6", "前后两个大面为深墨绿色", "panel.face_color",
    "隔板前后两个大面是深墨绿色（很深、偏冷的绿）。浅绿、草绿、灰色或其他颜色的不满足。" + ST, "computed_color", objs=["workstations"]),
  g("C7", "四周有一圈很细的浅灰白色边框", "panel.border",
    "隔板大面四周有一圈很细的浅灰白色边框。没有边框、边框很粗或颜色不对的，不满足，按出错的项数在档内取值。" + ST, objs=["workstations"]),
  g("C8", "顶面白色", "panel.top_color",
    "隔板顶面（窄长的上沿）是白色。" + ST, "computed_color", objs=["workstations"]),
  g("C9", "左右两端的窄面浅灰色", "panel.end_color",
    "隔板两端的窄面是浅灰色（比顶面略深）。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.5", "static", "椅垫", "workstation.mat", [
  g("C1", "平铺在地面上，在桌子前方", "mat.position",
    "椅垫平铺在地面上（贴地、没有厚度或很薄），位于桌子前方。立起来、悬空或在桌子后方的，不满足。" + ST, objs=["workstations"]),
  g("C2", "正对电脑和键盘、略偏左", "mat.alignment",
    "椅垫大致正对电脑和键盘，略偏左。" + SIDE + "明显偏到桌子右端（抽屉柜一侧）的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C4", "宽约为桌面长度的四成多", "mat.width",
    "椅垫宽度比半张桌子窄一点。明显超过半张桌子、或窄得只有桌长的一小段的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C5", "前后长度与桌面深度相当", "mat.length",
    "椅垫前后长度与桌面深度相当。明显更短（不到一半）或更长（超过一倍半）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C6", "圆角矩形", "mat.shape",
    "椅垫主体是圆角矩形。直角矩形、圆形或不规则形状的不满足。" + ST, objs=["workstations"]),
  g("C7", "靠桌子一侧的边中间向外凸出一块半圆形", "mat.bump",
    "椅垫靠桌子一侧的边中间向外凸出一块半圆形。没有凸出、凸在别的边上或不在中间的，不满足。" + ST, objs=["workstations"]),
  g("C8", "深青绿色", "mat.color",
    "椅垫是深青绿色（深、偏蓝的绿）。黑色、灰色、草绿或其他颜色的不满足。" + ST, "computed_color", objs=["workstations"]),
  g("C9", "靠一角略亮", "mat.highlight",
    "椅垫靠一角的区域略亮，其余较深。颜色完全均匀的不满足。" + ST, objs=["workstations"], note="很淡，可能难判。"),
]),
req("SR-4.6", "static", "抽屉柜", "workstation.cabinet", [
  g("C1", "挂在桌面下方的右端", "cabinet.position",
    "抽屉柜在桌面下方的右端，上沿贴着桌面底面。" + SIDE + "在左端、居中或不贴桌面的，不满足。" + ST, objs=["workstations"]),
  g("C2", "正面与桌子前沿齐平", "cabinet.front_flush",
    "抽屉柜正面与桌子前沿基本齐平。明显缩进或凸出的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "向后几乎伸到隔板……深度与桌面相同", "cabinet.depth",
    "抽屉柜从桌子前沿向后几乎伸到隔板，深度与桌面相同。明显更浅（不到桌深的四分之三）的不满足。" + ST, "geometry", objs=["workstations"],
    note="“向后几乎伸到隔板”和“深度与桌面相同”是同一事实，合为一条。"),
  g("C4", "不着地，底面离地距离约为柜高的八成", "cabinet.gap",
    "抽屉柜不着地，底面离地有一段空隙，约为柜高的八成。着地、或空隙明显更小（不到柜高的一半）或更大（超过柜高一倍半）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C5", "宽约为桌面长度的四成", "cabinet.width",
    "抽屉柜宽不到半张桌子。明显超过半张桌子、或窄得像一根柱子的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C6", "高约为桌面离地高度的一半", "cabinet.height",
    "抽屉柜高约为桌面离地高度的一半。明显更矮（不到三分之一）或更高（超过三分之二）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C7", "长方体", "cabinet.shape",
    "抽屉柜是长方体。" + ST, objs=["workstations"]),
  g("C8", "由左右两块薄侧板和夹在中间的柜体组成，正面左右各露出一条窄窄的侧板边", "cabinet.side_boards",
    "抽屉柜由左右两块薄侧板夹着柜体，正面左右各露出一条窄窄的侧板边。看不出侧板、只有一侧有、或侧板很厚的，不满足。" + ST, objs=["workstations"]),
  g("C9", "白色，侧面略暗", "cabinet.color",
    "抽屉柜是白色。" + ST, "computed_color", objs=["workstations"], note="“侧面略暗”由 SR-1.5.C1 判定。"),
  g("C10", "一条黑色细横线把正面分成上下两层抽屉", "cabinet.divider",
    "抽屉柜正面有一条黑色细横线，把正面分成上下两层抽屉。没有横线、不是黑色、多条或竖线的，不满足。" + ST, objs=["workstations"]),
  g("C11", "上层约占三分之一高，下层约占三分之二", "cabinet.divider_position",
    "横线把正面分成上层约三分之一、下层约三分之二。两层一样高或上大下小的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C12", "紧贴桌面下沿处略暗", "cabinet.top_shade",
    "抽屉柜正面紧贴桌面下沿的一窄条略暗。" + ST, objs=["workstations"], note="很淡，可能难判。"),
]),
req("SR-4.7", "static", "键盘", "workstation.keyboard", [
  g("C1", "在显示器正前方的桌面上，左右与显示器对齐", "keyboard.position",
    "键盘放在桌面上、显示器正前方，左右与显示器基本对齐。偏到一侧、在显示器后面或不在桌面上的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C2", "前沿离桌子前沿很近", "keyboard.front",
    "键盘前沿离桌子前沿很近。放在桌面中部或靠后的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "宽度与显示器差不多", "keyboard.width",
    "键盘宽度与显示器差不多。明显窄于（不到四分之三）或宽于（超过一倍半）显示器的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C4", "前后深度约为宽度的三分之一", "keyboard.depth",
    "键盘前后深度约为宽度的三分之一。接近正方形或细长条（不到宽度的五分之一）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C5", "扁平的长方块", "keyboard.shape",
    "键盘是扁平的长方块，有一点厚度。" + ST, objs=["workstations"]),
  g("C6", "前低后高，顶面微微前倾", "keyboard.tilt",
    "键盘前低后高，顶面微微向前倾斜。顶面水平或后低前高的，不满足。" + ST, objs=["workstations"], note="倾角很小，可能难判。"),
  g("C7", "顶面灰蓝色", "keyboard.top_color",
    "键盘顶面主色是灰蓝色（不鲜艳的中蓝）。" + ST, "computed_color", objs=["workstations"],
    note="4.7.6“键与键之间露出灰蓝色细缝”是同一底色，由本条判定。"),
  g("C8", "四周一圈细白边", "keyboard.border",
    "键盘顶面四周有一圈细白边。" + ST, objs=["workstations"]),
  g("C9", "侧面浅灰色", "keyboard.side_color",
    "键盘侧面是浅灰色。" + ST, "computed_color", objs=["workstations"]),
  g("C10", "右侧有一个黑色圆形轨迹球", "keyboard.trackball.position",
    "键盘顶面右侧有一个轨迹球。" + SIDE + "没有轨迹球或在左侧的，不满足。" + ST, objs=["workstations"]),
  g("C11", "直径约为键盘前后深度的三分之一", "keyboard.trackball.size",
    "轨迹球直径约为键盘前后深度的三分之一。明显更大（超过深度的三分之二）或小得像一个点的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C12", "黑色圆形轨迹球", "keyboard.trackball.look",
    "轨迹球是黑色的圆形。不是圆形或不是黑色的，不满足，按出错的项数在档内取值。" + ST, objs=["workstations"],
    note="形状与颜色是两个事实；轨迹球很小，这里合为一条，见 review 待定第 3 条。"),
  g("C13", "左侧一半是浅蓝色小方键排成的网格", "keyboard.keys.position",
    "键盘顶面左侧一半是按键区。" + SIDE + "按键区在右侧、居中或铺满整个顶面的，不满足。" + ST, objs=["workstations"]),
  g("C14", "小方键排成的网格，约十列四排", "keyboard.keys.grid",
    "按键是小方键排成的网格，大约十列、四排。不是方键、不成网格、或排数列数明显不同（少于三排或多于六排、少于七列或多于十五列）的，不满足。" + ST, objs=["workstations"]),
  g("C15", "浅蓝色小方键", "keyboard.keys.color",
    "按键是浅蓝色（比底色亮、偏青的蓝）。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.8", "static", "电脑整体", "workstation.computer", [
  g("C1", "左右方向大致居中、略偏左", "computer.x",
    "电脑放在桌面上，左右方向大致居中、略偏左。" + SIDE + "明显偏到右端（抽屉柜一侧）或左端尽头的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C2", "前后方向在桌面后半部", "computer.y",
    "电脑在桌面的后半部（靠隔板一侧）。在前沿附近的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "屏幕朝前，背对隔板", "computer.facing",
    "屏幕朝前（朝坐人的一侧），背对隔板。朝向隔板或侧面的不满足。" + ST, objs=["workstations"]),
  g("C4", "宽约为桌面长度的三分之一多一点", "computer.width",
    "电脑（显示器外壳）宽约为桌面长度的三分之一多一点。明显更宽（超过一半）或更窄（不到四分之一）的，不满足。" + ST, "geometry", objs=["workstations"]),
]),
req("SR-4.8.4", "static", "显示器底板", "computer.base", [
  g("C1", "显示器下方有一块浅灰色薄底板", "computer.base.presence",
    "显示器下方有一块薄底板，垫在显示器和桌面之间。没有底板的不满足。" + ST, objs=["workstations"]),
  g("C2", "比显示器略宽", "computer.base.width",
    "底板比显示器略宽（两侧各宽出一点）。明显窄于显示器或宽出很多的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "前后深度约为显示器深度的一半", "computer.base.depth",
    "底板前后深度约为显示器深度的一半。与显示器一样深或很窄的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C4", "浅灰色薄底板", "computer.base.color",
    "底板是浅灰色。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.8.5", "static", "两侧立柱与旋钮", "computer.posts", [
  g("C1", "显示器左右各有一根白色细立柱……从底板上立起", "computer.posts.presence",
    "显示器左右两侧各有一根细立柱，从底板上立起。缺一根或两根、粗得像板的，不满足，按出错的立柱数在档内取值。" + ST, objs=["workstations"],
    note="左右两根立柱是并列对象，合为一条。"),
  g("C2", "高约为显示器高度的八成", "computer.posts.height",
    "立柱比显示器矮一点。比显示器高、或矮得不到显示器一半的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "白色细立柱", "computer.posts.color", "立柱是白色。" + ST, "computed_color", objs=["workstations"]),
  g("C4", "每根立柱外侧面的上部有一个深蓝色圆形旋钮", "computer.knobs.presence",
    "每根立柱外侧面的上部有一个旋钮。缺旋钮、在立柱下部或内侧的，不满足，按出错的旋钮数在档内取值。" + ST, objs=["workstations"],
    note="两个旋钮是并列对象，合为一条。"),
  g("C5", "直径约为立柱高度的一半", "computer.knobs.size",
    "旋钮直径约为立柱高度的一半。小得像点或比立柱还宽很多的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C6", "深蓝色圆形旋钮", "computer.knobs.shape",
    "旋钮是圆形。" + ST, objs=["workstations"]),
  g("C7", "深蓝色圆形旋钮", "computer.knobs.color",
    "旋钮是深蓝色。" + ST, "computed_color", objs=["workstations"]),
  g("C8", "中心略亮", "computer.knobs.highlight",
    "旋钮中心比边缘略亮。" + ST, objs=["workstations"], note="很小，可能难判。"),
]),
req("SR-4.8.6", "static", "显示器外壳", "computer.case", [
  g("C1", "方正的盒子", "computer.case.shape", "显示器外壳是方正的盒子（直角为主的长方体）。扁平的薄板屏或圆滚的外形不满足。" + ST, objs=["workstations"]),
  g("C2", "前后深度略大于高度", "computer.case.depth",
    "外壳前后深度略大于高度。薄得像平板显示器、或深度是高度两倍以上的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C3", "从前往后略微收窄", "computer.case.taper",
    "外壳从前往后略微收窄（背面比正面小一点）。前后一样大或后面更大的，不满足。" + ST, objs=["workstations"], note="收窄很小，可能难判。"),
  g("C4", "白色；整体略向后仰", "computer.case.color", "外壳是白色。" + ST, "computed_color", objs=["workstations"],
    note="4.8.6.2 侧面“白色”、4.8.6.3 顶面“白色”是同一事实，由本条判定。"),
  g("C5", "整体略向后仰，约 5 度", "computer.case.tilt",
    "显示器整体稍微往上仰着（屏幕微微朝上）。笔直不仰、明显前倾或仰得很厉害的，不满足。" + ST, objs=["workstations"], note="角度很小，可能难判。"),
  g("C6", "背面：浅灰白色", "computer.case.back_color", "外壳背面是浅灰白色（比白色略暗）。" + ST, "computed_color", objs=["workstations"]),
  g("C7", "下半部中间有一块竖条格栅", "computer.case.back_vent",
    "外壳背面下半部中间有一块竖条格栅。" + ST, objs=["workstations"], note="背面只露出很少，可能难判。"),
  g("C8", "半高处有一条前后方向的横向细缝线", "computer.case.side_seam",
    "外壳左右侧面的半高处各有一条前后方向的横向细缝线。竖着的缝、或缝不在半高处的，不满足。" + ST + " 左右两个侧面并列，一并判。", objs=["workstations"]),
  g("C9", "侧面上有一片淡灰色阴影", "computer.case.side_shade",
    "外壳侧面上有一片淡灰色阴影。" + ST, objs=["workstations"]),
  g("C10", "有两排两列共四组深灰色短格栅", "computer.case.top_vents",
    "外壳顶面有四组格栅，排成两排两列。少于或多于四组、排列不是两排两列的，不满足。" + ST, objs=["workstations"]),
  g("C11", "每组是几道平行的短缝", "computer.case.top_vent_shape",
    "每组格栅是几道平行的短缝。" + ST, objs=["workstations"]),
  g("C12", "深灰色短格栅", "computer.case.top_vent_color",
    "格栅短缝是深灰色。" + ST, "computed_color", objs=["workstations"]),
]),
req("SR-4.8.7", "static", "显示器前面板", "computer.front", [
  g("C1", "几乎占满外壳正面", "computer.front.size",
    "前面板几乎占满外壳正面。只占正面一小块的不满足。" + ST, "geometry", objs=["workstations"]),
  g("C2", "深蓝色边框", "computer.front.bezel_color", "前面板边框是深蓝色。" + ST, "computed_color", objs=["workstations"]),
  g("C3", "上、下、左三边较窄，右边框很宽，约占面板宽度的四成", "computer.front.bezel_widths",
    "边框上、下、左三边较窄，右边框很宽，约占面板宽度的四成。" + SIDE + "四边一样宽、宽边在左或宽边很窄的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C4", "浅蓝色屏幕", "computer.front.screen_color", "屏幕是浅蓝色。" + ST, "computed_color", objs=["workstations"]),
  g("C6", "约占面板宽度的一半、高度的三分之二", "computer.front.screen_size",
    "屏幕约占面板宽度的一半、高度的三分之二。明显更大（几乎占满）或更小（不到三分之一）的，不满足。" + ST, "geometry", objs=["workstations"]),
  g("C7", "四周较暗，中间偏上有一点高光", "computer.front.screen_light",
    "屏幕四周较暗，中间偏上有一点高光。颜色完全均匀的不满足。" + ST, objs=["workstations"]),
  g("C8", "面板最外圈有一道很细的白边", "computer.front.white_rim", "面板最外圈有一道很细的白边。" + ST, objs=["workstations"]),
  g("C9", "边框上有两个很小的深色圆点，一个在上边中部偏左，一个在下边偏右", "computer.front.dots",
    "边框上有两个很小的深色圆点：一个在上边中部偏左，一个在下边偏右。" + SIDE + "缺点、多点或位置不对的，不满足，按出错的点数在档内取值。" + ST, objs=["workstations"],
    note="两个圆点是并列对象，合为一条；颜色和形状写在同一句里，点很小，“深色小圆点”作为一个对象判。"),
]),
# ---------------- 5 排列与各工位 ----------------
req("SR-5.1", "static", "工位排列", "arrangement", [
  g("C1", "四个工位以方柱为中心呈风车状，依次转 90 度", "arrangement.pinwheel",
    "四个工位以方柱为中心呈风车状排列，相邻工位依次转 90 度。排成一排、两两相对、或朝向全都相同的，不满足。",
    objs=["workstations", "tower"]),
  g("C2", "每块隔板的左端顶在方柱一个侧面靠角的位置，背面与方柱该侧面齐平", "arrangement.panel_tower",
    "每块隔板的左端顶在方柱一个侧面靠角的位置，隔板背面与方柱的这个侧面齐平；四块隔板各占方柱的一个侧面。" + ST,
    "geometry", objs=["workstations", "tower"], note="四块隔板是并列对象，合为一条；“四块隔板两两错开、把地面中部分成四块”由 C1、C2 推出，不另立。4.1 的“隔板左端靠着方柱”是同一事实。"),
  g("C3", "每个工位桌子的左端顶着下一个工位隔板的背面：工位四顶着工位二，工位二顶着工位一，工位一顶着工位三，工位三顶着工位四", "arrangement.desk_panel",
    "每个工位桌子的左端顶着下一个工位隔板的背面：纸巾盒工位（四）的桌子左端顶着它左边工位（二）的隔板背面，便签工位（三）的桌子左端顶着纸巾盒工位隔板的背面，其余依此类推。" + SIDE + "顶的是隔板正面、顶的是右端、或便签工位与纸巾盒工位的位置关系不对的，不满足，按出错的工位数在档内取值。" + VIS,
    "geometry", objs=["workstations"], note="四个关系是并列对象，合为一条；它同时决定风车的转向和带小物件的两个工位的位置。4.1 的“桌子左端顶着相邻工位隔板的背面”是同一事实。"),
]),
req("SR-5.2", "static", "工位一、工位三的椅垫", "workstations.mats_hidden", [
  g("C1", "桌面、键盘、抽屉柜、椅垫都被隔板挡住……键盘和椅垫几乎看不见", "mats.hidden",
    "工位一（隔着方柱与纸巾盒工位相对、离观者最远）和工位三（便签工位）的椅垫基本看不见：工位一的椅垫完全被挡住，工位三的椅垫至多露出很小的一角（不到椅垫的十分之一）。两个工位一并判，任一工位的椅垫明显露出的，不满足，按出错的工位数在档内取值。",
    "visual", objs=["workstation1", "workstation3"], refs=["5.2.2", "5.4.2"],
    note="用户 2026-12-22 要求把椅垫露出程度的差别写回 input 并设详细条件（最终 input 5.2）。两个工位的要求都是“基本看不见”，合为一条。"),
]),
req("SR-5.3", "static", "工位二的椅垫", "workstation2.mat", [
  g("C1", "隔板下沿与地面之间的空隙里露出一小部分椅垫", "workstation2.mat.where",
    "工位二（纸巾盒工位左边、背对观者的工位）的椅垫是从隔板下沿与地面之间的空隙里露出来的（露出的部分在隔板下沿下方的地面上）。从隔板上方、侧面或别处露出的，或完全看不见的，不满足。",
    "visual", objs=["workstation2"], refs=["5.3.2"]),
  g("C2", "隔板下沿与地面之间的空隙里露出一小部分椅垫", "workstation2.mat.amount",
    "工位二的椅垫只露出一小部分，大部分被隔板挡住（露出的面积明显不到椅垫的一半）。整块或大半块露出的，不满足。",
    "visual", objs=["workstation2"], refs=["5.3.2"], note="与 C1 分开：位置对但露出过多、或露出量对但从别处露出，都能单独出错。"),
]),
req("SR-5.4", "static", "便签", "workstation3.note", [
  g("C1", "贴在隔板朝桌子一面的上部、从右端算起约三分之一处", "note.position",
    "工位三（便签工位）隔板朝桌子一面的上部、从右端算起约三分之一处贴着一张便签。" + SIDE + "没有便签、贴在隔板背面、下部或左侧的，不满足。" + VIS,
    objs=["workstation3"], note="“画面里在工位三显示器的正上方”由透视推出，不另立。"),
  g("C2", "竖长的小长方形", "note.shape", "便签是竖长的小长方形（高大于宽）。横长或正方形的不满足。" + VIS, objs=["workstation3"]),
  g("C3", "高约为隔板高度的七分之一", "note.size",
    "便签高约为隔板高度的七分之一。明显更大（超过三分之一）或小得看不出的，不满足。" + VIS, "geometry", objs=["workstation3"]),
  g("C4", "白色", "note.color", "便签是白色。" + VIS, "computed_color", objs=["workstation3"]),
  g("C5", "上部有一个暗红色小圆点", "note.dot", "便签上部有一个小圆点。" + VIS, objs=["workstation3"]),
  g("C6", "暗红色小圆点", "note.dot_color", "小圆点是暗红色。" + VIS, "computed_color", objs=["workstation3"]),
  g("C7", "下面有约四道黑色细横线", "note.lines",
    "圆点下面有约四道细横线（三到六道都算）。没有横线或横线在圆点上方的，不满足。" + VIS, objs=["workstation3"]),
  g("C8", "黑色细横线", "note.lines_color", "横线是黑色。" + VIS, "computed_color", objs=["workstation3"]),
]),
req("SR-5.5", "static", "纸巾盒", "workstation4.tissue", [
  g("C1", "放在桌面右端、大致在抽屉柜正上方，前后在桌面中部偏后", "tissue.position",
    "工位四（纸巾盒工位）的桌面右端、大致在抽屉柜正上方放着一个纸巾盒，前后在桌面中部偏后。" + SIDE + "没有纸巾盒、在桌面左端、贴着前沿的，不满足。" + VIS,
    objs=["workstation4"]),
  g("C2", "斜放，转过约 20 度", "tissue.rotation",
    "纸巾盒斜放着，边不跟桌边平行。与桌边平行的不满足。" + VIS, objs=["workstation4"]),
  g("C3", "长约为桌面长度的五分之一", "tissue.size",
    "纸巾盒长约为桌面长度的五分之一。明显更大（超过三分之一）或更小（不到十分之一）的，不满足。" + VIS, "geometry", objs=["workstation4"]),
  g("C4", "长方体", "tissue.shape", "纸巾盒是长方体。" + VIS, objs=["workstation4"]),
  g("C5", "浅蓝色", "tissue.color", "纸巾盒是浅蓝色。" + VIS, "computed_color", objs=["workstation4"]),
  g("C6", "顶面中间有一个椭圆形开口", "tissue.opening",
    "纸巾盒顶面中间有一个椭圆形开口。没有开口、不是椭圆或不在中间的，不满足。" + VIS, objs=["workstation4"]),
  g("C7", "开口里是白色", "tissue.opening_color", "开口里是白色。" + VIS, "computed_color", objs=["workstation4"]),
  g("C8", "有一道深色细缝", "tissue.slit", "开口里有一道深色细缝。" + VIS, objs=["workstation4"]),
  g("C9", "露出一小片白色纸巾", "tissue.sheet", "开口里露出一小片白色纸巾。" + VIS, objs=["workstation4"], note="纸巾很小，可能难判。"),
  g("C10", "桌子前方地上的椅垫", "workstation4.mat.visible",
    "工位四（纸巾盒工位）的椅垫整块露在桌子前方的地上，轮廓完整，没有被桌子、抽屉柜或其他工位挡住。只露出一部分或看不见的，不满足。",
    "visual", objs=["workstation4"], refs=["5.5.2"], note="用户 2026-12-22 要求写回椅垫露出程度（最终 input 5.2）。"),
]),
]

D = [
req("DR-M1", "dynamic", "静止", "page", [
  g("C1", "没有交互，画面一直静止。", "page.static",
    "页面加载后静置 2 秒，前后两张截图相同：没有动画、旋转或任何变化。", "visual", "program+judge", fields=M, objs=["page"], state="idle"),
]),
]

modules = [
  {"id": "M1", "name": "页面整体（背景、组成、位置、视角、光照）与静止", "cap": 0.5, "requirements": ["SR-1.1", "SR-1.2", "SR-1.3", "SR-1.4", "SR-1.5", "DR-M1"]},
  {"id": "M2", "name": "地面", "cap": 0.5, "requirements": ["SR-2.1", "SR-2.2"]},
  {"id": "M3", "name": "中央方柱", "cap": 0.5, "requirements": ["SR-3.1", "SR-3.3", "SR-3.4"]},
  {"id": "M4", "name": "工位（共同构造、排列与独有小物件）", "cap": 8.5, "requirements": ["SR-4.1", "SR-4.2", "SR-4.3", "SR-4.4", "SR-4.5", "SR-4.6", "SR-4.7", "SR-4.8", "SR-4.8.4", "SR-4.8.5", "SR-4.8.6", "SR-4.8.7", "SR-5.1", "SR-5.2", "SR-5.3", "SR-5.4", "SR-5.5"]},
]


# ---- step 4 (user 2026-12-22 08:14Z "按方案修改"): drop conditions for what the GT does not show and one derived condition ----
DROPPED = {"SR-2.2.C2": "地面斜向细纹在 GT 里看不出（去掉后像素差最大 9/255），input 和规则同步删去",
           "SR-4.6.C4": "抽屉柜离地高度由 SR-4.6.C1（挂在桌面下）和柜高约为桌高一半必然带来",
           "SR-4.8.6.C6": "显示器背面在 GT 里只露出几像素的边，input 和规则同步删去",
           "SR-4.8.6.C7": "显示器背面格栅在 GT 里看不见，input 和规则同步删去"}
for r in S + D:
    r["mandatory_evidence"] = [e for e in r["mandatory_evidence"] if f'{r["id"]}.{e["id"]}' not in DROPPED]

# ---- renumber the requirements that lost a condition, and attach input_full_refs ----
RENUM = {}
for r in S + D:
    if r["id"] in ("SR-4.5", "SR-4.8.7", "SR-4.6", "SR-4.8.6"):
        for k, e in enumerate(r["mandatory_evidence"], 1):
            new = f"C{k}"
            if e["id"] != new:
                RENUM[f'{r["id"]}.{e["id"]}'] = f'{r["id"]}.{new}'
                e["id"] = new
for r in S + D:
    default = ["motion_constraints"] if r["id"].startswith("DR") else [r["id"].split("-", 1)[1]]
    for e in r["mandatory_evidence"]:
        e["input_full_refs"] = e.pop("_refs", default)

# ---- step 4: sources move from input_full.json to the final input.json ----
from final_sources import FINAL, NAMES
FIN = json.loads((REPO / 'cases/case-243-T1/input.json').read_text())
PARAS = {f"F{i}": t for i, t in enumerate(FIN["functional_requirements"].split("\n\n"), 1)}
PARAS["M1"] = FIN["motion_constraints"]
missing = []
for r in S + D:
    for e in r["mandatory_evidence"]:
        key = f'{r["id"]}.{e["id"]}'
        if key not in FINAL:
            missing.append(key); continue
        quote, ref, basis = FINAL[key]
        refs = ref if isinstance(ref, list) else [ref]
        for part in quote.split("……"):
            if not any(part in PARAS[x] for x in refs):
                raise SystemExit(f"final quote not in {refs}: {key} {part}")
        e["source_quote"] = quote
        e["source_refs"] = refs
        e["source_basis"] = "明确写出" if basis is None else f"推断：由“{quote}”推出，{basis}"
        if refs == ["M1"]:
            e["source_fields"] = ["motion_constraints"]
        for k in ("check", "note"):
            if k in e:
                for old, new in NAMES:
                    e[k] = e[k].replace(old, new)
    for old, new in NAMES:
        r["description"] = r["description"].replace(old, new)
if missing:
    raise SystemExit("no final source for: " + " ".join(missing))

N4 = sum(len(r["mandatory_evidence"]) for r in S if r["id"].startswith("SR-4."))

MERGES = [
  f"四个工位相同的构造（第 4 部分）每个事实只写一条，四个工位一起判，任一看得见的工位不满足即不满足，按出错的工位数在档内取值；第 4 部分的 {N4} 条条件都按此合并，而不是乘以 4。",
  "SR-1.2.C1：地面、方柱、四个工位的存在合为一条。",
  "SR-4.1.C1：隔板、桌面、抽屉柜、电脑、键盘、椅垫六种部件的“存在和数量”合为一条（4.3.1–4.8.1）。",
  "SR-4.1.C2：桌面、隔板、抽屉柜、键盘、显示器外壳、纸巾盒的“棱角分明，没有圆角”合为一条（同一要求、同属工位模块）。",
  "SR-4.8.5.C1/C4：左右两根立柱、两个旋钮各合为一条。",
  "SR-4.8.6.C6：外壳左右两个侧面的横向细缝合为一条（第四步按 GT 把“竖向”改正为“前后方向的横向”）。",
  "SR-4.8.7.C8：前面板上两个小圆点合为一条。",
  "SR-5.2.C1：对面工位、便签工位的椅垫“基本看不见”合为一条（要求相同）。",
  "SR-5.1.C2/C3：四块隔板与方柱的关系、四个“桌子左端顶下一个工位隔板背面”的关系各合为一条。",
  "同一事实只写一条（另一处在 note 里写“由某条判定”）：桌面长度=隔板长度（4.3.3/4.4.3 → SR-4.3.C3）；方柱顶端与隔板顶端（3.1/4.4.2 → SR-3.1.C6）；桌面贴隔板与隔板在工位后边（4.3.2/4.4.2 → SR-4.3.C1）；方柱白色（3.1/3.2/3.4 → SR-3.1.C7）；外壳白色（4.8.6/4.8.6.2/4.8.6.3 → SR-4.8.6.C4）；键盘灰蓝底色与键缝（4.7.5/4.7.6 → SR-4.7.C7）；抽屉柜“向后几乎伸到隔板”与“深度与桌面相同” → SR-4.6.C3；观者方向（1.4/5.5.1 → SR-1.4.C3）；“顶面最亮、侧面略暗”（1.5/3.2/4.6.5 → SR-1.5.C1）；隔板左端靠方柱、桌子左端顶相邻隔板（4.1/5.1 → SR-5.1.C2/C3）。",
  "由另一条必然带来的结果不单设条件：“屏幕偏左”由“右边框很宽、其余三边窄”（SR-4.8.7.C3）带来，原 SR-4.8.7.C5 已删（用户 2026-12-22 同意）。",
]

NOT_MERGED = [
  "左手工位与纸巾盒工位的椅垫露出（SR-5.3、SR-5.5.C10）：要求不同（一小块从空隙露出 / 整块露出），不合并。",
  "方柱没有圆角（SR-3.1.C8）与工位部件没有圆角（SR-4.1.C2）：要求相同，但分属方柱和工位两个模块，不合并。",
  "隔板顶面白色（SR-4.4.C8）与两端窄面浅灰（SR-4.4.C9）、桌面顶面近白（SR-4.3.C7）与前沿偏灰（SR-4.3.C8）：同一部件的不同面、颜色不同，不合并。",
  "便签圆点暗红（SR-5.4.C6）与横线黑色（SR-5.4.C8）：不同对象、颜色不同，不合并。",
  "旋钮的形状与颜色（SR-4.8.5.C6/C7）分开；轨迹球的“黑色圆形”合为一条（SR-4.7.C12，第二步审核稿已说明）。",
  "四个工位各自的独有物件（便签、纸巾盒）：对象不同，不合并。",
]

OPEN = [
  "第四步改动待用户确认后冻结（冻结由用户做）。",
]

STEP4 = [
  "GT 与 input：显示器侧面细缝改正为前后方向的横缝（input 第 11 段、input_full 4.8.6.2、SR-4.8.6.C6）；方柱竖条只写看得见的朝左手工位那面一条（第 5 段、SR-3.4.C3）；删去 GT 里看不见的显示器背面与格栅（原 SR-4.8.6.C6、C7）和看不出的地面斜向细纹（原 SR-2.2.C2）。",
  "放宽到最终 input 的大致说法：SR-3.3.C2、C3，SR-3.4.C4，SR-4.3.C5，SR-4.4.C4，SR-4.5.C3，SR-4.6.C4（原 C5），SR-4.7.C2，SR-4.8.5.C2，SR-4.8.6.C5，SR-5.5.C2。",
  "删去由其他条件推出的原 SR-4.6.C4（抽屉柜离地高度）；SR-4.6 原 C5–C12 改为 C4–C11，SR-4.8.6 原 C8–C12 改为 C6–C10。",
  "SR-1.1.C2 按“没有明说的排除项从宽判”改写；SR-2.1.C2 来源记为推断。",
  "每条条件的来源改为最终 input.json：source_quote 为最终 input 原文，source_refs 为段落（F1–F14、M1），source_basis 为“明确写出”或“推断：由……推出”；input_full_refs 保留。",
]

UNUSED = [
  "1.1“页面铺满视口”：并入 SR-1.1.C1。",
  "2.2“两条与地面边平行、在中心十字交叉的宽而柔和的暗带，大部分被工位挡住”：露出部分的样子写成 SR-2.2.C1，十字形本身看不出，不单独判。",
  "3.1“看得到顶面和朝向观者的两个侧面……只在工位四桌面下方露出一段”：由视角和摆放推出，不另立。",
  "3.2 顶面“白色，比侧面亮”：分别由 SR-3.1.C7、SR-1.5.C1 判定。",
  "4.6.5 抽屉柜“侧面略暗”：由 SR-1.5.C1 判定。",
  "4.8.6.2“左右侧面：白色”、4.8.6.3“顶面：白色”：由 SR-4.8.6.C4 判定。",
  "4.8.7“浅蓝色屏幕偏左”：由 SR-4.8.7.C3 必然带来，不单设。",
  "5.1“四块隔板在方柱四周两两错开，把地面中部分成四块”：由 SR-5.1.C1、C2 推出。",
  "5.2–5.5 各工位的“位置与朝向”“能看到的部分”：由 SR-1.4.C3、SR-5.1 和第 4 部分推出，不另立；其中椅垫露出多少按用户 2026-12-22 要求单设 SR-5.2、SR-5.3、SR-5.5.C10。",
  "5.4.3“画面里在工位三显示器的正上方”：由透视推出。",
  "第四步删去（用户 2026-12-22 08:14Z 同意）：地面斜向细纹（原 SR-2.2.C2，GT 里看不出）；显示器背面浅灰白与竖条格栅（原 SR-4.8.6.C6、C7，GT 里看不见）；抽屉柜离地约为柜高八成（原 SR-4.6.C4，由 SR-4.6.C1 和柜高推出，input 第 9 段仍保留描述）。",
  "已从 input_full 删去、条件随之删除：4.5.2“靠桌子的一小部分伸到桌子底下”（用户判为错误描述，原 SR-4.5.C3）；4.1“隔板右端向外伸到地面中部方块的边上”（画面里看不出，第二步本无条件）。",
]

rc = build(
  "case-243-T1", "T1", S, D, modules,
  "用户 2026-12-22 定：页面整体 0.5、地面 0.5、方柱 0.5、工位 8.5（工位的共同构造与排列、小物件合为一个模块）。",
  input_note="条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效）。",
  input_file="input.json",
  source_policy={
    "requirements": "最终 input.json（条件最初由 input_full.json 逐条写出）；每个能独立失败的事实一条，不加常识条件。forbidden 为空，没有门禁 G5.n；“画面一直是静止的”写成 DR-M1。",
    "gt": "ground_truth.html 只用于第四步自测，不作要求来源。",
    "model_outputs": "草稿阶段，尚无本案模型输出。"},
  render_baseline={"status": "DRAFT", "states": ["default", "idle"], "viewports": {"desktop": [1280, 800], "narrow": [1000, 800]},
    "browser_args": ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"], "device_scale_factor": 1,
    "note": "默认浏览器参数下云端截图的隔板有缺块，用上面的软件渲染参数后与代码几何一致（与 238–242 相同）。"},
  member_policy={
    "workstations": "四个工位按最终 input 第 3 段命名：纸巾盒工位 = 桌上有纸巾盒、离观者最近；左手工位 = 纸巾盒工位左手边（纸巾盒工位桌子左端顶着它的隔板背面）；对面工位 = 隔着方柱与纸巾盒工位斜对；便签工位 = 隔板上贴着便签。input_full 里依次叫工位四、工位二、工位一、工位三。",
    "left_right": "工位的左右、前后以坐在桌前、面对电脑的人为准：方柱在桌子左端，前方是坐人的一侧。",
    "workstation_parts": "按位置和外形识别部件，不依赖 DOM 结构或类名。"},
  granularity_policy={
    "facts": "一个能独立失败的事实一条：存在与位置、相对大小、形状、颜色、状态分开；由另一条必然带来的结果不单设。",
    "members": "同一检查作用在并列对象上合为一条（四个工位、两根立柱、两个旋钮、两个圆点、四块隔板、六种部件的直角），只判一次、定一档，出错数量只决定档内扣分；要求不同或分属不同模块的不合并。",
    "same_fact": "同一事实在 input 里出现多次的只写一条，其余在 note 里写由哪条判定；由其他条件推出的句子不另立（见 review 的“未写成条件的句子”）。",
    "numbering": "Requirement 编号沿用 input_full 的层级编号（SR-4.8.7 = input_full 4.8.7）；每条条件的 source_refs 写最终 input 的段落，input_full_refs 写对应的 input_full 条目。"},
  measure_policy={
    "qualitative_words": "“约”“略”“很”只按明显偏离判不满足；色名只判色系。",
    "visibility": "被挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"},
  prerequisites=[
    {"upstream": "SR-4.1.C1", "downstream": ["SR-4.3.C1", "SR-4.6.C1", "SR-4.7.C1", "SR-4.8.C1", "SR-4.5.C1"], "when": "确认某工位缺对应部件时，只阻断涉及该部件的条件。"},
    {"upstream": "SR-5.4.C1", "downstream": ["SR-5.4.C2", "SR-5.4.C3", "SR-5.4.C4", "SR-5.4.C5", "SR-5.4.C6", "SR-5.4.C7", "SR-5.4.C8"], "when": "确认没有便签时，便签的形状、大小、颜色与细节无法成立。"},
    {"upstream": "SR-5.5.C1", "downstream": ["SR-5.5.C2", "SR-5.5.C3", "SR-5.5.C4", "SR-5.5.C5", "SR-5.5.C6", "SR-5.5.C7", "SR-5.5.C8", "SR-5.5.C9"], "when": "确认没有纸巾盒时，纸巾盒的其余条件无法成立。"},
    {"upstream": "SR-4.8.5.C4", "downstream": ["SR-4.8.5.C5", "SR-4.8.5.C6", "SR-4.8.5.C7", "SR-4.8.5.C8"], "when": "确认没有旋钮时，旋钮的大小、形状、颜色无法成立。"},
  ],
  merge_notes=MERGES,
  open_points=OPEN,
  revision="manual_v1", rule_status="FROZEN_BY_USER_INSTRUCTION", input_status="input_approved",
  freeze={"status": "FROZEN_BY_USER_INSTRUCTION", "date": "2026-12-22",
          "user_words": "好的，可以继续进行完整的自动化评测流程。注意：1. GT自测花费不得超过1块。超过的部分你亲自作为Judge进行评测。2. 注意之前商讨过的提示词冗余问题",
          "before_outputs": True,
          "note": "用户 08:26Z 确认第四步并要求继续完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude（Agent）逐条判定（用户原话）。"},
  revision_history=[{"revision": "pre-dec054 manual_v1", "date": "2026-12-08", "note": "按旧 input.json 写的草稿，已归档到 versions/pre-dec054/rules_drafts/manual_v1/，本版不参考。"},
                    {"revision": "manual_v1", "date": "2026-12-22", "note": "案例构建流程第二步：依据 input_full.json 写成（用户 07:13Z 通过：“其他没什么问题，继续第三步可以”）；之后按用户要求加椅垫露出 4 条，按前三步审核删 2 条、加没有圆角 2 条、补 input_full_refs。第四步（用户 08:14Z“按方案修改”）：改正 2 条、删 4 条、放宽 11 条，来源改到最终 input.json，共 150 条。"}],
  cap_status="用户 2026-12-22 定",
  review_intro="2026-12-22，duet 按案例构建流程（DEC-054）第二步起草（依据 input_full.json），第四步一致性检查后来源改为最终 input.json。用户 2026-12-22 08:26Z 要求继续完整评测，按原话冻结（生成之前）。",
  review_date="2026-12-22",
  draft_checked=["source quotes are exact substrings of the final input.json (paragraph refs F1–F14, M1)", "step-4 consistency review against GT renders (SwiftShader, 1280×800)", "one condition per independently failing fact",
                 "parallel-object merging", "same fact written once", "module caps sum to 10", "check_rules.py structural check (against input.json)"],
  draft_not_performed=["GT self-test", "Judge run", "API calls", "model generation or scoring", "user acceptance"],
)

# ---- review.md: module counts, not-merged list, hard-to-judge list, sentences without conditions ----
rv = REPO / 'cases/case-243-T1/rules_drafts/manual_v1/review.md'
text = rv.read_text()
byid = {r["id"]: r for r in S + D}
counts = ["## 各模块条件数", "", "| 模块 | 上限 | 条件数 |", "|---|---:|---:|"]
for m in modules:
    counts.append(f"| {m['id']} {m['name']} | {m['cap']:g} | {sum(len(byid[x]['mandatory_evidence']) for x in m['requirements'])} |")
hard = [f"{r['id']}.{e['id']}（{e['target']}）" for r in S + D for e in r["mandatory_evidence"]
        if any(w in e.get("note", "") for w in ("难判", "判不了"))]
extra = "\n".join(counts) + "\n\n## 看似并列但没有合并\n\n" + "\n".join(f"- {t}" for t in NOT_MERGED) + \
        "\n\n## 较难判定\n\n" + "、".join(hard) + "。第四步对 GT 自测时若判不了，按流程在 GT 和规则中同步处理。\n\n"
extra = "## 第四步一致性检查的改动\n\n" + "\n".join(f"- {t}" for t in STEP4) + "\n\n" + extra
text = text.replace("## 并列条件的合并", extra + "## 并列条件的合并", 1)
sec = "## 未写成条件的句子\n\n" + "\n".join(f"- {t}" for t in UNUSED) + "\n\n"
text = text.replace("## 完整采分点", sec + "## 完整采分点", 1)
rv.write_text(text)
print("renumbered:", RENUM)
sys.exit(rc)
