"""Builds cases/case-252-T1/rules_drafts/manual_v1/eval_rules.json and review.md (duet draft 2026-12-08)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
W = "宽屏（1280×800 视口）下："
P = "手机宽度（390×800 视口）下："

S = [
req("SR-01", "static", "页面背景、内容与横幅的排列", "page", [
  ev("C1", L, "整页背景为很浅的灰色", "page.background",
     "页面背景是很浅的灰色（接近白、略带灰）。纯白、中灰或深灰、彩色，或带渐变、纹理、图案的背景不满足。横幅的投影不算背景。",
     "computed_color", "program+judge", objs=["page.background"],
     note="程序读 html、body 与最外层容器的背景计算值，并在远离横幅处采样。"),
  ev("C2", F, "页面没有其他文字或界面元素", "page.content",
     "页面上只有四条横幅，没有标题、说明、导航、按钮或其他横幅以外的可见内容。多出任何其他内容的不满足。",
     "visual", "program+judge", objs=["page"], note="程序列出横幅以外的可见文字与元素，可疑处看截图。"),
  ev("C3", L, "四条横幅自上而下排成一列，彼此留有间隔", "banners.column",
     "在 1280×800 与 390×800 视口下，四条横幅都自上而下排成一列（01 在最上，往下依次为 02、03、04），相邻横幅之间留有间隔、不相接。任一视口下并排、顺序不对或相接重叠的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "phone"], objs=["banners"],
     note="两个视口判法相同，合为一条；顺序取自功能“从上到下依次为”。"),
  ev("C4", L, "每条下方带柔和的投影", "banners.shadow",
     "在 1280×800 与 390×800 视口下，每条横幅下方都有一片柔和的投影。没有投影、或是硬边投影的，不满足，按出错的横幅数在档内取值。",
     "visual", "judge", viewport=["desktop", "phone"], objs=["banners"], note="四条、两个视口判法相同，合为一条。"),
]),
req("SR-02", "static", "横幅文字", "banners.text", [
  ev("C1", F, "四条横幅，从上到下依次为：1. 编号“01”，标题“gingerbread”……说明“Liquorice plum topping chocolate lemon.”", "banners.content",
     W + "四条横幅从上到下依次为：编号“01”、标题“gingerbread”、说明“Pancake muffin chocolate syrup brownie.”；编号“02”、标题“brownie”、说明“Cake lemon berry muffin plum macaron.”；编号“03”、标题“ice cream”、说明“Wafer apple tart pie muffin gingerbread.”；编号“04”、标题“lava cake”、说明“Liquorice plum topping chocolate lemon.”。任一横幅缺项、文字不对或与编号对错的，不满足，按出错的横幅数在档内取值。大小写不计。",
     "text", "program+judge", objs=["banners"], note="四条横幅判法相同，合为一条；配色由 SR-03.C1 判。"),
  ev("C2", L, "文字为黑色", "banners.text_color",
     W + "标题与说明文字都是黑色（或近黑）。灰色、白色或彩色的，不满足，按出错的横幅数在档内取值。圆标里的编号颜色由 SR-03.C3 判。",
     "computed_color", "program+judge", objs=["banners"]),
  ev("C3", L, "无衬线字体，标题为粗体，说明为常规字重", "banners.font",
     W + "标题与说明都是无衬线字体；标题是粗体，说明是常规字重（不加粗）。衬线、手写等字体，标题不加粗或说明也加粗的，不满足，按出错的项数在档内取值。",
     "visual", "program+judge", objs=["banners"], note="同一句的字体与字重合为一条；程序读 font-weight 与 font-family，字形边界交 Judge。"),
  ev("C4", L, "说明在标题下一行", "banners.desc_line",
     W + "每条横幅的说明文字在标题的下一行（标题之下、紧接着）。说明与标题在同一行、在标题上方或隔得很远的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
]),
req("SR-03", "static", "配色与编号", "banners.color", [
  ev("C1", [F, L], "每条横幅的彩色细线和编号圆标都使用该条的配色", "banners.scheme",
     W + "每条横幅的彩色细线和编号圆标都用该条的配色，四条依次为：01 橙红、02 青绿、03 深棕、04 草绿。任一横幅的细线或圆标色系不对、或细线与圆标不同色系的，不满足，按出错的横幅数在档内取值。只判色系。" + VIS,
     "computed_color", "program+judge", objs=["banners"],
     note="功能的“橙红配色、青绿配色……”与布局“使用该条的配色”同一事实，合为一条；被斜切标签压住的细线不采样。"),
  ev("C2", L, "从上方的浅色渐变到下方的深色", "banners.scheme_gradient",
     W + "彩色细线和编号圆标的颜色都是上下方向的渐变：上方较浅、下方较深。纯色、左右渐变或上深下浅的，不满足，按出错的横幅数在档内取值。" + VIS,
     "visual", "program+judge", objs=["banners"], note="细线与圆标判法相同，合为一条；程序在上下两端采样比较明度。"),
  ev("C3", L, "编号为白色，在圆标内居中", "banners.number",
     W + "圆标里的编号是白色，在圆标内水平和竖直都居中。编号不是白色、或明显偏离圆标中心的，不满足，按出错的圆标数在档内取值。",
     "geometry", "program+judge", objs=["banners"], note="部件与同一处说明的颜色合为一条（同 case-237 SR-05.C3）。"),
]),
req("SR-04", "static", "宽屏下的横幅", "banners.wide", [
  ev("C1", L, "横幅宽度固定、不随视口变宽（1280 宽的视口中约占六成）", "banners.width",
     "在 1280×800 与 1600×800 视口下测横幅宽度：两者基本相同（不随视口变宽）；在 1280×800 下约占视口宽度的六成。随视口变宽、占满视口或明显窄于一半的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport=["desktop", "wide"], objs=["banners"], note="“约六成”只判明显偏离；程序报告两个视口下的宽度与占比。"),
  ev("C2", L, "水平居中", "banners.center",
     W + "四条横幅都在视口中水平居中，左右留白基本相等。明显偏向一侧的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C3", L, "横幅为两端全圆的胶囊形", "banners.capsule",
     W + "每条横幅的外框是两端全圆的胶囊形。直角、小圆角或只有一端圆的，不满足，按出错的横幅数在档内取值。" + VIS,
     "geometry", "program+judge", objs=["banners"]),
  ev("C4", [F, L], "外框内嵌一圈彩色细线，细线内为上灰下白渐变的底板，底板右端圆角", "banners.layers",
     W + "每条横幅由外到内是三层：外框、外框内嵌的一圈彩色细线、细线内的底板；底板右端是圆角。缺任一层、彩色细线不是沿外框一圈（只有一段或是粗色带）、或底板右端是直角的，不满足，按出错的横幅数在档内取值。" + VIS,
     "visual", "judge", objs=["banners"],
     note="功能“由外框、一圈彩色细线、底板……组成”与布局的层次同一事实，合为一条；渐变方向见 C5。"),
  ev("C5", L, "外框为白到浅灰的上下渐变……细线内为上灰下白渐变的底板", "banners.layer_gradient",
     W + "外框是上下方向的渐变：上白、下浅灰；底板也是上下方向的渐变，但方向相反：上灰、下白。任一层是纯色、左右渐变或方向反了的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "program+judge", objs=["banners"], note="同一句里外框与底板的渐变方向判法相同，合为一条。"),
]),
req("SR-05", "static", "宽屏下的编号圆标与斜切标签", "banners.wide_parts", [
  ev("C1", L, "编号圆标位于横幅左端、竖直居中，较大", "disc.position",
     W + "编号圆标在横幅左端，竖直居中，尺寸较大（明显大于标题文字的高度）。在右端或中部、明显偏上偏下、或与文字差不多大的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
  ev("C2", L, "外面包着一圈浅灰色圆环，圆标下沿有一条较暗的弧带", "disc.ring",
     W + "圆标外面包着一圈浅灰色圆环；圆标下沿有一条比圆标颜色更暗的弧带。缺圆环、圆环不是浅灰、或缺下沿暗弧的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["banners"], note="四个圆标判法相同；同一句的圆环与暗弧合为一条。"),
  ev("C3", [F, L], "圆标右侧有一块白到浅灰渐变的斜切标签，从横幅顶边贯通到底边，右缘为自左上向右下的斜边", "tag.shape",
     W + "圆标右侧有一块斜切标签，颜色是白到浅灰的渐变；它从横幅顶边贯通到底边，右缘是一条自左上向右下的斜边。缺标签、没有贯通上下、右缘是竖直线或斜向相反（自左下向右上）、或是彩色的，不满足，按出错的横幅数在档内取值。",
     "visual", "program+judge", objs=["banners"], note="功能“宽屏版式下每条还有一块斜切标签”与布局同一事实，合为一条。"),
  ev("C4", L, "标签压在彩色细线和底板的左段之上，被压住的彩色细线不可见", "tag.cover",
     W + "斜切标签压在彩色细线和底板的左段上面：标签所在范围里看不到彩色细线，底板的左段被标签盖住。彩色细线从标签上面穿过或透出来、或标签在底板下面的，不满足，按出错的横幅数在档内取值。",
     "visual", "judge", objs=["banners"]),
  ev("C5", L, "标题和说明位于斜边右侧，标题在横幅上半部", "text.wide",
     W + "标题和说明都在斜切标签斜边的右侧，标题在横幅的上半部。文字压在标签上、在斜边左侧、或标题在下半部的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", objs=["banners"]),
]),
req("SR-06", "static", "手机宽度版式", "banners.phone", [
  ev("C1", L, "横幅变为占满视口宽度的直角矩形卡片，外框和彩色细线都是直角，没有斜切标签", "banners.phone.shape",
     P + "每条横幅是占满视口宽度的直角矩形卡片：外框和彩色细线都是直角，没有斜切标签。没有占满宽度、仍有圆角或胶囊两端、仍有斜切标签的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport="phone", objs=["banners"], note="同一句说窄屏卡片的形态，合为一条。"),
  ev("C2", L, "编号圆标缩小到约与标题文字同高、没有外圈圆环，位于标题左侧同一行", "disc.phone",
     P + "编号圆标缩小到大约与标题文字一样高，没有外圈圆环，位于标题左侧、与标题同一行。圆标仍然很大、仍有外圈圆环、或不在标题左侧同一行的，不满足，按出错的项数在档内取值。",
     "geometry", "program+judge", viewport="phone", objs=["banners"]),
  ev("C3", L, "说明从卡片左侧开始，占满卡片宽度", "desc.phone",
     P + "说明文字从卡片左侧开始（不缩进到圆标右侧），横向占满卡片宽度（两侧只留正常内边距）。说明缩在右侧一栏或只占一半宽度的，不满足，按出错的横幅数在档内取值。",
     "geometry", "program+judge", viewport="phone", objs=["banners"]),
]),
]

D = [
req("DR-01", "dynamic", "准静态", "page.static", [
  ev("C1", F, "页面完全静止，没有动画，也没有悬停、点击等交互效果", "page.static",
     "在 1280×800 视口下，页面加载 1 秒后静置 2 秒，前后两张截图相同；再在一条横幅上悬停、点击各一次，每次等 1 秒截图，画面与静置时相同。任何可见变化（动画、悬停或点击引起的变化）都不满足。",
     "interaction_visual", "program+judge", state="idle_then_pointer", objs=["page"],
     note="静止与无交互同一句，合为一条（同 case-237 DR-03，另加一次悬停与点击）。"),
]),
]

modules = [
  {"id": "M1", "name": "页面与准静态", "cap": 1.5, "requirements": ["SR-01", "DR-01"]},
  {"id": "M2", "name": "文字、配色与编号", "cap": 2, "requirements": ["SR-02", "SR-03"]},
  {"id": "M3", "name": "宽屏的胶囊横幅、圆标与斜切标签", "cap": 4.5, "requirements": ["SR-04", "SR-05"]},
  {"id": "M4", "name": "手机宽度版式", "cap": 2, "requirements": ["SR-06"]},
]

rc = build(
  "case-252-T1", "T1", S, D, modules,
  "作品难点在宽屏的胶囊外框多层渐变、圆标与斜切标签压层（README“特色：斜切编号条、圆标压层”），给 4.5；手机宽度版式是来源主题之一，给 2；文字、配色与编号 2；页面与准静态 1.5。",
  input_note="2026-11-24 duet 由 GT 写出的草稿，尚未经用户审核；本草稿按当前 input 写。",
  source_policy={
    "requirements": "input.json only；没有常识条件。functional“页面完全静止……”写成 DR-01 准静态。functional 的部件组成句并入 SR-04.C4（层次）与 SR-05.C3（斜切标签）。forbidden 为空，不另立禁令。",
    "gt": "ground_truth.html = source.html 只删 CodePen 样板（README“GT 相对来源的改动”）。GT 只用于理解措辞与锚点绑定，不作要求来源。",
    "model_outputs": "No model output exists or was read when drafting these rules."},
  render_baseline={"status": "NOT_FROZEN", "states": ["default", "idle_then_pointer"],
    "viewports": {"desktop": [1280, 800], "wide": [1600, 800], "phone": [390, 800]},
    "note": "input 写了宽屏（桌面宽屏）与窄屏（手机宽度）两套版式，没写切换宽度：desktop 1280×800 为宽屏主视口；wide 1600×800 只用于 SR-04.C1（宽度固定）；phone 390×800 用于 SR-06 全部，SR-01.C3、C4 在 desktop 与 phone 都测。其余条件只在 desktop。悬停、点击后等 1 秒再截图。页面若比视口高，采整页截图。",
    "resources": "页面无需外部资源；模型若引用外部资源且加载失败影响判定，记 UNRESOLVED。"},
  member_policy={
    "banners": "四条横幅按编号识别（01–04），不依赖 DOM 结构或类名。每条含外框、彩色细线、底板、编号圆标、标题、说明，宽屏另有斜切标签。"},
  granularity_policy={
    "members": "四条横幅判法相同的合为一条，任一成员不满足即不满足，按出错的横幅数在档内取值。",
    "facts": "按事实分条：内容、文字颜色、字体字重、说明位置；配色、渐变方向、编号；宽度、居中、胶囊、层次、两层渐变；圆标位置、圆环与暗弧、标签形状、标签压层、文字位置；手机宽度的卡片形态、圆标、说明。",
    "same_fact": "功能与布局对同一事实各说一次的合为一条：配色（SR-03.C1）、层次（SR-04.C4）、斜切标签（SR-05.C3）。functional 的“完全静止、没有动画和交互”合为 DR-01。"},
  measure_policy={
    "program_first": "背景与各部件颜色采样、横幅宽度与居中、圆角、文字内容与字重、各部件的相对位置由程序测；程序不确定时交 Judge，不判 FAIL。",
    "judge": "多层渐变、圆标外圈与暗弧、斜切标签的斜边方向与压层、投影是定性视觉条件，交 Judge；规则写最低判定标准，不预设数值阈值。",
    "qualitative_words": "“约占六成”“较大”“约与标题文字同高”“很浅的灰色”“柔和”只按明显偏离判不满足；色名只判色系。",
    "visibility": "被斜切标签和圆标压住的彩色细线、底板按看得见的部分判，这句写在判定文字里。"},
  prerequisites=[
    {"upstream": "SR-05.C3", "downstream": ["SR-05.C4", "SR-05.C5"], "when": "确认宽屏下没有斜切标签时，标签压层与“文字在斜边右侧”无法成立。"},
    {"upstream": "SR-04.C4", "downstream": ["SR-04.C5", "SR-03.C1", "SR-03.C2", "SR-05.C4"], "when": "确认缺外框、彩色细线或底板时，只阻断涉及缺失层的条件。"},
    {"upstream": "SR-05.C1", "downstream": ["SR-05.C2", "SR-03.C3"], "when": "确认宽屏下没有编号圆标时，圆标的外观与编号无法成立。"},
    {"upstream": "SR-02.C1", "downstream": ["SR-02.C4", "SR-05.C5", "SR-06.C3"], "when": "确认缺标题或说明时，只阻断涉及缺失部分的条件。"},
  ],
  forbidden_gates=None,
  merge_notes=[
    "四条横幅判法相同的各合为一条，任一成员不满足即不满足，按出错的横幅数在档内取值。",
    "功能与布局对同一事实各说一次的合为一条：配色、横幅层次、斜切标签；functional 的静止与无交互合为 DR-01。",
    "同一句里并列、判法相同的合为一条：彩色细线与圆标的渐变方向（SR-03.C2）、外框与底板的渐变（SR-04.C5）、圆标外圈与暗弧（SR-05.C2）。",
    "“排成一列、留有间隔”“下方投影”在两个视口判法相同，各合为一条（SR-01.C3、C4）。",
    "偏宽的合并：手机宽度卡片的“占满宽度、直角、没有斜切标签”合为 SR-06.C1；编号的白色与居中合为 SR-03.C3。",
  ],
  open_points=[
    "input 尚未经用户审核（input_draft）；你改 input 后规则跟着改。",
    "窄屏一段是否保留（input_problem.md 第 4 节第 1 条）；若删，SR-06 与 SR-01.C3、C4 的 phone 视口一起去掉。input 没写切换宽度，手机宽度取 390×800。",
    "“页面完全静止……”写在 functional 末尾（不是 motion_constraints），仍按 DR-01 准静态处理；若你把它挪进 motion，规则只改来源字段。",
    "“横幅宽度固定、不随视口变宽”加了 1600×800 视口比较；“约占六成”只按明显偏离判。",
    "作品难度是否足够（input_problem.md 第 4 节第 2 条）待你定。",
    "模块上限按 1.5 / 2 / 4.5 / 2 提议（页面与准静态 / 文字配色编号 / 宽屏横幅圆标标签 / 手机宽度）。",
  ],
)
sys.exit(rc)
