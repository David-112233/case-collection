import json, hashlib, sys
from pathlib import Path
case = Path(sys.argv[1])
inp_bytes = (case/"input.json").read_bytes()
BG, FR, LC = "business_background", "functional_requirements", "layout_constraints"
D, P, W = "desktop", "portrait", "wide"

def ev(eid, fields, quote, target, check, kind, decider, viewport=D, objs=None, note=None, state="default", src="input", reason=None, review=None, merged=None):
    e = {"id": eid, "mandatory": True, "source": src, "source_fields": fields if src == "input" else [],
         "source_quote": quote, "target": target, "check": check, "kind": kind, "decider": decider,
         "viewport": viewport, "state": state, "required_objects": objs or [target]}
    if note: e["note"] = note
    if reason: e["common_sense_reason"] = reason
    if review: e["review_status"] = review
    if merged: e["merge_reason"] = merged
    return e

ANY = "任一成员不满足即不满足；严重度在判定时同步给出，按不满足的成员数和偏差程度在档内取值。"
SR = []
SR.append(("SR-01", "页面与游戏机的位置、大小", "page", [FR, LC], [
  ev("C1", [LC], "页面背景为纯色浅薄荷绿", "page.background",
     "页面背景是单一纯色的浅薄荷绿（偏绿的浅色，明度高、饱和度低）。白色、灰色、深绿或其他色相，以及带渐变、纹理、图案的背景不满足。地面阴影和投影不算背景。",
     "computed_color", "program+judge", note="程序读 html、body 与最外层容器的背景计算值并在远离游戏机处采样；色名只判色系，不给色号。"),
  ev("C2", [LC], "游戏机位于视口正中", "console.position",
     "游戏机（含肩键，不含地面阴影）可见包围盒的中心与视口中心基本重合，水平和竖直都没有明显偏移。透视带来的少量偏差不算偏离；明显靠向一侧或一角的不满足。",
     "geometry", "program+judge", viewport=[D, P], objs=["console"],
     note="两个视口都测，合为一条判定；程序报告中心偏移占视口的比例，边界交 Judge。"),
  ev("C3", [LC], "整体尺寸随视口较短的一边等比缩放", "console.scale",
     "在 1280×800、1600×800、640×900 三个视口下测游戏机可见包围盒：短边同为 800 的前两个视口下大小基本相同；短边为 640 时约为 1280×800 下的 0.8 倍；三者宽高比不变。大小固定不变、随视口宽度而不是短边缩放、缩放时变形的，不满足。",
     "geometry", "program+judge", viewport=[D, W, P], objs=["console"],
     note="0.8 倍是两个视口短边之比（640/800），不是样式数值；程序报告比值，边界交 Judge。"),
]))
SR.append(("SR-02", "视角与摆放", "console.view", [BG, LC], [
  ev("C1", [BG], "游戏机以单个立体模型平放在地面上", "console.pose",
     "画面中只有一台游戏机，它是有厚度的立体模型，平放在地面上：顶面朝上，底面贴地，不竖立、不悬空倾斜，也不是没有厚度的平面图。",
     "screenshot_visual", "judge", note="layout 的“游戏机平放在地面上”说的是同一事实，合在本条。"),
  ev("C2", [LC], "从斜上方俯视", "console.view.angle",
     "视线从斜上方向下：同时能看到机身顶面和侧面的厚度。正俯视的平面图、平视或仰视的不满足。",
     "screenshot_visual", "judge"),
  ev("C3", [LC], "带轻微透视", "console.view.perspective",
     "画面带轻微的近大远小：机身上互相平行的棱向远处略有汇聚，但形体没有明显变形。透视强烈（远端明显缩小、广角变形）的不满足；看得出是严格平行投影、毫无汇聚的也不满足。",
     "screenshot_visual", "judge", note="程序可报告场景祖先元素的 perspective 作辅助，但只按画面判。"),
  ev("C4", [LC], "机身长轴从画面左上斜向右下，左手柄在左上、右手柄在右下", "console.view.orientation",
     "机身长轴在画面中从左上斜向右下；左上端是左手柄，右下端是右手柄，主机在中间。长轴水平、竖直或从左下斜向右上的不满足。",
     "screenshot_visual", "program+judge", objs=["handle.left", "console.body", "handle.right"],
     note="左右手柄按带不带单独小按键区分（右手柄有）；颜色对不对由 SR-04 负责，本条不以颜色认手柄。"),
]))
SR.append(("SR-03", "机身形体", "console.body", [FR, LC], [
  ev("C1", [FR], "游戏机由左、中、右三段组成……拼成一块扁平的长条形机身：左右段都为手柄，中段为主机", "console.segments",
     "机身由三段依次相接拼成一整块扁平的长条：长度明显大于宽度，厚度远小于长和宽；两端两段是手柄，中间一段是主机。段数不对、各段分开不相接、整体不是扁长条（如方块、厚盒子）的不满足。",
     "screenshot_visual", "judge", objs=["handle.left", "console.body", "handle.right"]),
  ev("C2", [FR], "三段等厚", "console.thickness",
     "三段厚度相同：三段顶面齐平、侧面高度一致，没有一段明显更厚或更薄。",
     "screenshot_visual", "program+judge", objs=["handle.left", "console.body", "handle.right"]),
  ev("C3", [FR], "左右手柄外侧的两个角都是大圆角", "handles.corners",
     "两个手柄远离主机一端的两个角都是明显的大圆角（圆弧占手柄宽度的相当部分），共四个外角。外角为直角或只有很小的倒角的不满足。" + ANY,
     "screenshot_visual", "judge", objs=["handle.left", "handle.right"], merged="两个手柄共用同一检查，合为一条（DEC-053）。"),
  ev("C4", [FR], "主机为直角长方体", "console.body.shape",
     "主机是四角为直角的长方体，没有圆角。",
     "screenshot_visual", "judge"),
  ev("C5", [LC], "两个手柄宽度相同，各约为主机宽度的四分之一", "handles.width",
     "沿机身长轴方向量，两个手柄宽度基本相同，各约为主机宽度的四分之一。两个手柄宽度明显不同，或与主机之比明显偏离四分之一（如接近一半），不满足。",
     "geometry", "program+judge", objs=["handle.left", "console.body", "handle.right"],
     note="程序在顶面上沿长轴测三段长度并报告比值，透视造成的偏差与边界交 Judge。"),
]))
SR.append(("SR-04", "机身三段的颜色", "console.colors", [LC], [
  ev("C1", [LC], "左手柄为浅珊瑚粉色", "handle.left.color",
     "左手柄顶面主色为浅珊瑚粉（带橙调的浅粉）。光影造成的明暗变化可以有，色系不对的不满足。", "computed_color", "program+judge", objs=["handle.left"]),
  ev("C2", [LC], "右手柄为青蓝色", "handle.right.color",
     "右手柄顶面主色为青蓝色（蓝绿之间的青色）。光影造成的明暗变化可以有，色系不对的不满足。", "computed_color", "program+judge", objs=["handle.right"]),
  ev("C3", [LC], "主机为带紫调的灰色", "console.body.color",
     "主机机身（屏幕以外的部分）为带紫调的灰色。中性灰、明显的紫色或其他色相不满足。", "computed_color", "program+judge", objs=["console.body"]),
]))
SR.append(("SR-05", "屏幕", "screen", [FR, LC], [
  ev("C1", [FR], "主机顶面有一块屏幕", "screen",
     "主机顶面上有一块矩形屏幕，由显示区和围在外面的边框组成。", "screenshot_visual", "judge"),
  ev("C2", [FR], "屏幕边框略微凸起", "screen.frame.raise",
     "屏幕边框比主机顶面略高，能看出一点高差（侧边、阴影或高光）。与顶面完全齐平看不出高差，或凸起成很厚的一块，不满足。", "screenshot_visual", "judge"),
  ev("C3", [LC], "屏幕边框四周留窄边", "screen.frame.width",
     "显示区四周都围着一圈边框，边框是窄边：上下左右四边都有，宽度较窄，显示区占屏幕的大部分。有一边或几边没有边框、或边框宽到显示区只占屏幕一小部分的，不满足。",
     "geometry_visual", "program+judge", objs=["screen.frame", "screen.display"],
     note="用户 2026-12-08 确认解读：屏幕边框四周有窄边。程序报告四边边框宽度与显示区占比，边界交 Judge。"),
  ev("C4", [LC], "屏幕边框为中灰色", "screen.frame.color",
     "屏幕边框为中等明度的灰色。", "computed_color", "program+judge", objs=["screen.frame"]),
  ev("C5", [LC], "屏幕为更深的深灰色", "screen.display.color",
     "显示区为深灰色，明显深于边框。浅于或接近边框、或为彩色的不满足。", "computed_color", "program+judge", objs=["screen.display", "screen.frame"]),
]))
SR.append(("SR-06", "手柄上的按键", "buttons", [FR, LC], [
  ev("C1", [FR], "左右手柄上都有一个大号圆形按键和四个小圆形按键", "buttons.count",
     "两个手柄上各有一个大号圆形按键和四个小圆形按键（右手柄另有的单独小按键由 C3 判，不计入这四个）。按键缺失、多出、或不是圆形的不满足。" + ANY,
     "screenshot_visual", "program+judge", objs=["handle.left", "handle.right"], merged="两个手柄共用同一检查，合为一条（DEC-053）。"),
  ev("C2", [FR], "四个按键排成菱形", "buttons.diamond",
     "每个手柄上的四个小按键排成菱形：上、下、左、右各一个，围着一个空的中心。排成一行、方阵或其他形状的不满足。" + ANY,
     "screenshot_visual", "judge", objs=["handle.left", "handle.right"], merged="两个手柄共用同一检查，合为一条。"),
  ev("C3", [FR], "右手柄上还有一个单独的小圆形按键", "buttons.right.extra",
     "右手柄上除菱形的四个小按键外，还有一个单独的小圆形按键，不属于菱形。", "screenshot_visual", "judge", objs=["handle.right"]),
  ev("C4", [FR], "大按键直径约为小按键的两倍", "buttons.size",
     "每个手柄上大按键的直径约为小按键的两倍。两者差不多大，或大按键大到三倍以上，不满足。" + ANY,
     "geometry", "program+judge", objs=["handle.left", "handle.right"],
     note="程序测按键在顶面上的直径并报告比值，透视造成的偏差与边界交 Judge。"),
  ev("C5", [FR], "且比小按键高", "buttons.height",
     "大按键从顶面凸起的高度明显高于小按键，能从侧面厚度或投影看出。两者一样高、大按键更矮、或按键都没有凸起的，不满足。" + ANY,
     "screenshot_visual", "judge", objs=["handle.left", "handle.right"]),
  ev("C6", [LC], "左手柄上，大按键在上，小按键在下", "buttons.left.layout",
     "左手柄上，大按键在画面上方，四个小按键的菱形在它下方。", "screenshot_visual", "program+judge", objs=["handle.left"]),
  ev("C7", [LC], "右手柄上相反", "buttons.right.layout",
     "右手柄上与左手柄相反：四个小按键的菱形在画面上方，大按键在它下方。", "screenshot_visual", "program+judge", objs=["handle.right"]),
  ev("C8", [LC], "且单独的小按键最下方", "buttons.right.extra.position",
     "右手柄上那个单独的小按键在该手柄所有按键中位置最靠下。", "screenshot_visual", "program+judge", objs=["handle.right"]),
  ev("C9", [LC], "摇杆和按键为近黑的深灰色", "buttons.color",
     "两个手柄上的大按键和小按键都是接近黑色的深灰色。按键为彩色、浅灰或与手柄同色的不满足。" + ANY,
     "computed_color", "program+judge", objs=["handle.left", "handle.right"],
     note="input 此处的“摇杆”即功能需求里的“大按键”。"),
]))
SR.append(("SR-07", "肩键与侧面接口", "shoulder_ports", [FR, LC], [
  ev("C1", [FR], "两个手柄远侧的外角各有一块突出的黑色肩键", "shoulders",
     "两个手柄远离观者一侧、远离主机一端的外角各有一块肩键，伸出机身边缘。缺失、位置不在远侧外角、或不突出的不满足。颜色由 C2 判。" + ANY,
     "screenshot_visual", "judge", objs=["handle.left", "handle.right"],
     note="左肩键可能被左手柄自身部分遮挡，只要能看出伸出的部分即可；完全看不见时记 UNRESOLVED，不判 FAIL。"),
  ev("C2", [LC], "肩键、接口为黑色", "shoulders_ports.color",
     "两块肩键和侧面的三个接口都是黑色（可比机身深色部分更黑）。" + ANY,
     "computed_color", "program+judge", objs=["shoulders", "ports"],
     merged="功能需求的“黑色肩键”与本句是同一事实；肩键和接口共用同一检查，合为一条。"),
  ev("C3", [FR], "主机朝向观者的长侧面上有3个并排接口：中间一个圆角长条形插口，两侧各一个小圆孔", "ports",
     "主机朝向观者的长侧面上有 3 个接口排成一行：中间是一个圆角长条形插口，左右两侧各一个小圆孔。数量、形状或排列不对的不满足。",
     "screenshot_visual", "judge", objs=["ports"]),
  ev("C4", [LC], "侧面接口居中", "ports.position",
     "这组接口位于主机长侧面的左右中部。明显偏向一端的不满足。", "geometry_visual", "judge", objs=["ports"]),
]))
SR.append(("SR-08", "光影", "lighting", [LC], [
  ev("C1", [LC], "机身四周有一圈深色接触阴影", "shadow.contact",
     "机身底边紧贴地面处有一圈深色的接触阴影，沿可见的机身四周分布。没有任何贴地阴影、或阴影离开机身另成一块的不满足。", "screenshot_visual", "judge"),
  ev("C2", [LC], "光从页面左侧照射游戏机", "lighting.direction",
     "明暗关系符合光从画面左侧照来：机身和按键朝左的面比朝右的面亮，投影落在物体右侧。光明显来自右侧、或各部件的光向互相矛盾的，不满足。", "screenshot_visual", "judge"),
  ev("C3", [LC], "光影符合自然规律", "lighting.natural",
     "整体光影自然：顶面与侧面的明暗有区分，面内过渡平滑，没有与光照无关的突兀黑块、亮斑或面片穿插。光照方向由 C2 负责，本条不重复扣分。", "screenshot_visual", "judge"),
]))
DR = [("DR-01", "固定视角、静态呈现", "console.static", [BG], [
  ev("C1", [BG], "以固定视角静态呈现", "console.static",
     "页面静止且视角固定：静置 2 秒前后两张截图相同；在游戏机上移动鼠标、按住拖动、滚动滚轮后，游戏机的视角、位置和大小都不变。", "interaction_visual", "program+judge",
     state="idle_then_pointer", objs=["console"],
     note="dimension: dynamic 只表示要驱动静置与指针操作采证，计分并入 M1（DEC-053）。"),
])]

