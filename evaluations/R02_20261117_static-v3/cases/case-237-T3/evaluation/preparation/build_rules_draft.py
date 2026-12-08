"""Builds cases/case-237-T3/rules_drafts/manual_v1/eval_rules.json and review.md (duet draft 2026-12-08)."""
import json, hashlib
from pathlib import Path
CASE = Path(__file__).resolve().parents[6] / 'cases/case-237-T3'
inp = json.loads((CASE/'input.json').read_text())
B,F,L,M = 'business_background','functional_requirements','layout_constraints','motion_constraints'

def ev(cid, fields, quote, target, check, kind, decider, state='default', objs=None, note=None, viewport='desktop'):
    if isinstance(fields,str): fields=[fields]
    e = {"id":cid,"mandatory":True,"source":"input","source_fields":fields,"source_quote":quote,"target":target,
         "check":check,"kind":kind,"decider":decider,"viewport":viewport,"state":state,
         "required_objects":objs or [target.split('.')[0]]}
    if note: e["note"]=note
    return e

def req(rid, dim, desc, target, evs):
    fields=[]
    for e in evs:
        for f in e["source_fields"]:
            if f not in fields: fields.append(f)
    return {"id":rid,"dimension":dim,"description":desc,"target":target,"source_fields":fields,"mandatory_evidence":evs}

