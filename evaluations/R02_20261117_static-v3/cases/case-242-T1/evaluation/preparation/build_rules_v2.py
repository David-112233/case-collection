"""Builds cases/case-242-T1/rules_drafts/manual_v2/ (2026-12-22, frozen on the user's words; see common_v2.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build
from common_v2 import COMMON, INTRO

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
BOTH = ["desktop", "small"]

S = [
req("SR-01", "static", "房间大小与视角", "room", [
  ev("C1", F, "页面是一间占满视口的空房间", "room.fill",
     "在 1280×800 和 1000×700 两个视口下，房间前端（左右墙、天花板、地板靠近观者的边缘）都贴着视口四边：房间占满整个视口，四周不露出房间以外的空白或背景，也没有被裁掉一大块。按固定像素尺寸画、换视口后不再贴边的，不满足。",
     "geometry", "judge", viewport=BOTH, objs=["room"]),
  ev("C2", L, "从房间前端中央往里看，带一点透视，墙、天花板和地板都向后墙收拢", "room.view",
     "画面是站在房间前端正中、正面望进房间的单点透视：左墙在左、右墙在右、天花板在上、地板在下，四个面都从视口边缘向画面中央的后墙收拢，近大远小。看到的是房间外部、斜着看、没有透视（四个面画成平面色块）、或收拢点明显不在画面中央的，不满足。",
     "visual", "judge", objs=["room"]),
  ev("C3", L, "后墙在视口正中，宽高大约是视口的一半", "room.back_wall",
     "在 1280×800 和 1000×700 两个视口下，后墙都是一个矩形，中心与视口中心基本重合，宽和高各约为视口的一半。明显偏离中央、明显大于或小于一半（如只有四分之一、或接近整个视口）、或换视口后比例明显改变的，不满足，按出错的项数在档内取值。" + VIS,
     "geometry", "judge", viewport=BOTH, objs=["room"]),
]),
req("SR-02", "static", "墙面、天花板与地板", "surfaces", [
  ev("C1", F, "由左墙、右墙、后墙、天花板和地板组成", "surfaces.faces",
     "房间有五个面：左墙、右墙、后墙、天花板和地板，彼此在墙角处相接，围成一个盒子。任一面缺失或明显没有接上的，不满足，按出错的面数在档内取值。" + VIS,
     "visual", "judge", objs=["room"]),
  ev("C2", L, "墙面为灰蓝色", "surfaces.wall_color",
     "左、右、后三面墙的主色都是灰蓝色（偏蓝的灰，饱和度低）。纯灰、白色、鲜艳的蓝或其他色相的，不满足，按出错的墙数在档内取值。",
     "computed_color", "judge", objs=["room"]),
  ev("C3", L, "中间亮、四周暗", "surfaces.wall_shading",
     "三面墙都不是均匀平涂：每面墙中间较亮、靠近四周边缘较暗，墙角处是逐渐变暗的过渡。墙面完全均匀、亮暗方向相反（中间暗四周亮）、或墙角是生硬分界没有过渡的，不满足，按出错的墙数在档内取值。" + VIS,
     "visual", "judge", objs=["room"], note="墙角渐暗由“四周暗”推出。"),
  ev("C4", L, "天花板为比墙面浅一点的灰色", "surfaces.ceiling",
     "天花板是灰色，比墙面略浅。比墙面更深、与墙面一样的灰蓝、明显偏白或带其他色相的，不满足。" + VIS,
     "computed_color", "judge", objs=["room"]),
  ev("C5", L, "地板为深棕色木地板", "surfaces.floor",
     "地板主色是深棕色的木色。浅色、灰色、红色或其他色相的不满足。",
     "computed_color", "judge", objs=["room"]),
  ev("C6", L, "木条顺着纵深方向铺，条缝向后墙汇聚", "surfaces.planks",
     "地板上看得出一条条木条：木条顺着纵深方向（从观者向后墙）铺，条缝随透视向后墙收拢汇聚。看不出木条、木条横向排列、或条缝互相平行不向后墙汇聚的，不满足。",
     "visual", "judge", objs=["room"]),
]),
req("SR-03", "static", "踢脚线", "baseboard", [
  ev("C1", F, "三面墙脚有踢脚线", "baseboard.place",
     "左、右、后三面墙的底部都有一条踢脚线：贴着墙脚走的一条窄条，看得出一点厚度（上沿有窄的顶面或明暗分界，像真实踢脚线）。任一面墙缺踢脚线、不贴墙脚、很宽、或完全看不出厚度的，不满足，按出错的墙数在档内取值。" + VIS,
     "visual", "judge", objs=["room"], note="窄、有厚度由真实踢脚线推出。"),
  ev("C2", L, "踢脚线比墙面浅一些", "baseboard.color",
     "踢脚线比所在的墙面浅一些。比墙面深、与墙面一样或带明显色相的，不满足，按出错的墙数在档内取值。" + VIS,
     "computed_color", "judge", objs=["room"]),
]),
req("SR-04", "static", "窗洞与窗框", "window", [
  ev("C1", L, "窗洞在左墙纵深的中段、偏上", "window.position",
     "左墙上有一个窗洞，位于左墙纵深方向的中段（不贴近观者一端，也不贴近后墙），高度上偏上（窗洞中心高于墙的半高）。没有窗洞、窗洞在其他墙上、明显靠前或靠后、或在墙的下半部的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["window"]),
  ev("C2", L, "宽约占左墙纵深的一半，高约占墙高的六成", "window.size",
     "窗洞沿纵深方向的宽度约为左墙纵深的一半，高度约为墙高的六成。宽或高明显偏离（如只有墙的四分之一，或几乎占满整面墙）的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["window"]),
  ev("C3", L, "窗洞上下能看到墙的厚度", "window.reveal",
     "窗洞凹进墙里：窗洞上沿和下沿（窗台）能看到墙的厚度形成的侧面，侧面迎着窗外的光，颜色比墙面浅。看不出墙的厚度、窗洞像贴在墙上的平面、或侧面比墙面还暗的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["window"], note="侧面颜色浅由窗外白光推出；manual_v1 的“浅灰色”改为“比墙面浅”。"),
  ev("C4", [F, L], "装着被一根竖梃分成左右两格的窗框", "window.frame",
     "窗洞里装着浅灰色的窗框，中间一根竖梃把窗分成左右两格；窗框装在洞口靠外的一侧（离观者更远的一面），所以窗洞上下的墙厚侧面露在窗框前面。缺窗框、缺竖梃、分格不是左右两格、窗框贴在墙内表面挡住墙厚侧面、颜色明显不是浅灰的，不满足，按出错的项数在档内取值。窗框被视口边缘或墙体挡住的部分不计。" + VIS,
     "visual", "judge", objs=["window"], note="浅灰来自 layout；装在靠外一侧由“窗洞上下能看到墙的厚度”推出。"),
  ev("C5", L, "窗外是一片白光", "window.light",
     "透过窗洞看到的窗外是一片白色（或几乎白色）的亮光，看不到其他景物。窗外是墙面色、深色、彩色或画了景物的，不满足。" + VIS,
     "visual", "judge", objs=["window"]),
]),
req("SR-05", "static", "吊扇的组成、位置与大小", "fan", [
  ev("C1", F, "天花板上吊着一台吊扇，自上而下为吸顶圆盘、细吊杆、几层圆盘叠成的电机和三片扇叶", "fan.parts",
     "天花板下吊着一台吊扇，自上而下依次是：贴在天花板上的吸顶圆盘、一根细长的吊杆、电机，以及围在电机周围的扇叶。缺任一部分、顺序不对、吊杆很粗很短、或吸顶圆盘没有贴着天花板的，不满足，按出错的部分数在档内取值。电机形状由 C2 判，扇叶数量与分布由 C3 判。" + VIS,
     "visual", "judge", objs=["fan"]),
  ev("C2", F, "几层圆盘叠成的电机", "fan.motor",
     "电机由几层圆盘上下叠成，整体呈柱状，看得出层次。电机是单个球体、方块、单片圆盘或看不出分层的，不满足。" + VIS,
     "visual", "judge", objs=["fan"]),
  ev("C3", L, "三片扇叶均匀分布", "fan.blades",
     "电机周围有三片扇叶，像长叶片（细长、明显长于宽），每片一端连在电机上、向外伸展，三片在水平面内均匀分布（彼此约 120°）。扇叶不是三片、不是长叶片形、没有连在电机上、或明显不均匀（如挤在一侧）的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["fan"], note="长叶片形是吊扇常识。"),
  ev("C4", L, "吊扇在天花板左右居中、纵深中部", "fan.position",
     "吊扇挂在天花板的左右中线上（不偏向左墙或右墙），纵深方向在房间中部（不贴近观者一端，也不贴近后墙）。明显偏左、偏右、靠前或靠后的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["fan"]),
  ev("C5", L, "整体较小", "fan.size",
     "吊扇整体较小：扇叶伸展的范围只占天花板宽度的一小部分，不接近两侧墙面，也不遮住后墙的大部分。只按明显过大判不满足。" + VIS,
     "visual", "judge", objs=["fan"]),
]),
req("SR-06", "static", "吊扇外观", "fan.look", [
  ev("C1", L, "吸顶圆盘、吊杆和电机为银灰色金属", "fan.metal",
     "吸顶圆盘、吊杆和电机都是银灰色，看得出金属光泽（有亮暗高光变化，不是单一平涂）。任一成员是黑色、白色、木色或其他彩色，或完全是无光泽的平涂灰，即不满足，按出错的成员数在档内取值。" + VIS,
     "visual", "judge", objs=["fan"]),
  ev("C2", L, "扇叶为木棕色", "fan.blade_color",
     "三片扇叶都是木棕色。灰色、银色、白色或其他色相的不满足，按出错的扇叶数在档内取值。" + VIS,
     "computed_color", "judge", objs=["fan"]),
  ev("C3", L, "略微倾斜，彼此前后遮叠", "fan.overlap",
     "扇叶略微倾斜（不是完全水平的平板），在画面上与电机、扇叶彼此之间有前后遮挡：近处的扇叶挡住电机或另一片扇叶的一部分，或被它们挡住。扇叶完全水平平铺、彼此毫无遮挡像平面图、或遮挡关系明显错乱的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["fan"]),
  ev("C4", L, "吊扇在天花板上有一片淡淡的影子，偏向右侧", "fan.shadow",
     "天花板上有一片吊扇的影子，颜色淡、边缘柔和，偏向吊扇右侧。没有影子、影子很深很硬、或偏向其他方向的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["fan"]),
]),
]

D = [
req("DR-01", "dynamic", "静态呈现", "page", [
  ev("C1", B, "静态呈现", "page.static",
     "页面加载 1 秒后静置 2 秒，前后截图相同：吊扇不转动，扇叶位置和明暗不变，画面里没有任何持续或循环的动画。",
     "visual", "judge", state="idle", objs=["page"]),
]),
]

modules = [
  {"id": "M1", "name": "页面、视角与静态", "cap": 1.5, "requirements": ["SR-01", "DR-01"]},
  {"id": "M2", "name": "房间各面与踢脚线", "cap": 2.5, "requirements": ["SR-02", "SR-03"]},
  {"id": "M3", "name": "窗洞与窗框", "cap": 2, "requirements": ["SR-04"]},
  {"id": "M4", "name": "吊扇（组成、位置与外观）", "cap": 4, "requirements": ["SR-05", "SR-06"]},
]

rc = build(
  "case-242-T1", "T1", S, D, modules,
  "duet 2026-12-08 提议：页面、视角与静态 1.5，房间各面与踢脚线 2.5，窗洞与窗框 2，吊扇 4。",
  input_note="input v3（2026-12-08 duet 按精简版 input-creator 改写），用户 2026-12-22 通过。",
  source_policy={
    "requirements": "input.json v3，加上常识（每处在 note 里写明）。forbidden 为空。",
    "gt": "GT 只用于自测，不作要求来源。GT 在云端无 GPU 浏览器里渲染有白色缺口（README），自测时按此说明。",
    "model_outputs": "Frozen before any model output of this case was read."},
  render_baseline={"status": "FROZEN", "states": ["default", "idle"], "viewports": {"desktop": [1280, 800], "small": [1000, 700]},
    "note": "small 只用于 SR-01.C1、C3。DR-01 静置 2 秒对比。",
    "resources": "外部资源加载失败影响判定的记 UNRESOLVED；无 GPU 渲染造成的缺口在判定时说明。"},
  member_policy={
    "room": "房间指左墙、右墙、后墙、天花板、地板五个面及踢脚线，按画面位置识别。",
    "window": "窗指左墙上的窗洞、墙厚侧面、窗框与窗外亮光。",
    "fan": "吊扇指吸顶圆盘、吊杆、电机与三片扇叶；影子由 SR-06.C4 判。"},
  granularity_policy={
    "members": "同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "位置、大小、颜色分开。",
    "same_fact": "功能与布局对同一部件各说一次的合为一条。"},
  measure_policy={
    "judge": "本轮由 Claude 看截图、读 DOM 计算样式与几何逐条判定（用户 2026-12-22 指示，不调用 Judge API）。",
    "qualitative_words": "“一半”“六成”“中段”“偏上”“较小”“淡淡”只按明显偏离判不满足；色名只判色系。",
    "visibility": "被其他部件挡住、看不清的成员按看得见的部分判。"},
  prerequisites=[
    {"upstream": "SR-02.C1", "downstream": ["SR-01.C3", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-02.C5", "SR-02.C6", "SR-03.*"], "when": "确认缺某个面时，只阻断涉及该面的条件。"},
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5"], "when": "确认左墙没有窗洞时，窗洞的大小、侧面、窗框与窗外条件无法成立。"},
    {"upstream": "SR-05.C1", "downstream": ["SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-05.C5", "SR-06.*"], "when": "确认没有吊扇时，吊扇条件无法成立；只缺某个部分时只阻断涉及该部分的条件。"},
  ],
  merge_notes=[
    "manual_v1 → v2：删 SR-01.C1（没有文字或其他元素，废话）；SR-04.C3 的“浅灰色侧面”改为“比墙面浅”（迎光推出）；SR-04.C4 改为 input v3 的“竖梃分两格”，补 v3 新写的窗框浅灰，“装在外侧”注明由墙厚可见推出。",
    "引文全部换成 input v3 原文；吊扇位置只在 SR-05.C4 判。",
  ],
  review_intro=INTRO,
  **COMMON,
)
sys.exit(rc)