def req(rid, desc, target, fields, evs, dim):
    return {"id": rid, "dimension": dim, "description": desc, "target": target, "source_fields": fields, "mandatory_evidence": evs}

static = [req(*r, "static") for r in SR]
dynamic = [req(*r, "dynamic") for r in DR]
n_ev = sum(len(r["mandatory_evidence"]) for r in static + dynamic)
modules = [
  {"id": "M1", "name": "页面与视角", "cap": 1, "requirements": ["SR-01", "SR-02", "DR-01"]},
  {"id": "M2", "name": "游戏机部件（机身、屏幕、手柄按键、肩键与接口）", "cap": 7, "requirements": ["SR-03", "SR-04", "SR-05", "SR-06", "SR-07"]},
  {"id": "M3", "name": "光影", "cap": 2, "requirements": ["SR-08"]},
]
assert sum(m["cap"] for m in modules) == 10
allreq = [r["id"] for r in static + dynamic]
assert sorted(x for m in modules for x in m["requirements"]) == sorted(allreq)

rules = {
 "schema_version": "semantic-eval-rules/3.0", "case_id": "case-236", "tier": "T1",
 "rule_status": "DRAFT_PENDING_USER_REVIEW", "revision": "manual_v1",
 "revision_history": [{"date": "2026-12-08", "by": "duet（用户指示）", "quote": "1. 屏幕窄边的意思是屏幕边框四周有窄边。这样来判 2. 不用留，这是废话", "changes": ["SR-05.C3 改按“显示区四周有一圈窄边框”判", "删去常识条件 SR-01.C4（游戏机完整显示在视口内）"]}, {"date": "2026-12-08", "by": "duet（用户指示）", "quote": "页面与视角 1分；机身、屏幕、手柄按键、肩键与接口7分；光影2分", "changes": ["score_modules 改为三个模块：M1 页面与视角 1、M2 游戏机部件 7、M3 光影 2"]}],
 "input_sha256": hashlib.sha256(inp_bytes).hexdigest(),
 "input_source": {"path": "input.json", "note": "用户 2026-12-08 改写的版本（提交 1963a6f，dd826b6 逐字节恢复）；duet 未改动"},
 "output_contract_ref": "scripts/eval_rules_generation/preparation/output_contract_v2.json",
 "scoring_policy_ref": "scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy",
 "source_policy": {"requirements": "input.json only；没有常识条件（用户 2026-12-08 删去“游戏机完整显示在视口内”）；business_background 中“单个立体模型平放在地面上”“以固定视角静态呈现”是结果，分别写成 SR-02.C1 与 DR-01.C1。",
                   "gt": "ground_truth.html = source.html 删去 CodePen 样板、拖动/平移/缩放脚本、.main 的 transition 与 cursor（review_20261124/source_to_gt.diff）。GT 只用于锚点绑定与自测，不作要求来源。",
                   "model_outputs": "No model output exists or was read when drafting these rules."},
 "render_baseline": {"status": "NOT_FROZEN", "states": ["default", "idle_then_pointer"],
   "viewports": {"desktop": [1280, 800], "wide": [1600, 800], "portrait": [640, 900]},
   "note": "大多数条件只在 desktop 采证；wide 与 portrait 只用于 SR-01.C2、C3（居中、按短边缩放）。",
   "resources": "页面无需外部资源；模型若引用外部资源且加载失败影响判定，记 UNRESOLVED。"},
 "member_policy": {"handles": "左右手柄按画面位置识别（左上一段、右下一段），也可按右手柄多一个单独小按键核对；不依赖颜色、DOM 顺序或类名。",
                   "buttons": "大按键、小按键按画面上的直径区分；右手柄的单独小按键是不属于菱形的那一个。",
                   "names": "input 布局约束里的“摇杆”即功能需求里的“大按键”。"},
 "granularity_policy": {"members": "两个手柄共用的检查（外角圆角、按键数量、菱形、大小比、高低、按键颜色、肩键）各合为一条，任一手柄不满足即不满足，按不满足的成员数在档内取值（DEC-053）。肩键与接口同为黑色，合为一条。",
                        "facts": "一句话里的独立事实分开：三段组成、等厚、外角圆角、主机直角、手柄宽度各一条；按键的数量、排列、大小、高低、位置、颜色各一条。",
                        "same_fact": "“平放在地面上”在背景与布局各说一次，合为 SR-02.C1；“黑色肩键”与“肩键、接口为黑色”合为 SR-07.C2；左右手柄的颜色由 SR-04 负责，SR-02.C4 不以颜色认手柄。"},
 "measure_policy": {"program_first": "背景与部件颜色采样、包围盒中心与大小、三段长度比、按键直径比由程序测；程序不确定时交 Judge，不判 FAIL。",
                    "judge": "视角、透视、平放、圆角、凸起高差、菱形、肩键、接口、光影是定性视觉条件，交 Judge；规则写最低判定标准，不预设数值阈值。",
                    "qualitative_words": "“约四分之一”“约两倍”“略微凸起”“窄边”“轻微透视”只按明显偏离判不满足，不设上下限；色名只判色系。",
                    "runtime_status": "Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage."},
 "quality_gate": [
   {"id": "G1", "description": "HTML forms a valid evaluable DOM; parser/environment failure alone is not model fatal failure.", "source": "project_output_contract"},
   {"id": "G2", "description": "JS is allowed by the shared v2 policy; no blanket script/event-attribute violation.", "source": "project_output_contract"},
   {"id": "G3", "description": "External fonts, font stylesheets, images and ordinary links are allowed; resource availability is checked separately.", "source": "project_output_contract"},
   {"id": "G4", "description": "One complete HTML; page CSS embedded in head/style or style attributes; required JS embedded.", "source": "project_output_contract"},
   {"id": "G5", "description": "input.forbidden is empty; no case-specific prohibition is invented.", "source": "input.forbidden"}],
 "static_requirements": static, "dynamic_requirements": dynamic,
 "dimension_policy": {"dimensions": ["D"], "reason": "DEC-053：只算一个总分 D。DR-01 的 dimension: dynamic 只表示要驱动静置与指针操作采证，计分并入 M1。"},
 "dependency_policy": {"version": "model-dependency-fail/1.0",
   "rule": "已确认模型缺失前置对象并实际阻断下游条件时，上下游都判 FAIL、各自判档（DEC-029）；定位、网络或采证失败记 UNRESOLVED；不受阻的成员继续检查。",
   "prerequisites": [
     {"upstream": "SR-03.C1", "downstream": ["SR-03.C2", "SR-03.C3", "SR-03.C5", "SR-04.*", "SR-06.*", "SR-07.C1"], "when": "确认缺少某个手柄或主机时，只阻断涉及缺失部分的条件。"},
     {"upstream": "SR-05.C1", "downstream": ["SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-05.C5"], "when": "确认主机顶面没有屏幕时，屏幕的外观条件无法成立。"},
     {"upstream": "SR-06.C1", "downstream": ["SR-06.C2", "SR-06.C4", "SR-06.C5", "SR-06.C6", "SR-06.C7", "SR-06.C9"], "when": "确认某个手柄缺少大按键或小按键时，只阻断涉及缺失按键的条件。"},
     {"upstream": "SR-06.C3", "downstream": ["SR-06.C8"], "when": "确认右手柄没有单独小按键时，其位置条件无法成立。"},
     {"upstream": "SR-07.C1", "downstream": ["SR-07.C2"], "when": "确认缺少肩键时，只阻断肩键这一成员的颜色判断。"},
     {"upstream": "SR-07.C3", "downstream": ["SR-07.C2", "SR-07.C4"], "when": "确认侧面没有接口时，接口的颜色与位置判断无法成立。"}]},
 "scoring": {"note": "Routing IDs only; formula and deductions come exclusively from the shared scoring policy.",
             "gates": {"fatal": {"gate_ids": ["G1"]}, "ordinary": {"gate_ids": ["G2", "G3", "G4", "G5"]}}},
 "score_modules": {"status": "用户 2026-12-08 指定上限：“页面与视角 1分；机身、屏幕、手柄按键、肩键与接口7分；光影2分”；冻结时确认",
   "formula": "D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050）。",
   "assignment": "模块由整条 Requirement 组成，每条 Requirement 恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。",
   "modules": modules,
   "cap_basis": "用户指定：游戏机各部件合为一个模块共 7 分，页面与视角 1 分，光影 2 分。",

   "timing": "规则草稿阶段提议，尚无模型输出。"},
 "draft_review": {"reviewer": "duet (Claude) implementer self-review", "independent_review": False, "date": "2026-12-08",
   "checked": ["source quotes are exact substrings of input", "member merging", "same-fact ownership", "module caps sum to 10", "check_rules.py structural check"],
   "not_performed": ["target registry / binding", "GT self-test against rules", "Judge run", "release freeze", "API calls", "model scoring", "user acceptance"]},
 "evidence_count": n_ev,
}
out = case/"rules_drafts"/"manual_v1"; out.mkdir(parents=True, exist_ok=True)
(out/"eval_rules.json").write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# review.md
L = []
L.append("# case-236 manual_v1 采分点审核稿\n")
L.append("2026-12-08，duet 起草，等用户审核。未冻结、未对 GT 跑规则自测、未调用 API、未评分。\n")
L.append(f"**{len(static)+len(dynamic)} 条 Requirement，{n_ev} 条 mandatory Evidence。** 依据你 2026-12-08 改写的 [input.json](../../input.json)，没有常识条件。规则：[eval_rules.json](eval_rules.json)。\n")
L.append("## 模块与上限（用户 2026-12-08 指定）\n")
L.append("| 模块 | 上限 | Requirement |\n|---|---:|---|")
for m in modules:
    names = "、".join(f"{r} {dict((x[0], x[1]) for x in SR + DR)[r]}" for r in m["requirements"])
    L.append(f"| {m['id']} {m['name']} | {m['cap']} | {names} |")