S = [
req("SR-01","static","页面、视角与唱机位置","page",[
  ev("C1",L,"页面背景为纯色暗紫灰色","page.background",
     "页面背景是单一纯色的暗紫灰色（偏紫的灰色，明度低、饱和度低）。白色、黑色、中性灰、鲜艳的紫色或其他色相，以及带渐变、纹理、图案的背景不满足。面板的外阴影不算背景。",
     "computed_color","program+judge",objs=["page.background"],note="程序读 html、body 与最外层容器的背景计算值并在远离面板处采样；色名只判色系，不给色号。"),
  ev("C2",F,"从正上方俯视","player.view",
     "唱机以正俯视呈现：面板是正对观者的正方形，看不到面板和部件的侧面厚度，没有透视汇聚或倾斜。斜视、侧视、带明显 3D 透视的不满足。",
     "visual","judge",objs=["player"],note="背景“俯视视角”与功能“从正上方俯视”是同一事实，合为一条。"),
  ev("C3",L,"唱机面板位于视口正中","player.position",
     "唱机面板可见包围盒的中心与视口中心基本重合，水平和竖直都没有明显偏移。面板下方的提示不计入面板。明显靠向一侧或一角的不满足。",
     "geometry","program+judge",objs=["player.panel"],note="程序报告中心偏移占视口的比例，边界交 Judge。"),
  ev("C4",L,"页面不出现滚动条","page.scroll",
     "在 1280×800 视口下，页面没有横向或纵向滚动条，文档宽高不超过视口。",
     "geometry","program",objs=["page"],note="程序比较 scrollWidth/scrollHeight 与视口，并看 overflow 计算值。"),
]),
req("SR-02","static","面板","player.panel",[
  ev("C1",F,"一块四角为圆角的正方形黑色面板","player.panel.shape",
     "面板是正方形（宽高基本相等），四个角都是圆角。长方形、圆形、直角或只有很小倒角的不满足。",
     "geometry","program+judge",objs=["player.panel"],note="程序报告宽高比；圆角程度交 Judge。"),
  ev("C2",[F,L],"面板为黑色","player.panel.color",
     "面板主色为黑色或近黑色。明显的灰色、彩色不满足；明暗渐变可以有。",
     "computed_color","program+judge",objs=["player.panel"],note="功能“黑色面板”与布局“面板为黑色”合为一条。"),
  ev("C3",L,"边缘有一圈细细的浅色高光，四周有深色外阴影","player.panel.edge",
     "面板边缘有一圈细的浅色高光，面板四周有深色外阴影。两者任一缺失即不满足，按缺失的项数在档内取值。高光很粗或成了明显的边框、阴影只在一侧的，不满足。",
     "visual","judge",objs=["player.panel"],note="并列的两项合为一条。"),
]),
req("SR-03","static","品牌标志","player.logo",[
  ev("C1",F,"面板左上角的品牌标志为一个左右镜像的粗体字母“D”图标，其右侧上方是大号粗体文字“DUSTIN'S”，下方是一行小号粗体文字“RECORD PLAYERS”","player.logo",
     "面板左上角有品牌标志：左边一个左右镜像（开口朝左）的粗体字母“D”图标；图标右侧上方是大号粗体文字“DUSTIN'S”，其下是一行小号粗体文字“RECORD PLAYERS”。缺图标、D 未镜像、文字不对、两行上下颠倒或大小关系相反、不在左上角的，不满足，按出错的项数在档内取值。文字大小写不计。",
     "visual","program+judge",objs=["player.logo"],note="程序核对两段文字与相对位置；镜像与粗体交 Judge。"),
]),
req("SR-04","static","唱片","player.record",[
  ev("C1",[F,L],"唱片的圆心与面板中心重合","player.record.position",
     "面板中央有一张圆形黑胶唱片，圆心与面板中心基本重合，没有明显偏移。",
     "geometry","program+judge",objs=["player.record","player.panel"],note="功能“面板中央是一张黑胶唱片”与布局“圆心与面板中心重合”合为一条。"),
  ev("C2",L,"直径约为面板边长的五分之四","player.record.size",
     "唱片直径约为面板边长的五分之四。明显偏离（如只有一半，或超出面板）的不满足。",
     "geometry","program+judge",objs=["player.record","player.panel"],note="只判明显偏离，不设上下限。"),
  ev("C3",L,"唱片为黑色，纹路为略浅的灰色细环","player.record.look",
     "唱片主色为黑色或近黑色，上面有多圈同心的细环纹路，颜色是比唱片略浅的灰色。唱片不是黑色、没有纹路、纹路只有一两圈或颜色过亮过粗的，不满足。",
     "visual","judge",objs=["player.record"]),
  ev("C4",L,"唱片上有几道从圆心放射的扇形淡淡反光","player.record.sheen",
     "唱片上有几道从圆心向外放射的扇形反光，反光淡、半透明，透过它仍能看到唱片和纹路。没有反光、反光不是从圆心放射的扇形、或反光很亮盖住唱片的，不满足。",
     "visual","judge",objs=["player.record"]),
]),
req("SR-05","static","唱片标签","player.label",[
  ev("C1",[F,L],"标签直径约为唱片直径的三分之一","player.label.size",
     "唱片中心有一枚圆形标签，与唱片同心，直径约为唱片直径的三分之一。没有标签、明显偏心或大小明显偏离的，不满足。",
     "geometry","program+judge",objs=["player.label","player.record"]),
  ev("C2",L,"标签为亮品红色，靠近外缘有一圈灰蓝色细环","player.label.color",
     "标签主色为亮品红色（鲜艳的紫红色），靠近标签外缘有一圈灰蓝色细环。主色不是品红、或没有这圈细环、细环颜色不是灰蓝的，不满足，按出错的项数在档内取值。",
     "computed_color","program+judge",objs=["player.label"]),
  ev("C3",F,"标签上沿圆周排列着大写文字“COOL BAND ALBUM”","player.label.text",
     "标签上有白色大写文字“COOL BAND ALBUM”，各字母沿标签圆周排成弧形，按顺序读得出这三个词。文字排成直线、内容不对、不是白色的，不满足，按出错的项数在档内取值。",
     "visual","program+judge",objs=["player.label"],note="并入布局“标签文字为白色”；字体由 SR-09.C3 负责。"),
  ev("C4",F,"标签正中有一个小圆孔","player.label.hole",
     "标签正中有一个银色（浅灰金属色）的小圆孔，远小于标签。没有小孔、不在正中、不是银灰色的，不满足。",
     "visual","judge",objs=["player.label"],note="并入布局“中心小孔为银色”。"),
]),
req("SR-06","static","唱臂（默认状态）","player.arm",[
  ev("C1",F,"面板右上方有一个圆形底座，向下伸出的一根金属唱臂，臂端有小方块唱头","player.arm.parts",
     "面板右上方有一个圆形底座，从底座向下伸出一根细长的唱臂，臂端有一个小方块唱头。三部分任一缺失、底座不是圆形、不在面板右上方的，不满足，按出错的项数在档内取值。",
     "visual","judge",objs=["player.arm"]),
  ev("C2",L,"默认状态下唱臂紧贴唱片右缘，唱头停在电源键上方","player.arm.rest",
     "默认状态下，唱臂竖直向下，在唱片右侧外紧挨唱片右边缘；唱头在唱片外、电源键的上方。唱臂斜搭在唱片上、离唱片明显有空隙或唱头不在电源键上方的，不满足。",
     "geometry","program+judge",objs=["player.arm","player.record","player.power"]),
]),
req("SR-07","static","音量旋钮与刻度（默认状态）","player.knob",[
  ev("C1",F,"面板左下角有一个圆形音量旋钮，旋钮上有文字“VOL”和一条短指示线","player.knob",
     "面板左下角有一个圆形旋钮，旋钮上有文字“VOL”和一条短指示线。缺旋钮、缺文字或缺指示线、不在左下角的，不满足，按出错的项数在档内取值。",
     "visual","program+judge",objs=["player.knob"]),
  ev("C2",F,"旋钮周围沿弧线排列着 9 个刻度，刻度旁依次标有数字 1 到 9","player.knob.ticks",
     "旋钮周围沿弧线有 9 个刻度，每个刻度旁有一个数字，依次是 1 到 9。刻度数量不对、不沿弧线、缺数字或数字顺序不对的，不满足。",
     "visual","program+judge",objs=["player.knob"]),
  ev("C3",L,"刻度从 1 到 9 逐个变长，且依次从旋钮左下方排列到右侧","player.knob.tick_order",
     "刻度 1 在旋钮左下方，沿旋钮上方依次排到右侧的刻度 9；刻度从 1 到 9 逐个变长。排列方向相反、起止位置明显不对、或刻度等长的，不满足，按出错的项数在档内取值。",
     "geometry","program+judge",objs=["player.knob"],note="并列的两项（排列方向、逐个变长）合为一条。"),
  ev("C4",L,"旋钮指示线指向刻度 1 附近","player.knob.pointer_default",
     "默认状态下，旋钮上的指示线指向刻度 1 一侧（与刻度 1 的方向基本一致）。指向其他刻度或中间的不满足。",
     "geometry","program+judge",objs=["player.knob"]),
]),
req("SR-08","static","电源键、指示灯与提示（默认状态）","player.power",[
  ev("C1",F,"面板右下角有圆形电源键（带电源图标）","player.power.button",
     "面板右下角有一个圆形按键，键上有电源图标（一个开口圆环加一条竖线）。缺按键、不是圆形、没有电源图标或不在右下角的，不满足。",
     "visual","judge",objs=["player.power"]),
  ev("C2",[F,L],"“POWER”文字和指示灯在电源键左侧同一水平线上","player.power.label",
     "电源键左侧有一个圆形小指示灯和文字“POWER”，三者在同一水平线上。缺指示灯或文字、不在电源键左侧、明显不在同一水平线的，不满足。",
     "geometry","program+judge",objs=["player.power"],note="功能与布局说的是同一组部件，合为一条。"),
  ev("C3",L,"默认状态下指示灯为半透明的灰白色","player.power.light_default",
     "默认状态下，指示灯是半透明的灰白色，不发红光。",
     "computed_color","program+judge",objs=["player.power"]),
  ev("C4",F,"电源键正下方的面板外有向上箭头“↑”和其下的文字“CLICK ME”","player.hint",
     "面板外、电源键的正下方有一个向上的箭头“↑”，箭头下方是文字“CLICK ME”。缺箭头或文字、在面板内、明显不在电源键正下方、上下颠倒的，不满足。",
     "geometry","program+judge",objs=["player.hint","player.power"]),
]),
req("SR-09","static","文字颜色与字体","player.text",[
  ev("C1",L,"品牌标志、刻度、数字、“POWER”、“VOL”为浅灰白色","player.text.light",
     "品牌标志（含 D 图标）、音量刻度、刻度数字、“POWER”、“VOL”都是浅灰白色（略暗于纯白的浅灰）。任一成员是深色或彩色即不满足，按出错的成员数在档内取值。",
     "computed_color","program+judge",objs=["player.logo","player.knob","player.power"],note="并列的五个成员合为一条（成员合并）。"),
  ev("C2",L,"“DUSTIN'S”“RECORD PLAYERS”为方正的粗体展示字体","player.text.logo_font",
     "“DUSTIN'S”和“RECORD PLAYERS”都用方正、粗壮的展示字体（字形方块感强，不是普通正文字体）。普通无衬线或衬线正文字体、细体的不满足，按出错的成员数在档内取值。",
     "visual","judge",objs=["player.logo"]),
  ev("C3",L,"“VOL”“CLICK ME”和标签文字为窄长的无衬线字体","player.text.narrow_font",
     "“VOL”“CLICK ME”和标签上的文字都是窄长（字形瘦高）的无衬线字体。宽体、衬线字体或与品牌标志相同的方正粗体的，不满足，按出错的成员数在档内取值。",
     "visual","judge",objs=["player.knob","player.hint","player.label"],note="并列的三个成员合为一条。"),
  ev("C4",L,"提示箭头和“CLICK ME”为白色","player.hint.color",
     "面板下方的提示箭头和文字“CLICK ME”都是白色。任一不是白色即不满足。",
     "computed_color","program+judge",objs=["player.hint"]),
]),
req("SR-10","static","部件颜色","player.parts_color",[
  ev("C1",L,"唱臂银色","player.arm.color",
     "唱臂是银色（浅灰的金属色），明显区别于深色的底座和唱头。黑色、白色或彩色的不满足。",
     "computed_color","program+judge",objs=["player.arm"]),
  ev("C2",L,"唱臂底座、唱头、音量旋钮和电源键为深色","player.dark_parts",
     "唱臂底座、唱头、音量旋钮和电源键都是深色（深灰到近黑）。任一成员是浅色或彩色即不满足，按出错的成员数在档内取值。",
     "computed_color","program+judge",objs=["player.arm","player.knob","player.power"],note="并列的四个成员合为一条。"),
  ev("C3",L,"电源图标为浅灰色，旋钮指示线为淡白色","player.marks.color",
     "电源键上的电源图标是浅灰色，旋钮上的指示线是淡白色（浅的、略透明的白）。两者都要在深色按键上清楚可见；任一是深色或彩色即不满足，按出错的项数在档内取值。",
     "computed_color","program+judge",objs=["player.power","player.knob"],note="同一句里并列的两个小标记合为一条。"),
]),
]

