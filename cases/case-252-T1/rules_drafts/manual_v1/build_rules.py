"""Build eval_rules.json and the listing part of review.md for case-252.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F8 / M1), literally or as an inference with its basis.
Run from the repo root: python cases/case-252-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {f'4.{i}' for i in range(1, 9)}  # section titles of section 4 without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])

B4 = ['第一条', '第二条', '第三条', '第四条']
B4V = [f'{b}·{v}' for v in ('宽屏', '窄屏') for b in B4]
VP = {
    'wide': ('宽屏 1280×640 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'fixed': ('宽屏 1280×640 与 1920×1080 两个视口的默认状态，对比横幅尺寸。', 'default', ['wide', 'wide_xl']),
    'zoom': ('宽屏 1280×640 默认状态；给 Judge 附每条横幅左段（圆标与斜切标签）的 3 倍放大截图。', 'default', ['wide']),
    'narrow': ('窄屏 375×667 默认状态。', 'default', ['narrow']),
    'both': ('宽屏 1280×640 与窄屏 375×667 两个视口的默认状态，各自判一遍。', 'default', ['wide', 'narrow']),
    'bothzoom': ('宽屏 1280×640 与窄屏 375×667 两个视口的默认状态；给 Judge 附横幅左段和圆标的 3 倍放大截图。', 'default', ['wide', 'narrow']),
    'idle': ('宽屏 1280×640；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×640；指针依次悬停在每条横幅上、再点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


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


# ================================================================ static
req('SR-01', '页面背景、排列、大小与字体', 'page', 'region')
ev('1.1', '纯色的浅灰，接近白色', '整页背景为单一的浅灰色，接近白色；纯白、明显的深灰、渐变、花纹或其他色系不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('1.2', '四条横幅和每条横幅下方的投影', '页面上有四条横幅；多于或少于四条不满足。', PJ, 'both', members=['宽屏', '窄屏'], key='banners')
ev('1.2', '没有页面标题、按钮、图片和其他元素', '页面上除四条横幅和它们的投影外，没有明显多出来的内容：页面标题、说明段落、按钮、图片或第五条横幅。横幅自身的部件不算多出的内容。', PJ, 'both', members=['宽屏', '窄屏'])
ev('1.4', '自上而下排成一列', '四条横幅自上而下排成一列，每行一条；并排或多列不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('1.4', '水平居中', '宽屏下四条横幅在页面中水平居中，左右留白大致相等。', P)
ev('1.4', '第一条与页面顶边之间、相邻两条之间各留一段相同的间隔，约为横幅高度的五分之一',
   '第一条横幅与页面顶边之间、相邻两条横幅之间都留有间隔，大小大致相同，约为宽屏横幅高度的五分之一；贴在一起、贴着顶边，或明显宽得多不满足。', PJ, 'both',
   members=['宽屏·顶部', '宽屏·横幅之间', '窄屏·顶部', '窄屏·横幅之间'], note='窄屏的间隔按宽屏横幅高度的五分之一比较（input_full 5.1“上下间隔与宽屏相同”）。')
ev('1.4', '横幅从页面顶部排起，不在页面里上下居中', '横幅从页面顶部排起，最后一条下方是空白；整组在页面里上下居中或贴底不满足。', PJ)
ev('1.5', '不随页面宽度缩放', '宽屏 1280 与 1920 两个视口里横幅的宽和高相同，没有随页面变宽而放大。', P, 'fixed')
ev('1.5', '宽约为高的 6.4 倍', '宽屏横幅的宽大约是高的六倍多；明显更短粗或明显更细长不满足。', P)
ev('1.5', '约占页面宽度的六成', '在 1280 宽的视口里，横幅宽约为页面宽度的六成；明显窄得多或宽得多不满足。', P)
ev('1.5', '一屏放得下全部四条，不出现滚动条', '1280×640 的视口里四条横幅都完整显示，页面没有纵向或横向滚动条。', P)
ev('1.6', '所有文字都是无衬线体', '标题、说明文字和编号都是无衬线体；衬线体、等宽体或手写体不满足。', PJ, 'both', members=['标题', '说明文字', '编号'])

req('SR-02', '四条横幅的配色、编号和文字', 'banners.content')
BANNERS = [
    ('2.2', '第一条', '橙红', '橙红（上方浅橙，下方砖红）', '01', 'gingerbread', 'Pancake muffin chocolate syrup brownie.'),
    ('2.3', '第二条', '青绿', '青绿（上方浅薄荷绿，下方深青绿）', '02', 'brownie', 'Cake lemon berry muffin plum macaron.'),
    ('2.4', '第三条', '深棕', '深棕（上方灰棕，下方近黑的深棕）', '03', 'ice cream', 'Wafer apple tart pie muffin gingerbread.'),
    ('2.5', '第四条', '草绿', '草绿（上方浅黄绿，下方深绿）', '04', 'lava cake', 'Liquorice plum topping chocolate lemon.'),
]
for ref, nth, cname, cdesc, num, title, desc in BANNERS:
    ev(ref + '+2.1', cname, f'从上往下{nth}横幅的彩色细线和编号圆片都是{cdesc}；色系不对，或细线与圆片不同色不满足。', PJ, 'both', members=['宽屏', '窄屏'])
for ref, nth, cname, cdesc, num, title, desc in BANNERS:
    ev(ref + '+2.1', f'编号“{num}”', f'从上往下{nth}横幅的编号为“{num}”（两位数字，带前导零）；写成一位数或别的数字不满足。', P, 'both', members=['宽屏', '窄屏'])
for ref, nth, cname, cdesc, num, title, desc in BANNERS:
    ev(ref + '+2.1+4.5.3', f'标题“{title}”', f'从上往下{nth}横幅的标题逐字为“{title}”，全部小写；缺失、改写或改大小写不满足。', P, 'both', members=['宽屏', '窄屏'])
for ref, nth, cname, cdesc, num, title, desc in BANNERS:
    ev(ref + '+2.1+4.6.2', f'说明“{desc}”', f'从上往下{nth}横幅的说明文字逐字为“{desc}”；缺失或改写不满足。', P, 'both', members=['宽屏', '窄屏'])

req('SR-03', '投影', 'banners.shadow')
ev('3.1', '每条横幅正下方各一片', '每条横幅下方都有一片投影；没有投影不满足。', PJ, 'both', members=B4V, key='shadow')
ev('3.1', '比横幅向下偏移约为横幅高度的五分之一', '投影向下偏移，下方露出的部分约为宽屏横幅高度的五分之一；投影只在上方、四周均匀，或明显错开得多不满足。', J, 'both', members=['宽屏', '窄屏'])
ev('3.1', '左右与横幅大致对齐', '投影左右与横幅大致对齐，没有明显偏向页面左侧或右侧。', J, 'both', members=['宽屏', '窄屏'])
ev('3.2', '与横幅外形相同', '宽屏下投影的外形跟随胶囊形横幅，两端是圆的；方角的长方形投影不满足。', J)
ev('3.2', '与横幅外形相同', '窄屏下投影的外形跟随长方形横幅，是占满宽度的一整条；两端是圆的不满足。', J, 'narrow')
ev('3.2', '边缘模糊、向外渐淡', '投影边缘模糊、向外渐渐变淡；边缘清晰的实色块或描边不满足。', J, 'both', members=['宽屏', '窄屏'])
ev('3.3', '很淡的灰色，半透明', '投影是很淡的灰色；浓黑、彩色或明显盖住背景的深色投影不满足。', PJ, 'both', members=['宽屏', '窄屏'])

req('SR-04', '横幅外形与三层结构（外框、彩色细线、底板）', 'banners.wide_body')
ev('4.1.1', '横向的胶囊形，左右两端都是完整的半圆', '宽屏横幅是横向的胶囊形：左右两端都是完整的半圆，上下两边是直线；直角、小圆角或只有一端是圆的不满足。', PJ, members=B4)
ev('4.2.1+4.1.2+5.2', '横幅最外一圈', '横幅最外有一圈外框，围住彩色细线和底板；没有外框、细线直接贴着背景不满足。', PJ, 'both', members=B4V, key='frame')
ev('4.2.1', '四周等宽', '外框四周宽度大致相同（左段被斜切标签盖住的部分不看）。', PJ, members=B4)
ev('4.2.1', '宽度约为横幅高度的十分之一', '外框宽度约为横幅高度的十分之一；细得像一条线，或明显宽得多不满足。', PJ, members=B4)
ev('4.2.2', '从上方的白色过渡到下方的浅灰色', '外框从上方的白色渐变到下方的浅灰色；纯色、上下颠倒或明显的深灰不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('4.3.1+4.1.2+5.2', '紧贴外框内侧的一圈细线', '外框内侧有一圈彩色细线，围住底板；没有细线不满足。', PJ, 'bothzoom', members=B4V, key='line')
ev('4.3.1', '紧贴外框内侧', '彩色细线紧贴外框内侧，与外框之间没有空隙，也没有压在底板中间。', PJ, 'bothzoom', members=['宽屏', '窄屏'])
ev('4.3.2', '约为外框宽度的四分之一', '彩色细线很细，约为外框宽度的四分之一；与外框一样宽或细到几乎看不见不满足。', PJ, 'zoom', members=B4)
ev('4.3.3', '上边为浅色、下边为深色', '彩色细线上浅下深：上边是浅色、下边是深色，右端圆弧从浅色过渡到深色；上下颠倒或一圈同一颜色不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('4.3.4', '左段被斜切标签盖住',
   '彩色细线的左段被斜切标签盖住：上边的细线从标签斜边的上端开始，下边的细线从斜边的下端开始，下边露出的比上边短；横幅左端的半圆处看不到细线。细线画在标签上面或左端仍露出细线不满足。', J, 'zoom', members=B4)
ev('4.4.2+4.4.1+4.1.2', '从上方的浅灰过渡到下方的白色', '彩色细线围住的底板从上方的浅灰渐变到下方的白色，与外框明暗方向相反；纯色、与外框同向或明显的深色不满足。', PJ, 'both', members=['宽屏', '窄屏'])

req('SR-05', '宽屏的标题与说明文字', 'banners.wide_text')
ev('4.5.1', '左边约在横幅宽度的十分之三处', '标题左边约在横幅宽度的十分之三处，在斜切标签斜边下端的右侧，没有被标签盖住；贴着横幅左端，或明显靠右得多不满足。', P, members=B4)
ev('4.5.1+4.6.1', '底板的上半部分', '标题在底板的上半部分，说明文字在标题正下方一行、位于下半部分；两者并排在同一行或顺序颠倒不满足。', PJ, members=B4)
ev('4.6.1', '与标题左对齐', '说明文字与标题左对齐。', P, members=B4)
ev('4.5.2', '字号比说明文字大约四分之一', '标题字号比说明文字大约四分之一；与说明一样大、比说明小，或明显大得多不满足。', P, 'both', members=['宽屏', '窄屏'])
ev('4.5.3', '黑色粗体', '标题为粗体。', P, 'both', members=['宽屏', '窄屏'])
ev('4.6.2', '黑色常规字重', '说明文字为常规字重，不是粗体。', P, 'both', members=['宽屏', '窄屏'])
ev('4.5.3+4.6.2', '黑色', '标题和说明文字都是黑色；灰色、白色或彩色不满足。', P, 'both', members=['标题', '说明文字'])
ev('4.5.3+4.6.2', '单行', '宽屏下标题和说明文字各只占一行，没有折行或被截断。', P, members=['标题', '说明文字'])

req('SR-06', '编号圆标', 'banners.badge')
ev('4.7.1', '外圈一个灰色圆环、圆环里一块彩色圆片、圆片上的编号', '宽屏下每条横幅左端有一个编号圆标：彩色圆片，上面印着编号；没有圆标不满足。', PJ, 'zoom', members=B4, key='badge')
ev('4.7.2', '上下居中', '圆标在横幅里上下居中。', P, members=B4)
ev('4.7.2', '圆心与横幅左端半圆的圆心重合', '圆标的圆心与横幅左端半圆的圆心大致重合，圆标套在左端的圆弧里；明显偏右或超出横幅左边不满足。', PJ, 'zoom', members=B4)
ev('4.7.2', '整个落在斜切标签上，压在标签之上', '圆标整个落在斜切标签上，画在标签上面，没有被标签盖住或裁掉。', J, 'zoom', members=B4)
ev('4.7.3', '连同圆环的外径约为横幅高度的八成', '圆标连同圆环的外径约为横幅高度的八成；明显小得多或超出横幅上下边不满足。', P, 'zoom', members=B4)
ev('4.7.3', '圆片直径约为横幅高度的六成', '彩色圆片直径约为横幅高度的六成；圆片撑满整个圆标（没有圆环的位置），或明显小得多不满足。', P, 'zoom', members=B4,
   note='圆环宽度约为外径的八分之一由外径和圆片直径必然带来，不另设条件。')
ev('4.7.4+4.7.1', '浅灰色', '宽屏下圆片外围有一圈浅灰色圆环；没有圆环，或圆环是白色、深灰、彩色不满足。', PJ, 'zoom', members=B4)
ev('4.7.4', '上方略深、下方略浅', '圆环上方略深、下方略浅；明显上浅下深不满足。差别很小，看不出明显反向即满足。', J, 'zoom', members=B4)
ev('4.7.5', '正圆', '圆片是正圆；椭圆、方形或圆角方形不满足。', PJ, 'bothzoom', members=['宽屏', '窄屏'])
ev('4.7.5', '上浅下深', '圆片的配色上浅下深渐变；纯色或上下颠倒不满足。', PJ, 'bothzoom', members=['宽屏', '窄屏'])
ev('4.7.5', '下沿内侧有一条更暗的月牙形暗带', '圆片下沿内侧有一条比圆片更暗的月牙形暗带，贴着下边缘、两头变尖；没有暗带，或暗带在上沿、是一整圈不满足。', J, 'bothzoom', members=['宽屏', '窄屏'], key='crescent')
ev('4.7.5', '最宽处约为圆片直径的六分之一', '月牙形暗带最宽处约为圆片直径的六分之一；明显宽得多不满足。', J, 'zoom', members=B4)
ev('4.7.5', '边缘有一圈极细的浅色描边', '圆片边缘有一圈很细的浅色描边；没有描边，或粗得明显不是细描边不满足。描边很细，看不清时按放大截图判。', J, 'zoom', members=B4)
ev('4.7.6', '白色的两位数字', '编号为白色；黑色、灰色或彩色不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('4.7.6', '位于圆片正中', '宽屏下编号位于圆片正中，上下左右都居中。', P, members=B4)
ev('4.7.6', '常规字重', '编号为常规字重，不是粗体。', P, 'both', members=['宽屏', '窄屏'])
ev('4.7.6+5.4', '字号与说明文字相同', '编号字号与说明文字大致相同；明显更小或更大不满足。', P, 'both', members=['宽屏', '窄屏'],
   note='窄屏下“编号几乎撑满圆片”由圆片缩小加字号不变必然带来，不另设条件。')

req('SR-07', '斜切标签', 'banners.label')
ev('4.8.1', '从横幅顶边一直到底边', '宽屏下每条横幅左端有一块斜切标签，从横幅顶边一直到底边；没有标签，或只占横幅高度的一部分不满足。', PJ, 'zoom', members=B4, key='label')
ev('4.8.1', '盖住外框、彩色细线和底板的左段', '标签盖住外框、彩色细线和底板的左段，画在三层上面；标签被底板或细线盖住、只画在底板里面不满足。', J, 'zoom', members=B4)
ev('4.8.1', '左边随横幅左端的半圆裁成圆弧', '标签左边随横幅左端的半圆裁成圆弧，没有伸出横幅外形；左边是直边或伸出横幅外不满足。', J, 'zoom', members=B4)
ev('4.8.2', '右边是一条直的斜边，自左上向右下倾斜', '标签右边是一条直的斜边，自左上向右下倾斜：上端在左、下端在右；竖直边、弧边或倾斜方向相反不满足。', J, 'zoom', members=B4)
ev('4.8.2', '上端约在横幅宽度的七分之一处', '斜边上端约在横幅宽度的七分之一处；明显靠右得多，或落在圆标左边不满足。', PJ, 'zoom', members=B4)
ev('4.8.2', '下端约在十分之三处', '斜边下端约在横幅宽度的十分之三处；明显偏左或偏右得多不满足。', PJ, 'zoom', members=B4,
   note='约 45 度的倾斜由上下两端的位置和横幅宽高比必然带来，不另设条件。')
ev('4.8.3', '从上方的白色过渡到下方的浅灰色，与外框同向、与底板相反', '标签从上方的白色渐变到下方的浅灰色，与外框同向、与底板相反（上半部比底板亮，下半部比底板暗）；纯色、上下颠倒或带彩色不满足。', PJ, 'zoom', members=B4)
ev('4.8.3', '斜边外侧有一圈很淡的阴影', '斜边外侧有一圈很淡的阴影，把标签和底板分开；没有阴影或阴影很浓、很宽不满足。', J, 'zoom', members=B4)
ev('4.8.4', '标签上除编号圆标外没有文字和图案', '标签上除编号圆标外没有文字、图标或图案。', J, 'zoom', members=B4)

req('SR-08', '窄屏版式', 'banners.narrow')
ev('5.1+1.3', '占满页面宽度，左右不留边', '窄屏下每条横幅占满页面宽度，左右不留边；仍是固定宽度的胶囊、两侧留白或超出页面不满足。', P, 'narrow', members=B4)
ev('5.1+1.3', '为直角长方形，四角没有圆角', '窄屏下横幅是直角长方形，四角没有圆角，两端不是半圆。', PJ, 'narrow', members=B4)
ev('5.2', '彩色细线成为一个直角长方形边框，四边都完整可见', '窄屏下彩色细线是一个直角长方形边框，四边（包括左边）都完整可见，没有被别的部件盖住一段。', PJ, 'narrow', members=B4)
ev('5.2', '外框宽度、细线粗细和各层颜色与宽屏相同', '窄屏下外框宽度与宽屏大致相同；明显变宽或变细不满足。', P, 'both')
ev('5.2', '外框宽度、细线粗细和各层颜色与宽屏相同', '窄屏下彩色细线粗细与宽屏大致相同；明显变粗或变细不满足。', P, 'both')
ev('5.3', '没有斜切标签', '窄屏下没有斜切标签。', PJ, 'narrow', members=B4)
ev('5.3', '编号圆标没有灰色圆环', '窄屏下圆片外没有灰色圆环。', PJ, 'narrow', members=B4)
ev('5.4', '缩小到与标题文字大致同高', '窄屏下圆片缩小到与标题文字大致同高，明显小于宽屏圆片；仍与宽屏一样大，或明显小得多不满足。', P, 'both', members=B4)
ev('5.4', '位于底板左上角、标题左侧，与标题在同一行', '窄屏下圆片在底板左上角、标题左侧，与标题在同一行；放在标题上方单独一行、在右侧或居中不满足。', PJ, 'narrow', members=B4)
ev('5.4', '上下对齐标题行的中间', '窄屏下圆片与标题行上下居中对齐。', P, 'narrow', members=B4)
ev('5.5', '紧接在圆片右侧', '窄屏下标题紧接在圆片右侧，中间只有很小的空隙；隔着大段空白不满足。', P, 'narrow', members=B4)
ev('5.6', '从底板左边开始，与圆片左边大致对齐，不再与标题左对齐', '窄屏下说明文字在标题下一行，从底板左边开始，与圆片左边大致对齐；仍与标题左对齐（缩进在圆片右边）不满足。', P, 'narrow', members=B4)
ev('5.6', '页面窄到手机竖屏宽度时自动折成两行', '375 宽时说明文字自动折行，完整显示在横幅内；不折行而超出横幅、被截断或缩小字号挤成一行不满足。', P, 'narrow', members=B4)
ev('5.7', '文字字号与宽屏相同', '窄屏下标题字号与宽屏相同，没有随页面变窄而缩小。', P, 'both')
ev('5.7', '文字字号与宽屏相同', '窄屏下说明文字字号与宽屏相同，没有随页面变窄而缩小。', P, 'both')
ev('5.7', '不出现横向滚动条', '窄屏下页面没有横向滚动条，内容没有超出页面右边。', P, 'narrow')

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '整个画面始终静止，没有动画', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在横幅上、点击横幅之后，画面没有变化（不变色、不移动、不展开、不弹出内容）。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- sources: final input.json (step 4)
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
SAME = '外框和细线的粗细、文字字号、各处颜色、上下间隔和影子都和宽屏一样'
COLORS = ['橙红色（上面浅橙，下面砖红）', '青绿色（上面浅薄荷绿，下面深青绿）', '深棕色（上面灰棕，下面近黑的深棕）', '草绿色（上面浅黄绿，下面深绿）']
USE = '每条横幅的颜色只用在它的彩色细线和编号圆片上'
SRC = {
    'SR-01': [[('F1', '页面是接近白色的浅灰纯色背景')],
              [('F1', '从上到下排着一列四条横幅')],
              [('F1', '从上到下排着一列四条横幅')],
              [('F1', '从上到下排着一列四条横幅')],
              [('F1', '水平居中')],
              [('F1', '第一条离页面顶边、相邻两条之间都留着同样的间隔，大约是横幅高度的五分之一'), ('F8', SAME)],
              [('F1', '从页面顶部开始往下排，最后一条下面是空白，不在页面里上下居中')],
              [('F3', '大小固定，不随屏幕变宽而放大')],
              [('F3', '宽大约是高的六倍多')],
              [('F3', '在 1280 宽的屏幕上大约占六成宽')],
              [('F3', '1280×640 的窗口一屏就能放下全部四条，不出现滚动条')],
              [('F1', '所有文字都是无衬线体')]],
    'SR-02': [[('F2', c), ('F2', USE)] for c in COLORS]
             + [[('F2', f'编号“{n}”')] for n in ('01', '02', '03', '04')]
             + [[('F2', f'标题“{t}”')] for t in ('gingerbread', 'brownie', 'ice cream', 'lava cake')]
             + [[('F2', f'说明“{t}”')] for t in ('Pancake muffin chocolate syrup brownie.', 'Cake lemon berry muffin plum macaron.',
                                               'Wafer apple tart pie muffin gingerbread.', 'Liquorice plum topping chocolate lemon.')],
    'SR-03': [[('F1', '每条横幅正下方都有一片很淡的灰色影子'), ('F8', SAME)],
              [('F1', '比横幅往下错开大约五分之一个横幅高')],
              [('F1', '每条横幅正下方都有一片很淡的灰色影子')],
              [('F1', '每条横幅正下方都有一片很淡的灰色影子'), ('F3', '又扁又长的胶囊，左右两头是完整的半圆')],
              [('F1', '每条横幅正下方都有一片很淡的灰色影子'), ('F8', '横幅变成占满屏幕宽度的直角长方形')],
              [('F1', '边缘模糊、往外渐渐变淡')],
              [('F1', '很淡的灰色影子')]],
    'SR-04': [[('F3', '又扁又长的胶囊，左右两头是完整的半圆')],
              [('F4', '最外面是一圈等宽的外框')],
              [('F4', '一圈等宽的外框')],
              [('F4', '宽度大约是横幅高度的十分之一')],
              [('F4', '从上面的白色渐变到下面的浅灰'), ('F8', '各处颜色')],
              [('F4', '紧贴外框里侧是一圈彩色细线')],
              [('F4', '紧贴外框里侧是一圈彩色细线')],
              [('F4', '大约只有外框四分之一宽')],
              [('F2', '都是上浅下深的渐变')],
              [('F5', '把外框、彩色细线和底板的左段都盖在下面'), ('F5', '标签的右边是一条直的斜边，从左上斜向右下')],
              [('F4', '细线里面是底板，反过来从上面的浅灰渐变到下面的白色')]],
    'SR-05': [[('F7', '标题从横幅大约十分之三宽的地方、标签斜边右边开始')],
              [('F7', '在底板上半部分；说明文字在标题正下方一行')],
              [('F7', '和标题左对齐')],
              [('F7', '标题加粗、比说明大大约四分之一'), ('F8', '文字字号')],
              [('F7', '标题加粗')],
              [('F7', '说明不加粗')],
              [('F7', '两行都是黑色')],
              [('F7', '各占一行')]],
    'SR-06': [[('F6', '编号圆标放在标签上')],
              [('F6', '上下居中')],
              [('F6', '圆心和横幅左端半圆的圆心重合')],
              [('F6', '编号圆标放在标签上')],
              [('F6', '连圆环的外径大约是横幅高度的八成')],
              [('F6', '里面的彩色圆片直径大约是横幅高度的六成')],
              [('F6', '最外面是一圈浅灰色圆环')],
              [('F6', '上面稍深、下面稍浅')],
              [('F6', '里面的彩色圆片')],
              [('F2', '都是上浅下深的渐变')],
              [('F6', '下沿内侧压着一道更暗的月牙形暗带'), ('F8', '月牙暗带还在')],
              [('F6', '最宽处大约是圆片直径的六分之一')],
              [('F6', '边缘有一圈很细的浅色描边')],
              [('F6', '编号是白色的')],
              [('F6', '位于圆片正中')],
              [('F6', '编号是白色的，不加粗')],
              [('F6', '和说明文字一样大'), ('F8', '文字字号')]],
    'SR-07': [[('F5', '从横幅顶边一直通到底边')],
              [('F5', '把外框、彩色细线和底板的左段都盖在下面')],
              [('F5', '顺着左端的圆弧')],
              [('F5', '标签的右边是一条直的斜边，从左上斜向右下')],
              [('F5', '上端大约在横幅宽度的七分之一处')],
              [('F5', '下端大约在十分之三处')],
              [('F5', '标签从上面的白色渐变到下面的浅灰，和外框同一个方向，跟底板正好相反')],
              [('F5', '斜边外侧带一圈很淡的阴影')],
              [('F5', '标签上除了圆标什么也没有')]],
    'SR-08': [[('F8', '横幅变成占满屏幕宽度的直角长方形，左右不留边')],
              [('F8', '横幅变成占满屏幕宽度的直角长方形，左右不留边，没有圆角')],
              [('F8', '这时没有斜切标签')],
              [('F8', '外框和细线的粗细')],
              [('F8', '外框和细线的粗细')],
              [('F8', '这时没有斜切标签')],
              [('F8', '圆标也没有灰色圆环')],
              [('F8', '缩到跟标题字差不多高')],
              [('F8', '放在底板左上角、标题左边，和标题在同一行')],
              [('F8', '和标题在同一行、上下居中')],
              [('F8', '标题紧挨在它右边')],
              [('F8', '说明文字在下一行，从底板左边开始，和圆片左边对齐')],
              [('F8', '手机竖屏下会自动折行')],
              [('F8', '文字字号')],
              [('F8', '文字字号')],
              [('F8', '页面不出现横向滚动条')]],
    'DR-01': [[('M1', '画面一直是静止的')],
              [('M1', '鼠标悬停或点击都不会引起变化')]],
}
INFER = {
    'SR-01.C3': '页面内容已逐一列出；只判明显多出的页面标题、段落、按钮、图片或第五条横幅',
    'SR-02.C9': '标题全部小写由逐字给出的文案带出', 'SR-02.C10': '标题全部小写由逐字给出的文案带出',
    'SR-02.C11': '标题全部小写由逐字给出的文案带出', 'SR-02.C12': '标题全部小写由逐字给出的文案带出',
    'SR-03.C3': '“正下方”即左右与横幅对齐',
    'SR-03.C4': '横幅投下的影子随横幅外形，宽屏两端是圆的',
    'SR-03.C5': '横幅投下的影子随横幅外形，窄屏是长方形',
    'SR-04.C9': '部分推断：“右端圆弧从浅到深”由上浅下深的一圈推出，其余明确写出',
    'SR-04.C10': '标签盖住细线左段、斜边从左上到右下，露出的细线就从斜边开始，下边比上边短',
    'SR-05.C1': '部分推断：“没有被标签盖住”由从斜边右边开始推出，其余明确写出',
    'SR-06.C9': '圆片即正圆',
    'SR-08.C3': '窄屏没有斜切标签，细线不被遮挡，又是直角长方形',
}
for r in R:
    assert len(SRC[r['id']]) == len(r['mandatory_evidence']), r['id']
    r['source_fields'] = []
    for e, cites in zip(r['mandatory_evidence'], SRC[r['id']]):
        eid = f"{r['id']}.{e['id']}"
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = ('推断：由“' + e['source_quote'] + '”推出，' + INFER[eid]) if eid in INFER else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]
assert set(INFER) <= {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used]
assert not missing, f'input_full items without a rule: {missing}'
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when, vp='wide'):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': vp, 'downstream': down, 'when': when}


banner_down = [k for k in EV if k.split('.')[0] in ('SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08')]
prerequisites = [
    pre(KEYS['banners'], banner_down, '确认缺少某条横幅时，只阻断与该条有关的成员', 'wide+narrow'),
    pre(KEYS['shadow'], ids('SR-03', KEYS['shadow']), '确认某条横幅没有投影', 'wide+narrow'),
    pre(KEYS['frame'], ['SR-04.C3', 'SR-04.C4', 'SR-04.C5', 'SR-04.C7', 'SR-08.C4'], '确认某条横幅没有外框', 'wide+narrow'),
    pre(KEYS['line'], ['SR-04.C7', 'SR-04.C8', 'SR-04.C9', 'SR-04.C10', 'SR-08.C3', 'SR-08.C5'], '确认某条横幅没有彩色细线', 'wide+narrow'),
    pre(KEYS['badge'], ids('SR-06', KEYS['badge']), '确认某条横幅没有编号圆标；窄屏的圆片条件另看窄屏是否有圆片'),
    pre(KEYS['crescent'], ['SR-06.C12'], '确认圆片上没有月牙形暗带'),
    pre(KEYS['label'], ids('SR-07', KEYS['label']) + ['SR-04.C10', 'SR-06.C4'], '确认某条横幅没有斜切标签'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面背景、排列与静止', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '投影', 'cap': 0.5, 'requirements': ['SR-03']},
    {'id': 'M3', 'name': '横幅', 'cap': 8.5, 'requirements': ['SR-02', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-252',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 09:11Z 看过第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，之后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三个被测模型的输出走 Judge API，每份上限 3 元。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-22“可以”），来源改为最终 input.json 的段落（F=功能，M=动效）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input_full.json 的全部需求，每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 已删除外链 prefixfree 脚本）只用于第四步自测，不作要求来源。',
        'model_outputs': '冻结时尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 640}, 'wide_xl': {'width': 1920, 'height': 1080},
                      'narrow': {'width': 375, 'height': 667},
                      'note': '宽屏版式在 1280×640 核对（1920×1080 只用于大小固定一条）；窄屏版式在 375×667 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '圆标、月牙暗带、描边、标签斜边和细线较小，给 Judge 附横幅左段的 3 倍放大截图。',
        'resources': 'JS 开启；页面无外部资源。',
    },
    'measure_policy': {
        'left_right': '页面都是平面元素，本案左右上下都按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设 input 没有的硬界限；看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、字号字重、文案、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '四条横幅（或宽屏、窄屏两个视口）相同的要求合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'font': '只判是否无衬线体，不判具体字体（云端没有来源指定的 Trebuchet MS、Verdana）。',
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
        'parallel': '同一要求、同一取值作用在四条横幅、宽屏与窄屏两个视口、或标题与说明两个对象上时合为一条，只判一次、定一档；成员见各条 members。取值不同的不算并列，分开设条件（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）：四条横幅的配色、编号、标题、说明各自一条，宽屏与窄屏投影外形、窄屏外框与细线的粗细、窄屏标题与说明的字号各自一条。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、字重、状态分开；一条条件只判一个事实，并列合一只合并同一事实的多个成员。',
        'consequences': '由另一条件必然带来的结果不重复设条件：圆环宽度（外径与圆片直径）、斜边约 45 度（两端位置与宽高比）、窄屏编号几乎撑满圆片（圆片缩小与字号不变）、全部小写和句首大写句号结尾（逐字文案）、四条横幅结构相同（各部件条件逐条横幅判）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（“页面1 投影0.5 横幅8.5”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分（横幅、投影）划分，页面整体与背景单列；窄屏版式是同一组横幅在另一视口的样子，归入横幅模块。',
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
            '多余元素': '只由 SR-01.C3 判；缺少的部件由其存在条件判。',
            '配色': '各条横幅的色系只由 SR-02.C1–C4 判；细线、圆片的上浅下深由 SR-04.C9、SR-06.C10 判。',
            '文案': '编号由 SR-02.C5–C8、标题由 C9–C12、说明由 C13–C16 逐条横幅判；大小写不另判。',
            '窄屏圆片': '有无圆片由 SR-06.C1 的宽屏成员和 SR-08.C8–C10 的窄屏判；圆环有无宽屏由 SR-06.C7、窄屏由 SR-08.C7 判。',
            '宽高与缩放': 'SR-01.C8 判不随页面缩放，C9 判宽高比，C10 判占页面宽度的比例，C11 判一屏放下。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is covered by at least one rule',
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
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input_full | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单\n\n| 条件 | 合并的对象 |\n|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, 'merged', sum('members' in e for e in EV.values()),
      {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
