"""Build eval_rules.json and the listing part of review.md for case-247 (case-construction, DEC-054).
Conditions were derived from input_full.json (step 2; kept as input_full_refs). After step 4 each condition cites the
final input.json by paragraph (sources_final.txt): a literal quote, or an inference with its basis.
Run from the repo root: python cases/case-247-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = Path(__file__).resolve().parent
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
ITEMS = {}
HEADERS = set()
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m:
            ITEMS[tag + m[1]] = (f, m[2])
            # 4.1 is the direction convention, 4.2-4.11 are section headings (4.10 and 4.11 carry their own convention)
            if f == FR and re.fullmatch(r'4\.\d+', m[1]):
                HEADERS.add(m[1])

VP = {
    'wide': ('宽屏 1280×800 默认状态（白天、未缩放），指针停在页面空白处。', 'default', ['desktop']),
    'both': ('宽屏 1280×800 与窄屏 500×800 两个视口的默认状态。', 'default', ['desktop', 'narrow']),
    'night': ('宽屏；从默认状态点击灯光入口一次，指针移到空白处，等待 1 秒后采证，与默认状态对比。', 'night', ['desktop']),
    'zoom': ('宽屏；从默认状态点击缩放入口一次，指针移到空白处，等待 1 秒后采证，与默认状态对比。', 'zoom', ['desktop']),
    'night_zoom': ('宽屏；先进入夜间模式，再点击缩放入口，等待 1 秒后采证，与只开夜间、只开缩放两种状态对比。', 'night_zoom', ['desktop']),
    'toggle_light': ('宽屏默认状态；点击灯光入口一次、等待 1 秒采证，再点一次、等待 1 秒采证，整个过程做两遍。', 'toggle_light', ['desktop']),
    'toggle_zoom': ('宽屏默认状态；点击缩放入口一次、等待 1 秒采证，再点一次、等待 1 秒采证，整个过程做两遍。', 'toggle_zoom', ['desktop']),
    'back_light': ('宽屏；进入夜间模式后再点一次灯光入口，指针移到空白处，等待 1 秒后采证，与初始默认状态对比。', 'back_from_night', ['desktop']),
    'back_zoom': ('宽屏；进入缩放后再点一次缩放入口，指针移到空白处，等待 1 秒后采证，与初始默认状态对比。', 'back_from_zoom', ['desktop']),
    'switch': ('宽屏；分别点击灯光入口和缩放入口，点击后 0、100、200、400 毫秒连续采证。', 'switching', ['desktop']),
    'idle': ('宽屏；默认、夜间、缩放三种状态各间隔 2 秒连续采证，指针停在空白处。', 'idle', ['desktop']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R = []
KEYS = {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, objs=None, note=None, members=None, key=None):
    """ref: input_full item number(s) joined by +; quote: literal text inside the first item;
    members: the parallel objects / viewports / states merged into this one condition."""
    r = R[-1]
    refs = ref.split('+')
    f, text = ITEMS[refs[0]]
    assert quote in text, (r['id'], ref, quote)
    fields = sorted({ITEMS[x][0] for x in refs})
    when, state, samples = VP[vp]
    target = target or r['target']
    e = {'id': f"C{len(r['mandatory_evidence']) + 1}", 'mandatory': True, 'source': 'input', 'source_fields': fields,
         'source_refs': refs, 'source_quote': quote, 'target': target, 'applies_when': when,
         'check': check + (MERGE if members else ''),
         'kind': 'dom_interaction' if r['dimension'] == 'dynamic' else KIND[decider],
         'decider': decider, 'viewport': 'desktop', 'state': state,
         'required_objects': objs or [target], 'sample_viewports': samples}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    for x in fields:
        if x not in r['source_fields']:
            r['source_fields'].append(x)
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS, key
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ M1 页面与背景
req('SR-01', '页面与背景', 'page', 'region')
ev('1.1', '整页为纯色浅天蓝', '页面背景为单一的浅天蓝色；白色、深蓝、渐变或花纹不满足。', PJ)
ev('1.2', '没有标题、说明文字和其他元素', '页面上没有明显多出来的页面级内容：标题、说明文字、额外的按钮或控件。房间里多出的小摆设不在本条判。', PJ,
   note='input 没有逐一排除的房间内小物件从宽，不在本条判。')
ev('1.4', '页面不滚动，不出现滚动条', '两个视口下页面都不能滚动，没有滚动条。', P, 'both', members=['宽屏', '窄屏'])

# ================================================================ M2 右下角按钮
req('SR-02', '右下角的两个按钮', 'buttons')
ev('1.2+2.1', '页面右下角两个图标按钮', '页面右下角有两个图标按钮，数量为两个；没有按钮、只有一个或多于两个不满足。', PJ, key='buttons')
ev('1.3', '贴近页面右边和下边', '两个按钮贴近页面右边和下边，位于右下角；离开角落到页面中部或其他角不满足。', PJ)
ev('2.1', '上下排列，中间有很小的间隔', '两个按钮上下排成一列，中间只有很小的间隔；左右并排或相隔很远不满足。', PJ)
ev('2.1', '下面是灯光按钮，上面是缩放按钮', '下面是灯光按钮（月牙图标），上面是缩放按钮（放大镜图标）；上下对调不满足。', J)
ev('1.4', '按钮很小', '按钮是很小的图标，明显小于工作室。', PJ)
ev('1.4', '大小固定，不随页面缩放', '窄屏下按钮大小与宽屏相同，不随页面缩放。', P, 'both')
ev('2.2', '默认只有图标，没有底色、边框和文字', '默认状态两个按钮只显示图标，没有底色、边框和文字标签。', PJ, members=['灯光按钮', '缩放按钮'])
ev('2.2', '两个图标大小相同', '两个图标大小相同。', PJ)
ev('2.2', '灰蓝色', '两个图标都是灰蓝色（偏灰的中蓝）；黑色、白色、鲜蓝或其他色系不满足。', PJ, members=['灯光图标', '缩放图标'])
ev('2.2', '都是实心的', '两个图标都是实心填充，不是空心线框。', J, members=['灯光图标', '缩放图标'])
ev('2.3', '默认为一弯月牙', '灯光按钮默认是一弯月牙图标；太阳、灯泡或其他图形不满足。', J, key='moon')
ev('2.3', '凸的一边朝页面右侧', '月牙凸的一边朝页面右侧（缺口朝左）；方向相反或朝上下不满足。', J)
ev('2.4', '默认为一个放大镜', '缩放按钮默认是一个放大镜图标（圆形镜片加手柄）。', J, key='magnifier')
ev('2.4', '圆形镜片里有一个加号', '镜片里有一个加号；没有符号或是减号不满足。', J)
ev('2.4', '手柄朝右下方', '放大镜的手柄朝右下方。', J)

# ================================================================ M3 投影
req('SR-03', '工作室下方的投影', 'room_shadow')
ev('3.1', '工作室下方的背景上有一圈模糊的深色阴影', '工作室下方的背景上有一片比背景深的阴影；没有阴影不满足。', PJ, key='room_shadow')
ev('3.1', '比地板略大，主要露在地板前面两条边的下方', '阴影比地板略大，主要露在地板前面两条边的下方；只在一侧、远离地板或大出很多不满足。', J)
ev('3.1', '边缘柔和，没有清晰轮廓', '阴影边缘柔和模糊，没有清晰轮廓。', J)

# ================================================================ M4 工作室
req('SR-04', '工作室的组成、位置、大小与视角', 'room', 'region')
ev('4.2.1', '一块正方形地板，以及沿地板后方两条边立起的两面墙', '有一块地板和沿地板后方两条边立起的两面墙，两墙在后方相交成墙角；缺地板、只有一面墙或两墙不相交不满足。', J, key='room')
ev('4.2.1', '前方两边敞开，没有墙，也没有天花板', '房间前方两边敞开，没有第三、第四面墙，也没有天花板。', J)
ev('1.3', '工作室水平居中', '工作室在页面中水平居中（投影不计入外接框）。', PJ)
ev('1.3', '竖直方向略偏上，整体中心约在页面高度的 45% 处', '工作室竖直方向大致居中、略偏上；明显贴近页面上沿或下沿不满足。', PJ)
ev('1.4', '工作室宽度约为页面较短一边的五分之三', '宽屏下工作室宽度约为页面高度（较短一边）的五分之三；明显接近较短一边或不到三分之一不满足。', PJ,
   note='高度约为较短一边的一半，由房间比例和视角决定，不另设条件。')
ev('1.4', '随较短一边等比缩放', '窄屏（较短一边变为宽度）下工作室按较短一边等比缩小，形状和物体位置关系不变；尺寸固定或按页面宽度缩放不满足。', PJ, 'both')
ev('1.4', '始终完整显示', '两个视口下工作室都完整显示，没有被页面边缘裁掉。', P, 'both', members=['宽屏', '窄屏'])
ev('4.2.2', '俯视约 20 度', '从房间斜上方看进去，略带俯视：能看到地板上表面，墙的下沿在画面上低于上沿；平视看不到地板或接近正俯视不满足。', J)
ev('4.2.2', '房间转了 45 度，墙角位于画面中线上方', '房间转了 45 度：墙角位于工作室外框的水平中线上、偏上方，左墙伸向页面左下方，右墙伸向页面右下方，两面墙在画面上大致对称；正对一面墙或从背后看到墙外侧不满足。', J,
   note='能看到哪些面（地板上表面和前侧边、墙内侧面、墙顶面和端面）由这条和墙、地板的厚度决定，不另设条件。')
ev('4.2.2', '几乎没有近大远小', '同方向的棱边大致平行，几乎没有近大远小。', J)
ev('4.2.3', '墙高约为地板边长的十分之九', '墙高略小于地板边长；明显矮于一半或高过地板边长很多不满足。', PJ)
ev('4.2.3', '墙有明显的厚度，约为墙高的十分之一', '墙有明显的厚度，能看到墙顶面和端面；纸片一样薄、看不出厚度不满足。', J)
ev('4.2.4', '都由棱角分明的方块拼成，没有圆角', '地板、墙和家具都是棱角分明的方块，没有圆角；盆栽植物、熊头像图案和阴影不在本条判。', J)

req('SR-05', '地板', 'floor')
ev('4.2.1+4.3.1', '一块正方形地板', '地板是正方形；明显长方形或其他形状不满足。', PJ)
ev('4.3.1', '很薄的正方形板', '地板是很薄的板，侧边只露出一条薄边；没有厚度或厚得像台子不满足。', J)
ev('4.3.2', '浅灰白色的木地板', '地板上表面为浅灰白色；深棕、黑色或彩色不满足。', PJ)
ev('4.3.2', '木纹和接缝清晰', '地板表面看得出由一条条宽木条拼成，有清晰的接缝和木纹；纯色平面不满足。', J)
ev('4.3.2', '木条与左墙平行', '木条的方向与左墙平行；与右墙平行或斜铺不满足。', J)
ev('4.3.3', '左前方一条为棕色', '地板左前方的侧边露出薄薄的棕色木边。', PJ)
ev('4.3.3', '右前方一条为较浅的浅棕色', '地板右前方的侧边是比左前边浅的浅棕色。', PJ)

req('SR-06', '墙面与踢脚线', 'walls')
ev('4.4.1', '一整面没有开口的墙', '左墙是一整面墙，没有门窗开口。', J)
ev('4.4.1', '内侧面为白色', '左墙内侧面为白色。', PJ)
ev('4.4.1', '下半部分书桌和显示器后面的墙上有几片柔和的浅灰色阴影', '左墙下半部分、书桌和显示器后面的墙上有柔和的浅灰色阴影；完全没有阴影不满足。', J)
ev('4.4.2', '内侧面为浅灰色，比左墙略暗', '右墙内侧面为浅灰色，比左墙略暗。', PJ,
   note='右墙上窗户、搁板和熊头像画的位置由各自的条件判，不另设条件。')
ev('4.4.3', '墙的顶面为浅灰色', '墙的顶面为浅灰色；深色或彩色不满足。', PJ)
ev('4.4.3', '敞开一端的端面为接近白色的浅灰色', '墙在敞开一端的端面为接近白色的浅灰色；深色或彩色不满足。', PJ)
ev('4.4.4', '两面墙的内侧底部各有一条', '两面墙的内侧底部各有一条踢脚线，贯穿整面墙；缺一面或只有一段不满足。', J, members=['左墙踢脚线', '右墙踢脚线'], key='skirting')
ev('4.4.4', '很低的', '踢脚线很低，只占墙高的一小部分。', J, members=['左墙踢脚线', '右墙踢脚线'])
ev('4.4.4', '浅灰白色踢脚线', '踢脚线为浅灰白色。', PJ, members=['左墙踢脚线', '右墙踢脚线'])

req('SR-07', '地毯', 'rug')
ev('4.5.1', '平铺在地板中部偏前的位置', '地板上平铺着一块地毯。', J, key='rug')
ev('4.5.1', '不压在书桌下面', '地毯不伸到书桌下面。', J)
ev('4.5.1', '离右墙和地板前方两条边都留有一段距离', '地毯离右墙和地板前方两条边都留有一段距离，不贴边。', J)
ev('4.5.1', '在沿左墙的方向上大致居中', '在沿左墙的方向上，地毯大致居中。', PJ)
ev('4.5.2', '正方形', '地毯是正方形。', PJ)
ev('4.5.2', '边长约为地板边长的五分之三', '地毯边长约为地板边长的五分之三；只有一小块或几乎铺满地板不满足。', PJ)
ev('4.5.2', '很薄', '地毯很薄，几乎贴着地板。', J)
ev('4.5.3', '深藏青色', '地毯为深藏青色（很深的蓝）；黑色、灰色或其他颜色不满足。', PJ)
ev('4.5.3', '长毛地毯，表面有毛绒的明暗纹理', '地毯表面有毛绒的明暗纹理，不是纯色平面。', J)

req('SR-08', 'JFDI 牌子', 'jfdi')
ev('4.6.1', '挂在左墙上部', '左墙上挂着一块牌子。', J, key='jfdi')
ev('4.6.1', '牌子上沿接近墙顶', '牌子在左墙上部，上沿接近墙顶。', PJ)
ev('4.6.1', '在左墙长度方向上大致居中', '在左墙长度方向上牌子大致居中。', PJ,
   note='牌子在书桌上方由它居中、靠上和书桌居中决定，不另设条件。')
ev('4.6.2', '横向长方形', '牌子是横向长方形，宽约为高的 1.5 倍；正方形或很扁的长条不满足。', PJ)
ev('4.6.2', '宽度约为左墙长度的四分之一', '牌子宽度约为左墙长度的四分之一。', PJ)
ev('4.6.3', '黑色底', '牌子底色为黑色。', PJ)
ev('4.6.3', '“JFDI”', '牌子上的文字为“JFDI”，逐字一致。', PJ, key='jfdi_text')
ev('4.6.3', '白色粗体无衬线字', '文字为白色。', PJ)
ev('4.6.3', '白色粗体无衬线字', '文字为粗体。', J)
ev('4.6.3', '白色粗体无衬线字', '文字为无衬线字体。', J)
ev('4.6.3', '正面居中写着', '文字在牌子正面居中，四个字母几乎占满牌子宽度；文字很小或超出牌子不满足。', PJ)

req('SR-09', '熊头像画', 'bear')
ev('4.7.1', '挂在右墙远离墙角的一侧', '右墙上挂着一幅画。', J, key='bear')
ev('4.7.1', '位于墙高的中下部', '画位于墙高的中下部。', PJ)
ev('4.7.1', '在搁板正下方，左右与搁板对齐', '画在搁板正下方，左右与搁板大致对齐。', PJ,
   note='画在右墙远离墙角一侧，由它与搁板对齐和搁板的位置决定，不另设条件。')
ev('4.7.2', '正方形薄画板', '画板是正方形。', PJ)
ev('4.7.2', '边长约为墙高的四分之一', '画板边长约为墙高的四分之一，与搁板长度相近。', PJ)
ev('4.7.3', '白色底', '画面底色为白色。', PJ)
ev('4.7.3', '卡通熊头', '画面上是一个卡通熊头（圆耳朵的熊）。', J, key='bear_head')
ev('4.7.3', '灰度的', '熊头是灰度的（黑白灰），没有彩色。', PJ)
ev('4.7.3', '戴着一副黑色墨镜', '熊头戴着一副黑色墨镜。', J)
ev('4.7.3', '熊头约占画面的四分之三', '熊头约占画面的四分之三；很小或超出画板不满足。', PJ)

req('SR-10', '搁板', 'shelf')
ev('4.8.1', '钉在右墙远离墙角的一侧', '右墙上远离墙角的一侧钉着一块搁板。', J, key='shelf')
ev('4.8.1', '高度约为墙高的三分之二', '搁板高度约为墙高的三分之二。', PJ,
   note='与窗户中部大致齐平，由搁板和窗户各自的高度决定，不另设条件。')
ev('4.8.2', '白色的长条薄板', '搁板为白色。', PJ)
ev('4.8.2', '从墙面向房间里伸出', '搁板是从墙面向房间里伸出的长条薄板。', J)
ev('4.8.2', '长度约为墙长的四分之一', '搁板长度约为墙长的四分之一。', PJ)
ev('4.8.3', '依次放着一个方块灯和一盆盆栽', '搁板上放着两样东西：一个方块灯和一盆盆栽。', J, key='shelf_items')
ev('4.8.3', '从靠近窗户的一端起', '从靠近窗户的一端起依次是方块灯、盆栽；顺序相反不满足。', J)

req('SR-11', '方块灯', 'light_cube')
ev('4.8.4', '小立方体', '方块灯是一个小立方体。', J, key='cube')
ev('4.8.4', '白色的小立方体', '白天方块灯为白色。', PJ)
ev('4.8.4', '转了一个角度，一条竖棱朝向房间', '方块灯转了一个角度，一条竖棱朝向房间，不与搁板边缘平行。', J)
ev('4.8.4', '大小与花盆相近', '方块灯大小与花盆相近。', PJ)

req('SR-12', '盆栽', 'plant')
ev('4.8.5', '方形小花盆', '盆栽有一个方形小花盆。', J, key='pot')
ev('4.8.5', '赤陶色', '花盆为赤陶色（橙棕色）。', PJ)
ev('4.8.5', '盆口露出黑色泥土', '花盆盆口露出黑色的泥土。', J)
ev('4.8.5', '绿色的阔叶植物', '盆里有一株植物，叶片为绿色。', PJ, key='plant')
ev('4.8.5', '阔叶植物，叶片层层向上', '植物是叶片层层向上的阔叶植物；草叶、仙人掌或花朵不满足。', J)
ev('4.8.5', '植物高度约为花盆的三倍', '植物高度约为花盆的三倍。', PJ)

req('SR-13', '窗户与窗台', 'window')
ev('4.9.1+4.9.2', '开在右墙靠近墙角的一侧', '右墙上开着一扇窗户。', J, key='window')
ev('4.9.1', '离墙角只有一小段墙', '窗户在右墙靠近墙角的一侧，离墙角只有一小段墙。', PJ)
ev('4.9.1', '下沿约在墙高的一半处', '窗户下沿约在墙高的一半处。', PJ)
ev('4.9.1', '上沿接近墙顶', '窗户上沿接近墙顶。', PJ)
ev('4.9.1', '宽度约为右墙长度的一半', '窗户宽度约为右墙长度的一半。', PJ,
   note='高度略小于宽度，由上下沿位置和宽度决定，不另设条件。')
ev('4.9.2', '白天看不到百叶帘', '白天窗户上看不到百叶帘，玻璃露在外面。', J)
ev('4.9.3', '白色方条围成的长方形外框', '窗框为白色。', PJ)
ev('4.9.3', '中间有一根横档', '窗框是长方形外框，中间有一根横档；没有横档、竖档或多根档不满足。', J, key='window_bar')
ev('4.9.3', '上小下大两格，上格约占三分之一', '横档把玻璃分成上小下大两格，上格约占三分之一。', PJ)
ev('4.9.4', '淡天蓝色', '玻璃为淡天蓝色。', PJ)
ev('4.9.4', '半透明', '玻璃半透明，能透出后面的背景色。', J)
ev('4.9.4', '两道斜向的白色高光', '玻璃上有两道斜向的白色高光。', J)
ev('4.9.5', '位于窗户下沿', '窗户下沿有一块窗台，向房间里伸出。', J, key='sill')
ev('4.9.5', '长度与窗户相同', '窗台长度与窗户相同。', PJ)
ev('4.9.5', '棕色木纹板', '窗台为棕色、有木纹。', PJ)

req('SR-14', '书桌的桌面与桌腿', 'desk')
ev('4.10.1+4.10.3', '靠左墙摆放，长边贴着左墙', '有一张书桌靠左墙摆放，长边贴着左墙。', J, key='desk')
ev('4.10.1', '在左墙长度方向上居中', '在左墙长度方向上书桌居中，两端离墙角和左墙敞开一端的距离相近。', PJ)
ev('4.10.2', '桌面长度约为左墙长度的四分之三', '桌面长度约为左墙长度的四分之三。', PJ)
ev('4.10.2', '进深约为桌长的五分之二', '桌面进深约为桌长的五分之二。', PJ)
ev('4.10.2', '桌面高度约为墙高的三分之一', '桌面高度约为墙高的三分之一。', PJ)
ev('4.10.4', '一块较薄的长方形台面', '桌面是一块较薄的长方形台面。', J)
ev('4.10.4', '黑色石材', '桌面为黑色。', PJ)
ev('4.10.4', '布满白色和灰色的细小斑点，前沿也能看到同样的斑点', '桌面上布满白色和灰色的细小斑点，前沿也有；纯色或木纹不满足。', J)
ev('4.10.5', '两条，分别靠近书桌的左右两端', '书桌有两条桌腿，分别靠近左右两端。', J, key='legs')
ev('4.10.5', '黑色', '两条桌腿都是黑色。', PJ, members=['左桌腿', '右桌腿'])
ev('4.10.5', '每条由一根竖直的方柱和一根贴地的横脚组成', '每条桌腿由一根竖直的方柱和一根贴地的横脚组成；四条细腿或板式桌腿不满足。', J, members=['左桌腿', '右桌腿'])
ev('4.10.5', '横脚与左墙垂直', '横脚与左墙垂直。', J, members=['左桌腿', '右桌腿'])
ev('4.10.5', '长度约为桌面进深的四分之三', '横脚长度约为桌面进深的四分之三。', PJ, members=['左桌腿', '右桌腿'])
ev('4.10.5', '方柱立在横脚中部偏墙的位置', '方柱立在横脚中部偏墙的位置。', J, members=['左桌腿', '右桌腿'])
ev('4.10.6', '桌下地板上有一片模糊的深色阴影', '桌下地板上有模糊的深色阴影，从左墙向房间里逐渐变淡。', J)

req('SR-15', '主机', 'mac')
ev('4.10.7', '挂在桌面下方', '桌面下方挂着一个扁平的方盒。', J, key='mac')
ev('4.10.7', '靠近右端的位置', '方盒靠近书桌右端（靠右墙的一端）。', J)
ev('4.10.7', '浅灰色', '方盒为浅灰色。', PJ)

req('SR-16', '两台显示器', 'monitors')
ev('4.10.8', '横向的宽屏', '桌上有一台横向的宽屏显示器。', J, key='main_monitor')
ev('4.10.8', '宽约为高的 2.4 倍', '主显示器是宽约为高 2.4 倍的超宽屏；普通 16:9 的比例或接近正方形不满足。', PJ)
ev('4.10.8', '宽度约为桌长的一半', '主显示器宽度约为桌长的一半。', PJ)
ev('4.10.8', '位于桌面长度方向的正中、靠近左墙', '主显示器位于桌面长度方向的正中、靠近左墙。', PJ)
ev('4.10.8', '屏幕朝向房间', '主显示器屏幕朝向房间，背面朝墙。', J)
ev('4.10.8', '下沿明显高出桌面', '主显示器下沿明显高出桌面，中间露出支撑立柱。', J)
ev('4.10.8+4.10.9', '一根灰色细立柱支撑', '两台显示器下方各有一根灰色细立柱支撑。', J, members=['主显示器', '竖屏显示器'])
ev('4.10.8', '屏幕下方偏左', '主显示器的立柱在屏幕下方偏左（书桌左端一侧）。', J)
ev('4.10.9', '竖向的屏幕', '桌上还有一台竖向的显示器。', J, key='portrait_monitor')
ev('4.10.9', '高约为宽的 1.6 倍', '竖屏显示器高约为宽的 1.6 倍。', PJ)
ev('4.10.9', '比主显示器高', '竖屏显示器的上沿比主显示器高。', PJ)
ev('4.10.9', '位于主显示器右侧、靠近书桌右端', '竖屏显示器位于主显示器右侧、靠近书桌右端（靠右墙的一端）；在左侧不满足。', J)
ev('4.10.9', '略微靠前', '竖屏显示器比主显示器略微靠前（离墙稍远）。', J)
ev('4.10.9', '转过约 30 度斜对着桌前的座位', '竖屏显示器转过一个角度，斜对着桌前的座位，不与主显示器平行。', J)
ev('4.10.8+4.10.9', '没有任何画面内容', '两块屏幕都没有任何画面内容（网页、图片、文字、壁纸等）。', J, members=['主显示器', '竖屏显示器'])
ev('4.10.8+4.10.9', '屏幕为均匀的中灰色', '两块屏幕都是均匀的中灰色；黑色、白色或彩色不满足。', PJ, members=['主显示器', '竖屏显示器'])
ev('4.10.8+4.10.9', '边框和背面为深灰色', '两台显示器的边框和背面为深灰色。', PJ, members=['主显示器', '竖屏显示器'])

req('SR-17', '鼠标垫', 'mousemat')
ev('4.10.10', '一块黑色的长方形垫子', '桌面上平铺着一块长方形垫子。', J, key='mousemat')
ev('4.10.10', '黑色', '垫子为黑色。', PJ)
ev('4.10.10', '桌面中部靠前的位置', '垫子在桌面中部靠前（靠房间一侧）的位置。', PJ)
ev('4.10.10', '长度约为桌长的一半', '垫子长度约为桌长的一半。', PJ)
ev('4.10.10', '键盘和鼠标都放在上面', '键盘和鼠标都放在垫子上。', J)

req('SR-18', '键盘', 'keyboard')
ev('4.10.11', '横放在主显示器前方的鼠标垫上', '主显示器前方横放着一把键盘。', J, key='keyboard')
ev('4.10.11', '长度约为桌长的五分之一', '键盘长度约为桌长的五分之一。', PJ)
ev('4.10.11', '深灰色底座', '键盘底座为深灰色。', PJ)
ev('4.10.11', '浅灰白色键帽', '键帽以浅灰白色为主，看得出一颗颗键帽。', J)
ev('4.10.11', '右侧有几列浅粉色键帽', '键盘右侧有几列浅粉色键帽。', J)
ev('4.10.11', '最左端有一颗红色键帽', '键盘最左端有一颗红色键帽。', J)

req('SR-19', '鼠标', 'mouse')
ev('4.10.12', '放在键盘右侧', '键盘右侧有一个鼠标。', J, key='mouse')
ev('4.10.12', '一个灰色的小方块', '鼠标是一个灰色的小方块。', J)
ev('4.10.12', '顶面有一小块亮绿色的光点', '鼠标顶面有一小块亮绿色的光点。', J)

req('SR-20', '台灯', 'lamp')
ev('4.10.13', '立在书桌左端靠墙的位置', '书桌上立着一盏台灯。', J, key='lamp')
ev('4.10.13', '书桌左端靠墙', '台灯在书桌左端（靠房间敞开一侧的一端）、靠墙的位置。', J)
ev('4.10.13', '一根灰色的细长灯杆', '台灯有一根细长的灯杆。', J)
ev('4.10.13', '一根灰色的细长灯杆', '灯杆为灰色。', PJ)
ev('4.10.13', '向墙的方向和上方倾斜，深灰色', '灯板为深灰色。', PJ)
ev('4.10.13', '顶端比两台显示器都高', '灯杆顶端比两台显示器都高。', PJ)
ev('4.10.13', '杆顶是一块扁平的长方形灯板', '杆顶是一块扁平的长方形灯板；圆形灯罩或球形灯泡不满足。', J)
ev('4.10.13', '向墙的方向和上方倾斜', '灯板向墙的方向和上方倾斜，不是水平或竖直。', J)

req('SR-21', '椅子的位置、朝向与大小', 'chair', 'element')
ev('4.11.1+4.11.3', '一把电竞椅', '房间里有一把椅子。', J, key='chair')
ev('4.11.1', '放在地毯上', '椅子放在地毯上。', J)
ev('4.11.1', '书桌中部的前方，离桌沿有一段距离', '椅子在书桌中部的前方，离桌沿有一段距离；贴着桌沿或远在房间另一侧不满足。', J)
ev('4.11.1', '椅面朝向书桌', '椅面朝向书桌，坐的人面朝书桌。', J,
   note='椅背朝向页面右侧、能看到椅背后面，由椅面朝向书桌和视角决定，不另设条件。')
ev('4.11.2', '椅子总高度约为墙高的一半，比桌面高出不少', '椅子总高度约为墙高的一半，比桌面高出不少。', PJ)

req('SR-22', '椅子的部件', 'chair.parts')
ev('4.11.4', '五根浅灰色的支腿从中心等角度向外伸出', '底座有五根支腿，从中心等角度向外伸出；四根、三根或不均匀不满足。', J, key='chair_base')
ev('4.11.4', '每根末端有一个黑色的小方块轮子', '每根支腿末端有一个小轮子。', J)
ev('4.11.5', '一根竖直的黑色方柱，连接底座中心和坐垫', '有一根竖直的气杆连接底座中心和坐垫。', J)
ev('4.11.6', '黑色的方形厚垫', '有一块方形的厚坐垫。', J, key='seat')
ev('4.11.7', '坐垫左右两侧各有一条向外上方翘起约 15 度的长条侧翼', '坐垫左右两侧各有一条长条侧翼。', J, members=['左侧翼', '右侧翼'], key='wings')
ev('4.11.7', '向外上方翘起约 15 度', '侧翼向外上方微微翘起；平放或竖直不满足。', J, members=['左侧翼', '右侧翼'])
ev('4.11.8', '立在坐垫后部的高靠背', '坐垫后部立着一块高靠背。', J, key='back')
ev('4.11.8', '高度约为坐垫宽度的 1.3 倍', '靠背高度约为坐垫宽度的 1.3 倍。', PJ)
ev('4.11.8', '略向后仰约 10 度', '靠背略向后仰；竖直或前倾不满足。', J)
ev('4.11.8', '靠背后面的上部有一个小的熊头像标志', '靠背后面的上部有一个小的熊头像标志。', J)
ev('4.11.9', '靠背顶上的一块方形厚块', '靠背顶上有一块方形厚块作头枕。', J, key='headrest')
ev('4.11.10', '左右各一个', '左右各有一个扶手，由一根短竖柱和一块向前伸出的水平扶手板组成。', J, members=['左扶手', '右扶手'], key='armrests')
ev('4.11.4', '五根浅灰色的支腿', '五根支腿为浅灰色。', PJ)
ev('4.11.5+4.11.4+4.11.6+4.11.7', '一根竖直的黑色方柱', '以下部分为黑色：轮子、气杆、坐垫、侧翼。只判已出现的部分。', PJ,
   target='chair.black', objs=['chair.wheels', 'chair.spine', 'chair.seat', 'chair.wings'], members=['轮子', '气杆', '坐垫', '侧翼'])
ev('4.11.8+4.11.9', '左右两条窄边为近黑色', '以下部分为近黑色（比坐垫的纯黑略浅）：靠背左右窄边、头枕。只判已出现的部分。', PJ,
   target='chair.nearblack', objs=['chair.back.edges', 'chair.headrest'], members=['靠背窄边', '头枕'])
ev('4.11.8+4.11.10', '前后两面为深灰色', '以下部分为深灰色（比坐垫略浅）：靠背前后两面、两个扶手。只判已出现的部分。', PJ,
   target='chair.darkgray', objs=['chair.back.faces', 'chair.armrests'], members=['靠背前后两面', '扶手'])
ev('4.11.6+4.11.7', '左右两侧的外侧面为白色', '坐垫和侧翼的左右外侧面为白色。只判已出现的部分。', PJ,
   target='chair.white', objs=['chair.seat.sides', 'chair.wings.sides'], members=['坐垫外侧面', '侧翼外侧面'])
ev('4.11.7+4.11.8+4.11.9', '四周镶细红边', '侧翼、靠背左右窄边和头枕左右窄边镶着细红边。只判已出现的部分。', J,
   target='chair.red_trim', objs=['chair.wings', 'chair.back.edges', 'chair.headrest'], members=['侧翼', '靠背窄边', '头枕窄边'])

req('SR-23', '墙上挂件的厚度与阴影', 'wall_items', 'relation')
ev('4.6.2+4.7.2', '薄板', 'JFDI 牌子和熊头像画都是贴墙的薄板，不是厚块。', J, objs=['jfdi', 'bear'], members=['JFDI 牌子', '熊头像画'])
ev('4.6.4+4.7.4+4.8.2+4.9.5', '有一圈模糊的深色阴影', '以下挂件旁边的墙上都有模糊的深色阴影：JFDI 牌子、熊头像画、搁板、窗台。只判已出现的挂件。', J,
   objs=['jfdi', 'bear', 'shelf', 'sill'], members=['JFDI 牌子', '熊头像画', '搁板', '窗台'], key='wall_shadows')
ev('4.6.4', '偏向页面左下方', '白天 JFDI 牌子的阴影偏向页面左下方（露在牌子左边和下边外侧）。', J, target='jfdi.shadow', key='jfdi_shadow')
ev('4.7.4', '画板右下方', '熊头像画的阴影偏向右下方。', J, target='bear.shadow', key='bear_shadow')
ev('4.8.2+4.9.5', '板下方的墙上有一片模糊的阴影', '搁板和窗台的阴影在板的下方。', J, objs=['shelf', 'sill'], members=['搁板', '窗台'])

# ================================================================ interaction, grouped by owning object
req('DR-01', '页面静止与切换方式', 'page', 'interaction', 'dynamic')
ev('M4.1', '没有自动播放或循环的动画', '默认、夜间、缩放三种状态下，间隔 2 秒的截图相同，没有自动播放或循环的动画。', P, 'idle', members=['默认', '夜间', '缩放'])
ev('M4.1', '没有声音', '页面不播放声音，没有音频元素在播放。', P, 'idle')
ev('M3.1', '点击后立即到位，没有过渡动画', '点击灯光和缩放按钮后，画面立即到达新状态，没有可见的过渡动画（100 毫秒后已与终态相同）。', P, 'switch', members=['灯光切换', '缩放切换'])

req('DR-02', '背景的夜间变化', 'page', 'interaction', 'dynamic')
ev('M1.2', '整页变为深藏青色，接近黑色', '夜间模式下页面背景变为深藏青色、接近黑色。', PJ, 'night')
ev('M1.10', '回到白天的样子', '再次点击灯光入口后，背景回到初始的浅天蓝色。按字面判：夜间时背景本就没变的，不在本条重复扣分。', PJ, 'back_light')

req('DR-03', '按钮的交互', 'buttons', 'interaction', 'dynamic')
ev('M1.1+M1.10', '点击右下角的灯光按钮，进入夜间模式', '点击灯光按钮进入夜间模式并保持，再点回到白天，可反复切换。按钮、背景或房间任一有变化即算切换，变化是否正确由对应条件判。', P, 'toggle_light', key='click_light')
ev('M1.9', '灯光按钮的图标由月牙换成太阳', '夜间模式下灯光按钮的图标换成太阳：中间一个实心圆，四周一圈短光芒。', J, 'night', key='sun')
ev('M1.9', '颜色不变', '夜间模式下两个按钮的图标颜色与白天相同。', P, 'night', members=['灯光图标', '缩放图标'])
ev('M1.9', '缩放按钮不变', '夜间模式下缩放按钮的图标、位置和样子不变。', P, 'night')
ev('M1.10', '回到白天的样子', '再次点击后灯光按钮的图标换回月牙。按字面判：夜间时本就没换的，不在本条重复扣分。', PJ, 'back_light')
ev('M2.1+M2.7', '点击缩放按钮', '点击缩放按钮进入缩放并保持，再点回到默认视角，可反复切换。按钮或画面任一有变化即算切换，变化是否正确由对应条件判。', P, 'toggle_zoom', key='click_zoom')
ev('M2.5', '灯光按钮隐藏', '缩放状态下灯光按钮隐藏。', P, 'zoom')
ev('M2.5', '缩放按钮留在原位', '缩放状态下缩放按钮留在原来的位置，没有移到别处。', P, 'zoom')
ev('M2.5', '出现白色圆形底', '缩放状态下缩放按钮出现白色圆形底。', PJ, 'zoom')
ev('M2.5', '图标换成镜片里是减号的放大镜', '缩放状态下缩放按钮的图标换成镜片里是减号的放大镜。', J, 'zoom')
ev('M2.7', '椅子和灯光按钮重新出现', '再次点击缩放按钮后，灯光按钮重新出现。按字面判：缩放时本就没隐藏的，不在本条重复扣分。', P, 'back_zoom')
ev('M2.7', '回到默认视角', '再次点击缩放按钮后，缩放按钮的白色圆底消失，图标换回加号放大镜。按字面判：缩放时本就没变的，不在本条重复扣分。', PJ, 'back_zoom')

req('DR-04', '工作室的夜间变化', 'room', 'interaction', 'dynamic')
ev('M1.3', '墙面、踢脚线、地板、窗台、地毯、书桌和桌上的物品、熊头像画、盆栽都明显变暗', '夜间模式下以下部分都比白天明显变暗：踢脚线、窗台、地毯、书桌和桌上的物品、盆栽。墙、地板、屏幕和熊头像画的颜色由下面几条判。', P, 'night',
   members=['踢脚线', '窗台', '地毯', '书桌和桌上物品', '盆栽'])
ev('M1.3', '左墙变为中灰色，右墙更暗', '夜间模式下左墙变为中灰色，右墙比左墙更暗。', PJ, 'night')
ev('M1.3', '地板变为深灰色', '夜间模式下地板上表面变为深灰色。', PJ, 'night')
ev('M1.3', '前面两条侧边变为深棕色', '夜间模式下地板前面两条侧边变为深棕色。', PJ, 'night', members=['左前侧边', '右前侧边'])
ev('M1.3', '显示器屏幕变为深灰色', '夜间模式下两块屏幕变为深灰色。', PJ, 'night', members=['主显示器', '竖屏显示器'])
ev('M1.3', '熊头像画变为灰色', '夜间模式下熊头像画整体变为灰色（白底变暗）。', PJ, 'night')
ev('M1.4', '盖住整个窗户', '夜间模式下窗户放下一整幅百叶帘，盖住整个窗户。', J, 'night', key='blinds')
ev('M1.4', '由 11 条', '百叶帘由 11 条木条组成。', PJ, 'night')
ev('M1.4', '横向的', '百叶帘的木条是横向的。', J, 'night')
ev('M1.4', '棕色木条', '百叶帘的木条为棕色。', PJ, 'night')
ev('M1.4', '条与条之间有细缝', '百叶帘的木条之间有细缝。', J, 'night')
ev('M1.5', '左墙上灯头附近和上方出现一大片柔和的暖白色光晕', '夜间模式下左墙上灯头附近和上方出现一大片柔和的暖白色光晕。', J, 'night', key='lamp_glow')
ev('M1.5', '一直照到 JFDI 牌子附近', '光晕向上一直照到 JFDI 牌子附近；只有灯头周围一小圈不满足。', J, 'night', key='glow_reach')
ev('M1.6', '方块灯变为粉色', '夜间模式下方块灯变为粉色。', PJ, 'night')
ev('M1.6', '发出柔光', '夜间模式下方块灯周围有柔和的发光。', J, 'night')
ev('M1.6', '周围的右墙和搁板表面被映成淡粉色', '夜间模式下方块灯周围的右墙和搁板表面被映成淡粉色。', J, 'night', members=['右墙', '搁板表面'])
ev('M1.7', '文字由白色变为浅灰色', '夜间模式下 JFDI 文字变为浅灰色（比白天暗、仍是浅色）。', PJ, 'night')
ev('M1.7', '牌子的阴影移到左边和上边外侧', '夜间模式下牌子的阴影偏向页面左上方。', J, 'night')
ev('M1.8', '白色部分变为灰色', '夜间模式下椅子的白色部分变为灰色。', PJ, 'night')
ev('M1.8', '红边变为暗红色', '夜间模式下椅子的红边变为暗红色。', PJ, 'night')
ev('M1.10', '回到白天的样子', '再次点击灯光入口后，房间回到白天的样子：百叶帘收起、台灯和方块灯熄灭、各部分颜色恢复。按字面判：夜间时本就没变的，不在本条重复扣分。', PJ, 'back_light')

req('DR-05', '工作室的缩放', 'room', 'interaction', 'dynamic')
ev('M2.2', '画面放大到原来的约六倍', '缩放状态下画面明显拉近，放大到书桌和两台显示器横向铺满画面；只放大一点或放大到只看见一个物体不满足。', PJ, 'zoom',
   note='裁到哪里随窗口比例变化，不判。')
ev('M2.2', '视线与左墙垂直，房间不再倾斜', '缩放状态下视线与左墙垂直，正对书桌，房间不再倾斜。', J, 'zoom')
ev('M2.3', '主显示器位于画面中部', '缩放状态下主显示器位于画面中部。', PJ, 'zoom',
   note='台灯、主显示器、竖屏显示器从左到右的顺序，竖屏显得较窄，键盘只露侧面，桌下的主机和桌腿，都由书桌的布局和正对的视线决定，不另设条件。')
ev('M2.3', '桌面石材的前沿横贯画面下部', '缩放状态下桌面石材的前沿横贯画面下部。', J, 'zoom')
ev('M2.4', '椅子消失', '缩放状态下椅子消失。', P, 'zoom')
ev('M2.6', '保持夜间的配色', '夜间模式下进入缩放，画面保持夜间配色，左墙上台灯的光晕仍然可见。', J, 'night_zoom')
ev('M2.7', '回到默认视角', '再次点击缩放按钮后，回到默认视角，椅子重新出现。按字面判：缩放时本就没变的，不在本条重复扣分。', PJ, 'back_zoom')

# ---------------------------------------------------------------- step 4: sources in the final input.json
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
SRC = {}
for line in (OUTDIR / 'sources_final.txt').read_text(encoding='utf-8').splitlines():
    if not line.strip() or line.startswith('#'):
        continue
    eid, rest_ = line.split(' ', 1)
    cites, _, why = rest_.partition(' => ')
    SRC[eid] = ([tuple(c.strip().split('|', 1)) for c in cites.split(' ;; ')], why.strip())
ALL = [f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']]
assert sorted(SRC) == sorted(ALL), (set(ALL) - set(SRC), set(SRC) - set(ALL))
for r in R:
    r['source_fields'] = []
    for e in r['mandatory_evidence']:
        eid = f"{r['id']}.{e['id']}"
        cites, why = SRC[eid]
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['input_full_refs'] = e['source_refs']
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = f"推断：由“{e['source_quote']}”推出，{why}" if why else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used and k not in HEADERS]
assert not missing, f'input_full items without a rule: {missing}'

STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'desktop', 'downstream': down, 'when': when}


def F(rid, text):
    hit = [k for k in EV if k.startswith(rid + '.') and text in EV[k]['check']]
    assert len(hit) == 1, (rid, text, hit)
    return hit[0]


def K(*keys):
    return [KEYS[k] for k in keys]


def rest(key):
    rid = KEYS[key].split('.')[0]
    return ids(rid, KEYS[key])


prerequisites = [
    pre(KEYS['buttons'], rest('buttons') + ids('DR-03'), '确认右下角没有按钮；只缺一个时只阻断与它相关的条件'),
    pre(KEYS['moon'], [F('SR-02', '凸的一边')], '确认灯光按钮不是月牙'),
    pre(KEYS['magnifier'], [F('SR-02', '加号'), F('SR-02', '手柄朝右下方')], '确认缩放按钮不是放大镜'),
    pre(KEYS['room_shadow'], rest('room_shadow'), '确认工作室下方没有阴影'),
    pre(KEYS['room'], [F('SR-04', '水平居中'), F('SR-04', '略偏上'), F('SR-04', '五分之三'), F('SR-04', '等比缩小'), F('SR-04', '完整显示'),
                       F('SR-04', '俯视'), F('SR-04', '转了 45 度'), F('SR-04', '墙高略小于'), F('SR-04', '厚度')],
        '确认没有房间（地板和墙都缺）；只缺一面墙时照常判'),
    pre(KEYS['skirting'], [F('SR-06', '很低'), F('SR-06', '浅灰白色')], '确认两面墙都没有踢脚线'),
    pre(KEYS['rug'], rest('rug'), '确认没有地毯'),
    pre(KEYS['jfdi'], rest('jfdi') + K('glow_reach', 'jfdi_shadow'), '确认左墙上没有牌子'),
    pre(KEYS['jfdi_text'], [F('SR-08', '文字为白色'), F('SR-08', '粗体'), F('SR-08', '无衬线'), F('SR-08', '正面居中'), F('DR-04', 'JFDI 文字')],
        '确认牌子上没有文字；文字不是“JFDI”时照常判'),
    pre(KEYS['wall_shadows'], K('jfdi_shadow', 'bear_shadow') + [F('SR-23', '板的下方'), F('DR-04', '阴影偏向页面左上方')], '确认挂件旁边都没有阴影；只缺某一件的阴影时只阻断它的方向条件'),
    pre(KEYS['bear'], rest('bear') + K('bear_shadow') + [F('DR-04', '熊头像画整体')], '确认右墙上没有画'),
    pre(KEYS['bear_head'], [F('SR-09', '灰度'), F('SR-09', '墨镜'), F('SR-09', '四分之三')], '确认画上没有熊头'),
    pre(KEYS['shelf'], rest('shelf') + [F('DR-04', '搁板表面')], '确认没有搁板；方块灯和盆栽放在别处时仍照常判它们自身的条件'),
    pre(KEYS['shelf_items'], [F('SR-10', '靠近窗户的一端')], '确认搁板上没有方块灯或盆栽'),
    pre(KEYS['cube'], rest('cube') + [F('DR-04', '方块灯变为粉色'), F('DR-04', '柔和的发光'), F('DR-04', '搁板表面')], '确认没有方块灯'),
    pre(KEYS['pot'], [F('SR-12', '赤陶色'), F('SR-12', '泥土'), F('SR-12', '三倍')], '确认没有花盆'),
    pre(KEYS['plant'], [F('SR-12', '层层向上'), F('SR-12', '三倍')], '确认没有植物'),
    pre(KEYS['window'], rest('window') + K('blinds'), '确认右墙上没有窗户'),
    pre(KEYS['window_bar'], [F('SR-13', '上小下大')], '确认窗框没有横档'),
    pre(KEYS['sill'], [F('SR-13', '窗台长度'), F('SR-13', '棕色')], '确认没有窗台'),
    pre(KEYS['desk'], rest('desk') + [F('SR-15', '右端'), F('SR-16', '桌长的一半'), F('SR-16', '桌面长度方向的正中'), F('SR-17', '中部靠前'),
                                      F('SR-17', '桌长的一半'), F('SR-18', '桌长的五分之一'), F('SR-20', '书桌左端'), F('SR-21', '书桌中部的前方')],
        '确认没有书桌；桌上物品放在别处时，只阻断它们与书桌的位置和比例条件'),
    pre(KEYS['legs'], [F('SR-14', '都是黑色'), F('SR-14', '竖直的方柱'), F('SR-14', '与左墙垂直'), F('SR-14', '横脚长度'), F('SR-14', '中部偏墙')], '确认没有桌腿'),
    pre(KEYS['mac'], [F('SR-15', '右端'), F('SR-15', '浅灰色')], '确认桌下没有主机'),
    pre(KEYS['main_monitor'], [F('SR-16', '2.4 倍'), F('SR-16', '桌长的一半'), F('SR-16', '桌面长度方向的正中'), F('SR-16', '朝向房间'), F('SR-16', '下沿明显高出'),
                               F('SR-16', '下方偏左'), F('SR-16', '上沿比主显示器高'), F('SR-16', '位于主显示器右侧'), F('SR-16', '略微靠前'), F('DR-05', '主显示器位于画面中部')],
        '确认没有横向宽屏；竖屏与它比较的条件一并阻断'),
    pre(KEYS['portrait_monitor'], [F('SR-16', '1.6 倍'), F('SR-16', '上沿比主显示器高'), F('SR-16', '位于主显示器右侧'), F('SR-16', '略微靠前'), F('SR-16', '转过一个角度')],
        '确认没有竖向显示器'),
    pre(KEYS['mousemat'], rest('mousemat'), '确认没有鼠标垫'),
    pre(KEYS['keyboard'], rest('keyboard') + [F('SR-19', '键盘右侧有一个鼠标')], '确认没有键盘；鼠标存在时只阻断它“在键盘右侧”的判断'),
    pre(KEYS['mouse'], rest('mouse'), '确认没有鼠标'),
    pre(KEYS['lamp'], rest('lamp') + [F('DR-04', '暖白色光晕'), F('DR-04', '照到 JFDI')], '确认没有台灯'),
    pre(KEYS['chair'], rest('chair') + ids('SR-22') + [F('DR-04', '椅子的白色'), F('DR-04', '椅子的红边'), F('DR-05', '椅子消失')], '确认没有椅子'),
    pre(KEYS['chair_base'], [F('SR-22', '末端有一个小轮子'), F('SR-22', '五根支腿为浅灰色')], '确认没有五爪底座'),
    pre(KEYS['back'], [F('SR-22', '1.3 倍'), F('SR-22', '向后仰'), F('SR-22', '熊头像标志')], '确认没有靠背'),
    pre(KEYS['blinds'], [F('DR-04', '11 条'), F('DR-04', '是横向的'), F('DR-04', '为棕色'), F('DR-04', '细缝')], '确认夜间没有百叶帘'),
    pre(KEYS['click_light'], ids('DR-02') + [k for k in ids('DR-03') if EV[k]['state'] in ('night', 'back_from_night') and k != KEYS['click_light']] + ids('DR-04') + [F('DR-05', '保持夜间配色')],
        '确认点击灯光入口（灯光按钮缺失时没有入口）无法进入夜间模式'),
    pre(KEYS['click_zoom'], [k for k in ids('DR-03') if EV[k]['state'] in ('zoom', 'back_from_zoom')] + ids('DR-05'), '确认点击缩放入口无法进入缩放'),
]
# keep the list readable: drop accidental self references
for p in prerequisites:
    p['downstream'] = [d for d in dict.fromkeys(p['downstream']) if d != p['upstream']]

n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '背景与页面', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01', 'DR-02']},
    {'id': 'M2', 'name': '右下角按钮', 'cap': 1, 'requirements': ['SR-02', 'DR-03']},
    {'id': 'M3', 'name': '投影', 'cap': 0.5, 'requirements': ['SR-03']},
    {'id': 'M4', 'name': '工作室', 'cap': 8,
     'requirements': ['SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13', 'SR-14', 'SR-15', 'SR-16',
                      'SR-17', 'SR-18', 'SR-19', 'SR-20', 'SR-21', 'SR-22', 'SR-23', 'DR-04', 'DR-05']},
]
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)
assert sum(m['cap'] for m in MODULES) == 10

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-247',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 2026-12-22 09:17Z 确认第四步修改并要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，没判完的条件由 Claude 判；每份模型输出的 Judge 评测上限 3 元（用户 09:17Z：“每份输出评测额度3元，不是生成额度”）。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=交互），见 sources_final.txt。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。',
        'gt': 'ground_truth.html（2026-12-22 内嵌 normalize.css 后的版本）是写 input_full.json 的来源；规则草稿不从 GT 补条件。',
        'model_outputs': 'No model output exists or was read when drafting these rules.',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'desktop': [1280, 800], 'narrow': [500, 800],
                      'note': '窄屏只用于按较短一边缩放、完整显示、不滚动和按钮大小固定；其余在宽屏核对。'},
        'states': ['default', 'night', 'zoom', 'night_zoom', 'back_from_night', 'back_from_zoom', 'switching', 'idle'],
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'device_scale_factor': 1,
        'resources': 'JS 开启，外部图片可加载。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '房间的“左墙、右墙”以站在房间敞开一角、面朝墙角的人为准，与页面左右一致；书桌的左右以坐在桌前面朝左墙的人为准（右端靠右墙）；椅子的左右以坐在椅子上的人为准。检查文字同时注明画面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；看得出接近即满足。',
        'program_first': '颜色、几何、像素对比、滚动、显隐和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'detail_crops': '房间里的物体很小，给 Judge 附房间区域和书桌区域的放大裁图。',
        'textures': '地板、窗台、桌面、地毯、盆栽、键帽和熊头像在 GT 里是外部图片；条件只判颜色、纹理和图案的描述，不要求同一张图片。',
        'runtime_status': 'Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage.',
    },
    'quality_gate': [
        {'id': 'G1', 'description': 'HTML 能形成可评测的 DOM；仅解析器或环境失败不算模型致命失败。', 'source': 'project_output_contract'},
        {'id': 'G2', 'description': '按通用 v2 允许 JS；不因含脚本或事件属性判违规。', 'source': 'project_output_contract'},
        {'id': 'G3', 'description': '允许外部字体、字体样式表、图片和普通链接；资源可用性单独检查。', 'source': 'project_output_contract'},
        {'id': 'G4', 'description': '单个完整 HTML；页面 CSS 内嵌在 head/style 或元素 style 属性；JS 内嵌，不依赖外部脚本文件。', 'source': 'project_output_contract'},
        {'id': 'G5', 'description': 'input.forbidden 为空；不另造案例禁令。', 'source': 'input.forbidden'},
    ],
    'static_requirements': STAT,
    'dynamic_requirements': DYN,
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动点击采证。'},
    'granularity_policy': {
        'facts': '能独立失败的事实各写一条：有无与位置、大小、形状、颜色、纹理、方向、状态分开；文字的颜色、粗细、字体分开。',
        'parallel': '同一要求作用在并列对象、视口或状态上时合为一条，只判一次、定一档；成员见各条 members。要求不同的不合并（如地板左前、右前侧边的深浅关系单列）。不同家具的同色（如桌面、桌腿、鼠标垫都是黑色）不合并，用户 2026-12-22 定“保持分开”。',
        'color_groups': '椅子各部分的颜色按黑色/近黑、深灰、白色、细红边四组合并；缺失的部分由其存在条件判，颜色条只判已出现的部分，某组全部缺失时该条判 FAIL。',
        'consequences': '由另一条件必然带来的结果不重复设条件，见各条 note。',
        'entries': '每个按钮的点击各一条；切换后的结果按所属对象分别判，不按入口重复。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定上限（原话：“按建议的上限”）：背景与页面 0.5、右下角按钮 1、投影 0.5、工作室 8。模块按 input_full 1.2 列出的组成部分（按钮、投影、工作室）划分，背景单列；点击后的变化按所属对象归入模块。',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050、DEC-053）。',
        'assignment': '模块由整条 Requirement 组成，每条恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
        'modules': MODULES,
        'timing': '规则草稿阶段，尚无模型输出。',
    },
    'dependency_policy': {
        'version': 'model-dependency-fail/1.0',
        'rule': 'Confirmed missing model prerequisite that actually blocks another independent mandatory condition: both FAIL (DEC-029). Locator, network or collection failure: UNRESOLVED. Unblocked members/conditions still evaluated.',
        'prerequisites': prerequisites,
    },
    'attribution_policy': {
        'direct_duplicates': '同一事实只扣一次；门禁与 Evidence 不重复。',
        'shared': {
            '多余元素': '只由 SR-01.C2 判页面级多余内容；缺少的物体由各自的存在条件判。',
            '椅子颜色': '只由 SR-22 的四条颜色组判，部件存在条件不看颜色。',
            '夜间变暗': 'DR-04.C1 只判没有单列颜色的部分；墙、地板、屏幕、熊头像画的夜间颜色由 DR-04.C2–C6 判。',
            '白天阴影 / 夜间阴影': 'JFDI 牌子阴影的白天方向（SR-08）和夜间方向（DR-04）分别判。',
            '缩放的触发 / 结果': '点击能否切换由 DR-03 判，切换后的按钮样子归 DR-03，画面归 DR-05。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'Claude implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of the cited paragraphs of the final input.json', 'every input_full item except the convention and headings is covered by at least one rule (input_full_refs)', 'module and dependency IDs resolve'],
                     'not_performed': ['independent review']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input 段落 | 来源 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(dict.fromkeys(e['source_refs']))} | {e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单（生成）\n\n| 条件 | 合并的对象 | 共同检查 |\n|---|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} | {e['check'].replace(MERGE, '')} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else '# case-247 manual_v1 采分点审核稿\n\n'
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
by = {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}
print('merged', sum('members' in e for e in EV.values()))
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, by)
for m in MODULES:
    print(m['id'], m['name'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