D = [
req("DR-01","dynamic","电源键切换播放状态","player.power.toggle",[
  ev("C1",M,"唱臂以底座为轴顺时针旋转，唱头落到唱片外圈","player.arm.play",
     "点击电源键，等待 1 秒后：唱臂以底座为轴顺时针转过一个角度，唱头落在唱片外圈（纹路区靠外的部分）上；底座位置不变。唱臂不动、逆时针转、底座跟着移动、唱头落到标签附近或仍在唱片外的，不满足。",
     "interaction_visual","program+judge",state="power_on",objs=["player.arm","player.record","player.power"],
     note="程序比较点击前后唱臂的旋转角与唱头位置，边界交 Judge。"),
  ev("C2",M,"指示灯变为红色并带柔和的红色光晕","player.power.light_on",
     "点击电源键后，指示灯变为红色，周围有一圈柔和的红色光晕。没变色、变成其他颜色、或只有红点没有光晕的，不满足，按出错的项数在档内取值。",
     "interaction_visual","program+judge",state="power_on",objs=["player.power"]),
  ev("C3",M,"面板下方的箭头和“CLICK ME”消失","player.hint.hidden",
     "点击电源键后，面板下方的箭头和“CLICK ME”都不再可见。任一仍可见即不满足。",
     "interaction_visual","program+judge",state="power_on",objs=["player.hint"]),
  ev("C4",M,"回到默认状态：唱臂转回竖直位置，指示灯恢复半透明灰白色，箭头和“CLICK ME”重新出现","player.power.off",
     "在播放状态下再次点击电源键，等待 1 秒后：唱臂转回竖直、紧贴唱片右缘的位置，指示灯恢复半透明灰白色且没有红色光晕，箭头和“CLICK ME”重新出现。三项任一没恢复即不满足，按没恢复的项数在档内取值。",
     "interaction_visual","program+judge",state="power_off_again",objs=["player.arm","player.power","player.hint"],
     note="并列的三项恢复合为一条。"),
]),
req("DR-02","dynamic","点击刻度转动指示线","player.knob.click",[
  ev("C1",M,"点击音量旋钮周围的任一刻度，旋钮的指示线转到指向该刻度，并保持到点击其他刻度","player.knob.pointer",
     "依次点击刻度 5 和刻度 9（或其数字），每次等待 1 秒：指示线转到指向被点的刻度，并在下一次点击前保持不动。指示线不动、指向不对、或松开后弹回的，不满足。",
     "interaction_visual","program+judge",state="tick_clicks",objs=["player.knob"],
     note="程序读指示线的旋转角并与刻度方向比较。"),
]),
req("DR-03","dynamic","准静态","page.static",[
  ev("C1",B,"准静态","page.static",
     "默认状态和点击电源键后的播放状态下，各静置 2 秒，前后两张截图相同：画面里没有持续或循环播放的动画。点击后 1 秒内完成的一次性过渡不算。",
     "interaction_visual","program+judge",state="idle_default_and_power_on",objs=["player"]),
]),
]

