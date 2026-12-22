"""Builds cases/case-238-T1/rules_drafts/manual_v2/ (2026-12-22, frozen on the user's words; see common_v2.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build
from common_v2 import COMMON, INTRO

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"

S = [
req("SR-01", "static", "页面背景", "page", [
  ev("C1", L, "页面背景为白色", "page.background",
     "页面背景是白色（纯白或几乎纯白）。灰色、米色、彩色，或带渐变、纹理、图案的背景不满足。歌单卡的投影不算背景。",
     "computed_color", "judge", objs=["page.background"]),
]),
req("SR-02", "static", "两个部件的排列", "layout", [
  ev("C1", [B, F], "页面左边是磁带，右边是歌单卡，两者并排", "layout.order",
     "页面上左右并排两个部件：左边是磁带，右边是歌单卡；磁带是正面平视的平面图（正对观者、没有透视）。缺任一部件、左右颠倒、上下排列或磁带不是正面平视的，不满足。",
     "visual", "judge", objs=["cassette", "card"], note="“正面平视”来自 business_background。"),
  ev("C2", L, "磁带和歌单卡差不多大", "layout.size",
     "磁带与歌单卡的可见宽度和高度都相近，没有一个明显比另一个大（投影不计入）。",
     "geometry", "judge", objs=["cassette", "card"], note="manual_v1 的“宽度相同”“高度相近”两条合为一条。"),
  ev("C3", L, "顶端对齐，中间留一道窄缝", "layout.align",
     "磁带与歌单卡的顶边在同一水平线上，二者之间有一道窄的空隙：既不相接或重叠，也没有宽到超过一个部件宽度的几分之一。顶边明显错开、相接重叠或间距很宽的，不满足，按出错的项数在档内取值。",
     "geometry", "judge", objs=["cassette", "card"]),
  ev("C4", L, "整体水平居中、靠近页面顶部", "layout.position",
     "两个部件合起来的包围盒在 1280 宽视口中水平居中（左右留白基本相等），顶边靠近页面顶部（上方只有较小的留白）。明显偏左或偏右、或在页面竖直中部及以下的，不满足，按出错的项数在档内取值。",
     "geometry", "judge", objs=["cassette", "card"]),
]),
req("SR-03", "static", "磁带外壳与螺丝", "cassette.shell", [
  ev("C1", F, "圆角矩形外壳", "cassette.shell.shape",
     "磁带外壳是横向（宽大于高）的圆角矩形。竖向、正方形、直角或圆形的不满足。",
     "geometry", "judge", objs=["cassette.shell"], note="横向由真实磁带的形状推出。"),
  ev("C2", F, "四角各有一颗螺丝", "cassette.screws",
     "外壳四个角上各有一颗圆形螺丝，每颗都贴近所在的角。少于或多于四颗、不是圆形、明显离开角落的，不满足，按出错的螺丝数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.shell"], note="螺丝是圆形由常识推出。"),
]),
req("SR-04", "static", "标签区", "cassette.label", [
  ev("C1", [F, L], "标签区占外壳上部的大部分", "cassette.label.box",
     "外壳上部有一块标签区，占据外壳上部的大部分。没有标签区、只占一小块或不在上部的，不满足。",
     "geometry", "judge", objs=["cassette.label", "cassette.shell"]),
  ev("C2", F, "上半部写着标题“Cassette tape & label box”，标题下有一条虚线", "cassette.label.title",
     "标签区上半部写着标题“Cassette tape & label box”，在标签区内大致水平居中；标题下方有一条虚线，横过标签区的大部分宽度。缺标题、文字不对、明显偏到一侧、缺虚线、虚线是实线或很短的，不满足，按出错的项数在档内取值。大小写不计。",
     "visual", "judge", objs=["cassette.label"], note="标题居中、虚线横过大部分宽度是标签上标题加书写线的常规排法；颜色由 SR-09 负责。"),
  ev("C3", F, "下半部为深灰色，白色与深灰色之间以几道横条纹过渡", "cassette.label.lower",
     "标签区下半部是深灰色；白色上半部与深灰色下半部之间有几道横向条纹，条纹的宽窄变化让颜色从白逐渐过渡到深灰（越往下深色越多、白色越少）。下半部不是深灰、没有条纹、只有一条或宽窄不变看不出过渡的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.label"], note="“过渡”即宽窄渐变；条数不计。"),
]),
req("SR-05", "static", "长条、卷轴孔与窗", "cassette.reel_band", [
  ev("C1", F, "横在标签区中部的一条两端为半圆的长条，长条里左右各有一个卷轴孔，中间是一扇窗", "cassette.reel_band.parts",
     "标签区中部横着一条两端为半圆的长条，长条里从左到右依次是左卷轴孔、窗、右卷轴孔。缺长条、两端不是半圆、缺任一部分或顺序不对的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["cassette.reel_band"]),
  ev("C2", [F, L], "长条压在标签区白色与深灰色的交界处", "cassette.reel_band.position",
     "长条在标签区内大致水平居中，并且横跨白色上半部与深灰色下半部的交界：上部在白色区、下部在深灰色区。明显偏左偏右、整条落在白色区或深灰色区内的，不满足。",
     "geometry", "judge", objs=["cassette.reel_band", "cassette.label"], note="水平居中来自“横在标签区中部”。"),
  ev("C3", L, "两端离标签区边缘各留一段，露出条纹", "cassette.reel_band.width",
     "长条比标签区窄，左右两端离标签区边缘各留一段距离，条纹在长条左右两侧都看得到。与标签区同宽或更宽、两侧看不到条纹的，不满足。",
     "geometry", "judge", objs=["cassette.reel_band", "cassette.label"]),
  ev("C4", F, "长条里左右各有一个卷轴孔", "cassette.reels.look",
     "两个卷轴孔都是圆孔，孔里有一圈沿圆周排列的小齿（真实磁带卷轴孔的样子），两孔大小基本相同，相对长条左右对称。任一孔不是圆形、看不出小齿、两孔大小明显不同或明显不对称的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.reels"], note="小齿、等大、对称由真实磁带推出；齿数不计。manual_v1 的“深色圆环与浅色外环”已删。"),
  ev("C5", F, "中间是一扇窗", "cassette.window.shape",
     "两个卷轴孔中间有一扇带边框的横向矩形窗（真实磁带的观察窗）。不是矩形、竖向、没有边框或明显偏向一个卷轴孔的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["cassette.window"], note="形状和边框由真实磁带推出。"),
  ev("C6", F, "透过窗能看到磁带大多绕在左边一卷上", "cassette.window.tape",
     "透过窗能看到磁带：左边一大卷占窗的大部分，边缘是弧形；右边只有很薄的一卷（窗的右端露出一段弧边或很窄的一条）。窗里看不到磁带、大卷在右边、两卷一样大的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["cassette.window"]),
]),
req("SR-06", "static", "磁头区", "cassette.head", [
  ev("C1", [F, L], "磁头区底边略微伸出外壳下沿", "cassette.head.shape",
     "外壳底部正中有一块上窄下宽的梯形磁头区，明显窄于外壳；它的底边略微伸出外壳下沿。不是梯形、上宽下窄、不居中、与外壳差不多宽、底边没有伸出或伸出很多的，不满足，按出错的项数在档内取值。",
     "geometry", "judge", objs=["cassette.head", "cassette.shell"], note="梯形、居中来自功能“外壳底部居中的一块梯形磁头区”；上窄下宽、窄于外壳由真实磁带推出。"),
  ev("C2", [F, L], "4个小圆孔中，外侧两个比内侧两个低一点", "cassette.head.holes",
     "磁头区上有 4 个小圆孔，左右对称，外侧两个比内侧两个低一点。孔数不是 4、不是圆孔、明显不对称、外侧不比内侧低的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["cassette.head"], note="左右对称由真实磁带推出。"),
]),
req("SR-07", "static", "歌单卡内容", "card", [
  ev("C1", F, "左边是黑底白字的方块“A”和“Side A”，右边是黑底白字的方块“B”和“Side B”，表头下有一条粗横线", "card.header",
     "歌单卡顶部有表头：左边是黑底白字的方块“A”，紧跟文字“Side A”；右边是黑底白字的方块“B”，紧跟文字“Side B”，B 这一组在卡片右半边；表头下方有一条粗横线。任一方块不是黑底白字、字母或文字不对、B 组不在右半边、缺粗横线的，不满足，按出错的项数在档内取值。大小写不计。",
     "visual", "judge", objs=["card.header"], note="B 组在右半边与圆点列在中线附近一致（manual_v1 SR-07.C2 并入）；横线颜色由 SR-09 负责。"),
  ev("C2", F, "左栏写着“Demo —”，下一行写着“I'm not good at lorem ipsum”", "card.left",
     "表头以下的左栏有一行“Demo —”，其下一行是“I'm not good at lorem ipsum”。缺行、文字不对、两行顺序颠倒的，不满足。标点的直弯引号和破折号写法不计。",
     "text", "judge", objs=["card.body"]),
  ev("C3", F, "右栏写着“Any text — Not just song names”", "card.right",
     "表头以下的右栏写着“Any text — Not just song names”（可以折成两行）。缺失或文字不对的不满足。破折号写法不计。",
     "text", "judge", objs=["card.body"]),
  ev("C4", [F, L], "歌单卡的圆点列在卡片中线附近，从表头下一直排到卡片底部", "card.dots",
     "卡片中线附近有一列竖向排列的小圆点，每行一个，从表头下方一直排到卡片底部。没有圆点、不在中线附近、一行多个或只排到一半的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["card.body"]),
  ev("C5", L, "左右两栏的文字从表头下第二行写起，落在横线上", "card.text_on_lines",
     "左右两栏的文字都从表头下方第二行开始（第一行空着），每行文字的底部落在一条横线上，像写在横线纸上。从第一行开始、文字压在横线中间或悬在两线之间的，不满足，按出错的项数在档内取值。",
     "geometry", "judge", objs=["card.body"]),
]),
req("SR-08", "static", "歌单卡外观", "card.look", [
  ev("C1", L, "歌单卡为白底浅灰横线，表头一行没有横线", "card.paper",
     "表头以下的卡片是白底的横线纸：每行一条浅灰色横线，从表头下排到卡片底部；表头这一行是白色，没有横线。没有横线、横线是深色或彩色、表头也画了横线的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["card"]),
  ev("C2", L, "卡片四周有淡淡的投影", "card.shadow",
     "卡片四周有一圈淡淡的、柔和的投影。没有投影、投影很重很硬或只在一侧的，不满足。",
     "visual", "judge", objs=["card"], note="manual_v1 的“细灰边和白色内框”已删。"),
]),
req("SR-09", "static", "线条、配色与字体", "colors", [
  ev("C1", L, "磁带用黑色细线勾勒", "cassette.lines",
     "磁带各部分的轮廓线都是黑色细线。没有轮廓线、线条是灰色或彩色、线条很粗的，不满足。",
     "visual", "judge", objs=["cassette"]),
  ev("C2", L, "外壳、标签区上半部、长条和磁头区为白色", "cassette.white_parts",
     "外壳、标签区上半部、长条和磁头区都是白色。任一成员是灰色、彩色或深色即不满足，按出错的成员数在档内取值。" + VIS,
     "computed_color", "judge", objs=["cassette"], note="manual_v1 把“卷轴孔”列为白色，与 input 冲突，已删。"),
  ev("C3", L, "螺丝、卷轴孔、窗和窗里的磁带为深浅不一的灰色", "cassette.grey_parts",
     "螺丝、卷轴孔（孔的边圈和小齿；孔中透出的底色不算）、窗和窗里的磁带都是灰色，各处的灰有深有浅、不全一样。任一成员是白色、纯黑或彩色即不满足，按出错的成员数在档内取值；所有灰色都同一种深浅的也不满足。" + VIS,
     "computed_color", "judge", objs=["cassette"]),
  ev("C4", L, "标题下的虚线为灰色，表头下的粗横线和圆点为黑色", "lines.color",
     "磁带标题下的虚线是灰色；歌单卡表头下的粗横线和中栏的圆点是黑色。任一颜色不对即不满足，按出错的项数在档内取值。",
     "computed_color", "judge", objs=["cassette.label", "card"]),
  ev("C5", L, "除“A”“B”外，文字都是黑色、圆润随意的手写体", "text.font",
     "除“A”“B”两个方块里的字母外，页面上所有文字（磁带标题、“Side A”“Side B”、两栏文字）都是同一种笔画圆润、随意的手写体。印刷体（普通无衬线、衬线、等宽）或不同部分用了不同字体的，不满足，按用错字体的文字块数在档内取值。",
     "visual", "judge", objs=["cassette.label", "card"]),
  ev("C6", L, "除“A”“B”外，文字都是黑色", "text.color",
     "除“A”“B”两个方块里的白字外，页面上所有文字都是黑色（或近黑）。灰色、彩色文字不满足，按出错的文字块数在档内取值。",
     "computed_color", "judge", objs=["cassette.label", "card"]),
]),
]

D = [
req("DR-01", "dynamic", "静态呈现", "page", [
  ev("C1", B, "静态呈现", "page.static",
     "页面加载 1 秒后静置 2 秒，前后截图相同；鼠标悬停在磁带、歌单卡上，以及各点击一次，画面都不变化（光标除外）。有持续或循环动画、悬停或点击引起可见变化的，不满足。",
     "visual", "judge", state="idle,hover,click", objs=["page"], note="manual_v1 的门禁 G5.3 改由 business_background“静态呈现”承担，作为普通条件计分。"),
]),
]

modules = [
  {"id": "M1", "name": "页面、排列与静态", "cap": 1, "requirements": ["SR-01", "SR-02", "DR-01"]},
  {"id": "M2", "name": "磁带（外壳、标签区、长条与窗、磁头区）", "cap": 5, "requirements": ["SR-03", "SR-04", "SR-05", "SR-06"]},
  {"id": "M3", "name": "歌单卡（内容与外观）", "cap": 2.5, "requirements": ["SR-07", "SR-08"]},
  {"id": "M4", "name": "线条、配色与字体", "cap": 1.5, "requirements": ["SR-09"]},
]

rc = build(
  "case-238-T1", "T1", S, D, modules,
  "磁带是主体、细节最多，给 5；歌单卡 2.5；线条、配色与字体横跨两个部件，单列 1.5；页面、排列与静态 1（duet 2026-12-08 提议，静态条件并入 M1）。",
  input_note="input v3（2026-12-08 duet 按精简版 input-creator 改写），用户 2026-12-22 通过。",
  source_policy={
    "requirements": "input.json v3，加上常识和真实磁带的公开知识（每处在 note 里写明）。forbidden 为空，没有门禁 G5.n；“静态呈现”写成 DR-01。",
    "gt": "ground_truth.html = source.html 只删 CodePen 样板。GT 只用于自测，不作要求来源。",
    "model_outputs": "Frozen before any model output of this case was read."},
  render_baseline={"status": "FROZEN", "states": ["default", "idle", "hover", "click"], "viewports": {"desktop": [1280, 800]},
    "note": "所有条件在 1280×800 采证；页面比视口高时采整页截图。",
    "resources": "外部字体加载失败影响判定的记 UNRESOLVED。"},
  member_policy={
    "cassette": "磁带指左边的部件：外壳、标签区、长条（含卷轴孔与窗）、磁头区、螺丝。",
    "card": "歌单卡指右边的部件：表头、横线纸、三栏内容、投影。",
    "columns": "左中右三栏按位置识别，不依赖 DOM 结构或类名。"},
  granularity_policy={
    "members": "同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "部件的存在、位置、颜色分开；文字的字体与颜色分开（SR-09.C5/C6）。",
    "same_fact": "功能与布局对同一部件各说一次的合为一条。"},
  measure_policy={
    "judge": "本轮由 Claude 看截图、读 DOM 计算样式与几何逐条判定（用户 2026-12-22 指示，不调用 Judge API）。",
    "qualitative_words": "“差不多大”“窄缝”“靠近顶部”“大部分”“略微伸出”“低一点”只按明显偏离判不满足；色名只判色系。",
    "visibility": "被其他部件挡住、看不清的成员按看得见的部分判，看不见的不因此判不满足。"},
  prerequisites=[
    {"upstream": "SR-02.C1", "downstream": ["SR-02.C2", "SR-02.C3"], "when": "确认缺磁带或缺歌单卡时，两者之间的比较条件无法成立。"},
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-05.C2", "SR-05.C3"], "when": "确认没有标签区时，标签区及长条相对标签区的条件无法成立。"},
    {"upstream": "SR-05.C1", "downstream": ["SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-05.C5", "SR-05.C6"], "when": "确认没有长条时，只阻断涉及缺失部分的条件。"},
    {"upstream": "SR-07.C1", "downstream": ["SR-09.C4"], "when": "确认没有表头时，粗横线颜色无法成立。"},
  ],
  merge_notes=[
    "manual_v1 → v2：删 G5.1（不得用图片等，input 无依据）、G5.2（没有其他内容，废话）、SR-04.C1 的三边等距、SR-04.C2（只有上方两角圆角）、SR-05.C4 的深浅两圈环、SR-08.C3 的细灰边与白色内框、SR-09.C2 里的“卷轴孔为白色”（与 input 冲突）。",
    "G5.3（无动画、无交互）改为 DR-01，来源“静态呈现”。SR-02.C2 与 SR-08.C1 合为“差不多大”；SR-07.C2 并入 SR-07.C1；SR-05.C4/C5 合为卷轴孔一条。",
  ],
  review_intro=INTRO,
  **COMMON,
)
sys.exit(rc)
