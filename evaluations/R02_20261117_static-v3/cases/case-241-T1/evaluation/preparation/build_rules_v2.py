"""Builds cases/case-241-T1/rules_drafts/manual_v2/ (2026-12-22, frozen on the user's words; see common_v2.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_draft_lib import B, F, L, M, X, ev, req, build
from common_v2 import COMMON, INTRO

TEXT = "Lorem ipsum, dolor sit amet consectetur adipisicing elit. Error similique unde eius magnam, aliquam ducimus!"

S = [
req("SR-01", "static", "页面背景与位置", "page", [
  ev("C1", L, "页面背景为浅灰色", "page.background",
     "页面背景是浅灰色（明度高的中性灰）。白色、深灰、彩色，或带渐变、纹理、图案的背景不满足。圆环的白色圆面不算背景。",
     "computed_color", "judge", objs=["page.background"]),
  ev("C2", L, "圆圈整体在页面中水平居中", "circles.position",
     "在 1280×800 视口下，六个圆圈合起来的包围盒水平居中，左右留白基本相等（文字块、连线和小圆点不计入）。明显偏左或偏右的不满足。",
     "geometry", "judge", objs=["circles"]),
]),
req("SR-02", "static", "圆圈的排列与大小", "circles", [
  ev("C1", L, "从左到右分4列：第1列为圆圈1；第2列上为圆圈3、下为圆圈2；第3列上为圆圈4、下为圆圈5；第4列为圆圈6", "circles.columns",
     "圆圈从左到右排成 4 列：最左一列只有圆圈 1；第二列上方是圆圈 3、下方是圆圈 2；第三列上方是圆圈 4、下方是圆圈 5；最右一列只有圆圈 6。任一圆圈所在的列或上下位置不对，不满足，按位置不对的圆圈数在档内取值。",
     "geometry", "judge", objs=["circles"], note="manual_v1 的“五列”是 input 笔误，v3 改为 4 列。"),
  ev("C2", L, "圆圈1和6在中间高度", "circles.ends",
     "圆圈 1 和圆圈 6 的圆心在竖直方向位于整组圆圈的中部，大致在第二、三列上下两个圆圈之间的高度。明显靠上或靠下（与某一排圆圈同高）的不满足，按出错的圆圈数在档内取值。",
     "geometry", "judge", objs=["circles"]),
  ev("C3", L, "第2、3列的上下两个圆圈左右错开一点，实心圆偏左", "circles.offset",
     "第二列和第三列各自上下两个圆圈不在同一竖直线上，而是左右错开一点：实心圆（圆圈 2、4）比同列的圆环（圆圈 3、5）靠左。任一列没有错开或方向相反的，不满足，按出错的列数在档内取值。",
     "geometry", "judge", objs=["circles"]),
  ev("C4", L, "实心圆直径大约是圆环的三分之二", "circles.size",
     "两个实心圆（圆圈 2、4）的直径大约是圆环（圆圈 1、3、5、6）外径的三分之二。只判明显偏离：实心圆与圆环一样大、比圆环大，或小到不足圆环的一半，按出错的圆圈数在档内取值。",
     "geometry", "judge", objs=["circles"], note="manual_v1 的“约 200 像素、约 130 像素”与 input v3 冲突，改为比例。"),
]),
req("SR-03", "static", "圆圈的样式、编号与颜色", "circles.style", [
  ev("C1", F, "圆圈编号1到6，其中1、3、5、6是圆环，2、4是实心圆，编号在圆圈正中", "circles.numbers",
     "六个圆圈各写着一个编号，依次为 1 至 6（与 SR-02.C1 的位置对应），编号在圆圈正中；圆圈 1、3、5、6 是圆环，圆圈 2、4 是实心圆。缺编号、编号重复或错位、编号明显不在圆心、圆圈类型不对的，不满足，按出错的圆圈数在档内取值。",
     "visual", "judge", objs=["circles"]),
  ev("C2", L, "圆环中间为白色圆面，外圈是一道粗色环", "circles.ring",
     "每个圆环中间是白色圆面，外圈是一道粗的彩色色环（明显比描边粗，又不占去大半圆面）。圆环没有白面、色环细如描边或粗到占去大半圆面的，不满足，按出错的圆环数在档内取值。",
     "visual", "judge", objs=["circles"], note="manual_v1 的“约为直径的十分之一”已删。"),
  ev("C3", L, "色环内侧有一圈柔和的阴影，像凹下去的圆盘", "circles.inset",
     "每个圆环的色环内侧有一圈柔和的阴影，让白色圆面看起来像凹下去的圆盘。没有阴影、阴影在圆环外侧，或是生硬的实线圈的，不满足，按出错的圆环数在档内取值。",
     "visual", "judge", objs=["circles"]),
  ev("C4", L, "圆圈的颜色从1到6由灰蓝逐渐变为鲜亮的青色", "circles.colors",
     "六个圆圈的颜色（圆环看色环，实心圆看填充）各不相同，从 1 到 6 由灰蓝逐渐变为鲜亮的青色：1 最灰、偏蓝，越往后越鲜亮、越青，6 是鲜亮的青色。色系明显不对（如红、黄、紫）、顺序上明显不是由灰变鲜亮、或六个颜色一样的，不满足，按出错的圆圈数在档内取值。相邻两色差别小是正常的，只判色系与整体趋势。",
     "visual", "judge", objs=["circles"], note="manual_v1 逐个点名的中间色（灰绿、灰青、青、亮青）已删。"),
  ev("C5", L, "编号为黑色；实心圆整块填色，编号为白色", "circles.number_color",
     "圆环（1、3、5、6）中央的编号是黑色（或近黑）；实心圆（2、4）整块填色，中央的编号是白色。任一编号颜色不对、实心圆没有整块填色的，不满足，按出错的圆圈数在档内取值。",
     "computed_color", "judge", objs=["circles"]),
  ev("C6", L, "编号都是斜体，实心圆里的略小", "circles.number_style",
     "六个编号都是斜体数字，字号醒目（在圆面里显得大）；实心圆里的编号略小于圆环里的。直体、编号很小（远小于圆面）或实心圆编号比圆环编号还大的，不满足，按出错的编号数在档内取值。",
     "visual", "judge", objs=["circles"], note="“醒目”由“实心圆里的略小”与编号作为主体内容推出。"),
]),
req("SR-04", "static", "文字块", "blocks", [
  ev("C1", F, "从上到下为：标题“N Location”（N为该圆圈的编号）、小标题“option infographic”、正文“" + TEXT + "”", "blocks.content",
     "每个圆圈各连着一个文字块，共六个；每块从上到下是：标题“N Location”（N 与对应圆圈的编号相同）、小标题“option infographic”、正文“" + TEXT + "”。缺块、缺行、文字不对、N 与圆圈编号不符或三行顺序不对的，不满足，按出错的文字块数在档内取值。大小写和标点写法不计。",
     "text", "judge", objs=["blocks"]),
  ev("C2", L, "文字块大约和圆环一样宽", "blocks.width",
     "每个文字块的宽度大约和圆环的外径相同，正文因此折成多行。明显偏离（如宽到正文只占一两行、或窄到每行只有一两个词）的不满足，按出错的文字块数在档内取值。",
     "geometry", "judge", objs=["blocks"], note="manual_v1 的“约 200 像素”已改为与圆环的比较。"),
  ev("C3", L, "文字为黑色无衬线字体，标题和小标题加粗，正文为小字", "blocks.type",
     "每个文字块里：文字都是黑色无衬线字体；标题和小标题加粗，标题比小标题大（“小”标题），正文是最小的字。字号层级不对、标题或小标题不是粗体、用了衬线或手写等字体、文字不是黑色的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["blocks"]),
  ev("C4", L, "圆圈1、2、5的文字块在圆圈下方……圆圈3、4、6的文字块在圆圈上方", "blocks.side",
     "圆圈 1、2、5 的文字块在各自圆圈的下方，圆圈 3、4、6 的文字块在各自圆圈的上方。任一文字块上下位置不对的，不满足，按出错的文字块数在档内取值。",
     "geometry", "judge", objs=["blocks"]),
  ev("C5", L, "左对齐，标签尖角在左端；圆圈3、4、6的文字块在圆圈上方，右对齐", "blocks.align",
     "圆圈 1、2、5 的文字块左对齐，圆圈 3、4、6 的文字块右对齐。任一文字块对齐方式不对（含居中）的，不满足，按出错的文字块数在档内取值。",
     "geometry", "judge", objs=["blocks"]),
]),
req("SR-05", "static", "箭头标签与连线", "tags", [
  ev("C1", [F, L], "标题做成箭头形标签", "tags.shape",
     "每个标题做成箭头形标签：标题上下各有一条细横线，一端收成尖角。圆圈 1、2、5 的尖角在标题左端、朝左；圆圈 3、4、6 的尖角在右端、朝右。缺上下细线、没有尖角、尖角方向或所在端不对的，不满足，按出错的标签数在档内取值。",
     "visual", "judge", objs=["blocks"], note="上下两条细线与尖角所在端来自 layout。"),
  ev("C2", [F, L], "折线从标签尖角拐出，竖着连到圆圈旁边", "tags.lines",
     "每个圆圈与自己的文字块之间有一条细折线：从标签尖角拐出（一小段横线），再竖着连到圆圈旁边。缺连线、没有接到尖角、够不到圆圈或连到别的圆圈的，不满足，按出错的连线数在档内取值。",
     "visual", "judge", objs=["blocks"]),
  ev("C3", L, "标签上下两条细线和折线与对应圆圈同色", "tags.color",
     "每个标签上下的细线和每条折线，颜色都与对应圆圈同色系。尖角处斜线的颜色不判。任一标签或折线明显是别的圆圈的颜色或别的色系的，不满足，按出错的文字块数在档内取值。",
     "computed_color", "judge", objs=["blocks"]),
]),
req("SR-06", "static", "装饰小圆点", "dots", [
  ev("C1", [F, L], "小圆点每3个一组，散在圆圈之间的空隙里，不压到圆圈", "dots.place",
     "页面上有 9 个实心小圆点，散在圆圈之间和周围的空隙里，任何一个都不压到圆圈。数量不是 9、是空心圈、或有圆点压在圆圈上的，不满足，按出错的项数在档内取值。",
     "visual", "judge", objs=["dots"], note="9 个来自功能“9个装饰小圆点”。"),
  ev("C2", L, "三组小圆点分别与圆圈1、4、6同色", "dots.color",
     "9 个小圆点按颜色分三组、每组 3 个：一组与圆圈 1 同色，一组与圆圈 4 同色，一组与圆圈 6 同色。分组数、每组个数或颜色不对的，不满足，按出错的圆点数在档内取值。",
     "computed_color", "judge", objs=["dots"]),
  ev("C3", L, "其中一个明显较大，在圆圈4和6之间", "dots.big",
     "小圆点里有一个明显比其他的大，它位于圆圈 4 与圆圈 6 之间。没有明显较大的圆点，或它不在圆圈 4 与 6 之间的，不满足。",
     "visual", "judge", objs=["dots"], note="input 没说大圆点是哪组颜色，manual_v1 的“圆圈 6 的颜色组”已删。"),
]),
]

D = [
req("DR-01", "dynamic", "静态信息图", "page", [
  ev("C1", B, "制作一张静态信息图页面", "page.static",
     "页面加载 1 秒后静置 2 秒，前后截图相同：没有持续、循环或自动播放的动画。任何可见变化都不满足。",
     "visual", "judge", state="idle", objs=["page"]),
]),
]

modules = [
  {"id": "M1", "name": "页面与静态", "cap": 1, "requirements": ["SR-01", "DR-01"]},
  {"id": "M2", "name": "圆圈（排列、样式、编号与颜色）", "cap": 4, "requirements": ["SR-02", "SR-03"]},
  {"id": "M3", "name": "文字块、箭头标签与连线", "cap": 3.5, "requirements": ["SR-04", "SR-05"]},
  {"id": "M4", "name": "装饰小圆点", "cap": 1.5, "requirements": ["SR-06"]},
]

rc = build(
  "case-241-T1", "T1", S, D, modules,
  "duet 2026-12-08 提议：圆圈 4，文字块与连线 3.5，小圆点 1.5，页面与静态 1。",
  input_note="input v3（2026-12-08 duet 按精简版 input-creator 改写，修正“五列”为 4 列），用户 2026-12-22 通过。",
  source_policy={
    "requirements": "input.json v3，加上常识（每处在 note 里写明）。forbidden 为空。",
    "gt": "GT 只用于自测，不作要求来源。",
    "model_outputs": "Frozen before any model output of this case was read."},
  render_baseline={"status": "FROZEN", "states": ["default", "idle"], "viewports": {"desktop": [1280, 800]},
    "note": "所有条件在 1280×800 采证；页面比视口高时采整页截图。",
    "resources": "页面无需外部资源；模型若引用外部资源且加载失败影响判定，记 UNRESOLVED。"},
  member_policy={
    "circles": "六个编号圆圈：圆环 1、3、5、6 与实心圆 2、4，按显示的编号与位置识别。",
    "blocks": "六个文字块，每块含箭头形标题、小标题和正文；按与哪个圆圈相连识别。",
    "dots": "装饰小圆点：圆圈、文字块和连线以外的实心小圆。"},
  granularity_policy={
    "members": "同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。",
    "facts": "位置、样式、颜色分开。",
    "same_fact": "功能与布局对同一部件各说一次的合为一条。"},
  measure_policy={
    "judge": "本轮由 Claude 看截图、读 DOM 计算样式与几何逐条判定（用户 2026-12-22 指示，不调用 Judge API）。",
    "qualitative_words": "“错开一点”“三分之二”“一样宽”“粗”“柔和”“明显较大”只按明显偏离判不满足；色名只判色系与趋势。",
    "visibility": "被其他部件挡住、看不清的成员按看得见的部分判。"},
  prerequisites=[
    {"upstream": "SR-03.C1", "downstream": ["SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-04.C1", "SR-04.C4", "SR-04.C5"], "when": "确认圆圈没有编号、认不出几号时，按编号定义的排列与文字块对应无法成立。"},
    {"upstream": "SR-04.C1", "downstream": ["SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5", "SR-05.C1", "SR-05.C2", "SR-05.C3"], "when": "确认缺文字块时，只阻断涉及缺失文字块的条件。"},
    {"upstream": "SR-06.C1", "downstream": ["SR-06.C2", "SR-06.C3"], "when": "确认没有小圆点时，颜色分组与大圆点无法成立。"},
  ],
  merge_notes=[
    "manual_v1 → v2：删 SR-01.C3（没有其他内容，废话）；SR-02.C4 像素改比例、SR-03.C2 删十分之一、SR-03.C4 改为渐变趋势、SR-04.C2 像素改为与圆环同宽、SR-06.C3 删大圆点的颜色组；SR-02.C1 改为 4 列。",
    "圆圈类型并入 SR-03.C1；文字颜色（input v3 新写的“文字为黑色”）并入 SR-04.C3。",
  ],
  review_intro=INTRO,
  **COMMON,
)
sys.exit(rc)