rules = {
 "schema_version":"semantic-eval-rules/3.0","case_id":"case-237","tier":"T3",
 "rule_status":"DRAFT_PENDING_USER_REVIEW","revision":"manual_v1","revision_history":[{"date":"2026-12-08","by":"duet（用户指示）","quote":"唱机部件这一模块给7分，交互与准静态这一模块给2分。","changes":["score_modules：M2 唱机部件 6→7，M3 交互与准静态 3→2，M1 页面与视角 1 不变"]}],
 "input_sha256":hashlib.sha256((CASE/'input.json').read_bytes()).hexdigest(),
 "input_source":{"path":"input.json","note":"用户 2026-12-08 改写稿（b2ed9f1）加用户确认的 3 处颜色与删刻度“白色”（2aa7d4f）"},
 "output_contract_ref":"scripts/eval_rules_generation/preparation/output_contract_v2.json",
 "scoring_policy_ref":"scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy",
 "source_policy":{
   "requirements":"input.json only；没有常识条件。business_background 的“俯视视角”与功能的“从正上方俯视”合为 SR-01.C2；“准静态”写成 DR-03.C1。",
   "gt":"ground_truth.html = source.html 删去 CodePen 样板、持续动画与过渡、Tone.js 音乐（README“GT 相对来源的改动”）。GT 只用于锚点绑定与自测，不作要求来源。",
   "model_outputs":"No model output was read when drafting these rules (generation ran in parallel on the user's instruction)."},
 "render_baseline":{"status":"NOT_FROZEN",
   "states":["default","power_on","power_off_again","tick_clicks","idle_default_and_power_on"],
   "viewports":{"desktop":[1280,800]},
   "note":"所有条件只在 1280×800 采证。交互后等待 1 秒再截图。",
   "resources":"页面需要外部字体时，字体加载失败影响判定的记 UNRESOLVED。"},
 "member_policy":{
   "hint":"“提示”指面板下方的向上箭头和“CLICK ME”。",
   "arm":"唱臂指底座伸出的细长杆；底座、唱头分别判颜色。",
   "ticks":"刻度按旁边的数字识别，不依赖 DOM 顺序或类名。"},
 "granularity_policy":{
   "members":"同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值：浅灰白色五项（SR-09.C1）、深色四项（SR-10.C2）、两种字体各一条（SR-09.C2/C3）、高光与外阴影（SR-02.C3）、刻度排列与长度（SR-07.C3）、关机后三项恢复（DR-01.C4）、电源图标与指示线颜色（SR-10.C3）。",
   "facts":"部件的存在、位置、颜色分属不同谓语时分开；但部件与它在同一处说明的颜色合为一条（标签文字白色在 SR-05.C3，小孔银色在 SR-05.C4）。",
   "same_fact":"“黑色面板”与“面板为黑色”合为 SR-02.C2；“POWER”和指示灯在功能与布局各说一次，合为 SR-08.C2。"},
 "measure_policy":{
   "program_first":"背景与部件颜色采样、面板与唱片几何、唱臂与指示线旋转角、滚动条由程序测；程序不确定时交 Judge，不判 FAIL。",
   "judge":"字体气质、镜像 D、反光、高光阴影、光晕是定性视觉条件，交 Judge；规则写最低判定标准，不预设数值阈值。",
   "qualitative_words":"“约五分之四”“约三分之一”“附近”只按明显偏离判不满足；色名只判色系。",
   "visibility":"被其他部件挡住、看不清的成员，在判定文字里按看得见的部分判，看不见的不因此判不满足。",
   "runtime_status":"Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage."},
 "quality_gate":None,
 "static_requirements":S,"dynamic_requirements":D,
 "dimension_policy":{"dimensions":["D"],"reason":"DEC-053：只算一个总分 D。DR 的 dimension: dynamic 只表示要驱动交互或静置采证。"},
 "dependency_policy":{"version":"model-dependency-fail/1.0",
   "rule":"已确认模型缺失前置对象并实际阻断下游条件时，上下游都判 FAIL、各自判档（DEC-029）；定位、网络或采证失败记 UNRESOLVED；不受阻的成员继续检查。",
   "prerequisites":[
     {"upstream":"SR-04.C1","downstream":["SR-04.C2","SR-04.C3","SR-04.C4","SR-05.*"],"when":"确认没有唱片时，唱片与标签的条件无法成立。"},
     {"upstream":"SR-05.C1","downstream":["SR-05.C2","SR-05.C3","SR-05.C4"],"when":"确认没有标签时，标签的外观条件无法成立。"},
     {"upstream":"SR-06.C1","downstream":["SR-06.C2","SR-10.C1","DR-01.C1"],"when":"确认缺唱臂时，只阻断涉及缺失部分的条件。"},
     {"upstream":"SR-07.C1","downstream":["SR-07.C4","DR-02.C1"],"when":"确认缺旋钮或指示线时，指示线的条件无法成立。"},
     {"upstream":"SR-07.C2","downstream":["SR-07.C3","DR-02.C1"],"when":"确认缺刻度时，刻度排列与点击刻度无法成立。"},
     {"upstream":"SR-08.C1","downstream":["DR-01.*"],"when":"确认没有电源键时，电源键交互无法成立。"},
     {"upstream":"SR-08.C4","downstream":["SR-09.C4","DR-01.C3"],"when":"确认没有提示时，提示的颜色与消失无法成立。"}]},
 "scoring":None,
 "score_modules":{
   "status":"用户 2026-12-08 指定上限：“唱机部件这一模块给7分，交互与准静态这一模块给2分。”页面与视角保持 1 分；冻结时确认",
   "formula":"D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050）。",
   "assignment":"模块由整条 Requirement 组成，每条 Requirement 恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。",
   "modules":[
     {"id":"M1","name":"页面与视角","cap":1,"requirements":["SR-01"]},
     {"id":"M2","name":"唱机部件（面板、品牌标志、唱片与标签、唱臂、旋钮与刻度、电源键与提示、颜色与字体）","cap":7,"requirements":["SR-02","SR-03","SR-04","SR-05","SR-06","SR-07","SR-08","SR-09","SR-10"]},
     {"id":"M3","name":"交互与准静态","cap":2,"requirements":["DR-01","DR-02","DR-03"]}],
   "cap_basis":"用户指定：唱机部件 7 分，交互与准静态 2 分；页面与视角 1 分。",
   "timing":"规则草稿阶段提议，尚无模型输出。"},
 "draft_review":{"reviewer":"duet (Claude) implementer self-review","independent_review":False,"date":"2026-12-08",
   "checked":["source quotes are exact substrings of input","parallel-member merging","same-fact ownership","module caps sum to 10","check_rules.py structural check"],
   "not_performed":["target registry / binding","GT self-test against rules","Judge run","release freeze","API calls for rules","model scoring","user acceptance"]},
}
src = json.load(open(CASE.parent / 'case-236-T1/rules_drafts/manual_v1/eval_rules.json'))
rules["quality_gate"]=src["quality_gate"]; rules["scoring"]=src["scoring"]
rules["evidence_count"]=sum(len(r["mandatory_evidence"]) for r in S+D)
out = CASE/'rules_drafts/manual_v1'; out.mkdir(parents=True, exist_ok=True)
(out/'eval_rules.json').write_text(json.dumps(rules,ensure_ascii=False,indent=2)+"\n")
# review.md
lines=["# case-237 manual_v1 采分点审核稿","",
f"2026-12-08，duet 起草，等用户审核。未冻结、未对 GT 跑规则自测、未调用 Judge、未评分。三个模型的输出按用户指示同步生成，起草时未读。","",
f"**{len(S)+len(D)} 条 Requirement，{rules['evidence_count']} 条 mandatory Evidence。** 依据 [input.json](../../input.json)，没有常识条件。规则：[eval_rules.json](eval_rules.json)。","",
"## 模块与上限（用户 2026-12-08 指定）","","| 模块 | 上限 | Requirement |","|---|---:|---|"]
names={r["id"]:r["description"] for r in S+D}
for m in rules["score_modules"]["modules"]:
    lines.append(f"| {m['id']} {m['name']} | {m['cap']} | " + "、".join(f"{x} {names[x]}" for x in m["requirements"]) + " |")
lines+=["","## 并列条件的合并","","- 同一句里并列、谓语相同的成员合为一条，任一成员不满足即不满足，按出错的成员数在档内取值："+rules["granularity_policy"]["members"].split("：",1)[1],
"- 部件与同一处说明的颜色合为一条：标签文字白色并入 SR-05.C3，小孔银色并入 SR-05.C4。",
"- 同一事实说了两次的合为一条："+rules["granularity_policy"]["same_fact"],
"- 采证只用 1280×800；交互后等 1 秒再截图。被挡住看不见的成员按看得见的部分判，这句写进了判定文字（case-236 的教训：备注不送 Judge）。","","## 完整采分点",""]
for r in S+D:
    lines.append(f"### {r['id']} {r['description']}"); lines.append("")
    for e in r["mandatory_evidence"]:
        lines.append(f"- **{r['id']}.{e['id']}** {e['check']}")
        lines.append(f"  - 判定：{e['decider']}；状态：{e['state']}；来源：`{'/'.join(e['source_fields'])}`「{e['source_quote']}」" + (f"。备注：{e['note']}" if e.get('note') else ""))
    lines.append("")
(out/'review.md').write_text("\n".join(lines))
print(rules["evidence_count"])
