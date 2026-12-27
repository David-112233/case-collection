"""Build eval_rules.json and the listing part of review.md for case-260.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F8, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-260-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

from final_sources import S

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
FINAL = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR = 'functional_requirements'
assert not inp['motion_constraints'] and not inp['forbidden']
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+\.\d+) (.+)', line)
    if m:
        ITEMS[m[1]] = m[2]

E12 = ['左上边', '右上边', '左边', '右边', '左下边', '右下边', '通向正上角的杆', '通向左上角的杆', '通向右上角的杆', '通向左下角的杆', '通向右下角的杆', '通向正下角的杆']
RIM, SPOKE = E12[:6], E12[6:]
V4 = ['左边', '右边', '通向正上角的杆', '通向正下角的杆']
A4 = ['左上边', '右下边', '通向右上角的杆', '通向左下角的杆']  # 左下到右上方向
D4 = ['右上边', '左下边', '通向左上角的杆', '通向右下角的杆']  # 左上到右下方向
C6 = ['正上', '右上', '右下', '正下', '左下', '左上']
W2 = ['1280 宽', '768 宽']
VP = {
    'wide': ('1280×900 默认状态，整页截图。', ['wide']),
    'zoom': ('1280×900 默认状态，整页截图；给 Judge 附框架的 3 倍放大截图。', ['wide']),
    'both': ('1280×900 与 768×1024 两个视口的默认状态，整页截图。', ['wide', 'narrow']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element'):
    R.append({'id': rid, 'dimension': 'static', 'type': typ, 'description': desc, 'target': target,
              'source_fields': [FR], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, members=None, note=None, key=None):
    """ref: input_full item numbers joined by +; quote: literal text inside the first item."""
    r = R[-1]
    refs = ref.split('+')
    assert all(x in ITEMS for x in refs) and quote in ITEMS[refs[0]], (r['id'], ref, quote)
    when, samples = VP[vp]
    target = target or r['target']
    e = {'id': f"C{len(r['mandatory_evidence']) + 1}", 'mandatory': True, 'source': 'input', 'source_fields': [FR],
         'source_refs': refs, 'source_quote': quote, 'target': target, 'applies_when': when,
         'check': check + (MERGE if members else ''), 'kind': KIND[decider], 'decider': decider,
         'viewport': samples[0], 'state': 'default', 'required_objects': [target], 'sample_viewports': samples}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ M1 page
req('SR-01', '页面整体', 'page', 'region')
ev('1.1', '亮黄绿色', '背景为明亮的黄绿色；深绿、墨绿、纯黄、蓝绿或其他色系不满足。', PJ, target='background')
ev('1.1', '没有渐变和纹理', '背景是均匀的一种颜色，没有渐变、花纹或纹理。', PJ, target='background')
ev('1.2', '没有文字、按钮、地面、投影和其他元素', '页面上除立方体框架外，没有明显多出来的内容，如标题、说明文字、按钮、图案或承托框架的地面。只看多余的东西；投影由“没有投影和阴影”那条判。', PJ)
ev('1.3', '水平居中', '框架在页面上左右居中；明显偏向一侧不满足。', P)
ev('1.3', '竖直方向大致居中、略偏下', '框架在页面上下方向大致居中，正中或略偏下都算满足；明显靠近页面顶部或底部不满足。', P)
ev('1.4', '框架高度接近页面高度的一半', '1280×900 下，框架的高度接近页面高度的一半；明显小得多，或几乎占满页面高度不满足。', P)
ev('1.4', '页面变宽或变窄时，框架大小不变', '页面从 1280 宽变到 768 宽时，框架的大小不变；跟着页面明显放大或缩小不满足。', P, 'both')
ev('1.5', '不出现滚动条', '页面没有横向和纵向滚动条，也不能滚动。', P, 'both', members=W2)

# ================================================================ M2 frame
req('SR-02', '框架的形状与结构', 'frame', 'region')
ev('1.2+2.4', '只有一个镂空的立体立方体框架', '页面上有一个由粗杆搭成的立体框架，认得出是立方体；实心方块、平面图案，或认不出立方体不满足。不看各零件是否完整。', J, key='frame')
ev('2.1', '能看到各部分朝上、朝左、朝右的三种面', '从斜上方看立方体的一个角：杆子朝上、朝左、朝右的三种面都能看到。从下往上看（看到底面）、正对一个面，或只画出一两种面不满足。', J)
ev('2.2+2.1', '正六边形', '框架的外轮廓是正六边形，六条边大致一样长；明显压扁、拉长或不是六边形不满足。断口处的小缺口不算。', PJ)
ev('2.2', '一个角朝正上方，一个角朝正下方，左右两条边竖直', '六边形的一个角朝正上方、一个角朝正下方，左右两条边竖直；上下是平边，或整体歪斜不满足。', PJ)
ev('2.3', '没有近大远小', '没有近大远小：同一方向的棱互相平行，各处的杆子不因远近变粗变细；能看出向远处收拢不满足。', PJ)
ev('2.4', '六条沿六边形的六条边', '六边形的六条边上都有一条方杆；缺少某一条不满足。杆子中间断开不算缺。', J, members=RIM, key='rim')
ev('2.4', '六条从中心分别通到六个角', '从中心到六个角各有一条方杆；缺少某一条，或没有通到角上不满足。杆子中间断开、被前面的零件挡住一段都不算缺。', J, members=SPOKE, key='spokes')
ev('2.8', '六块大小相同的空当，均匀围在中心四周，透出背景的黄绿色', '外圈和中心的杆子之间有六块空当，能看到背景色；空当被面片填住，或被杆子完全挤没不满足。', PJ, members=['左上', '右上', '左', '右', '左下', '右下'])

req('SR-03', '方杆的粗细与画法', 'bars')
ev('2.5', '截面为正方形', '方杆的截面是正方形，杆子相邻两个面看上去一样宽；扁板、圆管或三角形的杆子不满足。', J)
ev('2.5', '粗细全部相同', '所有方杆粗细相同；有的明显更粗或更细不满足。', PJ)
ev('2.5', '竖杆在画面上的宽度约为框架总宽的六分之一', '竖杆在画面上的宽度（左右两个面合起来）约为框架总宽的六分之一；明显细成线条，或粗到几乎没有空当不满足。', PJ)
ev('2.5', '棱角分明，没有圆角', '方杆的棱和角都是尖的，没有圆角。', J, 'zoom')
ev('2.7', '描边', '面与面之间、零件边缘没有另加的描边或轮廓线；放大后才看得出的极细接缝不扣分。', J, 'zoom')
ev('2.7+1.2', '阴影', '没有任何投影和阴影：背景上没有框架的影子，零件之间也没有互相投下的影子。三种面的深浅不同不算阴影。', J, 'zoom')

req('SR-04', '配色', 'colors')
ev('2.6', '朝右的面最亮，为番茄红', '朝右的面（朝画面右下方的侧面）为明亮的番茄红；粉色、橙黄、暗红或其他色系不满足。只看这一种面。', PJ)
ev('2.6', '朝上的面居中，为砖红色', '朝上的面为砖红色；明亮的番茄红、深褐或其他色系不满足。只看这一种面。', PJ)
ev('2.6', '朝左的面最暗，为深红褐色', '朝左的面（朝画面左下方的侧面）为深红褐色；砖红、番茄红、黑色、灰色或其他色系不满足。只看这一种面。', PJ)
ev('2.6', '七个零件都遵守这一规律', '朝向相同的面在各个零件上颜色相同；个别零件的同向面用了另一种深浅不满足。只看零件之间是否一致，颜色本身由前三条判。', PJ)
ev('2.7', '每个面都是均匀的纯色，没有渐变', '每个面是均匀的一种颜色，没有渐变和高光。', PJ, members=['朝右的面', '朝上的面', '朝左的面'])

req('SR-05', '断口', 'gaps', 'relation')
ev('3.1+2.4', '十二处，每条方杆的正中各一处', '十二条方杆每条都断成两段；某条没有断开、连成一整根不满足。', J, 'zoom', members=E12, key='gaps')
ev('3.1+2.4', '正中', '断口在整条方杆的正中（外圈的杆从一个角到另一个角，通向中心的杆从中心到角）；明显偏向一端不满足。杆子一头被前面的零件挡住、露出的两段长短不同不算。', PJ, members=E12)
ev('3.1', '断口两边的杆端仍在同一条直线上', '断口两边的两段对齐在同一条直线上；错开或歪斜不满足。', J, 'zoom', members=E12)
ev('3.2+3.5', '约为方杆粗细的五分之二', '断口很窄，约为方杆粗细的五分之二；宽到两段完全分开、中间露出贯通的背景，或窄到只剩一条细线不满足。断口两侧各露出一个小三角形的背景是正常的，不算贯通。', PJ, 'zoom', members=E12)
ev('3.2', '十二处相同', '各处断口的宽度大致相同；有的明显更宽或更窄不满足。', PJ)
ev('3.3', '断面平整，与方杆垂直', '杆端是平整的方形断面，与杆子垂直；斜切、尖头或参差的断面不满足。', J, 'zoom', members=E12)
ev('3.3', '竖杆看到下段朝上的端面', '竖杆的断口处能看到下段朝上的端面；看不到端面，或看到的是上段的底面不满足。', J, 'zoom', members=V4)
ev('3.3', '左下到右上方向的杆看到右上段朝左的端面', '左下到右上方向的杆，断口处能看到右上段朝左的端面；看不到端面，或看到的是另一段的端面不满足。', J, 'zoom', members=A4)
ev('3.3', '左上到右下方向的杆看到左上段朝右的端面', '左上到右下方向的杆，断口处能看到左上段朝右的端面；看不到端面，或看到的是另一段的端面不满足。', J, 'zoom', members=D4)
ev('3.4+3.6', '竖杆是上段压住下段', '竖杆的断口处，上段在前，盖住下段端面的一部分；下段盖住上段，或两段互不遮挡不满足。', J, 'zoom', members=V4)
ev('3.4+3.6', '左下到右上方向的杆是左下段压住右上段', '左下到右上方向的杆，断口处左下段在前，盖住右上段端面的一部分；右上段盖住左下段，或两段互不遮挡不满足。', J, 'zoom', members=A4)
ev('3.4+3.6', '左上到右下方向的杆是右下段压住左上段', '左上到右下方向的杆，断口处右下段在前，盖住左上段端面的一部分；左上段盖住右下段，或两段互不遮挡不满足。', J, 'zoom', members=D4)

# ================================================================ M3 corners
req('SR-06', '外圈的六个转角件', 'corners')
ev('4.2+4.1', '每个都由三根互相垂直的短杆在角上相接，连成一体，相接处没有缝', '六个角上的零件各由三根短杆在角上接成一体，接头处没有缝，也没有错位；某个角上的短杆互相脱开或对不上不满足。', J, 'zoom', members=C6, key='corners')
ev('4.3', '前两根朝上的面连成尖角朝上的“∧”形', '正上方的转角件：左右两根短杆朝上的面连成一个尖角朝上的“∧”形。', J, 'zoom', target='corner.top')
ev('4.3', '朝向框架内部的侧面在正中相接', '正上方的转角件：“∧”形下面能看到两根短杆朝向框架内部的侧面，它们在正中相接；看不到这两个侧面不满足。', J, 'zoom', target='corner.top')
ev('4.3', '向下的短杆从这两根下面露出来，上端被它们挡住', '正上方的转角件：向下的短杆在左右两根的后面，上端被它们挡住；画在它们前面不满足。', J, 'zoom', target='corner.top')
ev('4.3', '能看到左侧的深红褐色面和右侧的番茄红面', '正上方的转角件：向下的短杆能看到左右两个侧面；只有一个面、像一块平板不满足。颜色由配色各条判。', J, 'zoom', target='corner.top')
ev('4.4', '向上的短杆在最前面', '正下方的转角件：向上的短杆在最前面，左右两根短杆靠近它的一端被它挡住；竖杆在后面不满足。', J, 'zoom', target='corner.bottom')
ev('4.4', '它左侧的面与左上短杆朝左的面连成一片深红褐色，右侧的面与右上短杆朝右的面连成一片番茄红', '正下方的转角件：竖杆的侧面与同一侧短杆的侧面连成一片，左右各一片，在正中的竖棱相接。', J, 'zoom', target='corner.bottom', members=['左侧', '右侧'])
ev('4.4', '左上和右上两根短杆朝上的面分在竖杆两边', '正下方的转角件：左右两根短杆都能看到朝上的面，分在竖杆两边。', J, 'zoom', target='corner.bottom', members=['左边的短杆', '右边的短杆'])
ev('4.5+4.7', '右上和右下两根朝上的面连成尖角朝左的“<”形', '左上方和右上方的转角件：沿上边的短杆与伸向中心的短杆，朝上的面连成一个尖角朝框架外侧的“V”形（左边的像“<”，右边的像“>”）。', J, 'zoom', target='corner.upper_sides', members=['左上', '右上'])
ev('4.5+4.7', '右下短杆和向下短杆朝左的面连成一片深红褐色', '左上方和右上方的转角件：伸向中心的短杆与向下的短杆，朝框架外侧的侧面连成一片。', J, 'zoom', target='corner.upper_sides', members=['左上', '右上'])
ev('4.5+4.7', '右上短杆和向下短杆朝右的面为番茄红，在框架内侧露出一部分', '左上方和右上方的转角件：沿上边的短杆和向下的短杆，在框架内侧都能看到一部分侧面；内侧没有厚度不满足。', J, 'zoom', target='corner.upper_sides', members=['左上', '右上'])
ev('4.6+4.7', '向上短杆和右下短杆朝左的面连成一片“L”形的深红褐色', '左下方和右下方的转角件：向上的短杆与沿下边的短杆，朝框架外侧的侧面连成一片“L”形（右边的左右相反）。', J, 'zoom', target='corner.lower_sides', members=['左下', '右下'])
ev('4.6+4.7', '向上短杆朝右的面为番茄红；右下短杆露出朝上的面', '左下方和右下方的转角件：在“L”形的内侧，能看到向上短杆朝内的侧面和沿下边短杆朝上的面；内侧没有厚度不满足。', J, 'zoom', target='corner.lower_sides', members=['左下', '右下'])
ev('4.6+4.7', '右上短杆在它们后面，露出朝上的面和朝右的面，靠近转角的一端被挡住', '左下方和右下方的转角件：伸向中心的短杆在另外两根的后面，靠近转角的一端被挡住；画在它们前面不满足。', J, 'zoom', target='corner.lower_sides', members=['左下', '右下'])

# ================================================================ M4 center
req('SR-07', '中心的十字件', 'center')
ev('5.2+5.1+5.3', '六根短杆在中心相接，连成一体', '框架正中只有一个零件，六根短杆在中心接成一体，像立体的十字；画成一前一后两个分开的角、六根没有接在一起，或接头处有缝不满足。', J, 'zoom', key='center')
ev('5.4', '三根的棱在框架正中的一点相接', '伸向正上、左下、右下的三根短杆，它们的棱在框架正中的一点相接；棱没有汇到一点不满足。', J, 'zoom')
ev('5.5+5.4', '靠近中心的一端被前面的三根挡住', '伸向左上、右上、正下的三根短杆在后面，靠近中心的一端被前面三根挡住；画在前面三根之上不满足。', J, 'zoom', members=['左上', '右上', '正下'])
ev('5.4+5.5', '向上的短杆能看到左侧的深红褐色面、右侧的番茄红面', '中心向上和向下的两根短杆，都能看到朝左和朝右的两个侧面；只有一个面不满足。颜色由配色各条判。', J, 'zoom', members=['正上', '正下'])
ev('5.4+5.5', '左下的短杆能看到朝上的面和朝右的面', '中心伸向左下和右上的两根短杆，都能看到朝上的面和朝右的面；只有一个面不满足。颜色由配色各条判。', J, 'zoom', members=['左下', '右上'])
ev('5.4+5.5', '右下的短杆能看到朝上的面和朝左的面', '中心伸向右下和左上的两根短杆，都能看到朝上的面和朝左的面；只有一个面不满足。颜色由配色各条判。', J, 'zoom', members=['右下', '左上'])

# ================================================================ assemble
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {'F' + b.split('. ', 1)[0]: b for b in final[FR].split('\n\n')}
assert list(S) == [f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']]
for r in R:
    for e in r['mandatory_evidence']:
        para, quote, basis = S[f"{r['id']}.{e['id']}"]
        assert quote in PARA[para], (r['id'], e['id'], quote)
        e['input_full_refs'] = e['source_refs']
        e['source_refs'], e['source_quote'] = [para], quote
        e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}
used = {x for e in EV.values() for x in e['input_full_refs']}
assert not set(ITEMS) - used, sorted(set(ITEMS) - used)


def ids(*rids, skip=()):
    return [k for k in EV if k.split('.')[0] in rids and k not in skip]


def pre(up, down, when):
    assert all(k in EV for k in [up, *down]) and up not in down
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'wide', 'downstream': down, 'when': when}

ALL = ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07']
prerequisites = [
    pre(KEYS['frame'], ids(*ALL, skip=[KEYS['frame']]), '确认页面上没有立体框架'),
    pre(KEYS['rim'], ids('SR-05', 'SR-06'), '确认外圈缺少某一条方杆时，只阻断与该杆有关的成员'),
    pre(KEYS['spokes'], ids('SR-05', 'SR-06', 'SR-07'), '确认缺少某一条通向中心的方杆时，只阻断与该杆有关的成员'),
    pre(KEYS['gaps'], ids('SR-05', skip=[KEYS['gaps']]), '确认某条方杆没有断开时，只阻断该处断口的成员'),
    pre(KEYS['center'], ids('SR-07', skip=[KEYS['center']]), '确认中心没有接成一体，而且因此无法判断棱、遮挡或侧面'),
]
MODULES = [
    {'id': 'M1', 'name': '页面整体', 'cap': 1.0, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '框架整体与断口', 'cap': 4.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05']},
    {'id': 'M3', 'name': '六个转角件', 'cap': 3.0, 'requirements': ['SR-06']},
    {'id': 'M4', 'name': '中心十字件', 'cap': 2.0, 'requirements': ['SR-07']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-260',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '冻结并做到 GT 自检',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。评测做到 GT 自检停。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“按清单改”），来源改为最终 input.json 的段落（F1–F8）。'},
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
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'narrow': {'width': 768, 'height': 1024},
                      'note': '除框架大小不变、不能滚动两条外，都在 1280×900 的整页截图上判。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '断口、转角件、中心十字件，给 Judge 附框架的 3 倍放大截图。',
        'resources': 'JS 开启；允许外部字体。',
    },
    'measure_policy': {
        'left_right': '框架没有正反面之分，上下左右都指画面方向；“朝左的面”指朝向画面左下方的侧面，“朝右的面”指朝向画面右下方的侧面。',
        'approximate': '“约”和比例按清楚可辨的差别判，看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色和滚动由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '取值相同的要求作用在多条杆、多处断口、多个转角件或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'antialias': '放大后才看得出的极细接缝和锯齿是渲染造成的，不扣分。',
        'attached_text': 'Judge 只看得到 check 和范围说明，所以豁免都写在 check 里，不用 note。',
        'runtime_status': 'Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage.',
    },
    'quality_gate': [
        {'id': 'G1', 'description': 'HTML 能形成可评测的 DOM；仅解析器或环境失败不算模型致命失败。', 'source': 'project_output_contract'},
        {'id': 'G2', 'description': '按通用 v2 允许 JS；不因含脚本或事件属性判违规。', 'source': 'project_output_contract'},
        {'id': 'G3', 'description': '允许外部字体、字体样式表、图片和普通链接；资源可用性单独检查。', 'source': 'project_output_contract'},
        {'id': 'G4', 'description': '单个完整 HTML；页面 CSS 内嵌在 head/style 或元素 style 属性；JS 内嵌，不依赖外部脚本文件。', 'source': 'project_output_contract'},
        {'id': 'G5', 'description': 'input.forbidden 为空；不另造案例禁令。', 'source': 'input.forbidden'},
    ],
    'static_requirements': R,
    'dynamic_requirements': [],
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。motion_constraints 为空，没有动态条件。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个同类对象或视口上时合为一条，只判一次、定一档；成员见各条 members。取值不同的分开设条件。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、方向、角度、前后顺序分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件，清单见 review.md。',
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“通过，按建议分值”），在任何模型输出生成前设定。每个模块由 input_full 的完整小节组成：M1＝第 1 节，M2＝第 2、3 节，M3＝第 4 节，M4＝第 5 节。',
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
            '缺杆': '十二条方杆有没有只由 SR-02.C6、C7 判；转角件和中心件只判接头、可见的面和前后关系。',
            '颜色': '三种面的颜色只由 SR-04.C1–C3 各判各的，颜色都对时明暗顺序自然成立，不另判；零件之间是否一致由 C4 判，是否均匀由 C5 判；SR-05 至 SR-07 只判面看不看得到。',
            '断口': '断没断由 SR-05.C1 判，宽窄由 C4 判，看到哪一段的端面由 C7–C9 判，谁压住谁由 C10–C12 判。',
            '投影和阴影': '只由 SR-03.C6 判；其他多余内容只由 SR-01.C3 判。',
            '接头': '转角件的接头由 SR-06.C1 判，中心的接头由 SR-07.C1 判；其余各条只判面的形状和前后关系。',
                },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is cited by at least one rule',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['GT self-test', 'Judge run', 'API calls']},
    'evidence_count': {'static': len(EV), 'dynamic': 0, 'total': len(EV)},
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
print('evidence', len(EV), 'merged', sum('members' in e for e in EV.values()), {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for r in R:
    print(r['id'], len(r['mandatory_evidence']), end='; ')
print()
