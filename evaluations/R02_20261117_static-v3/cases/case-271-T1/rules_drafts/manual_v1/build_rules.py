"""Build eval_rules.json and the listing part of review.md for case-271.
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-271-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'1.7'}  # wording note on left/right, not a requirement
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.4 纸箱高度约为页面高度的四分之一': '由宽度（SR-02.C5）、箱体比例（SR-02.C11）和后面两片箱盖的长度（SR-06.C4）带来',
    '1.7 左右、前后的方位说明': '写法说明，不是画面要求',
    '2.2 “从斜上方俯看”': '由露出箱内（SR-02.C2）、底边向下斜（SR-03.C1）和箱口的扁菱形（SR-04.C1）带来',
    '2.4 箱体宽度约为整个纸箱的三分之二': '与前面两片箱盖每侧伸出约四分之一（SR-07.C2）是同一件事',
    '2.5 箱内整体比外侧暗': '由两面内壁各自的颜色（SR-04.C5、C7）带来',
    '3.3 竖棱处黄橙相接的清楚分界': '由两个外侧面的渐变方向（SR-03.C5）带来',
    '4.1 箱口左右两角高度接近、4.2 分界线略偏左': '由箱体的朝向带来，已由右前面略窄（SR-03.C2）判过',
    '5.5 后面两片是整个纸箱最高的部分': '由后面两片向上翻起（SR-06.C1）带来',
    '5.9 左右两端是最左、最右的点': '由前面两片的伸出长度（SR-07.C2）带来',
    '5.10 前面两片盖住的高度、“越靠近竖棱盖得越少”': '由前面两片的姿态和伸出长度（SR-07.C1、C2）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应部位的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'big': (f'{W} 与 1920×1080 的默认状态，对比纸箱的大小和位置。', 'default', ['wide', 'xwide']),
    'phone': (f'{W} 与手机宽度 375×667 的默认状态，对比纸箱的大小和位置。', 'default', ['narrow', 'wide']),
    'three': (f'{W}、1920×1080 与手机宽度 375×667 的默认状态；滚动用真实的鼠标滚轮和键盘（End、方向键）试，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'idle': (f'{W}；页面打开后立即开始，约 4 秒内连续截图，指针停在空白处。', 'idle', ['wide']),
    'poke': (f'{W}；指针依次悬停在箱体、箱内和四片箱盖上，再各点击一次，每次采证后移回空白处，与默认状态对比。', 'hover_click', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', members=None, note=None, key=None, target=None):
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
         'required_objects': [target], 'sample_viewports': samples, 'input_full_refs': refs}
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



# ================================================================ page background
req('SR-01', '页面背景：颜色、多余内容、滚动', 'page', 'region')
ev('1.2', '高饱和度的玫红色', '背景为鲜艳的玫红色；粉白、暗红、紫色、橙红或其他色系不满足。', PJ)
ev('1.2', '均匀铺满整页，没有渐变和图案', '背景是铺满整页的一种均匀颜色，没有渐变、图案，也没有露出别的底色。', PJ)
ev('1.1', '没有文字、按钮、图标和其他物体', '纸箱以外没有明显多余的内容，如标题、说明文字、按钮、图标或别的物体。箱子下面的投影不在这里判。', PJ)
ev('1.6', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=['1280×900', '1920×1080', '375×667'])

# ================================================================ box as a whole, body, inside
req('SR-02', '纸箱整体：构成、位置、大小、缩放与视角', 'box', 'region')
ev('2.1+1.1', '一个略扁的方形箱体', '画面上有一个立体的方形箱体；没有箱子，或只是一个平面的方块、图标不满足。', PJ, key='box')
ev('2.1+2.2', '上口敞开', '箱体上口敞开，能看到里面；上口被盖住或画成实心的顶面不满足。', J, key='open')
ev('1.3+1.5', '左右居中', '三个视口下，纸箱都在页面左右居中；明显偏向一侧不满足。箱盖左右伸出略有不同造成的小偏差不算。', P, 'three', members=['1280×900', '1920×1080', '375×667'])
ev('1.3', '整个纸箱在页面上半部分，下方是大片空白的背景', '整个纸箱在页面的上半部分，下方留大片空白；上下居中或偏下不满足。', P)
ev('1.4', '宽度不到页面宽度的三分之一', '连同翻开的箱盖，纸箱宽度略小于页面宽度的三分之一；接近或超过页面宽度的一半，或不到页面宽度的六分之一不满足。', P)
ev('1.5', '纸箱大小不变', '页面从 1280×900 变到 1920×1080 时，纸箱大小不变；跟着明显变大或变小不满足。', P, 'big')
ev('1.5', '与页面顶端的距离不变', '页面从 1280×900 变到 1920×1080 时，纸箱与页面顶端的距离不变；明显下移或上移不满足。', P, 'big')
ev('1.5', '页面窄到手机宽度时，纸箱等比缩小，左右两侧仍留有空隙', '手机宽度下纸箱等比缩小，左右两侧都留有空隙；两侧被切掉、贴住页面边，或被压扁不满足。', PJ, 'phone')
ev('2.2', '箱体的一条竖棱正对观看者', '箱体的一条竖棱正对观看者，左右两个外侧面都斜着露出来；只看到一个正面，或一面正对、另一面只剩窄边不满足。', J, key='edge')
ev('2.3', '箱体左右两条外侧竖边向下略微收拢', '箱体有轻微的近大远小：左右两条外侧竖边越往下越靠拢，下面比上面稍窄；两条竖边完全平行、向下张开，或收拢得像漏斗不满足。', PJ, 'zoom')
ev('2.4', '正对观看者的竖棱，高度略多于箱体宽度的一半', '箱体偏矮偏宽：正对观看者的竖棱，高度略多于箱体宽度的一半；高度接近或超过箱体宽度，或不到宽度的三分之一不满足。', P)
ev('2.6', '箱子上没有胶带、文字、标签和印刷图案', '箱子上没有胶带、文字和标签。', J, 'zoom')
ev('2.6', '箱子下面没有投影', '箱子下面和旁边没有投影。', PJ)

req('SR-03', '箱体外侧的左前面和右前面', 'box.body', 'element')
ev('3.4+3.1+3.2', '两个面的底边在竖棱下端相交成一个尖角', '左前面和右前面的底边都向中间斜下去，在竖棱下端交成朝下的尖角；底边是一条水平线，或向中间翘起不满足。', PJ, key='bottom')
ev('3.2', '比左前面略窄', '右前面比左前面略窄；两面一样宽、右前面更宽，或窄到不足左前面的一半不满足。', P)
ev('3.3+5.3', '竖棱上没有描边', '箱体外侧的竖棱、外侧竖边和底边都没有描边；箱盖自己的灰色细线不算。', PJ, 'zoom')
ev('2.5+3.1+3.2', '柠檬黄和橙黄', '面上只有柠檬黄和橙黄两种颜色；牛皮纸的棕色、米色、纯橙红或其他色系不满足。渐变的方向不在这里判。', PJ, members=['左前面', '右前面'])
ev('3.1+3.2', '左侧为橙黄色，向右渐变为柠檬黄', '面的左侧是橙黄色，向右平滑过渡到柠檬黄；整面一种颜色，或方向相反不满足。', PJ, members=['左前面', '右前面'], key='body_dir')

req('SR-04', '箱口和箱内', 'box.inside', 'element')
ev('4.1', '左右长、上下扁的菱形', '箱口是左右长、上下扁的菱形；上下和左右差不多长，或扁到几乎看不见箱内不满足。', P, key='mouth')
ev('4.1', '前面的角正好在竖棱的顶端', '箱口与箱体接在一起：箱口前面的角正好落在竖棱的顶端；明显错开或中间有缝不满足。', PJ, 'zoom')
ev('4.2+2.2', '后面的角向下有一条竖线，把箱内分成左后内壁和右后内壁两部分', '从箱口后面的角向下有一条竖直的分界，箱内分成左右两面内壁；箱内是一整块颜色，看不出两面不满足。', J, 'zoom', key='inner')
ev('4.2', '线很细，接近黑色', '两面内壁之间是一条很细的近黑色竖线；没有这条深色线，或线很粗不满足。', PJ, 'zoom', key='seam')
ev('4.3', '左上端为金黄色，向右下逐渐变深，经过棕色，到右下角为很深的褐色', '左后内壁左上端是金黄色，向右下逐渐变深，到右下角是很深的褐色，画成近黑也算满足；整面一种颜色、整面都与箱外一样亮，或方向相反不满足。', PJ, 'zoom', key='in_l')
ev('4.4', '从箱口后角斜向左下有一条看得出来的明暗分界', '左后内壁上看得出一条从箱口后角斜向左下的明暗分界，右下方比左上方更深，不要求对比强烈；只有平滑渐变、看不出分界，或分界方向不同不满足。', J, 'zoom', key='diag')
ev('4.5+2.5', '靠内壁分界线的一侧为深棕色，向右逐渐变浅，到最右端为橙黄色', '右后内壁靠分界线的一侧是深棕色，向右逐渐变浅，到最右端是橙黄色；整面一种颜色、整面都与箱外一样亮，或方向相反不满足。', PJ, 'zoom', key='in_r')
ev('2.2', '看不到箱底', '箱内只看到两面内壁，看不到箱底。只因俯看角度太高而露出箱底，并且箱口已经因为不够扁判不满足（SR-04.C1）的，本条不再判不满足。', J, 'zoom', key='floor')

# ================================================================ flaps
req('SR-05', '四片箱盖：数量、连接、形状与颜色', 'flaps', 'element')
ev('5.1+2.1', '四片，左前、右前、左后、右后各一片，分别从箱口的四条边向外翻开', '箱口的四条边上各有一片向外翻开的箱盖，共四片；没有箱盖、数量不是四片，或有的盖在箱口上不满足。', PJ, key='flaps')
ev('5.1', '根部与箱口的边完全贴合，没有缝隙', '箱盖的根部与箱口的边贴合，中间没有露出背景的缝，也没有错位。', PJ, 'zoom', members=['左前', '右前', '左后', '右后'], key='fl_join')
ev('5.2', '平整的四边形，没有弯曲', '箱盖是平整的四边形；弯曲，或明显不是四边形不满足。', J, 'zoom', members=['左前', '右前', '左后', '右后'], key='fl_quad')
ev('5.2', '连着箱口的边与箱口这条边一样长', '箱盖的根部与它所在的箱口边一样长；明显短一截或伸出两端不满足。', PJ, 'zoom', members=['左前', '右前', '左后', '右后'], key='fl_root')
ev('5.3', '每片箱盖的四条边都有一圈很细的灰色线', '箱盖四周有一圈很细的灰色线；没有这圈线，或是粗的、黑色的描边不满足。', PJ, 'zoom', members=['左前', '右前', '左后', '右后'], key='fl_line')
ev('5.4', '后面两片之间、左侧两片之间、右侧两片之间的空隙里是玫红色背景', '相邻两片箱盖互不相连，中间是尖端对着箱口角的 V 形空隙，空隙里露出玫红色背景；两片连在一起或互相重叠不满足。', PJ, 'zoom', members=['左后与右后之间', '左前与左后之间', '右前与右后之间'], key='fl_gap')
ev('2.5+5.6+5.7+5.11+5.12', '四片箱盖都用同样的两种颜色，柠檬黄和橙黄', '箱盖上只有柠檬黄和橙黄两种颜色；牛皮纸的棕色、米色、纯橙红或其他色系不满足。渐变的方向不在这里判。', PJ, members=['左前', '右前', '左后', '右后'], key='fl_col')
ev('5.7+5.11', '左侧为柠檬黄，向右渐变为橙黄色', '箱盖左侧是柠檬黄，向右平滑过渡到橙黄色；整片一种颜色，或方向相反不满足。', PJ, members=['右后', '左前'], key='fl_lr')
ev('5.6', '连着箱口的一边为柠檬黄，向上渐变为顶端的橙黄色', '左后箱盖的根部是柠檬黄，向上平滑过渡到顶端的橙黄色；整片一种颜色，或方向相反不满足。', PJ, key='fl_lb')
ev('5.12', '连着箱口的一边为橙黄色，向外渐变为外沿的柠檬黄', '右前箱盖的根部是橙黄色，向外平滑过渡到外沿的柠檬黄；整片一种颜色，或方向相反不满足。', PJ, key='fl_rf')

req('SR-06', '后面两片箱盖的姿态', 'flaps.back', 'element')
ev('5.5', '斜着向上、向外翻起，高高立在箱口后面', '箱盖斜着向上、向外翻起，立在箱口后面；放平、垂到箱体后面，或竖直向上没有外斜不满足。', J, members=['左后', '右后'], key='bk_up')
ev('5.5', '两片的顶端差不多一样高', '后面两片箱盖的顶端差不多一样高；明显一高一低不满足。', P, key='bk_same')
ev('5.5', '都是靠中间的角最高，向外侧降低', '箱盖的顶边靠中间的一端最高，向外侧斜着降低；顶边水平，或外侧更高不满足。', PJ, members=['左后', '右后'], key='bk_slope')
ev('5.2', '伸出的长度约为箱体边长的一半', '后面的箱盖伸出的长度约为箱口边长的一半；只有窄窄一条，或比箱口的边还长不满足。前面两片的长度由 SR-07.C2 判。', PJ, members=['左后', '右后'], key='bk_len')

req('SR-07', '前面两片箱盖的姿态', 'flaps.front', 'element')
ev('5.8+5.10', '向外翻过水平，外沿略微下垂', '箱盖向外翻过水平，外沿比根部低，盖在箱体前面，挡住外侧面的上部；向上翘起、贴着箱壁垂直垂下，或被箱体挡住不满足。', J, members=['左前', '右前'], key='fr_pose')
ev('5.9', '每侧伸出约为箱体宽度的四分之一', '左前箱盖的左端和右前箱盖的右端伸到箱体之外，每侧伸出约为箱体宽度的四分之一；没有伸出箱体，或伸出超过箱体宽度的一半不满足。', P, members=['左侧', '右侧'], key='fr_out')
ev('5.10+5.4', '竖棱本身完全露出', '两片前箱盖之间分开，正对观看者的竖棱从上到下完全露出；竖棱上段被箱盖挡住，或两片在竖棱前连成一片不满足。', J, 'zoom', key='fr_edge')

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '始终静止，没有落下、弹跳或开盖的动画', '页面打开后连续截到的画面都相同：纸箱一开始就是箱盖翻开的样子，没有落下、弹跳、开盖或其他动画。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在箱体、箱内和箱盖上，以及点击它们之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['source_refs']}
missing = sorted(set(ITEMS) - used)
assert not missing, missing
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


# ---------------------------------------------------------------- sources in the final input.json (step 4)
FINAL = CASE / 'input.json'
sys.path.insert(0, str(OUTDIR))
sys.dont_write_bytecode = True
from final_sources import FS, paragraphs  # noqa: E402
PARA = paragraphs(CASE)
assert set(FS) == set(EV), set(FS) ^ set(EV)
for k, e in EV.items():
    paras, quote, basis = FS[k]
    paras, parts = paras.split('+'), quote.split('；；')
    assert all(any(q in PARA[x] for x in paras) for q in parts), k
    e['source_refs'], e['source_quote'] = paras, '；'.join(parts)
    e['source_fields'] = sorted({MC if x.startswith('M') else FR for x in paras})
    e['source_basis'] = '推断：' + basis if basis else '明确写出'
for r in R:
    r['source_fields'] = sorted({f for e in r['mandatory_evidence'] for f in e['source_fields']})


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


def after(*keys):
    return [KEYS[k] for k in keys]


prerequisites = [
    pre(KEYS['box'], [k for r in ('SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07') for k in ids(r, KEYS['box'])], '确认画面上没有立体的箱子；画成平面时，仍能对应上的位置、大小、颜色照常判'),
    pre(KEYS['open'], ids('SR-04'), '确认箱口是封住的，看不到箱内'),
    pre(KEYS['inner'], after('seam', 'in_l', 'diag', 'in_r'), '确认箱内没有分成两面内壁'),
    pre(KEYS['flaps'], [k for r in ('SR-05', 'SR-06', 'SR-07') for k in ids(r, KEYS['flaps'])], '确认没有箱盖；只缺几片时，只阻断缺少的那几片的成员和条件'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps approved by the user, 2026-12-28
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '箱体和箱内', 'cap': 5.0, 'requirements': ['SR-02', 'SR-03', 'SR-04']},
    {'id': 'M3', 'name': '四片箱盖', 'cap': 4.5, 'requirements': ['SR-05', 'SR-06', 'SR-07']},
]
# input_full sections each module may draw from; section 1 holds both the page background and the box as a whole
SECTION = {'M1': {'1', 'M1'}, 'M2': {'1', '2', '3', '4'}, 'M3': {'2', '5'}}
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-271',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-28“都按清单改”），来源改为最终 input.json 的段落（F1–F8、M1）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input.json 的全部需求（逐条由 input_full.json 展开），每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 不作要求来源；第四步已用于核对。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 375, 'height': 667},
                      'note': '1920×1080 和 375×667 只用于居中、大小和位置随页面的变化、不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '箱盖的灰色细线、箱内竖线和斜线只有一两个像素宽，给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '斜边的锯齿、箱盖与箱口交界处一像素左右的混色，不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按页面方向，前后指离观看者近或远。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用元素、内嵌 SVG 或画布绘制都可以，只看画面。',
        'members': '同一要求作用在两个外侧面、几片箱盖、几处空隙或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停、点击或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-28 定：“通过，上限按建议”（0.5、5、4.5）。',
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
            '缩放': '不同视口下的大小和位置只由 SR-02.C3、C6–C8 判，其余条件只看 1280×900。',
            '颜色与方向': '用错颜色由 SR-03.C4、SR-05.C7 判；渐变有无和方向由各自的方向条件判。颜色错但深浅走向对的，方向条件不再判不满足。',
            '箱盖长度': '后面两片由 SR-06.C4 判，前面两片由 SR-07.C2 判。',
            '前后遮挡': '前箱盖盖在箱体前面由 SR-07.C1 判；竖棱露出由 SR-07.C3 判。',
            '俯看角度': '俯看太高时箱口不扁由 SR-04.C1 判；同一原因露出箱底，SR-04.C8 不再判不满足。',
            '投影与多余内容': '箱子下面的投影由 SR-02.C13 判，箱子上的印刷内容由 SR-02.C12 判，箱子以外的内容由 SR-01.C3 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-28',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is referenced by at least one condition',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['independent review', 'GT self-test', 'Judge run', 'freeze', 'API calls']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input_full 条目 | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单\n\n| 条件 | 判定内容 | 合并的对象 |\n|---|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {e['check'].replace(MERGE, '')} | {'、'.join(e['members'])} |")
lines.append('\n## 没有单独设条件的内容\n\n| input_full 里的内容 | 原因 |\n|---|---|')
lines += [f'| {k} | {v} |' for k, v in NOT_SEPARATE.items()]
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, 'merged', sum('members' in e for e in EV.values()),
      {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