L.append("")
L.append("## 写法\n")
L.append("- 两个手柄共用的检查合为一条，任一手柄不满足即不满足，按出错的手柄数在档内取值。")
L.append("- “平放在地面上”“黑色肩键”在两处出现的，各合为一条。")
L.append("- 比例和色名只判明显偏离，不设数值阈值；“0.8 倍”只是两个视口短边之比。")
L.append("- 采证主视口 1280×800；1600×800、640×900 只用于居中、按短边缩放两条。\n")
L.append("## 完整采分点\n")
for r in static + dynamic:
    L.append(f"### {r['id']} {r['description']}\n")
    for e in r["mandatory_evidence"]:
        src = f"`{ '、'.join(e['source_fields']) }`「{e['source_quote']}」" if e["source"] == "input" else f"常识：{e['common_sense_reason']}"
        L.append(f"- **{r['id']}.{e['id']}** {e['check']}")
        L.append(f"  - 判定：{e['decider']}；来源：{src}" + (f"。备注：{e['note']}" if e.get("note") else ""))
    L.append("")
L.append("## 依赖（DEC-029）\n")
for d in rules["dependency_policy"]["prerequisites"]:
    L.append(f"- {d['upstream']} → {'、'.join(d['downstream'])}：{d['when']}")
L.append("\n## 用户 2026-12-08 的审核答复\n")
L.append("- “屏幕边框四周留窄边”指屏幕边框四周有窄边，SR-05.C3 按此判。")
L.append("- 常识条件“游戏机完整显示在视口内”删去。")
L.append("- 模块上限：页面与视角 1；机身、屏幕、手柄按键、肩键与接口合为一个模块 7；光影 2。")
L.append("\n## 还待你定\n")
L.append("1. **input 的小问题，未改动：** 布局里“摇杆和按键为近黑的深灰色”的“摇杆”在功能需求里叫“大按键”，规则按同一物体处理；`motion_constraints` 是一个空格，生成 Prompt 时动效段为空；布局最后一句缺句号。")
(out/"review.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("requirements", len(static)+len(dynamic), "evidence", n_ev)
