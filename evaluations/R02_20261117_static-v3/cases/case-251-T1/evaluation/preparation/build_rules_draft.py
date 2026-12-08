"""Builds cases/case-251-T1/rules_drafts/manual_v1/eval_rules.json and review.md (duet draft 2026-12-08)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
W = "宽屏（1280×800 视口）下："
NR = "窄屏（480×800 视口）下："

S = [
req("SR-01", "static", "页面背景、内容与卡片的排列", "page", [
  ev("C1", [F, L], "页面背景为上述图片，铺满整个视口、居中裁切", "page.bg_image",
     "在 1280×800 视口下，页面背景用的是 input 给出的图片（kreator_rockharz_july_2018.jpg），铺满整个视口、居中裁切，没有平铺重复或留出空白边。没有使用这张图片、只铺了一部分或平铺的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["page.background"],
     note="功能给出图片地址、布局要求铺满居中，同一事实合为一条；程序读背景的 background-image 地址与 background-size/position；图片加载失败记 UNRESOLVED。"),
  ev("C2", L, "上面盖一层半透明白色，使图片只隐约可见、整体呈浅灰白", "page.bg_overlay",
     "背景图片上盖着一层半透明的白色，图片只隐约可见，页面背景整体看上去是浅灰白。图片清晰鲜艳、或白色完全盖住看不到图片的，不满足。",
     "visual", "judge", objs=["page.background"]),
  ev("C3", F, "页面只有四张选项卡片，没有页面标题、导航或按钮", "page.content",
     "页面上只有四张选项卡片，没有页面标题、导航、按钮或卡片以外的其他可见内容。多出任何其他内容的不满足。",
     "visual", "program+judge", objs=["page"], note="程序列出卡片以外的可见文字与元素，可疑处看截图。"),
  ev("C4", L, "四张卡片竖直排成一列", "cards.column",
     "在 1280×800 与 480×800 视口下，四张卡片都竖直排成一列，从上到下依次是 01、02、03、04，相邻卡片之间留有窄缝（不相接，也不隔得很开）。任一视口下排成多列、顺序不对、相接或间隔很大的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "narrow"], objs=["cards"],
     note="“竖直排成一列”与“相邻卡片之间留有窄缝”同一句，两个视口判法相同，合为一条；从上到下的顺序按功能“依次为 01……04”理解（见待用户定）。"),
  ev("C5", L, "水平居中，从页面顶部开始排列", "cards.position",
     W + "四张卡片合起来水平居中（左右留白基本相等），从页面顶部开始排列（第一张卡片上方只有较小的留白）。明显偏向一侧、或整体在页面竖直中部的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", objs=["cards"]),
]),
req("SR-02", "static", "卡片内容与字体", "cards.content", [
  ev("C1", F, "四张卡片的编号、甜点名、说明文字和图标依次为：01，GINGERBREAD……04，LAVA CAKE", "cards.text",
     W + "每张卡片都有：两位编号和单词 OPTION、第一行 DELICIOUS 与第二行甜点名、一段说明、一个水果 emoji。四张卡片依次为：01、GINGERBREAD、“Cake muffin donut chocolate cake jelly sesame wafer tart pie muffin.”、🍊；02、BROWNIE、“Cake cookie lemon muffin plum. Orange topping macaroon chocolate.”、🍐；03、ICE CREAM、与 01 相同的说明、🍇；04、LAVA CAKE、与 02 相同的说明、🍓。任一卡片缺项、文字不对或与编号对错的，不满足，按出错的卡片数在档内取值。说明文字大小写不计；emoji 字形随系统字体，能认出是哪一个即可。",
     "text", "program+judge", objs=["cards"], note="四张卡片判法相同，合为一条；圆点由 SR-05.C3 判。"),
  ev("C2", [F, L], "页面所有文字使用 KoHo 字体", "page.font",
     W + "页面上的文字（编号、OPTION、标题、说明）都用 KoHo 字体，不是浏览器默认字体或其他字体。程序读计算字体并确认 KoHo 已加载；字体加载失败记 UNRESOLVED。用了别的字体的，不满足，按出错的文字类别数在档内取值。",
     "visual", "program+judge", objs=["cards"],
     note="功能“使用 Google Fonts 的 KoHo 字体”与布局同一事实，合为一条。emoji 不计。"),
]),
req("SR-03", "static", "宽屏下的卡片", "cards.wide", [
  ev("C1", L, "每张卡片宽度固定（约 620px）", "cards.width",
     "在 1280×800 与 1600×800 视口下测卡片宽度：两者基本相同（不随视口变宽），约为 620 像素。随视口变宽、或与约 620 像素明显不同（如占满视口、只有一半）的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "wide"], objs=["cards"], note="“约”只判明显偏离；程序报告两个视口下的宽度。"),
  ev("C2", L, "两端为完整半圆的胶囊形", "cards.shape",
     W + "每张卡片是两端为完整半圆的胶囊形。直角、小圆角或椭圆形的，不满足，按出错的卡片数在档内取值。" + VIS,
     "geometry", "program+judge", objs=["cards"]),
  ev("C3", L, "向右下方投下柔和阴影", "cards.shadow",
     W + "每张卡片向右下方投下柔和的阴影。没有阴影、硬边阴影或阴影朝其他方向的，不满足，按出错的卡片数在档内取值。",
     "visual", "judge", objs=["cards"]),
  ev("C4", L, "卡片底色为浅灰白，上半部较亮、下半部稍暗，两部分在卡片高度中部以一条水平分界相接", "cards.base",
     W + "卡片底色（色块以外）是浅灰白：上半部较亮、下半部稍暗，两部分在卡片高度中部以一条水平分界相接。底色是彩色或深色、没有上下两部分、或分界不在中部的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "program+judge", objs=["cards"], note="四张卡片判法相同，合为一条。"),
]),
req("SR-04", "static", "宽屏下的编号色块", "blocks.wide", [
  ev("C1", L, "编号色块交替位于卡片两端：01、03 在左端，02、04 在右端", "blocks.side",
     W + "编号色块在卡片的一端：01、03 在左端，02、04 在右端。缺色块、在错误的一端或不在端部的，不满足，按出错的卡片数在档内取值。",
     "geometry", "program+judge", objs=["blocks", "cards"]),
  ev("C2", L, "色块的外侧随卡片呈半圆，内侧边缘是一条斜线：上端更靠近卡片中部，下端更靠近卡片外端", "blocks.slant",
     W + "色块外侧随卡片一起呈半圆；内侧边缘（朝卡片中部的一边）是一条斜线，斜线上端比下端更靠近卡片中部。内侧是竖直线或弧线、或斜向相反（下端更靠近中部）的，不满足，按出错的色块数在档内取值。斜线下半段被折角三角形改变的轮廓由 C4 判。" + VIS,
     "visual", "program+judge", objs=["blocks"]),
  ev("C3", [F, L], "色块为由外端的深色到内侧的浅色的横向渐变（01 由橙到黄，02 由绿到黄绿，03 由深青蓝到青绿，04 由玫红到粉红）", "blocks.color",
     W + "四个色块的主题色依次为橙黄、黄绿、青蓝、粉红，都是左右方向的渐变，靠卡片外端较深、靠内侧较浅：01 由橙到黄，02 由绿到黄绿，03 由深青蓝到青绿，04 由玫红到粉红。色系不对、纯色无渐变、或深浅方向相反的，不满足，按出错的色块数在档内取值。只判色系与深浅方向。" + VIS,
     "computed_color", "program+judge", objs=["blocks"],
     note="功能“主题色依次为橙黄、黄绿、青蓝、粉红”与布局的渐变色说的是同一组颜色，合为一条。"),
  ev("C4", L, "在色块斜边的下半段，有一块颜色更深的同色系三角形……折角带有阴影", "blocks.fold",
     W + "色块斜边的下半段有一块颜色更深的同色系三角形：顶点在斜边中部，底边沿卡片下缘，另一条边从斜边中部向下、朝卡片中部斜出。于是色块的内侧轮廓上半段向外收、下半段又向内伸：左端的色块（01、03）呈“<”形，右端的色块（02、04）呈“>”形，像纸条在中部向下折过；折角处带有阴影。没有三角形、三角形不比色块深、轮廓方向不对、或折角没有阴影的，不满足，按出错的色块数在档内取值。",
     "visual", "judge", objs=["blocks"],
     note="折角的形状、颜色与阴影同属一段描述，合为一条（阴影并入属偏宽的合并，见待用户定）。"),
  ev("C5", L, "色块内是白色文字：上面是大号的两位编号，下面是较小的大写 OPTION，两者居中对齐", "blocks.text",
     W + "色块里是白色文字：上面是大号的两位编号，下面是较小的大写 OPTION，两者水平居中对齐。文字不是白色、编号不在 OPTION 上方、编号不比 OPTION 大、或没有居中对齐的，不满足，按出错的色块数在档内取值。",
     "visual", "program+judge", objs=["blocks"], note="部件与同一处说明的颜色合为一条（同 case-237 SR-05.C3）。"),
]),
req("SR-05", "static", "宽屏下的文字区与图标", "cards.body", [
  ev("C1", L, "两行标题左对齐，DELICIOUS 较细，甜点名为特粗体，两行字号相同，两行都是大写", "titles.type",
     W + "卡片中部（色块以外）是文字区。两行标题左对齐、字号相同、都是大写；第一行 DELICIOUS 字重较细，第二行甜点名是特粗体。没有左对齐、两行字号明显不同、不是大写、或两行粗细关系不对的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["cards"], note="四张卡片判法相同，合为一条；颜色见 C2。"),
  ev("C2", L, "颜色为该卡的主题色（较深的一端）", "titles.color",
     W + "两行标题的颜色是本卡的主题色、接近色块较深一端的颜色（01 橙、02 绿、03 深青蓝、04 玫红一类）。黑色、灰色或与本卡主题色不同色系的，不满足，按出错的卡片数在档内取值。",
     "computed_color", "program+judge", objs=["cards", "blocks"]),
  ev("C3", [F, L], "其下是 5 个等距的小圆点，颜色同主题色，从左到右逐渐变淡", "dots",
     W + "标题下方有一排 5 个等距的小圆点，颜色是本卡的主题色，从左到右逐渐变淡。数量不是 5、间距明显不等、颜色不是主题色、或深浅不变或方向相反的，不满足，按出错的卡片数在档内取值。",
     "visual", "program+judge", objs=["cards"], note="功能“标题下方一排 5 个小圆点”与布局同一事实，合为一条。"),
  ev("C4", L, "再下是两行深灰色的说明文字", "desc",
     W + "圆点下方是说明文字，排成两行，颜色是深灰色。说明不在圆点下方、明显多于或少于两行、或颜色不是深灰（如浅灰、彩色）的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["cards"], note="KoHo 未加载造成折行变化时记 UNRESOLVED。"),
  ev("C5", L, "水果图标较小，位于卡片上没有色块那一端的上部", "icon.wide",
     W + "水果图标较小，位于卡片上没有色块的那一端的上部（01、03 在右端上部，02、04 在左端上部）。图标很大、在色块那一端、或在下部的，不满足，按出错的卡片数在档内取值。",
     "geometry", "program+judge", objs=["cards"]),
]),
req("SR-06", "static", "窄屏版式", "cards.narrow", [
  ev("C1", L, "卡片占满视口宽度，变成直角矩形", "cards.narrow.shape",
     NR + "每张卡片占满视口宽度，是直角矩形（不再是胶囊形）。没有占满宽度、或仍有圆角的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport="narrow", objs=["cards"]),
  ev("C2", L, "色块变成卡片顶部一条横贯全宽、带左右渐变的彩色横条，编号和 OPTION 在横条中部排成一行……不再有斜边和折角", "blocks.narrow",
     NR + "色块变成卡片顶部一条横贯全宽的彩色横条，横条带左右方向的渐变；编号和 OPTION 在横条中部排成一行；不再有斜边和折角。仍是端部色块、没有横贯全宽、没有渐变、编号与 OPTION 上下两行或不在中部、仍有斜边或折角的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", viewport="narrow", objs=["blocks", "cards"],
     note="同一段对窄屏横条的描述合为一条，包括“不再有斜边和折角”。"),
  ev("C3", L, "横条下方为标题、圆点和说明文字，左对齐，说明文字占满宽度", "cards.narrow.text",
     NR + "横条下方依次是标题、圆点和说明文字，都左对齐，说明文字横向占满卡片宽度（两侧只留正常内边距）。顺序不对、居中或右对齐、说明只占一半宽度的，不满足，按出错的卡片数在档内取值。",
     "geometry", "program+judge", viewport="narrow", objs=["cards"]),
  ev("C4", L, "水果图标在标题右侧、靠卡片右缘", "icon.narrow",
     NR + "水果图标在标题的右侧，靠近卡片右缘。图标在标题左侧、下方或远离右缘的，不满足，按出错的卡片数在档内取值。",
     "geometry", "program+judge", viewport="narrow", objs=["cards"]),
]),
]

D = []

modules = [
  {"id": "M1", "name": "页面背景、内容与字体", "cap": 2, "requirements": ["SR-01", "SR-02"]},
  {"id": "M2", "name": "宽屏的卡片与编号色块", "cap": 4, "requirements": ["SR-03", "SR-04"]},
  {"id": "M3", "name": "宽屏的文字区与图标", "cap": 2, "requirements": ["SR-05"]},
  {"id": "M4", "name": "窄屏版式", "cap": 2, "requirements": ["SR-06"]},
]

rc = build(
  "case-251-T1", "T1", S, D, modules,
  "作品看点是宽屏下的胶囊卡片与斜切折角色块（README“特色：彩色折纸条、交替折角”），给 4；宽屏文字区 2；窄屏版式是来源主题之一，给 2；页面背景、内容与字体 2。input 没有动态描述，不设准静态条件。",
  input_note="2026-11-24 duet 由 GT 写出的草稿，尚未经用户审核；本草稿按当前 input 写。",
  source_policy={
    "requirements": "input.json only；没有常识条件。business_background 的“斜切色块、折角、左右交替”由 SR-04 体现，不另立条。input 没有 motion_constraints，也没写静止，不设准静态条件。forbidden 为空，不另立禁令。",
    "gt": "ground_truth.html = source.html 只删 CodePen 样板（README“GT 相对来源的改动”）。GT 只用于理解措辞与锚点绑定，不作要求来源。",
    "model_outputs": "No model output exists or was read when drafting these rules."},
  render_baseline={"status": "NOT_FROZEN", "states": ["default"],
    "viewports": {"desktop": [1280, 800], "wide": [1600, 800], "narrow": [480, 800]},
    "note": "input 写了两套版式：宽屏 >约624px、窄屏 <约624px。desktop 1280×800 为宽屏主视口；wide 1600×800 只用于 SR-03.C1（宽度固定）；narrow 480×800 用于 SR-06 全部，SR-01.C4 在 desktop 与 narrow 都测。其余条件只在 desktop。页面若比视口高，采整页截图。",
    "resources": "页面需要 Google Fonts 的 KoHo 与 input 给出的背景图片；加载失败影响判定的记 UNRESOLVED。emoji 字形随系统字体。"},
  member_policy={
    "cards": "四张选项卡片按编号识别（01–04），不依赖 DOM 结构或类名。",
    "blocks": "每张卡片上带编号和 OPTION 的彩色色块；宽屏在卡片一端，窄屏为顶部横条。"},
  granularity_policy={
    "members": "四张卡片、四个色块判法相同的合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "按事实分条：背景图、白色覆盖、内容、字体；卡片宽度、形状、阴影、底色；色块所在端、斜边、颜色渐变、折角、色块文字；标题字形、标题颜色、圆点、说明、图标。",
    "same_fact": "功能与布局对同一事实各说一次的合为一条：背景图片（SR-01.C1）、KoHo 字体（SR-02.C2）、主题色与色块渐变（SR-04.C3）、5 个圆点（SR-05.C3）。"},
  measure_policy={
    "program_first": "背景图地址与铺放、字体、卡片宽度与形状、色块位置与颜色采样、文字内容与位置由程序测；程序不确定时交 Judge，不判 FAIL。",
    "judge": "白色覆盖的程度、阴影、斜边与折角、圆点渐淡是定性视觉条件，交 Judge；规则写最低判定标准，不预设数值阈值。",
    "qualitative_words": "“约 620px”“较小”“稍暗”“窄缝”“逐渐变淡”只按明显偏离判不满足；色名只判色系；断点“约 624px”只用于选视口，不作判定阈值。",
    "visibility": "被色块或折角挡住的卡片部分按看得见的部分判，这句写在判定文字里。"},
  prerequisites=[
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5", "SR-05.C5"], "when": "确认宽屏下没有色块时，色块的形状、颜色、折角与文字以及“图标在没有色块那一端”无法成立。"},
    {"upstream": "SR-04.C2", "downstream": ["SR-04.C4"], "when": "确认色块没有斜边时，斜边下半段的折角无法成立。"},
    {"upstream": "SR-02.C1", "downstream": ["SR-05.C1", "SR-05.C4", "SR-06.C3"], "when": "确认缺标题或说明时，只阻断涉及缺失部分的条件。"},
    {"upstream": "SR-01.C1", "downstream": ["SR-01.C2"], "when": "确认没有背景图时，图片“隐约可见”无法成立。"},
  ],
  forbidden_gates=None,
  merge_notes=[
    "四张卡片、四个色块判法相同的各合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "功能与布局对同一事实各说一次的合为一条：背景图片、KoHo 字体、主题色与色块渐变、5 个圆点。",
    "“竖直一列、相邻窄缝”在宽屏和窄屏判法相同，合为 SR-01.C4。",
    "标题的字形与颜色分两条（SR-05.C1、C2），一个看字形、一个读颜色。",
    "偏宽的合并：折角的“带有阴影”并入折角形状（SR-04.C4）；窄屏横条的“不再有斜边和折角”并入横条（SR-06.C2）；色块文字的白色并入色块文字排布（SR-04.C5）。",
  ],
  open_points=[
    "input 尚未经用户审核（input_draft）；你改 input 后规则跟着改。",
    "input 没有明说卡片从上到下的顺序，SR-01.C4 按功能“依次为 01……04”理解为 01 在最上；若不要求顺序请说。",
    "“卡片宽度固定（约 620px）”写了数值（input_problem.md 第 1 节）：规则只按明显偏离判，并加了 1600×800 视口比较是否固定。",
    "SR-02.C2 KoHo 字体依赖 Google Fonts 加载；云端或本地加载失败时记 UNRESOLVED。",
    "与 case-250 同一作者、同类题材（input_problem.md 第 2 节），是否都保留待你定。",
    "模块上限按 2 / 4 / 2 / 2 提议（页面背景内容字体 / 宽屏卡片与色块 / 宽屏文字区 / 窄屏）。",
  ],
)
sys.exit(rc)
