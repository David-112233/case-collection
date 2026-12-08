"""Builds cases/case-250-T1/rules_drafts/manual_v1/eval_rules.json and review.md (duet draft 2026-12-08)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
W = "宽屏（1280×800 视口）下："
MD = "中等宽度（560×800 视口）下："
NR = "窄屏（400×800 视口）下："

S = [
req("SR-01", "static", "页面背景、内容与横幅的排列", "page", [
  ev("C1", L, "页面背景为白色", "page.background",
     "页面背景是白色（纯白或几乎纯白）。灰色、米色、彩色，或带渐变、纹理、图案的背景不满足。横幅的投影不算背景。",
     "computed_color", "program+judge", objs=["page.background"],
     note="程序读 html、body 与最外层容器的背景计算值，并在远离横幅处采样。"),
  ev("C2", F, "页面只有四条横幅，没有页面标题、导航或按钮", "page.content",
     "页面上只有四条横幅，没有页面标题、导航、按钮或其他横幅以外的可见内容。多出任何其他内容的不满足。",
     "visual", "program+judge", objs=["page"], note="程序列出横幅以外的可见文字与元素，可疑处看截图。"),
  ev("C3", L, "四条横幅竖直排成一列……编号从下往上递增：01 在最下方，04 在最上方", "banners.order",
     "在 1280×800、560×800、400×800 三个视口下，四条横幅都竖直排成一列（上下排列，不并排），编号从下往上递增：01 在最下方，往上依次是 02、03，04 在最上方。任一视口下排成多列或顺序不对的，不满足，按出错的视口数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "medium", "narrow"], objs=["banners"],
     note="三个视口判法相同，合为一条。宽屏的左右交错不算“多列”。"),
  ev("C4", L, "整体在视口中水平居中、竖直方向大致居中", "banners.center",
     "在 1280×800 与 560×800 视口下，四条横幅（含圆片）合起来的包围盒在视口中水平居中，竖直方向大致居中。明显偏向一侧、紧贴顶部或底部的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "medium"], objs=["banners"],
     note="窄屏下横幅占满宽度、整体可能高于视口，不在本条测；程序报告包围盒中心与视口中心的偏移。"),
]),
req("SR-02", "static", "横幅内容、文字与主色", "banners.content", [
  ev("C1", F, "四条横幅的编号、图标、标题和说明文字依次为：01……macaroon……chupa chups.", "banners.text",
     W + "四条横幅的编号、图标、标题、说明依次为：01、🖱️、gingerbread、“Cake cookie lemon drops muffin sugar plum. Liquorice pudding sugar plum topping macaroon pie chocolate.”；02、✔️、ice cream、“Cake muffin donut chocolate cake jelly sesame snaps wafer tart pie sweet roll muffin chupa chups.”；03、➕、lava cake、与 01 相同的说明；04、⭐、macaroon、与 02 相同的说明。编号写成两位数字。任一横幅缺项、文字不对或与编号对错的，不满足，按出错的横幅数在档内取值。大小写不计；emoji 字形随系统字体，能认出是哪一个即可。",
     "text", "program+judge", objs=["banners"], note="四条横幅判法相同，合为一条；只在宽屏采证（见待用户定：来源在中等宽度会切掉 02、04 的部分文字）。"),
  ev("C2", F, "一行标题，标题文字前有一个灰色图标；标题下方的一段说明文字", "banners.text_layout",
     W + "每条横幅里，图标在标题文字的前面、与标题同一行，说明文字在标题下方。图标在标题后、单独一行，或说明在标题上方的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C3", [F, L], "标题前的图标为灰色（去色）的 emoji", "banners.icon",
     W + "标题前的图标是去了色的灰色 emoji（灰度显示，看不出原来的彩色）。图标保持彩色、或换成了非 emoji 的图形的，不满足，按出错的横幅数在档内取值。",
     "visual", "program+judge", objs=["banners"], note="功能“灰色图标”与布局同一事实，合为一条；程序可读 filter 与像素饱和度。"),
  ev("C4", L, "文字均为白色", "banners.text_color",
     W + "横幅上的标题、说明文字都是白色（或近白）。任一文字块是深色或彩色的，不满足，按出错的横幅数在档内取值。圆片上的编号颜色由 SR-04.C7 判，图标颜色由 C3 判。",
     "computed_color", "program+judge", objs=["banners"]),
  ev("C5", L, "无衬线字体，标题字号明显大于说明文字", "banners.font",
     W + "横幅文字是无衬线字体，标题字号明显大于说明文字。衬线、手写等字体，或标题与说明差不多大的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["banners"], note="同一句的字体与字号关系合为一条；字形边界交 Judge。"),
  ev("C6", F, "四条横幅的主色依次为红色、金黄色、青绿色、灰褐色", "banners.color",
     W + "四条横幅的主色依次为：01 红色、02 金黄色、03 青绿色、04 灰褐色。任一横幅色系不对的，不满足，按出错的横幅数在档内取值。只判色系。",
     "computed_color", "program+judge", objs=["banners"], note="程序在横幅两端深色处采样。"),
]),
req("SR-03", "static", "宽屏下的横幅", "banners.wide", [
  ev("C1", L, "每条横幅为同样大小的横向圆角矩形", "banners.wide.shape",
     W + "四条横幅大小基本相同，都是横向（宽大于高）的圆角矩形。大小明显不一、竖向或直角的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C2", L, "宽度固定、不随视口伸缩……宽度不变", "banners.width",
     "在 1280×800 与 560×800 视口下测横幅宽度：两者基本相同（横幅宽度固定，在中等宽度下也不变）。横幅随视口变宽变窄的，不满足。",
     "geometry", "program+judge", viewport=["desktop", "medium"], objs=["banners"],
     note="宽屏“宽度固定、不随视口伸缩”与中等宽度“宽度不变”是同一事实，合为一条。"),
  ev("C3", L, "相邻横幅之间只留很窄的缝", "banners.wide.gap",
     W + "相邻横幅之间只有很窄的缝（远小于横幅高度），既不相接重叠，也没有宽到接近横幅高度的空隙。按出错的缝数在档内取值。圆片压到上方横幅不算横幅相接。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C4", L, "横幅左右交错排列：01、03 向左错开，02、04 向右错开", "banners.stagger",
     W + "横幅左右交错：01、03 相对页面中线向左错开，02、04 向右错开。不交错（左右对齐）或方向相反的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C5", L, "每条横幅的背景是横向渐变：两端为较深的主色，中间较浅较亮", "banners.gradient",
     W + "每条横幅的背景是左右方向的渐变：两端是较深的主色，中间较浅较亮。纯色、上下渐变、或中间更深的，不满足，按出错的横幅数在档内取值。" + VIS,
     "visual", "program+judge", objs=["banners"], note="四条判法相同，合为一条；被圆片盖住的一角不算。"),
  ev("C6", L, "每条横幅下方有一片模糊的深色投影，偏向该横幅错开的一侧", "banners.shadow",
     W + "每条横幅下方有一片模糊的深色投影，偏向这条横幅错开的一侧（01、03 偏左，02、04 偏右），使横幅像略微浮离页面。没有投影、投影是清晰的硬边、或偏向另一侧的，不满足，按出错的横幅数在档内取值。" + VIS,
     "visual", "judge", objs=["banners"]),
]),
req("SR-04", "static", "宽屏下的圆片与编号", "discs.wide", [
  ev("C1", L, "向左错开的 01、03 圆片在横幅右端，向右错开的 02、04 圆片在横幅左端；标题和说明文字在横幅上没有圆片的那一侧", "discs.end",
     W + "每条横幅一端嵌着一个圆片：01、03 的圆片在横幅右端，02、04 的圆片在横幅左端；标题和说明文字在横幅另一侧，不与圆片重叠。缺圆片、圆片在错误的一端、或文字与圆片在同一侧的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners", "discs"],
     note="圆片所在端与文字所在侧是同一句说的同一组相对位置，合为一条（偏宽，见待用户定）。"),
  ev("C2", L, "圆片直径大于横幅高度，向上超出横幅上沿，并向横幅外侧（远离页面中线的一侧）超出横幅端部", "discs.overhang",
     W + "圆片直径大于横幅高度；圆片向上超出横幅上沿，并向横幅外侧（远离页面中线的一侧）超出横幅端部。圆片比横幅矮、完全落在横幅内、或向页面中线一侧超出的，不满足，按出错的圆片数在档内取值。",
     "geometry", "program+judge", objs=["discs", "banners"]),
  ev("C3", L, "01、02、03 的圆片向上压在它上方那条横幅的下部，盖住那条横幅的一角，04 的圆片超出最上方横幅的上沿", "discs.stack",
     W + "01、02、03 的圆片向上压在它上方那条横幅的下部，盖住那条横幅的一角（圆片在上、横幅在下）；04 的圆片超出最上方横幅的上沿。圆片被上方横幅盖住、碰不到上方横幅、或 04 圆片没超出上沿的，不满足，按出错的圆片数在档内取值。",
     "visual", "program+judge", objs=["discs", "banners"], note="程序比较圆片与上方横幅的包围盒并在重叠处采样，层叠关系交 Judge。"),
  ev("C4", L, "圆片为米白色，带由浅到稍暗的竖向渐变和一圈细细的浅米色描边", "discs.look",
     W + "圆片是米白色，带上浅下稍暗的竖向渐变，外圈有一道细细的浅米色描边。纯白无渐变、彩色、没有描边或描边很粗的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["discs"], note="四个圆片判法相同；同一句的颜色、渐变、描边合为一条。"),
  ev("C5", L, "并向横幅一侧投下柔和阴影", "discs.shadow",
     W + "每个圆片向所在横幅一侧投下柔和的阴影。没有阴影或是硬边阴影的，不满足，按出错的圆片数在档内取值。" + VIS,
     "visual", "judge", objs=["discs"]),
  ev("C6", L, "字号很大、几乎占满圆片", "discs.number_size",
     W + "圆片上的两位编号字号很大，几乎占满圆片。编号小到只占圆片一小块的，不满足，按出错的圆片数在档内取值。",
     "geometry", "program+judge", objs=["discs"]),
  ev("C7", L, "颜色与所在横幅的主色相同", "discs.number_color",
     W + "圆片上的编号颜色与所在横幅的主色同色系（01 红、02 金黄、03 青绿、04 灰褐）。编号为白色、黑色或与横幅主色不同色系的，不满足，按出错的圆片数在档内取值。",
     "computed_color", "program+judge", objs=["discs", "banners"]),
]),
req("SR-05", "static", "中等宽度版式", "banners.medium", [
  ev("C1", L, "四条横幅不再交错，左缘和右缘对齐", "banners.medium.align",
     MD + "四条横幅不再左右交错，左缘和右缘都基本对齐。仍有明显交错的，不满足。",
     "geometry", "program+judge", viewport="medium", objs=["banners"]),
  ev("C2", L, "相邻横幅之间的空隙加大", "banners.medium.gap",
     MD + "相邻横幅之间的空隙明显比宽屏（1280×800）下大。空隙与宽屏一样窄或更窄的，不满足。",
     "geometry", "program+judge", viewport=["desktop", "medium"], objs=["banners"], note="程序比较两个视口下的横幅间距。"),
  ev("C3", L, "圆片不再压到上方横幅，圆片仍在原来那一端，但完全落在横幅宽度以内，只向上略超出横幅上沿", "discs.medium",
     MD + "圆片仍在原来那一端（01、03 在右端，02、04 在左端），左右完全落在横幅宽度以内，只向上略超出横幅上沿，不再压到上方横幅。圆片换了端、向外超出横幅端部、仍压住上方横幅、或完全没有超出上沿的，不满足，按出错的圆片数在档内取值。",
     "geometry", "program+judge", viewport="medium", objs=["discs", "banners"],
     note="同一句说圆片在中等宽度下的位置，合为一条。"),
]),
req("SR-06", "static", "窄屏版式", "banners.narrow", [
  ev("C1", L, "横幅占满视口宽度，变成直角矩形，相邻横幅之间留很窄的缝", "banners.narrow.shape",
     NR + "每条横幅占满视口宽度，是直角矩形（没有圆角），相邻横幅之间留着很窄的缝。没有占满宽度、仍是圆角、相接无缝或缝很宽的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport="narrow", objs=["banners"], note="同一句说窄屏横幅的形态，合为一条。"),
  ev("C2", L, "不再显示圆片，编号改为白色大号数字，位于横幅内左上方", "banners.narrow.number",
     NR + "横幅上不再有圆片；编号是白色的大号数字，位于横幅内的左上方。仍显示圆片、编号不是白色、很小或不在左上方的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", viewport="narrow", objs=["banners"]),
  ev("C3", L, "编号下方依次为带图标的标题和说明文字，均左对齐", "banners.narrow.text",
     NR + "编号下方依次是带图标的标题和说明文字，都左对齐。顺序不对、文字居中或右对齐、标题前没有图标的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", viewport="narrow", objs=["banners"]),
]),
]

D = []

modules = [
  {"id": "M1", "name": "页面、横幅内容与文字", "cap": 2, "requirements": ["SR-01", "SR-02"]},
  {"id": "M2", "name": "宽屏的横幅与圆片叠盖", "cap": 5, "requirements": ["SR-03", "SR-04"]},
  {"id": "M3", "name": "中等宽度与窄屏版式", "cap": 3, "requirements": ["SR-05", "SR-06"]},
]

rc = build(
  "case-250-T1", "T1", S, D, modules,
  "作品看点是宽屏下的交错与圆片叠盖（README“特色：圆片信息图、编号叠盖”），给 5；响应式的另外两套版式是来源主题，给 3；页面、内容与文字 2。input 没有动态描述，不设准静态条件。",
  input_note="2026-11-24 duet 由 GT 写出的草稿，尚未经用户审核；本草稿按当前 input 写。",
  source_policy={
    "requirements": "input.json only；没有常识条件。business_background 的“交错、叠盖”由 SR-03、SR-04 体现，不另立条。input 没有 motion_constraints，也没写静止，不设准静态条件。forbidden 为空，不另立禁令。",
    "gt": "ground_truth.html = source.html 只删 CodePen 样板（README“GT 相对来源的改动”）。GT 只用于理解措辞与锚点绑定，不作要求来源。",
    "model_outputs": "No model output exists or was read when drafting these rules."},
  render_baseline={"status": "NOT_FROZEN", "states": ["default"],
    "viewports": {"desktop": [1280, 800], "medium": [560, 800], "narrow": [400, 800]},
    "note": "input 写了三套版式：宽屏 >约625px、中等 约480–625px、窄屏 <约480px，各取一个落在区间中部的视口：desktop 1280×800（宽屏）、medium 560×800、narrow 400×800。SR-01.C1–C2、SR-02、SR-03（除 C2）、SR-04 只在 desktop；SR-01.C3 三个视口；SR-01.C4 desktop+medium；SR-03.C2、SR-05.C2 desktop+medium；SR-05 其余在 medium；SR-06 在 narrow。页面若比视口高，采整页截图。",
    "resources": "页面无需外部资源；emoji 字形随系统字体，影响判定时记 UNRESOLVED。"},
  member_policy={
    "banners": "四条横幅按编号识别（01–04），不依赖 DOM 结构或类名。",
    "discs": "宽屏、中等宽度下每条横幅一端的米白色圆片；窄屏下不再有圆片。"},
  granularity_policy={
    "members": "四条横幅、四个圆片判法相同的合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "每条按事实分条：内容、图标与标题说明的排布、图标灰色、文字颜色、字体字号、主色；宽屏的形状、宽度、缝、交错、渐变、投影；圆片的所在端、超出、叠盖、外观、阴影、编号大小、编号颜色。",
    "same_fact": "功能与布局对同一事实各说一次的合为一条：灰色图标（SR-02.C3）。宽屏“宽度固定”与中等宽度“宽度不变”合为 SR-03.C2。"},
  measure_policy={
    "program_first": "背景与各部件颜色、横幅与圆片的包围盒、交错方向、缝与间距、宽度、文字内容与位置由程序测；程序不确定时交 Judge，不判 FAIL。",
    "judge": "渐变、投影、圆片描边与阴影、叠盖层次、灰色 emoji 是定性视觉条件，交 Judge；规则写最低判定标准，不预设数值阈值。",
    "qualitative_words": "“很窄的缝”“大致居中”“略超出”“几乎占满”“明显大于”只按明显偏离判不满足；色名只判色系；断点“约 625px”“约 480px”只用于选视口，不作判定阈值。",
    "visibility": "被圆片盖住的横幅一角按看得见的部分判，这句写在判定文字里。"},
  prerequisites=[
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5", "SR-04.C6", "SR-04.C7", "SR-05.C3"], "when": "确认宽屏下没有圆片时，圆片的条件无法成立；只阻断涉及缺失圆片的条件。"},
    {"upstream": "SR-03.C4", "downstream": ["SR-03.C6"], "when": "确认横幅没有交错时，“投影偏向错开的一侧”无法成立。"},
    {"upstream": "SR-02.C1", "downstream": ["SR-02.C2", "SR-02.C3", "SR-06.C3"], "when": "确认缺标题或图标时，只阻断涉及缺失部分的条件。"},
  ],
  forbidden_gates=None,
  merge_notes=[
    "四条横幅、四个圆片判法相同的各合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "宽屏“宽度固定、不随视口伸缩”与中等宽度“宽度不变”是同一事实，合为 SR-03.C2，用 desktop 与 medium 两个视口比较。",
    "三个视口下“竖直一列、01 在下 04 在上”判法相同，合为 SR-01.C3。",
    "偏宽的合并：圆片所在端与文字所在侧合为 SR-04.C1；圆片的米白色、竖向渐变与描边合为 SR-04.C4（阴影单列 C5）；窄屏横幅的占满宽度、直角与窄缝合为 SR-06.C1。",
    "编号的大小与颜色分两条（SR-04.C6、C7），一个看几何、一个读颜色。",
  ],
  open_points=[
    "input 尚未经用户审核（input_draft）；你改 input 后规则跟着改。",
    "来源在中等宽度下会切掉 02、04 横幅最左几个字母（input_problem.md 第 2 节第 1 条）。本草稿按默认做法：文字内容只在宽屏判，中等宽度只判版式。若你选择修 GT，规则不用改。",
    "窄屏版式那一段（SR-06 三条）是否保留，取决于你是否保留 input 最后一段（input_problem.md 第 2、3 节）。",
    "视口按三个区间各取一个：1280、560、400（高度都取 800）；SR-01.C4 居中只在 1280 与 560 测，窄屏不测。",
    "SR-04.C1（圆片所在端 + 文字在另一侧）、SR-06.C1（占满宽度 + 直角 + 窄缝）两处合并偏宽；若要分开请说。",
    "模块上限按 2 / 5 / 3 提议（页面内容与文字 / 宽屏横幅与圆片 / 中等与窄屏）。",
  ],
)
sys.exit(rc)
