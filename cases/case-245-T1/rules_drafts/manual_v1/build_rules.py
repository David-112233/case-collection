"""Build eval_rules.json and the listing part of review.md for case-245 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-245-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.3', '3.4', '3.5', '3.6', '3.7', '3.8', '3.9'}  # section titles; may be quoted, need no rule of their own
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m:
        ITEMS[m[1]] = (FR, m[2])
ITEMS['M'] = (MC, inp[MC])

VP = {
    'wide': ('1280×900 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'large': ('1280×900 与 1920×1080 两个视口的默认状态，对比图案区尺寸。', 'default', ['wide', 'large']),
    'small': ('放不下原大图案的三个视口：1280×800（高度不够）、768×1024 与 375×667（宽度不够），默认状态。', 'default', ['short', 'tablet', 'phone']),
    'all': ('1280×900、1920×1080、1280×800、768×1024、375×667 五个视口的默认状态。', 'default', ['wide', 'large', 'short', 'tablet', 'phone']),
    'zoom': ('1280×900 默认状态；给 Judge 附整幅截图，以及第 5–8 排一整组和四条边的 4 倍放大截图（device_scale_factor 4）。', 'default', ['wide']),
    'idle': ('1280×900；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('1280×900；指针悬停在图案区中部、再点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}
SMALL = ['1280×800', '768×1024', '375×667']
ALL = ['1280×900', '1920×1080'] + SMALL


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, members=None, note=None, key=None, basis=None):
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
         'decider': decider, 'viewport': samples[0], 'state': state,
         'required_objects': [target], 'sample_viewports': samples,
         'input_full_refs': refs, 'source_basis': ('推断：' + basis) if basis else '明确写出'}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    r['source_fields'] += [x for x in fields if x not in r['source_fields']]
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


RED = ['1-1', '1-2', '1-3', '1-4', '2-3', '2-5', '3-2', '3-5', '4-2', '4-4', '4-5', '4-6']
STRIPED = ['1-5', '1-6', '2-1', '2-2', '2-4', '2-6', '3-1', '3-3', '3-4', '3-6', '4-1', '4-3']
assert len(set(RED + STRIPED)) == 24
PLAIN = ['2-2', '2-3', '2-5', '2-6', '3-1', '3-2', '3-4', '3-5', '4-1']
NOTCH = ['1-1', '1-4', '2-1', '4-4']
CUBE = ['2-1', '2-4', '1-3', '1-6']
PAIR = ['1-2 与 1-3', '1-5 与 1-6']
BOX = ['3-3', '3-6']
CUBE2 = ['4-3', '4-6']
WIN = ['1-6 退后的浅驼色墙', '3-3 右墙', '3-6 右墙']

# ================================================================ M1 page
req('SR-01', '页面背景、图案区的位置大小与滚动', 'page', 'region')
ev('1.1', '纯色深炭灰', '视口背景为单一的深炭灰色（近黑、略带蓝灰）；渐变、纹理、浅色或明显的彩色不满足。', PJ)
ev('1.2', '只有一块矩形图案区', '页面上有一块矩形图案区；没有图案或图案不成一块矩形（如铺满整个视口、圆形）不满足。', PJ, key='area')
ev('1.2', '没有文字、标题、按钮、链接或其他元素', '页面上除图案区外没有明显多出来的内容：标题、说明文字、按钮、链接或第二块图案。', PJ)
ev('1.3', '水平、垂直都居中', '图案区在视口中水平、垂直都居中，左右两边露出的背景大致相等，上下两边也大致相等。', P, 'all', members=ALL)
ev('1.4', '宽约为高的 1.36 倍', '图案区宽约为高的 1.36 倍；接近正方形（不到 1.2 倍）或宽于 1.6 倍不满足。', P)
ev('1.4', '图案区宽约占视口宽度的九成多', '1280×900 下图案区保持原大，宽约占视口宽度的九成多，左右各露出约为视口宽度 4% 的背景；铺满视口宽度或宽度不到视口的四分之三不满足。', P,
   note='上下只露出很窄一条背景由宽度和宽高比必然带来，不另设条件。')
ev('1.4', '视口再大，图案区也不再放大', '1920×1080 下图案区的宽高与 1280×900 下相同，没有随视口放大。', P, 'large')
ev('1.4', '整块等比缩小（格子数、比例和花样都不变）', '视口放不下时图案区整块等比缩小：宽高比不变，每排仍约 14 个格子、花样相同；只压窄宽度、改变格子数或重新排布不满足。', PJ, 'small', members=SMALL)
ev('1.4', '保持居中并完整显示，不被裁掉', '这些视口里图案区四条边都在视口内，图案完整可见，没有被裁掉。', P, 'small', members=SMALL)
ev('1.4', '缩到正好放下为止', '缩小的程度正好放下：受限的方向上只留窄边（宽度不够时左右各留出和 1280 宽时一样宽的边，高度不够时上下各留一条窄边）；贴满视口边缘，或缩得过小、受限方向上也留出大片背景不满足。', P, 'small', members=SMALL)
ev('1.5', '图案区四角是直角', '图案区四角是直角，没有圆角。', PJ)
ev('1.5', '没有边框', '图案区四周没有边框或描边，格子被切断的边缘直接贴着背景。', PJ)
ev('1.5', '阴影', '图案区没有投影或外发光。', PJ)
ev('1.6', '不出现滚动条', '页面不能滚动，不出现横向或纵向滚动条。', P, 'all', members=ALL)

req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M', '画面始终静止，没有任何动画', '页面加载后间隔 2 秒的两张截图相同，没有入场动画、自动播放或循环的动画。', P, 'idle')
ev('M', '没有交互', '指针悬停在图案区上、点击它之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

# ================================================================ M2 pattern
req('SR-02', '格子的形状与排列、边缘裁切', 'pattern.grid')
ev('2.1', '大小相同的正六边形格子', '图案区由大小相同的正六边形格子密铺而成；没有六边形格子、格子大小不一或明显不是正六边形不满足。', PJ, 'zoom', key='tiling')
ev('2.1', '格子之间没有间隙和描边线', '格子之间没有间隙，也没有描边线；格子之间露出背景色的缝或画出轮廓线不满足（亚像素的抗锯齿浅线不算）。只在 1280×900 原大时判，缩小后格子交界因缩放出现的细缝不判。', J, 'zoom')
ev('2.1', '六边形的尖角朝上、朝下，左右两条边竖直', '六边形尖角朝上、朝下，左右两条边竖直；尖角朝左右（平边朝上）不满足。', J, 'zoom')
ev('2.2', '上下相邻两排左右错开半个格子', '格子成横排，上下相邻两排左右错开半个格子，下一排的上尖角嵌在上一排两格之间。', J, 'zoom')
ev('2.2', '每排在图案区宽度内约 14 个格子', '每排在图案区宽度内约 14 个格子（12 到 16 个可接受）。', PJ, 'zoom',
   note='排距约为图案区高度的十二分之一由正六边形、每排 14 格和宽高比必然带来，不另设条件。')
ev('2.3+1.5', '图案铺满整块矩形', '图案铺满整块矩形，边上的格子被矩形边直接切断；矩形内留出空白、或只放完整格子留下锯齿边不满足。', J, 'zoom')
ev('2.3', '上边穿过第 1 排格子的中心', '矩形上边穿过最上面一排格子的中心，这一排只露出下半部分（地面）。', J, 'zoom')
ev('2.3', '下边穿过第 13 排格子的中心', '矩形下边穿过最下面一排格子的中心，这一排只露出上半部分（两面墙）。', J, 'zoom')
ev('2.3+2.7', '奇数排最左、最右两个格子被左右两边从中间切开', '从上数第 1、3、5……奇数排两端的格子被矩形边从中间切开、各露出一半，偶数排两端的格子完整。', J, 'zoom', members=['左边', '右边'],
   note='2.7 的“第 1、3 排比第 2、4 排向左错开半格”与此是同一事实，不另设条件。')

req('SR-03', '每个格子的基本构成与配色', 'pattern.cells')
ev('2.4', '三个面在格子中心的一点相交', '每个格子由三块组成：从格子中心向上尖角是一条竖直棱线，棱线左右两块平行四边形是左墙和右墙，中心以下是一块菱形地面，三块在格子中心相交。', J, 'zoom')
ev('2.5+3.5.1', '左墙近黑色，比背景还略黑一点', '除 1-3、1-6（左墙位置是退后的浅驼色墙）和 3-3、3-6（条纹左墙）外，左墙都是近黑色，接近纯黑；明显的灰色、彩色或比背景浅不满足。', PJ, 'zoom')
ev('2.5+3.5.6', '右墙浅驼色（米棕色）', '右墙都是浅驼色（米棕色）；白色、黄色、灰色或其他颜色不满足。', PJ, 'zoom')
ev('2.5', '地面是暗红色', '暗红地面是偏暗的砖红色；鲜红、粉红、橙色或棕色不满足。', PJ, 'zoom')
ev('2.5', '条纹由深、浅两种灰褐色的极细条交替组成', '条纹地面由深、浅两种灰褐色的极细条交替组成，远看是均匀的灰褐色；粗条纹、明显别的颜色或纯色平涂不满足。', J, 'zoom')
ev('2.5', '条纹方向从左下斜向右上', '地面条纹从左下斜向右上，与地面菱形的左上边平行；横条、竖条或另一个斜向不满足。', J, 'zoom')
ev('2.5', '所有面都是均匀平涂', '除条纹外，所有面都是均匀平涂，没有渐变、阴影或高光。', J, 'zoom')

req('SR-04', '花样按 4 排 × 6 格重复', 'pattern.repeat')
ev('2.6', '横向每 6 格重复一次', '花样横向每 6 个格子重复一次：同一排里相隔 6 格的格子样子相同，相隔 1–5 格的不全相同。', J, 'zoom')
ev('2.6', '纵向每 4 排重复一次', '花样纵向每 4 排重复一次：相隔 4 排、同一位置的格子样子相同。', J, 'zoom')
ev('2.6', '图案区的第 1 排是组内第 1 排', '花样的起点：矩形最上面一排是组内第 1 排，每排最左边的格子是组内第 1 格（例如最上面一排从左数第 2 格是退后右墙的格子）。', J, 'zoom',
   note='横向两组完整再接下一组的开头、纵向正好 3 组，由起点、每排约 14 格和矩形大小必然带来，不另设条件。')

req('SR-05', '各格的地面颜色', 'pattern.floor_colors')
ev('3.1.1+3.1.2+3.1.3+3.1.4', '1-1 至 1-4 暗红', '以下格子的地面是暗红色：' + '、'.join(RED) + '。', J, 'zoom', members=RED)
ev('3.1.1+3.1.2+3.1.3+3.1.4', '1-5、1-6 条纹', '以下格子的地面是灰褐条纹：' + '、'.join(STRIPED) + '。', J, 'zoom', members=STRIPED)

req('SR-06', '普通格', 'pattern.plain_cells')
ev('3.2', '只有两面墙和平整的地面，没有其他部件', '以下格子只有两面墙和平整的地面，没有小方块、缺口、窗洞或其他部件：' + '、'.join(PLAIN) + '。', J, 'zoom', members=PLAIN)

req('SR-07', '地面前角的小缺口', 'pattern.notches')
ev('3.3.1+3.3+3.4.4', '尖角处缺了一块小菱形', '1-1、1-4、2-1、4-4 的地面前角各有一个缺口。', J, 'zoom', members=NOTCH, key='notch')
ev('3.3.1', '下尖角与地面的下尖角重合', '缺口在地面最靠前（最下方）的尖角处，缺口的下尖角与地面的下尖角重合。', J, 'zoom', members=NOTCH)
ev('3.3.1', '宽约为地面宽度的一半', '缺口是一块小菱形，宽约为地面宽度的一半（面积约为地面的四分之一）；小到几乎看不见或超过地面的一半不满足。', J, 'zoom', members=NOTCH)
ev('3.3.2', '左半是近黑色三角，右半是浅驼色三角', '缺口被过下尖角的竖直线分成左右两半：左半近黑色三角，右半浅驼色三角；左右颜色相反或单色不满足。', J, 'zoom', members=NOTCH)

req('SR-08', '墙角的小方块', 'pattern.corner_cubes')
ev('3.4.1+3.5.7+3.6.4', '墙角处放着一个小立方体', '2-1、2-4、1-3、1-6 的墙角处各有一个小立方体。', J, 'zoom', members=CUBE, key='cube')
ev('3.4.1+3.5.7', '贴着左墙、右墙和地面，把墙角点挡住', '小方块贴着两面墙和地面放在墙角，把墙角点挡住：顶面菱形的下尖角落在格子中心，前面的竖棱从格子中心向下通到地面。', J, 'zoom', members=CUBE)
ev('3.4.2+3.5.7', '边长约为墙宽的一半', '小方块边长约为墙宽的一半，顶面菱形的宽约为地面宽度的一半；小到不足墙宽的四分之一或大到占满墙角不满足。', J, 'zoom', members=CUBE)
ev('3.4.3+3.6.4', '顶面暗红', '小方块的顶面是暗红色。', J, 'zoom', members=CUBE)
ev('3.4.3+3.5.7', '左侧面浅驼色，右侧面近黑色', '小方块的左侧面浅驼色、右侧面近黑色（1-3、1-6 的左侧面与身后的浅驼色墙连成一片，也算满足）；左右颜色相反或与墙同为一色看不出方块不满足。', J, 'zoom', members=CUBE)

req('SR-09', '退后的右墙与加长的地面（1-2 与 1-3、1-5 与 1-6）', 'pattern.recessed_walls')
ev('3.5.2+3.6', '在墙宽的一半处向后退进去一截', '1-2（1-5）的右墙在墙宽一半处退进去：紧挨竖直棱线的左半是浅驼色墙面，右半是同样宽的近黑色窄面（转角面），两条都从地面通到格子上沿；整面浅驼右墙不满足。', J, 'zoom', members=PAIR, key='jog')
ev('3.5.2+3.6.2+3.2', '伸进上方 4-2 格（上一组第 4 排第 2 格）的地面前角', '近黑色窄面越过格子上沿，伸进上方 4-2（4-5）格的地面前角，在那里与退后墙的顶端形成一个左黑右浅驼的三角缺口。', J, 'zoom', members=PAIR)
ev('3.5.5', '从 1-2 延伸过来的退后浅驼色墙面', '1-3（1-6）左墙的位置是退后的浅驼色墙面，与 1-2（1-5）的退后墙连在一起，不是近黑墙。', J, 'zoom', members=PAIR)
ev('3.5.5', '只在上半部紧挨竖直棱线处有一块近黑色平行四边形', '1-3（1-6）左墙位置的上半部、紧挨竖直棱线处有一块近黑色平行四边形，约为左墙面积的四分之一。', J, 'zoom', members=PAIR)
ev('3.5.3+3.5.4+3.6.1', '向页面右侧加长一倍', '1-2（1-5）的地面向右加长一倍，与 1-3（1-6）的地面连成一整片，中间没有分界；右墙退进去的墙脚下也铺着同样的地面。', J, 'zoom', members=PAIR)

req('SR-10', '条纹左墙与带门洞的长方块（3-3、3-6）', 'pattern.long_blocks')
ev('3.7.1', '灰褐细条纹（不是近黑色）', '3-3、3-6 的左墙是灰褐细条纹，不是近黑色。', J, 'zoom', members=BOX)
ev('3.7.1', '条纹与墙的上下边平行', '左墙的条纹与墙的上下边平行，从左下斜向右上；竖条、横条或另一个斜向不满足。', J, 'zoom', members=BOX)
ev('3.7.4', '长方块的位置和大小', '3-3、3-6 的地面上各立着一个长方块。', J, 'zoom', members=BOX, key='box')
ev('3.7.4+3.7.3', '立在地面的右半边，从右墙脚一直伸到地面最前端', '长方块立在地面的右半边，后端贴着右墙脚，前端到地面最前端；地面只在长方块左边露出窄窄一条。', J, 'zoom', members=BOX)
ev('3.7.4', '高约为墙高的一半', '长方块高约为墙高的一半；与墙一样高或矮到不足四分之一不满足。', J, 'zoom', members=BOX)
ev('3.7.4', '宽约为地面宽度的一半', '长方块宽约为地面宽度的一半；占满整个地面宽度或细到不足四分之一不满足。', J, 'zoom', members=BOX,
   note='顶面是向页面左下伸长的平行四边形，由位置和大小必然带来，不另设条件。')
ev('3.7.5', '顶面暗红', '长方块的顶面是暗红色。', J, 'zoom', members=BOX)
ev('3.7.5', '朝页面右下的长侧面近黑色', '长方块朝页面右下的长侧面近黑色，最前端朝页面左下的小端面浅驼色。', J, 'zoom', members=BOX)
ev('3.7.6', '小端面上开着一个门洞，近黑色', '长方块的小端面上有一个近黑色的门洞。', J, 'zoom', members=BOX, key='door')
ev('3.7.6', '在端面中部偏左，从端面一半高处一直通到端面底边', '门洞在端面中部偏左，从端面一半高处一直通到端面底边。', J, 'zoom', members=BOX)
ev('3.7.6', '宽约为端面宽度的五分之二', '门洞宽约为端面宽度的五分之二；细成一条线或占满端面不满足。', J, 'zoom', members=BOX)

req('SR-11', '左前方的小方块（4-3、4-6）', 'pattern.front_cubes')
ev('3.8.1', '地面左前方放着一个小立方体', '4-3、4-6 的地面左前方各有一个小立方体。', J, 'zoom', members=CUBE2, key='cube2')
ev('3.8.1+3.8.2', '贴着左墙和地面，左边与格子的左竖边对齐', '小方块贴着左墙和地面，左边与格子的左竖边对齐，右边的竖棱与格子中心在同一条竖线上；右墙不被挡住。', J, 'zoom', members=CUBE2,
   note='边长约为墙宽一半（3.8.2）由左右两边的位置必然带来，不另设条件。')
ev('3.8.3', '4-3 的小方块顶面暗红', '4-3 的小方块顶面是暗红色。', J, 'zoom')
ev('3.8.3', '4-6 的小方块顶面是灰褐条纹（方向同地面条纹）', '4-6 的小方块顶面是灰褐条纹，条纹方向与地面条纹相同。', J, 'zoom')
ev('3.8.3', '左侧面浅驼色；右侧面近黑色', '小方块左侧面浅驼色，右侧面近黑色（与上方近黑左墙连成一片也算满足）。', J, 'zoom', members=CUBE2)

req('SR-12', '窗洞（1-6、3-3、3-6）', 'pattern.windows')
ev('3.9+3.6.3+3.7.2', '窗洞的样子（1-6、3-3、3-6）', '1-6 左墙位置的退后浅驼色墙上、3-3 和 3-6 的右墙上各有一个近黑色的窗洞。', J, 'zoom', members=WIN, key='window')
ev('3.9.1', '竖长小开口，形状是随墙面倾斜的平行四边形', '窗洞是竖长的小开口，形状是随墙面倾斜的平行四边形；圆形、正放的矩形或横长不满足。', J, 'zoom', members=WIN)
ev('3.9.1', '宽约为墙宽的五分之一', '窗洞宽约为墙宽的五分之一；细成一条线或宽过墙宽的一半不满足。', J, 'zoom', members=WIN)
ev('3.9.1', '高约为墙高的五分之二', '窗洞高约为墙高的五分之二；矮到不足五分之一或高过墙高的四分之三不满足。', J, 'zoom', members=WIN)
ev('3.9.1+3.6.3+3.7.2', '上沿离墙顶约为墙高的四分之一', '窗洞在墙的上部：上沿离墙顶约为墙高的四分之一；贴着墙顶或在墙的下半部不满足。', J, 'zoom', members=WIN)
ev('3.9.1+3.6.3+3.7.2', '左沿离墙左边约为墙宽的八分之一', '窗洞靠墙的左边：左沿离墙左边约为墙宽的八分之一（1-6 的窗洞因此在近黑色平行四边形左边，3-3、3-6 的窗洞靠近竖直棱线）；在墙的中间或右半不满足。', J, 'zoom', members=WIN)
ev('3.9.2', '下端靠右有一小块灰褐色三角', '窗洞下端靠右有一小块灰褐色三角；没有或颜色明显不同不满足。', J, 'zoom', members=WIN)

# ---------------------------------------------------------------- final input sources (step 4)
FINAL_INPUT = CASE / 'input.json'
fin = json.loads(FINAL_INPUT.read_text(encoding='utf-8'))
FPARA = {}
for i, para in enumerate(fin[FR].split('\n\n'), 1):
    assert para.startswith(f'{i}. '), para[:10]
    FPARA[f'F{i}'] = (FR, para)
FPARA['M'] = (MC, fin[MC])
FINAL = {  # evidence id: (final paragraphs, literal quote from the first one, inference or None)
    'SR-01.C1': ('F1', '深炭灰（近黑、带一点蓝灰）的纯色背景', None),
    'SR-01.C2': ('F1', '正中只放一块矩形图案', None),
    'SR-01.C3': ('F1', '也没有任何文字、标题或按钮', None),
    'SR-01.C4': ('F1', '始终居中', None),
    'SR-01.C5': ('F1', '图案宽约为高的 1.36 倍', None),
    'SR-01.C6': ('F1', '宽度占屏幕的九成多，左右各露出约 4% 的背景', None),
    'SR-01.C7': ('F1', '屏幕再大，它也不跟着放大', None),
    'SR-01.C8': ('F1', '整块等比缩小到正好放下为止，格子数和花样都不变', None),
    'SR-01.C9': ('F1', '完整显示', None),
    'SR-01.C10': ('F1', '左右至少留出和 1280 宽时一样宽的边，上下至少留一条窄边', None),
    'SR-01.C11': ('F1', '四个角是直角', None),
    'SR-01.C12': ('F1', '没有边框', None),
    'SR-01.C13': ('F1', '没有边框和阴影', None),
    'SR-01.C14': ('F1', '页面不滚动，不出现滚动条', None),
    'DR-01.C1': ('M', '画面一直是静止的', None),
    'DR-01.C2': ('M', '没有交互', None),
    'SR-02.C1': ('F2', '大小相同的正六边形格子', None),
    'SR-02.C2': ('F2', '格子之间没有缝，也没有描边', None),
    'SR-02.C3': ('F2', '六边形尖角朝上、朝下', '由“六边形尖角朝上、朝下”推出左右两条边竖直'),
    'SR-02.C4': ('F2', '相邻两排错开半格', '错开半格明确写出；“下一排的上尖角嵌在上一排两格之间”由“无缝铺满”加“错开半格”推出'),
    'SR-02.C5': ('F2', '每排大约 14 格', None),
    'SR-02.C6': ('F2', '矩形的四条边直接把边上的格子切断', None),
    'SR-02.C7': ('F2', '上边切在最上面一排格子的中心', None),
    'SR-02.C8': ('F2', '下边切在最下面一排格子的中心', None),
    'SR-02.C9': ('F2', '第 1、3、5……排两头的格子各切掉一半', None),
    'SR-03.C1': ('F3', '格子中心就是墙角，从中心往上是一条竖直的墙棱', '三块的划分明确写出；两面墙是平行四边形、地面是菱形，由正六边形从中心这样划分推出'),
    'SR-03.C2': ('F3', '墙棱左边是一面近黑色的墙（比背景还黑一点）', None),
    'SR-03.C3': ('F3', '右边是一面浅驼色（米棕色）的墙', None),
    'SR-03.C4': ('F3', '地面有暗红色和灰褐色细条纹两种', None),
    'SR-03.C5': ('F3', '条纹由深浅两种灰褐色的极细线交替组成', None),
    'SR-03.C6': ('F3', '线从左下斜向右上，和地面的左上边平行', None),
    'SR-03.C7': ('F3', '除了条纹，所有面都是平涂的纯色', None),
    'SR-04.C1': ('F4', '横着每 6 格重复一次', None),
    'SR-04.C2': ('F4', '竖着每 4 排重复一次', None),
    'SR-04.C3': ('F4', '最上面一排是一组的第 1 排', None),
    'SR-05.C1': ('F5', '地面是暗红色的格子有 1-1 到 1-4', None),
    'SR-05.C2': ('F5', '其余 12 格的地面是条纹', '由暗红名单推出其余 12 格的名单'),
    'SR-06.C1': ('F5', '下面没有提到的格子，都只有两面墙和地面', '普通格名单由第 6–11 段列出的特殊格推出'),
    'SR-07.C1': ('F6', '1-1、1-4、2-1、4-4 的地面最前面的尖角缺了一小块', None),
    'SR-07.C2': ('F6', '最前面的尖角缺了一小块', '缺在尖角上，所以缺口的下尖角与地面的下尖角重合'),
    'SR-07.C3': ('F6', '宽约为地面一半的小菱形', None),
    'SR-07.C4': ('F6', '左边近黑、右边浅驼', None),
    'SR-08.C1': ('F7+F8', '2-1、2-4 的墙角里放着一个小方块', None),
    'SR-08.C2': ('F7+F8', '顶面最下面的尖角落在格子中心', None),
    'SR-08.C3': ('F7+F8', '边长约为墙宽的一半', None),
    'SR-08.C4': ('F7+F8', '顶面暗红', None),
    'SR-08.C5': ('F7+F8', '左面浅驼，右面近黑', None),
    'SR-09.C1': ('F8', '1-2 的右墙在一半宽的地方往里退了一截', '退进去的两段仍是墙面，所以都从地面通到格子上沿'),
    'SR-09.C2': ('F8', '戳进上方 4-2 格的地面前角', None),
    'SR-09.C3': ('F8', '占住了 1-3 本该是黑墙的位置', None),
    'SR-09.C4': ('F8', '只在上半部挨着墙棱的地方留下一小块黑色', None),
    'SR-09.C5': ('F8', '1-2 的地面往右加长了一倍，和 1-3 的地面连成一整片', None),
    'SR-10.C1': ('F9', '左墙不是黑的，而是和条纹地面一样的灰褐细条纹', None),
    'SR-10.C2': ('F9', '条纹顺着墙的上下边，从左下斜向右上', None),
    'SR-10.C3': ('F9', '地面的右半边立着一个长方块', None),
    'SR-10.C4': ('F9', '从右墙脚一直伸到地面最前面', '位置明确写出；地面只在长方块左边露出一条，由“地面的右半边立着”推出'),
    'SR-10.C5': ('F9', '高约为墙的一半', None),
    'SR-10.C6': ('F9', '宽约为地面的一半', None),
    'SR-10.C7': ('F9', '长方块的顶面暗红', None),
    'SR-10.C8': ('F9', '朝页面右下的长侧面近黑', None),
    'SR-10.C9': ('F9', '小端面上开着一个近黑色的门洞', None),
    'SR-10.C10': ('F9', '在端面中间偏左，从半高一直通到底边', None),
    'SR-10.C11': ('F9', '宽约为端面的五分之二', None),
    'SR-11.C1': ('F10', '4-3 和 4-6 的地面左前方放着一个同样大小的小方块', None),
    'SR-11.C2': ('F10', '左边和格子的左边齐平，右边正好到格子中心', None),
    'SR-11.C3': ('F10', '4-3 的小方块顶面暗红', None),
    'SR-11.C4': ('F10', '4-6 的顶面是和地面一样的灰褐条纹', None),
    'SR-11.C5': ('F10', '左面浅驼，右面近黑', None),
    'SR-12.C1': ('F11+F8+F9', '三扇窗（1-6、3-3、3-6）', None),
    'SR-12.C2': ('F11', '跟着墙面倾斜的竖长近黑小洞', None),
    'SR-12.C3': ('F11', '宽约为墙宽的五分之一', None),
    'SR-12.C4': ('F11', '高约为墙高的五分之二', None),
    'SR-12.C5': ('F11', '上沿离墙顶约为墙高的四分之一', None),
    'SR-12.C6': ('F11', '左沿离墙的左边约为墙宽的八分之一', '位置明确写出；1-6 的窗在近黑块左边，由窗靠墙的左边、黑块挨着墙棱推出'),
    'SR-12.C7': ('F11', '窗洞下端靠右有一小块灰褐色三角', None),
}
for r in R:
    for e in r['mandatory_evidence']:
        k = f"{r['id']}.{e['id']}"
        refs, quote, basis = FINAL.pop(k)
        refs = refs.split('+')
        assert quote in FPARA[refs[0]][1], (k, quote)
        e['source_refs'] = refs
        e['source_quote'] = quote
        e['source_fields'] = sorted({FPARA[x][0] for x in refs})
        e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
assert not FINAL, FINAL

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used and k not in HEADERS]
assert not missing, f'input_full items without a rule: {missing}'
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when, vp='wide'):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': vp, 'downstream': down, 'when': when}


M2_REQ = ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'SR-12']
prerequisites = [
    pre(KEYS['area'], [k for k in ids('SR-01') if k not in (KEYS['area'], 'SR-01.C1', 'SR-01.C3', 'SR-01.C14')],
        '确认页面上没有图案区时，阻断图案区的位置、大小、缩放和外形条件'),
    pre(KEYS['tiling'], [k for rid in M2_REQ for k in ids(rid) if k != KEYS['tiling']],
        '确认图案区里没有六边形格子时，阻断依赖格子的条件；只是格子大小不一或不是正六边形时，照常判其余条件'),
    pre(KEYS['notch'], ids('SR-07', KEYS['notch']), '确认某格没有缺口时，只阻断该格'),
    pre(KEYS['cube'], ids('SR-08', KEYS['cube']), '确认某格没有小方块时，只阻断该格'),
    pre(KEYS['jog'], ['SR-09.C2'], '确认 1-2（1-5）的右墙没有退进去时，阻断窄面伸进上方格子这一条'),
    pre(KEYS['box'], [k for k in ids('SR-10') if k not in ('SR-10.C1', 'SR-10.C2', KEYS['box'])], '确认某格没有长方块时，只阻断该格'),
    pre(KEYS['door'], ['SR-10.C10', 'SR-10.C11'], '确认长方块端面没有门洞时，只阻断该格'),
    pre(KEYS['cube2'], ids('SR-11', KEYS['cube2']), '确认某格没有小方块时，只阻断该格'),
    pre(KEYS['window'], ids('SR-12', KEYS['window']), '确认某处没有窗洞时，只阻断该处'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面整体与背景', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '图案区', 'cap': 9.0, 'requirements': M2_REQ},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-245',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {
        'status': 'FROZEN_BY_USER_INSTRUCTION',
        'date': '2026-12-22',
        'by': 'user',
        'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
        'before_outputs': True,
        'note': '用户 08:53Z 确认第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三个被测模型的输出走 Judge API，每份上限 3 元（用户原话）。',
    },
    'input_sha256': hashlib.sha256(FINAL_INPUT.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'input_approved',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效），由删句推出的条件 source_basis 标“推断”。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '最终 input.json 的全部需求（第二步由 input_full.json 逐条写出，第四步核对来源），每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 加了视口放不下时整块等比缩小）只用于第四步自测，不作要求来源。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'large': {'width': 1920, 'height': 1080},
                      'short': {'width': 1280, 'height': 800}, 'tablet': {'width': 768, 'height': 1024}, 'phone': {'width': 375, 'height': 667},
                      'note': '1280×900 是轮次的评测视口，图案在这里保持原大；其余视口只用于大小、缩放、居中和滚动条件。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '格子细节很小（一格宽约 84px），给 Judge 附第 5–8 排一整组和四条边的 4 倍放大截图，并标出格子编号（组内 a-b）。',
        'resources': '本案没有外部资源。',
    },
    'measure_policy': {
        'left_right': '本案的左墙、右墙、左侧面、右侧面都按画面方向（页面左侧、右侧），input_full 2.4 已写明。',
        'cell_ids': '格子编号 a-b 指组内第 a 排第 b 格；组从矩形左上角起算（input_full 2.6），按出现的所有组判，任一组出错即该成员出错。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，条件里写的界限只用来排除明显不符；第四步已核对，规则没有比最终 input 更细的数值。',
        'program_first': '尺寸、位置、居中、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '同一要求作用在多个格子、多个视口或多处窗洞上时合为一条，任一成员不满足即不满足，按出错成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停/点击或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求作用在几个格子（如四个有缺口的格子）、几个视口或三处窗洞上时合为一条，只判一次、定一档；成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小（宽和高分开）、形状、颜色分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。',
        'floor_colors': '24 格的地面颜色按颜色分两条：暗红的 12 格一条、条纹的 12 格一条，每条只判“这些格子是这种颜色”这一个事实。',
        'consequences': '由另一条件必然带来的结果不重复设条件：上下露出的窄背景（宽度加宽高比）、约 12 排（正六边形加每排 14 格加宽高比）、横纵组数（起点加格子数）、长方块顶面形状（位置加大小）、左前方小方块的大小（左右两边的位置）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（“按 1 / 9 定”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分（只有一块图案区）划分，页面整体与背景单列。',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050、DEC-053）。',
        'assignment': '模块由整条 Requirement 组成，每条恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
        'modules': MODULES,
    },
    'dependency_policy': {
        'version': 'model-dependency-fail/1.0',
        'rule': 'Confirmed missing model prerequisite that actually blocks another independent mandatory condition: both FAIL (DEC-029). Locator, network or collection failure: UNRESOLVED. Unblocked members/conditions still evaluated.',
        'prerequisites': prerequisites,
    },
    'attribution_policy': {
        'direct_duplicates': '同一事实只扣一次；门禁与 Evidence 不重复。',
        'shared': {
            '多余元素': '页面上多出的内容只由 SR-01.C3 判；格子里多出的部件由 SR-06.C1（普通格）判。',
            '左墙颜色': '普通的近黑左墙由 SR-03.C2 判；1-3、1-6 由 SR-09.C3/C4 判；3-3、3-6 由 SR-10.C1 判。',
            '地面颜色': '暗红的色调由 SR-03.C4 判，条纹的样子与方向由 SR-03.C5/C6 判，哪一格用哪种由 SR-05 判。',
            '4-2、4-5 的三角缺口': '由下方格子的退后墙造成，只由 SR-09.C2 判，不算 SR-07 的缺口，也不让 4-2、4-5 判为多出部件。',
            '缩放': 'SR-01.C8 判等比（比例与花样不变），C9 判完整显示，C10 判缩小的程度；C4 的居中在各视口照常判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of the final input.json paragraphs', 'every input_full item is covered by at least one rule', 'step 4 consistency check against GT screenshots, input.json and rules',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['GT self-test', 'Judge run', 'freeze', 'API calls']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input（input_full） | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])}（{'、'.join(e['input_full_refs'])}） | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单（自动生成）\n\n| 条件 | 合并的对象 |\n|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, 'merged', sum('members' in e for e in EV.values()),
      {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len([k for k in ITEMS if k not in HEADERS]))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
