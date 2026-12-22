"""Build eval_rules.json and the listing part of review.md for case-244.
Rules were derived from input_full.json (step 2); after step 4 every condition cites the final input.json (SRC below).
Run from the repo root: python cases/case-244-T1/rules_drafts/manual_v1/build_rules.py cases/case-244-T1"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(sys.argv[1])
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m and '：' in m[2]:  # skip pure headings such as "3.1 圆环"
        ITEMS[m[1]] = (FR, m[2])
ITEMS['M'] = (MC, inp[MC])

VP = {
    'wide': ('宽屏 1280×800 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'wider': ('宽屏 1280×800 与更宽的 1600×900 两个视口的默认状态对比。', 'default', ['wide', 'wider']),
    'narrow': ('窄屏 500×800 默认状态，与宽屏对比。', 'default', ['wide', 'narrow']),
    'cross': ('宽屏 1280×800 默认状态；给 Judge 附八个交点的放大裁图（由 1 倍截图放大）。', 'default', ['wide']),
    'idle': ('宽屏；默认状态间隔 2 秒连续采证；再把指针移到各环上、点击各环，每次等待 1 秒后采证，与默认状态对比。', 'idle_hover_click', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
RINGS = ['蓝环', '黑环', '红环', '黄环', '绿环']
PAIRS = ['蓝与黄', '黄与黑', '黑与绿', '绿与红']
CROSS = ['蓝黄上', '蓝黄下', '黄黑上', '黄黑下', '黑绿上', '黑绿下', '绿红上', '绿红下']
R = []
KEYS = {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, objs=None, note=None, members=None, key=None):
    """ref: input_full item number(s) joined by +; quote: literal text inside the first item;
    members: the parallel objects/viewports/states merged into this one condition."""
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
         'decider': decider, 'viewport': samples[-1], 'state': state,
         'required_objects': objs or [target], 'sample_viewports': samples, 'source_basis': '明确写出'}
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
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ static
req('SR-01', '页面与背景', 'page', 'region')
ev('1.1', '整页为纯白色', '页面背景为纯白色；灰色、彩色、渐变或花纹不满足。', PJ)
ev('1.2', '没有标题、文字、按钮或其他元素', '页面上只有五环标志，没有标题、说明文字、按钮或其他图形；环本身多出的细小装饰不影响本条。', PJ)
ev('1.3', '五环水平居中', '五环整体在页面中水平居中。', PJ, key='hcenter')
ev('1.3', '靠近页面顶部；上方留有一段空白，高度约为单个环直径的一半', '五环靠近页面顶部，上方留有一段空白，高度约为单个环直径的一半；紧贴顶边，或五环在页面竖直居中甚至更靠下，不满足。', PJ, key='top',
   note='“五环下方是大片空白”由五环靠近顶部、整体不高必然带来，不另设条件。')
ev('1.4', '五环总宽略超过页面宽度的一半', '1280 宽时五环总宽比半个页面宽一点；明显窄于半个页面，或接近铺满页面，不满足。', PJ, key='width')
ev('1.4', '大小固定，页面再变宽也不放大', '页面从 1280 宽变到 1600 宽时，五环大小不变；跟着页面放大不满足。', P, 'wider', key='fixed')
ev('1.4', '始终完整显示，不出现横向滚动条', '500 宽时五环完整显示在视口内，左右各留一点边距，页面不出现横向滚动条；有环被裁掉、超出视口或出现横向滚动不满足。', PJ, 'narrow', key='fit')
ev('1.4', '五环整体等比缩小', '500 宽时五环整体等比缩小：环的大小、环线粗细和间距同比例变小，排列与相交关系和宽屏一致；只压扁一个方向、环挤到一起或改成竖排不满足。', PJ, 'narrow', key='scale')

req('SR-02', '五环的组成与排列', 'rings', 'region')
ev('2.1+1.2', '五个圆环，分上下两排', '有五个圆环，分上下两排：上排三个、下排两个；没有五环、环的个数不对或排成一行不满足。', PJ, key='rings')
ev('2.1', '上排三个，从左到右为蓝、黑、红；下排两个，从左到右为黄、绿', '上排从左到右依次为蓝、黑、红，下排从左到右依次为黄、绿；任何位置颜色对调不满足。颜色本身准不准由 SR-03.C6 判，这里只看哪个位置是哪种颜色。', PJ, key='order')
ev('2.2', '上排三个环的圆心在同一条水平线上，等距排开', '上排三个环的圆心在同一条水平线上，左右间距相等。', PJ, key='top_row')
ev('2.2+2.3', '相邻两环之间留有一道窄缝，缝宽略大于环线粗细', '同一排相邻两环之间都留有一道窄缝，缝宽与环线粗细相近、略大；相切、相交或隔得很远不满足。', PJ,
   members=['蓝与黑', '黑与红', '黄与绿'], key='gaps', note='2.3 的“上排各环之间、下排两环之间互不相交”由留缝必然带来，不另设条件。')
ev('2.2', '下排两个环的圆心在另一条水平线上，比上排低约半个环直径（略少于一半）', '下排两个环的圆心在同一条水平线上，比上排低一些、但不到半个环直径；两排几乎一样高，或下排低出明显超过半个环，不满足。', PJ, key='low_row')
ev('2.2', '黄环在蓝、黑两环的正中下方，绿环在黑、红两环的正中下方', '黄环圆心在蓝、黑两环圆心左右正中，绿环圆心在黑、红两环圆心左右正中；明显偏向一侧不满足。', PJ,
   members=['黄环', '绿环'], key='centred')
ev('2.3', '每个下排的环都与它左上、右上的两个环相交，共四对', '蓝与黄、黄与黑、黑与绿、绿与红四对环各自相交，每对有两个交点；不相交或只是相切不满足。', PJ,
   members=PAIRS, key='intersect')
ev('2.4', '没有阴影、渐变、描边或立体效果', '五环是平面图形，没有阴影、描边或立体效果。颜色是否均匀（渐变）由 SR-03.C7 判。', J, key='flat')

req('SR-03', '圆环', 'rings.each')
ev('3.1.1', '五个环大小相同', '五个环外径相同。', PJ, members=RINGS)
ev('3.1.1', '正圆形的环', '每个环都是正圆形的环；椭圆或多边形不满足。', PJ, members=RINGS)
ev('3.1.1', '中间空心，透出白色背景', '每个环中间空心，透出白色背景；实心圆盘不满足。', PJ, members=RINGS)
ev('3.1.1', '环线粗细处处相同', '每个环的环线粗细均匀，五个环粗细相同；一处粗一处细或各环粗细不同不满足。', PJ, members=RINGS)
ev('3.1.1', '约为环直径的十五分之一', '环线很细，粗细约为环直径的十五分之一；明显比十五分之一粗很多、看起来是粗环，或细得几乎看不清，不满足。', PJ)
ev('3.1.2', '蓝环为明亮的中蓝色，黑环为纯黑色，红环为鲜红色，黄环为金黄色，绿环为鲜绿色', '各环颜色分别为明亮的中蓝、纯黑、鲜红、金黄、鲜绿；明显偏到别的色相（如黄变橙、蓝变紫）或发灰发暗不满足。按环的位置对应颜色，位置对调由 SR-02.C2 判。', PJ, members=RINGS)
ev('3.1.2', '每个环都是均匀的纯色', '每个环整圈是均匀的纯色，没有渐变或纹理。', PJ, members=RINGS)

req('SR-04', '交点（套扣）', 'crossings', 'relation')
ev('3.2.1+3.2.2+3.2.3+3.2.4+3.2.5', '每对相交的环在两个交点处一上一下，像链环一样扣在一起',
   '四对相交的环各自扣在一起：两个交点中，一个交点处这个环在上，另一个交点处那个环在上。一对环在两个交点都是同一个环在上（只是叠放）不满足。', PJ, 'cross',
   members=PAIRS, key='weave', note='程序报告每个交点处的像素颜色供 Judge 参考。')
ev('3.2.1+3.2.2+3.2.3+3.2.4+3.2.5', '靠上的交点处左边的环在上，靠下的交点处右边的环在上',
   '套扣方向：每对环靠上的交点处左边的环在上，靠下的交点处右边的环在上。即蓝环最右侧、黄环顶部的交点蓝在黄上，蓝环底部、黄环最左侧的交点黄在蓝上；黑环最左侧、黄环顶部的交点黄在黑上，黑环底部、黄环最右侧的交点黑在黄上；黑环最右侧、绿环顶部的交点黑在绿上，黑环底部、绿环最左侧的交点绿在黑上；红环最左侧、绿环顶部的交点绿在红上，红环底部、绿环最右侧的交点红在绿上。只判已经一上一下的环对，整对方向反过来不满足；没有扣在一起的环对由 C1 判，不在本条重复扣分。', PJ, 'cross',
   members=PAIRS, key='direction', note='程序报告每个交点处的像素颜色供 Judge 参考。')
ev('3.2.1', '在上的环在交点处连续不断，在下的环被挡住；交点处没有缝隙、描边或杂色',
   '每个交点处，在上的环连续不断地盖住在下的环；交点处有缝隙、断口、描边、杂色或两色混合不满足。', J, 'cross', members=CROSS, key='clean')

# ================================================================ dynamic (only stillness)
req('DR-01', '页面静止', 'page', 'interaction', 'dynamic')
ev('M', '没有交互，画面一直静止', '默认状态间隔 2 秒的截图相同，没有动画；指针悬停在环上、点击环之后画面也不变化。', P, 'idle', members=['静止 2 秒', '悬停各环', '点击各环'])


# ================================================================ sources in the final input.json (step 4)
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for block in final[FR].split('\n\n'):
    n, body = block.split('. ', 1)
    PARA['F' + n] = (FR, body)
PARA['M1'] = (MC, final[MC])
SRC = {
    'SR-01': [[('F1', '页面是纯白底')], [('F1', '上面只有一个奥运五环标志')], [('F1', '水平居中')], [('F1', '靠近顶部，上方空出大约半个环高的距离')],
              [('F1', '在 1280 左右宽的笔记本屏幕上，五环比半个页面宽一点')], [('F1', '大小固定，屏幕再宽也不放大')],
              [('F1', '左右留一点边，始终完整显示，不出现横向滚动条')], [('F1', '页面窄到放不下时，五环整体等比缩小')]],
    'SR-02': [[('F2', '五个圆环一样大'), ('F3', '上排三个环排成一行'), ('F3', '下排两个环一样高')],
              [('F2', '上排从左到右是蓝、黑、红，下排从左到右是黄、绿')],
              [('F3', '上排三个环排成一行，相邻两个之间各留一道同样宽、比环线略宽的窄缝')],
              [('F3', '相邻两个之间各留一道同样宽、比环线略宽的窄缝'), ('F3', '彼此之间也留同样宽的窄缝')],
              [('F3', '下排两个环一样高，比上排低不到半个环')], [('F3', '分别在上面两个环的正中下方')],
              [('F3', '每个下排的环都和它左上、右上的两个环交叠')], [('F2', '整个标志是平面的，没有阴影、描边或立体效果')]],
    'SR-03': [[('F2', '五个圆环一样大')], [('F2', '五个圆环')], [('F2', '五个圆环'), ('F1', '页面是纯白底')], [('F2', '环线很细，粗细均匀')],
              [('F2', '大约是环直径的十五分之一')], [('F2', '分别是明亮的中蓝、纯黑、鲜红、金黄和鲜绿')], [('F2', '颜色都是干净的纯色')]],
    'SR-04': [[('F4', '交叠的地方像链环一样一上一下扣在一起')],
              [('F4', '靠上的那个交点是左边的环压在上面，靠下的那个交点是右边的环压在上面'), ('F4', '比如蓝环在自己最右侧压住黄环的顶部，黄环又在自己最左侧压住蓝环的底部')],
              [('F4', '压在上面的环在交叠处完整连续'), ('F2', '没有阴影、描边或立体效果'), ('F2', '颜色都是干净的纯色')]],
    'DR-01': [[('M1', '画面一直是静止的，没有交互')]],
}
INFER = {
    'SR-02.C3': '一样大的环排成一行、两道缝一样宽，圆心就在一条水平线上且等距',
    'SR-02.C7': '部分推断：两个圆交叠就有两个交点，两个下排环共四对',
    'SR-03.C2': '圆环即正圆形的环',
    'SR-03.C3': '环是空心的，中间看到的就是白底',
    'SR-03.C4': '部分推断：五个环一样大，环线都约为直径的十五分之一，粗细就相同',
    'SR-04.C2': '部分推断：规律对四对交叠的环都适用，八个交点谁在上由此唯一确定（蓝黄一对是原文例子）',
    'SR-04.C3': '部分推断：完整连续即交点处没有缝隙或断口；描边和杂色由“没有描边”“干净的纯色”排除',
}
for r in R:
    assert len(SRC[r['id']]) == len(r['mandatory_evidence']), r['id']
    r['source_fields'] = []
    for e, cites in zip(r['mandatory_evidence'], SRC[r['id']]):
        eid = f"{r['id']}.{e['id']}"
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['input_full_refs'] = e['source_refs']
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = '推断：由“' + e['source_quote'] + '”推出，' + INFER[eid] if eid in INFER else '明确写出'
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


def pre(up, down, when):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': EV[up]['viewport'], 'downstream': down, 'when': when}


def K(*keys):
    return [KEYS[k] for k in keys]


prerequisites = [
    pre(KEYS['rings'], K('hcenter', 'top', 'width', 'fixed', 'fit', 'scale') + ids('SR-02', KEYS['rings']) + ids('SR-03') + ids('SR-04'),
        '确认页面上没有任何圆环；只是个数或分排不对时，按已有的环照常判'),
    pre(KEYS['intersect'], ids('SR-04'), '确认某对环不相交时，该对在 SR-04 各条中计为失败成员；其余环对照常判'),
    pre(KEYS['weave'], K('direction'), '确认四对环都没有一上一下时，方向条件无法判定，一并 FAIL；部分环对扣在一起时只判这些环对'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面与背景（含位置、大小、窄屏缩放与静止）', 'cap': 1.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '五环（组成与排列、圆环、交点）', 'cap': 8.5, 'requirements': ['SR-02', 'SR-03', 'SR-04']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-244',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'input_approved',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-22：“可以，按照你的方案修改”），来源改为最终 input.json 的段落（F=功能，M=动效）。'},
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '删掉 然后可以开始完整的自动化评测流程。注意：1. GT自测花费不得超过1元。超过后你来亲自担任Judge。2. 注意我们之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 08:34Z 确认第四步修改并要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定（用户原话）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 修改后的版本）只用于第四步自测，不作要求来源。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': [1280, 800], 'wider': [1600, 900], 'narrow': [500, 800]},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'device_scale_factor': 1,
        'note': '宽屏判外观与排列；1600 宽只用于“大小固定”；500 宽只用于窄屏完整显示和等比缩小。云端截图用软件渲染参数，与 238–243 相同。',
        'resources': 'JS 开启。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '五环是平面图形，左右、上下都按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；看得出接近即满足。不满足的界限用与最终 input 相同的大致说法（第四步已放宽）。',
        'program_first': '颜色、几何、滚动和静止由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'detail_crops': '交点条件给 Judge 附八个交点的放大裁图，并由程序报告每个交点中心的颜色。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示该条件要驱动悬停/点击采证。'},
    'granularity_policy': {
        'parallel': '同一检查作用在并列对象、视口或状态上的合为一条，只判一次、定一档；成员见各条 members。五个环的形状、粗细、颜色各一条；四对环的相交、套扣、套扣方向各一条；八个交点的干净程度一条。',
        'facts': '能独立失败的事实各写一条：个数与分排、颜色位置、颜色本身、排列、留缝、相交、套扣、套扣方向分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件：五环下方的大片空白（由靠近顶部带来）、同排的环互不相交（由留缝带来）。',
        'summary_items': 'input_full 3.2.1 的概括句与 3.2.2–3.2.5 的逐对描述是同一组事实，只写一次（SR-04.C1、C2）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（确认建议值：“对”）：页面 1.5、五环 8.5。按 input_full 1.2 的组成（只有五环）划分，背景单列；静止条件归页面。套扣按四对合并判、保留“没有交互”检查，也按用户确认。',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050、DEC-053）。',
        'assignment': '模块由整条 Requirement 组成，每条 Requirement 恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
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
            '颜色位置 / 颜色本身': '某位置用了别的环的颜色由 SR-02.C2 判；颜色偏色由 SR-03.C6 判。',
            '套扣 / 套扣方向': '只叠放没扣在一起由 SR-04.C1 判；扣在一起但方向反了由 SR-04.C2 判。',
            '平面 / 均匀纯色': '阴影、描边、立体效果由 SR-02.C8 判；渐变由 SR-03.C7 判。',
            '宽屏大小 / 窄屏缩放': '1280 宽时的总宽、1600 宽时不放大、500 宽时完整显示与等比缩小分别判。',
            '多余元素': '只由 SR-01.C2 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are exact substrings of the final input.json (paragraph refs F1–F4, M1)', 'every input_full item is covered', 'step-4 consistency review against GT renders (SwiftShader; 1280, 1600, 500 wide)', 'one condition per independently failing fact', 'parallel-object merging', 'module and dependency IDs resolve', 'check_rules.py structural check (against input.json)'],
                     'not_performed': ['GT self-test', 'Judge run', 'API calls', 'model generation or scoring']},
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
lines.append('\n## 合并清单\n\n| 条件 | 合并的对象 |\n|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('merged', sum('members' in e for e in EV.values()))
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
