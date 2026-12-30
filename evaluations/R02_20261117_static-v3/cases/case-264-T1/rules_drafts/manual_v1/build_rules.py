"""Build eval_rules.json and the listing part of review.md for case-264.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F9 and M1, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-264-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

from final_sources import S

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
FINAL = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
assert inp[MC] and not inp['forbidden']
ITEMS = {}
for field, prefix in ((FR, ''), (MC, 'M')):
    for line in inp[field].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m:
            ITEMS[prefix + m[1]] = m[2]
HEADINGS = {'1.4', '5.4', '5.5', '5.6'}  # directions note and section titles, nothing to judge

ALL = ['1280×900', '1920×1080', '500×800']
VP = {
    'wide': ('1280×900 默认状态截图。', ['wide']),
    'zoom': ('1280×900 默认状态截图；给 Judge 附相关部位的 3 倍放大截图。', ['wide']),
    'narrow': ('500×800 默认状态截图。', ['narrow']),
    'all': ('1280×900、1920×1080、500×800 三个视口的默认状态截图。', ['wide', 'xwide', 'narrow']),
    'time': ('1280×900；页面加载后指针停在页面外，间隔 2 秒连续截图。', ['wide']),
    'act': ('1280×900；指针依次移到页面四角、纸层和品牌文字上，再各点击一次，与默认状态的截图对比。', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [FR if dim == 'static' else MC], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, members=None, note=None, key=None):
    """ref: input_full item numbers joined by + (M… = motion_constraints); quote: literal text inside the first item."""
    r = R[-1]
    refs = ref.split('+')
    assert all(x in ITEMS for x in refs) and quote in ITEMS[refs[0]], (r['id'], ref, quote)
    when, samples = VP[vp]
    target = target or r['target']
    e = {'id': f"C{len(r['mandatory_evidence']) + 1}", 'mandatory': True, 'source': 'input', 'source_fields': r['source_fields'],
         'source_refs': refs, 'source_quote': quote, 'target': target, 'applies_when': when,
         'check': check + (MERGE if members else ''), 'kind': 'dom_interaction' if r['dimension'] == 'dynamic' else KIND[decider],
         'decider': decider, 'viewport': samples[0], 'state': 'default', 'required_objects': [target], 'sample_viewports': samples}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ M1 page and deep floor
req('SR-01', '页面整体', 'page', 'region')
ev('1.3', '纸铺满整个页面', '纸层铺满整个页面，四边都没有露出白边或另外的背景；纸层缩成页面中间的一块、四周留空不满足。', PJ, 'all', members=ALL)
ev('1.3', '不出现滚动条', '页面正好一屏，不出现滚动条，也滚不动。', P, 'all', members=ALL)
ev('1.1', '没有导航、按钮和其他文字', '除纸层、绿色底面和一组品牌文字外，没有明显多出来的内容，如导航、按钮、其他文字或图案。', PJ)

req('SR-02', '最深处的底面', 'floor', 'region')
ev('2.1+1.1', '在最内圈的洞里露出', '最内圈的洞里露出一块底面，与周围的纸分得开；洞里和周围的纸连成一片、看不出有底面不满足。', PJ, key='floor')
ev('2.2', '中等明度的绿色', '底面是绿色；蓝色、黄色、灰色等其他色系不满足。只看色系，不看亮度。', PJ)
ev('2.2', '比紧挨着它的内圈几层纸明显更亮', '底面明显比紧挨着它的内圈几层纸亮；和它们一样暗，或更暗不满足。', PJ)
ev('2.2', '中等明度的绿色', '底面的亮度适中，不刺眼；接近白色或像荧光、强光一样很亮的绿色不满足。只判太亮，偏暗不在本条判。', PJ)

req('DR-01', '页面静止，没有交互', 'page', 'visual', 'dynamic')
ev('M1.2', '画面始终静止', '页面加载后间隔 2 秒的截图相同：纸层不漂移，没有任何动画。', P, 'time')
ev('M1.1+M1.2', '鼠标移动、悬停或点击都不会引起任何变化', '鼠标在页面上移动、点击之后，画面没有变化；纸层或文字跟着鼠标移动、倾斜不满足。', P, 'act', members=['移动', '点击'])

# ================================================================ M2 paper layers and shadows
req('SR-03', '纸层的数量、形状、位置和大小', 'papers')
ev('3.1+1.1', '看上去是一圈套一圈的环', '画面是多层中间镂空的纸，从里往外洞一层比一层大，看上去一圈套一圈；没有镂空的洞，或只有一两圈不满足。', PJ, key='papers')
ev('3.1', '八层', '一共八层纸，也就是能数出八条洞边，被页面边缘裁掉一部分的也算；多一层或少一层都不满足。', PJ)
ev('3.2', '接近椭圆', '洞的整体形状接近椭圆；方形、多边形、星形或波浪形不满足。', J)
ev('3.2', '不规则，像手工剪出来的', '洞边不规则，像手工剪出来的，左右、上下不完全对称；标准的正圆、椭圆或圆角矩形不满足。', J)
ev('3.2', '边线平滑，没有尖角', '洞边是平滑的曲线，没有尖角、折线或锯齿。', J)
ev('3.2', '不是同一个形状的简单放大', '各层洞的形状相近，但各有不同，不是同一个形状逐层放大；一眼看出是同一个形状放大的不满足。洞本来就是标准椭圆时，本条视为满足。', J)
ev('3.3', '大致都以页面中心为中心', '从里往外前六圈的洞大致都以页面中心为中心；整体明显偏向一边或一角不满足。最外面两圈不看。', PJ)
ev('3.4', '相邻两层洞边之间的距离大致均匀', '环的宽度大致均匀，允许各处略有宽窄；有的环特别宽、有的特别窄，或相邻洞边碰在一起不满足。', PJ)
ev('3.4', '约为页面宽度的 4% 到 7%', '环的宽度约为页面宽度的二十分之一；多数环不到四十分之一，或超过十分之一不满足。', PJ)
ev('3.5', '宽度约为页面宽度的四分之一多一点', '最内圈的洞宽约为页面宽度的四分之一多一点；不到五分之一，或超过五分之二不满足。', PJ)
ev('3.5', '高度约为页面高度的三分之一', '最内圈的洞高约为页面高度的三分之一；不到四分之一，或超过一半不满足。', PJ)
ev('3.6', '洞边完整地露在页面内', '从里往外第二到第五圈的洞边完整地露在页面内；有被页面边缘裁掉的不满足。', PJ, members=['第二圈', '第三圈', '第四圈', '第五圈'])
ev('3.7', '洞的上下边正好贴着页面的上下边，左右两侧离页面边缘还有一段距离', '第六圈的洞上下边贴着或几乎贴着页面的上下边，左右两侧仍完整地露在页面内；上下离页面边缘还很远，或左右也被裁掉不满足。', PJ)
ev('3.8+3.3', '第七圈的右侧刚好到页面右边缘', '第七圈的洞左侧露出从上到下的弧线，右侧到达或几乎贴着页面右边缘；右侧也明显留着一段不满足。整圈都露在页面里的由“上下都被裁掉”一条判，本条视为满足。', PJ)
ev('3.8+3.3', '第八圈的右侧大部分伸出页面，只在右上角和右下角露出弧线', '第八圈（最外圈）的洞左侧露出从上到下的弧线，右侧大部分在页面外，只在右上角和右下角露出一点；左右露出的一样多，或整圈都看不到不满足。整圈都露在页面里的由“上下都被裁掉”一条判，本条视为满足。', PJ)
ev('3.8', '上下都被页面边缘裁掉', '第七、第八圈的洞比页面还高，上下都被页面边缘裁掉；洞的上边或下边露在页面内，或整圈都露在页面里不满足。', PJ, members=['第七圈', '第八圈'])
ev('3.10', '洞也变成竖长的椭圆', '页面变成 500×800 时，洞跟着变成竖长形，高度大于宽度；仍是横向的椭圆，或保持正圆不满足。', PJ, 'narrow')

req('SR-04', '纸层的颜色', 'papers.color')
ev('3.9', '较鲜明的深绿色', '各层纸都是绿色系，最内层可以接近黑色；出现蓝、灰、黄等其他色系不满足。', PJ)
ev('3.9', '往里逐层变暗', '纸的颜色从外往里逐层变暗；所有层同一个颜色、顺序相反，或忽明忽暗不满足。', PJ)
ev('3.9', '最外层是较鲜明的深绿色', '最外层是看得出绿色的深绿；接近黑色，或颜色很浅、很亮不满足。只看深浅，不看色系。', PJ)
ev('3.9', '最内层接近黑色', '最内层的纸接近黑色；仍是明显的绿色不满足。所有层都是同一个颜色时，本条视为满足。', PJ)
ev('3.9', '均匀的纯色，没有纹理', '除阴影外，每层纸都是均匀的一种颜色，没有纸纹、图案或颗粒。', PJ)
ev('3.9', '描边', '洞边没有另加的描边或亮线。', J, 'zoom')

req('SR-05', '纸层的阴影', 'papers.shadow', 'relation')
ev('4.1', '每层纸都在它后面的一层上投下阴影，最内层的阴影落在最深处的底面上', '每层纸的洞边都有阴影，落在后面一层上，最内层的阴影落在绿色底面上；有的洞边没有阴影不满足。', PJ, members=['第一圈（最内圈）', '第二圈', '第三圈', '第四圈', '第五圈', '第六圈', '第七圈', '第八圈'], key='shadow')
ev('4.1+1.2', '阴影紧贴洞边，落在洞的里侧', '阴影落在洞的里侧，看上去外圈的纸压在内圈的纸上面，越往中间越深；阴影落在洞的外侧，看上去像一块块圆片往上堆不满足。', J)
ev('4.2', '黑色', '阴影是黑色或很暗的深色；彩色的光晕或发亮的边不满足。', PJ)
ev('4.2', '边缘柔和，离洞边越远越淡', '阴影边缘柔和，离洞边越远越淡；边缘清晰的一条硬边不满足。', J)
ev('4.3', '洞的上边下方的阴影最深最宽', '阴影整体向下偏：洞的上边下方的阴影明显比洞的下边处深而且宽；四周一样，或下边比上边更深不满足。', PJ)

# ================================================================ M3 brand text
req('SR-06', '品牌文字的组成、排布和共同样式', 'brand')
ev('5.1+1.1', '拼图图标和品牌名', '页面中间有一个拼图图标、一个品牌名和一行标语；缺少任何一个不满足。样子和文字对错由后面的条件判。', PJ, members=['拼图图标', '品牌名', '标语'], key='brand')
ev('5.1', '上面一行是拼图图标和品牌名，图标在左，品牌名在右；下面一行是标语', '上面一行是图标和品牌名，标语单独在它们下面一行；分行不对，或标语在上面不满足。', P)
ev('5.1', '图标在左，品牌名在右', '图标在品牌名的左边。', P)
ev('5.1', '都水平居中', '两行在页面中都水平居中。上面一行按图标加品牌名的总宽算。', P, 'all', members=ALL)
ev('5.2', '整组位于页面正中', '两行合起来在页面中上下居中，没有明显偏上或偏下。', P, 'all', members=ALL)
ev('5.2+1.2', '不被任何一层纸挡住', '品牌文字在所有纸层的前面，完整露出；有一部分被纸盖住不满足。', PJ)
ev('5.3+5.5.3+5.2', '总宽约为页面宽度的一半', '上面一行很大，总宽约为页面宽度的一半；不到三分之一，或超过三分之二不满足。', P)
ev('5.4.4+5.6.5', '均匀的亮柠檬黄，偏绿', '图标和标语都是亮柠檬黄，可以略偏绿；橙黄、纯绿、白色或暗黄不满足。', PJ, members=['拼图图标', '标语'])
ev('5.5.2+5.6.2', '无衬线的粗体字', '品牌名和标语都是无衬线字体；衬线体、手写体不满足。不判具体是哪种字体。', J, members=['品牌名', '标语'])
ev('5.7', '有一层柔和的黑色阴影，向下偏', '品牌文字有柔和的黑色阴影，看起来浮在前面：品牌名周围和下方的绿色底面被柔和地压暗。完全没有阴影，或是硬边、彩色的阴影不满足。只看绿色底面上的部分，落在近黑的纸上看不清的不算缺。', J, 'zoom')
ev('5.8', '页面变窄时文字随之缩小', '500×800 下品牌文字跟着缩小，两行都完整地在页面内；大小不变而超出页面不满足。', P, 'narrow')
ev('5.8', '两行仍各占一行，不折行', '500×800 下图标和品牌名仍在同一行，标语仍是一行，都不折行。', P, 'narrow', members=['图标和品牌名', '标语'])

req('SR-07', '拼图图标', 'brand.icon')
ev('5.4.1', '主体是方形', '图标是一块拼图片，主体是方形；圆形或其他不像拼图的图案不满足。', J)
ev('5.4.1', '上、左、下三边各有一个向外凸出的圆头', '主体的上、左、下三边各有一个向外凸出的圆头。', J, 'zoom', members=['上边', '左边', '下边'])
ev('5.4.1', '右边有一个向内凹的圆形缺口', '主体的右边有一个向内凹的圆形缺口；没有缺口，或右边也是凸出的圆头不满足。', J, 'zoom')
ev('5.4.4+5.4.1', '均匀的亮柠檬黄', '图标内部是均匀的一种颜色，没有图案或渐变。', PJ, 'zoom')
ev('5.4.1', '没有描边', '图标是实心的，没有另加的描边；只画出轮廓线不满足。', J, 'zoom')
ev('5.4.2', '高度与品牌名的大写字母 E 差不多', '图标连同圆头的高度与大写字母 E 差不多；明显矮一大截，或高一大截不满足。', P)
ev('5.4.3', '与品牌名上下居中对齐', '图标与品牌名上下居中对齐，没有明显偏高或偏低。', P)
ev('5.4.3', '约半个图标宽的空隙', '图标与品牌名之间的空隙约为半个图标宽；紧贴在一起，或超过一个图标宽不满足。', P)

req('SR-08', '品牌名', 'brand.name')
ev('5.5.1', '“Enrichr”，首字母大写，其余小写', '文字为“Enrichr”，拼写和大小写都一致。', P)
ev('5.5.2', '笔画粗而均匀', '品牌名是粗体；常规或更细的字重不满足。', PJ)
ev('5.5.2', '字母排得较紧', '品牌名的字母排得较紧，没有刻意拉开间距。', PJ)
ev('5.5.4', '顶部是米白色', '品牌名顶部是接近白色的米白；其他颜色不满足。', PJ, 'zoom')
ev('5.5.4', '往下过渡到灰绿色', '品牌名从上往下逐渐变成灰绿色；上下一个颜色、横向渐变，或变成别的颜色不满足。', PJ, 'zoom')

req('SR-09', '标语', 'brand.tag')
ev('5.6.1', '“BUILT IN LAYERS”，全部大写', '文字显示为“BUILT IN LAYERS”，拼写一致，全部大写。', P)
ev('5.6.2', '字形又高又窄', '标语的字形又高又窄；普通宽度或偏宽的字体不满足。', J)
ev('5.6.2', '字母之间拉开明显的间距', '标语的字母之间拉开了看得出来的间距；字母紧挨着不满足。', PJ)
ev('5.6.3', '字母高度约为品牌名大写字母的一半', '标语的字母高度约为品牌名大写字母的一半；不到三分之一，或超过四分之三不满足。', P)
ev('5.6.4', '间隔小于标语自身的字高', '标语紧跟在品牌名下方，间隔小于标语的字高；两者相碰，或间隔超过标语的字高不满足。', P)

# ================================================================ assemble
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {p + b.split('. ', 1)[0]: (f, b) for f, p in ((FR, 'F'), (MC, 'M')) for b in final[f].split('\n\n')}
assert list(S) == [f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']]
for r in R:
    for e in r['mandatory_evidence']:
        ref, quote, basis = S[f"{r['id']}.{e['id']}"]
        paras = ref.split('+')
        assert all(any(q in PARA[x][1] for x in paras) for q in quote.split('；')), (r['id'], e['id'], quote)
        assert {PARA[x][0] for x in paras} == set(e['source_fields'])
        e['input_full_refs'] = e['source_refs']
        e['source_refs'], e['source_quote'] = paras, quote
        e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}
used = {x for e in EV.values() for x in e['input_full_refs']}
assert set(ITEMS) - used == HEADINGS, sorted(set(ITEMS) - used)


def ids(*rids, skip=()):
    return [k for k in EV if k.split('.')[0] in rids and k not in skip]


def pre(up, down, when):
    assert all(k in EV for k in [up, *down]) and up not in down
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'wide', 'downstream': down, 'when': when}


prerequisites = [
    pre(KEYS['papers'], ids('SR-03', 'SR-04', 'SR-05', 'SR-02', skip=[KEYS['papers']]), '确认没有镂空的纸层，或只有一两圈时，只阻断因此无法判断的条件和成员'),
    pre(KEYS['floor'], ['SR-02.C2', 'SR-02.C3', 'SR-02.C4'], '确认洞里没有底面'),
    pre(KEYS['shadow'], ['SR-05.C2', 'SR-05.C3', 'SR-05.C4', 'SR-05.C5'], '确认所有洞边都没有阴影；只缺一部分时，看有阴影的洞边'),
    pre(KEYS['brand'], ids('SR-06', 'SR-07', 'SR-08', 'SR-09', skip=[KEYS['brand']]), '确认缺少图标、品牌名或标语时，只阻断与它有关的条件和成员'),
]
MODULES = [
    {'id': 'M1', 'name': '页面整体和底面', 'cap': 0.5, 'requirements': ['SR-01', 'SR-02', 'DR-01']},
    {'id': 'M2', 'name': '纸层和阴影', 'cap': 6.5, 'requirements': ['SR-03', 'SR-04', 'SR-05']},
    {'id': 'M3', 'name': '品牌文字', 'cap': 3.0, 'requirements': ['SR-06', 'SR-07', 'SR-08', 'SR-09']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-264',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '截图没问题，冻结',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 看过本地截图后确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“都按清单改”），来源改为最终 input.json 的段落（F1–F9、M1）。'},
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
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 500, 'height': 800},
                      'note': '铺满、居中、不滚动和窄屏缩放用到其他视口；其余都在 1280×900 的截图上判。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '洞边的一段、拼图图标、品牌名和标语，给 Judge 附 3 倍放大截图。',
        'resources': 'JS 开启；允许外部字体。',
    },
    'measure_policy': {
        'left_right': '左右、上下都指页面方向。洞的圈数从里往外数，最内圈为第一圈。',
        'approximate': '“约”和比例按清楚可辨的差别判，看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色和滚动由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '取值相同的要求作用在多个纸层、部位、文字或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'paper_color': '纸的颜色取阴影以外的部分；阴影只由 SR-05 判。',
        'font': '只判无衬线、粗细和宽窄，不判具体字体。洞和图标用哪种画法都可以，只看画出来的样子。',
        'runtime_status': 'Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage.',
    },
    'quality_gate': [
        {'id': 'G1', 'description': 'HTML 能形成可评测的 DOM；仅解析器或环境失败不算模型致命失败。', 'source': 'project_output_contract'},
        {'id': 'G2', 'description': '按通用 v2 允许 JS；不因含脚本或事件属性判违规。', 'source': 'project_output_contract'},
        {'id': 'G3', 'description': '允许外部字体、字体样式表、图片和普通链接；资源可用性单独检查。', 'source': 'project_output_contract'},
        {'id': 'G4', 'description': '单个完整 HTML；页面 CSS 内嵌在 head/style 或元素 style 属性；JS 内嵌，不依赖外部脚本文件。', 'source': 'project_output_contract'},
        {'id': 'G5', 'description': 'input.forbidden 为空；不另造案例禁令。', 'source': 'input.forbidden'},
    ],
    'static_requirements': [r for r in R if r['dimension'] == 'static'],
    'dynamic_requirements': [r for r in R if r['dimension'] == 'dynamic'],
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。静止和无交互两条照常计入页面整体和底面。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个同类对象或视口上时合为一条，只判一次、定一档；成员见各条 members。取值不同的分开设条件。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、方向分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件，清单见 review.md。',
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“通过，上限按建议”），在任何模型输出生成前设定。模块由 input_full 的完整小节组成：第 1、2 节和静止要求归 M1，第 3、4 节归 M2，第 5 节归 M3。',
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
            '底面的明暗': '太暗由 SR-02.C3 判，太亮由 SR-02.C4 判，色系由 SR-02.C2 判。',
            '标准椭圆': '洞是标准椭圆由 SR-03.C4 判；SR-03.C6 只看各层是否为同一形状放大。',
            '外面两圈画小了': '整圈都露在页面里时只由 SR-03.C16 判，SR-03.C14、C15 视为满足。',
            '洞的偏移': '前六圈是否居中由 SR-03.C7 判；最外两圈偏右由 SR-03.C14、C15 判。',
            '前后次序': '只由阴影落在洞的里侧还是外侧看出来，由 SR-05.C2 判，不在纸层里另设条件。',
            '多余元素': '只由 SR-01.C3 判。',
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
    'evidence_count': {'static': sum(k.startswith('SR') for k in EV), 'dynamic': sum(k.startswith('DR') for k in EV), 'total': len(EV)},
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
