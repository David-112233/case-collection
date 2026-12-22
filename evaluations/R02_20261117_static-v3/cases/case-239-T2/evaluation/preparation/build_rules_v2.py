"""Builds cases/case-239-T2/rules_drafts/manual_v2/ (2026-12-22, frozen on the user's words; see common_v2.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build
from common_v2 import COMMON, INTRO

VIS = "被其他部件挡住、看不清的部分按看得见的部分判，看不见的不因此判不满足。"
BOTH = ["desktop", "narrow"]

S = [
req("SR-01", "static", "页面、视角与磁带的位置、大小", "page", [
  ev("C1", L, "页面背景为纯色明亮的天蓝色", "page.background",
     "页面背景是单一纯色的明亮天蓝色（偏蓝的亮色）。白色、灰色、深蓝、青绿或其他色相，以及带渐变、纹理、图案的背景不满足。地面投影不算背景。",
     "computed_color", "judge", objs=["page.background"]),
  ev("C2", L, "磁带位于视口正中", "cassette.position",
     "在 1280×800 和 1000×800 两个视口下，磁带（不含投影）可见包围盒的中心都与视口中心基本重合。透视带来的少量偏差不算偏离；任一视口明显靠向一侧或一角即不满足，按出错的视口数在档内取值。",
     "geometry", "judge", viewport=BOTH, objs=["cassette"]),
  ev("C3", L, "随视口宽度等比缩放", "cassette.scale",
     "1000×800 视口下磁带（不含投影）的宽和高约为 1280×800 时的 1000/1280（约 0.78 倍），宽高比不变。大小固定、只随高度或较短边缩放（两个视口高度相同，大小就不会变）、缩放时变形的，不满足。",
     "geometry", "judge", viewport=BOTH, objs=["cassette"]),
  ev("C4", L, "页面不出现滚动条", "page.scrollbars",
     "1280×800、1000×800 的默认状态和 1280×800 的悬停状态下，页面都没有横向或纵向滚动条（文档没有超出视口、或已隐藏溢出）。任一状态出现滚动条即不满足。",
     "geometry", "judge", viewport=BOTH, state="default,hover", objs=["page"], note="manual_v1 的门禁 G5.3 改为普通条件，来源是 layout 原文。"),
  ev("C5", [F, L], "磁带以长边着地竖立", "cassette.stand",
     "画面中只有一盒磁带，它是有厚度的立体模型，以长边着地竖立在地面上：长边在下、贴着地面（或投影起点），正面竖直朝向观者。平躺、以短边立着、悬空倾斜，或是没有厚度的平面图的，不满足。",
     "visual", "judge", objs=["cassette"]),
  ev("C6", L, "视线略高于磁带，透视很弱：正面朝向观者、稍偏向左，还能看到右侧端面和很窄的一条顶面", "cassette.view",
     "视角从略高于磁带、偏右一点的位置看过去：正面朝向观者稍偏左，占磁带可见画面的大部分；正面右侧能看到窄的右端面，上方能看到一条很窄的顶面；看不到背面和左端面。透视很弱：平行的棱几乎平行，没有明显近大远小。正对正面看不到端面或顶面、能看到左端面或背面、端面或顶面宽得与正面相当、明显俯视或仰视、透视变形明显的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette"], note="manual_v1 的 SR-01.C5（视角）与 C6（透视很弱）同句，合为一条。"),
  ev("C7", L, "正面的上下边缘从左往右略微向下斜", "cassette.tilt",
     "正面的上边缘和下边缘都不是水平的，而是从左往右略微向下倾斜（右端比左端低一点）。完全水平、向上倾斜或倾斜得很陡的，不满足。",
     "geometry", "judge", objs=["cassette"]),
]),
req("SR-02", "static", "外壳与角螺丝", "cassette.shell", [
  ev("C1", F, "扁平的长方体外壳", "cassette.shell.shape",
     "外壳是一个扁平的长方体：正面宽度明显大于高度，厚度（看得到的端面、顶面宽度）很薄，远小于高度。正方形、竖长、厚盒子或看不出是长方体的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.shell"], note="宽大于高来自“以长边着地”，薄由“扁平”与真实磁带推出。"),
  ev("C2", L, "外壳为近黑的深灰色，磁头区略浅……光从左侧低低地照过来", "cassette.shell.color",
     "外壳是近黑的深灰色；三个可见面明暗不同，符合光从左侧照来：朝左偏的正面最亮（仍是深灰），背光的右端面最暗、接近纯黑，被光掠过的顶面介于两者之间。外壳是浅色或彩色、三个面一样亮、或明暗顺序不对的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.shell"], note="各面明暗由“光从左侧低低地照过来”推出。"),
  ev("C3", F, "正面四角各有一颗小螺丝", "cassette.screws",
     "正面四个角上各有一颗小螺丝，每颗都贴近所在的角。少于或多于四颗、明显离开角落或大得不像小螺丝的，不满足，按出错的螺丝数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.shell"]),
]),
req("SR-03", "static", "文字", "cassette.text", [
  ev("C1", [F, L], "正面左上部的一行小字“Missy Elliott Mix”", "cassette.text.content",
     "外壳正面左上角附近有一行小号文字“Missy Elliott Mix”，不贴着边缘。缺文字、文字不对、不在左上角附近、贴着边缘或字号大到占正面很大一块的，不满足，按出错的项数在档内取值。大小写不计。",
     "visual", "judge", objs=["cassette"], note="位置来自 layout“文字靠近正面左上角”；不贴边是常识。"),
  ev("C2", L, "文字为鲜亮的黄绿色", "cassette.text.color",
     "这行文字是鲜亮的黄绿色（偏黄的亮绿）。白色、灰色、纯黄、深绿或其他色相，或颜色暗淡发灰的，不满足。",
     "computed_color", "judge", objs=["cassette"]),
  ev("C3", L, "无衬线字体", "cassette.text.font",
     "这行文字是无衬线字体。衬线字体、手写体、等宽字体的不满足。",
     "visual", "judge", objs=["cassette"]),
]),
req("SR-04", "static", "窗与卷轴", "cassette.window", [
  ev("C1", [F, L], "窗大致在正面正中", "cassette.window.position",
     "正面中部有一条横向长条形的窗（宽明显大于高），大致位于正面正中。缺窗、竖向、明显偏离正中的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["cassette.window"], note="横向长条来自功能“一条横向长窗”。"),
  ev("C2", L, "比正面短得多", "cassette.window.length",
     "窗的长度明显短于正面宽度，左右两端离正面边缘各留出一段。与正面差不多宽或更宽的，不满足。",
     "geometry", "judge", objs=["cassette.window"]),
  ev("C3", [F, L], "两个卷轴靠近窗的两端", "cassette.reels.position",
     "窗里左右各有一个圆形卷轴，左边的靠近窗左端，右边的靠近窗右端。少于两个、不是圆形、挤在中间或在窗外的，不满足，按出错的卷轴数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.window"]),
  ev("C4", F, "窗里左右各有一个卷轴", "cassette.reels.teeth",
     "每个卷轴上看得出一圈齿（沿圆周排列的短条或齿，在卷轴侧边或中心孔周围均可），像真实磁带的卷轴。任一卷轴看不出齿即不满足，按出错的卷轴数在档内取值。齿很小、看不清时按看得见的部分判。" + VIS,
     "visual", "judge", objs=["cassette.window"], note="卷轴带齿由真实磁带推出；manual_v1 的“外圈一道细环”及其黑色已删。"),
  ev("C5", L, "窗里为深色，卷轴为暗黄色", "cassette.window.color",
     "窗里（卷轴以外的部分）是深色；两个卷轴是暗黄色（偏暗的黄色，不是亮黄、橙或绿）。任一成员颜色不对即不满足，按出错的成员数在档内取值。" + VIS,
     "computed_color", "judge", objs=["cassette.window"]),
]),
req("SR-05", "static", "磁头区与螺丝颜色", "cassette.head", [
  ev("C1", [F, L], "正面下沿中部一块略微凸出的梯形磁头区", "cassette.head.shape",
     "正面下沿正中有一块上窄下宽的梯形磁头区：底边贴着外壳下沿，明显窄于正面，并从正面略微凸出（看得出一点厚度或高差）。缺磁头区、不是梯形、上宽下窄、不居中、底边离开下沿、与正面差不多宽、完全平贴看不出凸出的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.head"], note="上窄下宽、底边贴下沿来自 layout；“明显窄于正面”由“中部一块”推出。"),
  ev("C2", F, "上面有2个圆孔，两孔之间有一颗小螺丝", "cassette.head.parts",
     "磁头区上有 2 个圆孔，两孔之间有一颗小螺丝。孔数不是 2、不是圆孔、缺中间螺丝或螺丝不在两孔之间的，不满足，按出错的项数在档内取值。" + VIS,
     "visual", "judge", objs=["cassette.head"]),
  ev("C3", L, "磁头区略浅，圆孔和螺丝更深", "cassette.head.color",
     "磁头区是深灰色，比外壳正面略浅；磁头区上的圆孔和所有螺丝（四角四颗与磁头区一颗）比外壳正面更深。磁头区比正面暗或明显发白、圆孔或螺丝不比正面深或是彩色的，不满足，按出错的项数在档内取值。" + VIS,
     "computed_color", "judge", objs=["cassette.head"]),
]),
req("SR-06", "static", "地面投影（默认状态）", "shadow", [
  ev("C1", L, "光从左侧低低地照过来，投影为半透明的深色，向画面右侧伸出较长一段", "shadow.shape",
     "地面上有磁带的投影：从磁带底部开始，沿地面向画面右侧伸出较长一段（光从左侧低照的长影子）。没有投影、伸向左侧或上方、只是磁带下方一圈很短的阴影的，不满足。",
     "visual", "judge", objs=["shadow"], note="manual_v1 的“一端收尖的斜长四边形”已删。"),
  ev("C2", L, "投影为半透明的深色", "shadow.color",
     "投影是半透明的深色，比天蓝色背景明显更暗，又能看出是背景色被压暗（不是不透明的纯黑或灰块）。与背景差不多亮、不透明或是彩色的，不满足，按出错的项数在档内取值。",
     "computed_color", "judge", objs=["shadow"]),
  ev("C3", L, "边缘清晰", "shadow.edge",
     "默认状态（鼠标不在磁带上）下，投影边缘清晰，没有明显模糊或向外扩散的晕边。",
     "visual", "judge", objs=["shadow"]),
]),
]

D = [
req("DR-01", "dynamic", "悬停磁带时抬起", "cassette.hover", [
  ev("C1", M, "鼠标悬停在磁带上时，磁带竖直向上抬起一小段，离开地面", "cassette.hover.lift",
     "鼠标移到磁带正面中部，等 1 秒：磁带整体（外壳及其上所有部件）竖直向上移动一小段，底边离开地面，与投影起点之间出现空隙；投影不跟着上移。磁带不动、左右或斜向移动、只有部分部件移动、以缩放或旋转代替、抬起很多的，不满足，按出错的项数在档内取值。",
     "visual", "judge", state="hover", objs=["cassette", "shadow"]),
  ev("C2", M, "投影变淡、边缘变模糊", "shadow.hover",
     "悬停状态下（同 C1 的截图），地面投影比默认状态明显变淡，边缘变得模糊。投影不变、反而变深、只变淡不模糊或只模糊不变淡、投影消失的，不满足，按出错的项数在档内取值。",
     "visual", "judge", state="hover", objs=["shadow"]),
  ev("C3", M, "鼠标移开后恢复原样", "cassette.unhover",
     "悬停后把鼠标移到页面空白处，等 1 秒：磁带回到原位、底边贴着地面，投影恢复默认的深浅和清晰边缘，与默认截图基本一致。任一项没恢复即不满足，按没恢复的项数在档内取值。",
     "visual", "judge", state="unhover", objs=["cassette", "shadow"]),
]),
req("DR-02", "dynamic", "准静态", "page", [
  ev("C1", B, "准静态", "page.static",
     "除悬停磁带时的抬起和投影变化外，页面没有其他动画或交互：默认和悬停状态各静置 2 秒，前后截图相同（卷轴不转动，没有持续或循环动画）；在磁带上点击一次后，除悬停效果外画面不变。悬停后 1 秒内完成的一次性过渡不算。有任何其他可见变化的，不满足。",
     "visual", "judge", state="idle,hover_idle,click", objs=["page"], note="manual_v1 的门禁 G5.4 改为普通条件，来源是 business_background“准静态”。"),
]),
]

modules = [
  {"id": "M1", "name": "页面与视角", "cap": 1, "requirements": ["SR-01"]},
  {"id": "M2", "name": "磁带部件与投影（外壳、文字、窗与卷轴、磁头区、投影）", "cap": 7, "requirements": ["SR-02", "SR-03", "SR-04", "SR-05", "SR-06"]},
  {"id": "M3", "name": "悬停交互与准静态", "cap": 2, "requirements": ["DR-01", "DR-02"]},
]

rc = build(
  "case-239-T2", "T2", S, D, modules,
  "按 236/237 的“页面与视角 1、主体 7、交互 2”（duet 2026-12-08 提议）。forbidden 清空后，“准静态”并入交互模块。",
  input_note="input v3（2026-12-08 duet 按精简版 input-creator 改写），用户 2026-12-22 通过。",
  source_policy={
    "requirements": "input.json v3，加上常识和真实磁带的公开知识（每处在 note 里写明）。forbidden 为空，没有门禁 G5.n；“不出现滚动条”“准静态”写成 SR-01.C4、DR-02。",
    "gt": "GT 只用于自测，不作要求来源。",
    "model_outputs": "Frozen before any model output of this case was read."},
  render_baseline={"status": "FROZEN", "states": ["default", "hover_cassette", "unhover", "idle", "click"],
    "viewports": {"desktop": [1280, 800], "narrow": [1000, 800]},
    "note": "narrow 只用于 SR-01.C2、C3、C4。hover_cassette：鼠标移到磁带正面中部后等 1 秒；unhover：再移到页面左上角空白处等 1 秒。",
    "resources": "外部脚本或字体加载失败影响判定的记 UNRESOLVED。"},
  member_policy={
    "cassette": "磁带指外壳及其上的文字、窗、卷轴、磁头区、螺丝，不含地面投影。",
    "shadow": "投影指地面上从磁带底部向右伸出的深色区域；可以由几块拼成，按整体判。",
    "screws": "螺丝包括正面四角四颗和磁头区两孔之间一颗；位置分别由 SR-02.C3 与 SR-05.C2 判，颜色由 SR-05.C3 判。"},
  granularity_policy={
    "members": "同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "部件的存在、位置、颜色分开。",
    "same_fact": "功能与布局对同一部件各说一次的合为一条。"},
  measure_policy={
    "judge": "本轮由 Claude 看截图、读 DOM 计算样式与几何逐条判定（用户 2026-12-22 指示，不调用 Judge API）。",
    "qualitative_words": "“正中”“略高”“稍偏”“很窄”“短得多”“一小段”“较长”只按明显偏离判不满足；色名只判色系。",
    "visibility": "被其他部件挡住、看不清的成员按看得见的部分判，看不见的不因此判不满足。"},
  prerequisites=[
    {"upstream": "SR-02.C1", "downstream": ["SR-01.C6", "SR-01.C7", "SR-02.C2", "SR-02.C3", "SR-03.*", "SR-04.*", "SR-05.*"], "when": "确认没有可辨认的立体外壳时，只阻断涉及缺失部分的条件。"},
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5"], "when": "确认没有窗时，窗长、卷轴及窗内颜色无法成立。"},
    {"upstream": "SR-04.C3", "downstream": ["SR-04.C4", "SR-04.C5"], "when": "确认没有卷轴时，卷轴的齿与颜色无法成立；只阻断卷轴成员。"},
    {"upstream": "SR-05.C1", "downstream": ["SR-05.C2", "SR-05.C3"], "when": "确认没有磁头区时，磁头区上的孔、螺丝与颜色无法成立；角螺丝颜色照常判。"},
    {"upstream": "SR-06.C1", "downstream": ["SR-06.C2", "SR-06.C3", "DR-01.C2", "DR-01.C3"], "when": "确认没有地面投影时，投影外观与悬停变化无法成立；DR-01.C3 只阻断投影恢复这一项。"},
  ],
  merge_notes=[
    "manual_v1 → v2：删 G5.1（不得用图片等，input 无依据）、G5.2（没有其他元素，废话）、SR-04.C4 的“外圈一道细环”、SR-04.C5 的细环黑色、SR-06.C1 的“一端收尖的四边形”。",
    "G5.3（无滚动条）改为 SR-01.C4，G5.4（无其他动画）改为 DR-02；SR-01.C5 与 C6 同句合为 SR-01.C6。",
  ],
  review_intro=INTRO,
  **COMMON,
)
sys.exit(rc)
