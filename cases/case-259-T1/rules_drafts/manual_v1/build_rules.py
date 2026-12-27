"""Build eval_rules.json and the listing part of review.md for case-259.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F10, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-259-T1/rules_drafts/manual_v1/build_rules.py"""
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
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m:
        ITEMS[m[1]] = m[2]
# headings such as “2.1 带子” carry no fact of their own
ITEMS = {k: v for k, v in ITEMS.items() if not any(o.startswith(k + '.') for o in ITEMS)}

VP = {
    'wide': ('1280×900 默认状态。', ['wide']),
    'zoom': ('1280×900 默认状态；给 Judge 附普通编织处、头顶、后颈和右下胸前的 4 倍放大截图。', ['wide']),
    'tall': ('500×800 默认状态。', ['narrow']),
    'all': ('1280×900、1920×1080、500×800 三个视口的默认状态。', ['wide', 'large', 'narrow']),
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
VP2, VP3 = ['1920×1080', '500×800'], ['1280×900', '1920×1080', '500×800']
HV = ['横带', '竖带']
req('SR-01', '页面整体：背景、铺满、滚动与缩放', 'page', 'region')
ev('1.1', '蓝紫色', '带子之间露出的背景为蓝紫色；纯蓝、紫红、灰色或其他色系不满足。', PJ, target='background')
ev('1.1', '没有渐变和纹理', '人像以外的背景是均匀的一种颜色，没有渐变和纹理。人像轮廓附近的柔和过渡不算。', PJ, target='background')
ev('1.2', '没有文字、按钮和其他元素', '页面上除编织面和人像外，没有明显多出来的内容，如标题、说明文字、按钮或另外的图案。', PJ)
ev('1.3+1.5', '编织面铺满整个页面', '编织面铺满整个页面，带子一直延伸到四边以外；四周留空，或长的一边两端露出没有编织的空白不满足。', PJ, 'all', members=VP3)
ev('1.4', '不出现滚动条', '页面没有滚动条，也不能滚动。', P, 'all', members=VP3)
ev('1.5', '随页面宽和高中较短的一边等比缩放', '页面尺寸变化时，编织面和人像一起按较短的一边等比缩放：与 1280×900 相比，1920×1080 下带子和人像都更大，500×800 下都更小，横竖比例不变。大小固定不变、被拉伸变形，或只有其中一样缩放不满足。', PJ, 'all', members=VP2)
ev('1.5', '人像保持在页面正中的位置', '页面尺寸变化后，人像仍在页面正中的位置；跑到一边或一角不满足。1280×900 下的位置由 SR-04 判。', PJ, 'all', members=VP2, key='centered')

# ================================================================ M2 weave
req('SR-02', '横竖两组带子', 'strands')
ev('2.1.1+1.2', '横带和竖带两组，各自等间距平行排列', '页面上有横竖两组带子，每组都由许多根平行的带子组成；只有一组，或只画了方格线、看不出是有宽度的带子不满足。', PJ, key='weave')
ev('2.1.1', '各自等间距平行排列', '同一组里相邻带子的间距相同；疏密不均不满足。', PJ, members=HV)
ev('2.1.1+2.3', '横带的间距与竖带的间距相等', '横带的间距和竖带的间距大致相等，围成的空格接近正方形；空格明显是扁长方形或竖长方形不满足。', PJ)
ev('2.1.1', '页面较短的一边上正好排三十根', '1280×900 下，从上到下约排三十根横带；明显稀得多或密得多不满足。竖带的数量由间距相等决定，不另判。', PJ)
ev('2.1.2', '所有带子一样粗', '所有带子粗细相同；横带和竖带明显不一样粗，或有的带子特别粗、特别细不满足。', PJ)
ev('2.1.2+2.3', '粗细约为间距的三分之一', '空格的边长约为带宽的两倍；带子细得像一条线，或宽到几乎没有空格不满足。', PJ, 'zoom')
ev('2.1.3+2.3', '带子不是笔直的，沿长度方向有轻微的波浪起伏', '带子沿长度方向有波浪起伏，边缘是弯的；完全笔直不满足。', J, 'zoom', members=HV, key='wave')
ev('2.1.3', '幅度很小', '波浪的起伏很小，带子看上去仍基本是直的；弯成明显的蛇形或大波浪不满足。', PJ, 'zoom', members=HV)
ev('2.1.3', '每经过两个交叉点起伏一次', '起伏的节奏跟着交叉点走：每经过两个交叉点起伏一次；一个起伏跨过很多格，或一格里弯好几次不满足。', J, 'zoom', members=HV)
ev('2.1.3', '同一组带子的起伏一致，彼此平行', '同一组里各根带子的起伏方向一致，彼此平行；相邻带子一根向左弯、一根向右弯，间距忽宽忽窄不满足。', J, 'zoom', members=HV)
ev('2.1.4', '横带和竖带的配色相同，都是带粉调的浅色', '带子整体为带粉调的浅色；纯白、灰色、米黄、鲜艳的粉红或其他色系不满足。', PJ, 'zoom', members=HV)
ev('2.1.4', '沿长度方向渐变', '带子的颜色沿长度方向柔和地深浅变化；整根是一种颜色，或深浅之间是硬边不满足。', PJ, 'zoom', members=HV, key='grad')
ev('2.1.4', '压在上面的交叉点处最亮，接近白色', '带子在压在上面的交叉点处最亮，接近白色；最亮处在别的位置，或明显不够亮不满足。', PJ, 'zoom', members=HV)
ev('2.1.4', '到被压住的交叉点旁最深，为浅粉紫色', '带子在快要钻到另一根带子下面的地方最深，为浅粉紫色；最深处在别的位置，或深成黑色、深紫色不满足。', PJ, 'zoom', members=HV)
ev('2.1.5', '每根带子的两条边都有黑色细线', '每根带子的两条长边都有黑色描边；没有描边、只有一边有，或描边是别的颜色不满足。', PJ, 'zoom', members=HV, key='outline')
ev('2.1.5', '约为带宽的十分之一', '黑色描边是细线；明显粗重，或细得看不清不满足。', PJ, 'zoom')

req('SR-03', '带子的交叉（只看人像轮廓断口以外的交叉点）', 'crossings', 'relation')
ev('2.2.1', '一上一下交替地压过和穿过另一组带子', '沿着任意一根带子看，它一上一下交替地压过和穿过另一组带子；某组带子始终在上面，或连续压过两根以上不满足。', J, 'zoom', members=HV, key='alt')
ev('2.2.1', '相邻的两根带子上下正好相反', '相邻的两根平行带子，在同一根交叉带上一根在上、一根在下，横带在上和竖带在上的交叉点像棋盘格一样交错；相邻带子同上同下，排成整行或整列不满足。', J, 'zoom')
ev('2.2.2', '上面的带子完整可见，它的两条黑边连续', '交叉点处，上面的带子完整，两条黑边连续穿过，没有被下面带子的线条截断或画花。', J, 'zoom')
ev('2.2.2', '下面的带子连同黑边被完全挡住', '交叉点处，下面的带子和它的黑边被上面的带子完全挡住；带子半透明、透出下面的颜色或线条不满足。', J, 'zoom')
ev('2.2.2', '在上面带子的两侧接着露出来', '下面的带子从上面带子的两侧接着露出来，两头对得上，紧贴上面带子的边；两头错位，或在交叉点前就断开、留出缝隙不满足。', J, 'zoom')
ev('2.2.2', '带子之间没有投影', '带子之间没有投影，上面的带子没有在下面的带子或背景上落下阴影。', J, 'zoom')

# ================================================================ M3 portrait
req('SR-04', '人像整体：形式、位置与大小', 'portrait')
ev('3.1.1+1.2', '一个人的头和肩的侧面剪影', '编织面里能看出一个人的头和肩的侧面剪影：有头、脖子和肩；看不出是人，或是正面的头像不满足。形状按断口连成的线和深色区域的边缘看。', J, key='person')
ev('3.1.1', '脸朝页面右侧', '人像的脸朝页面右侧；朝左不满足。', J, key='facing')
ev('3.1.1', '没有单独画出的轮廓线', '人像没有另外画出的轮廓线，也不是用另一种颜色的带子拼成的图案。', J)
ev('3.1.2', '头部大致在页面水平正中', '头部大致在页面水平正中；明显偏到左半边或右半边不满足。', PJ)
ev('3.1.2', '头顶约在页面高度的十二分之一处', '头顶靠近页面顶边，约在页面高度的十二分之一处；贴到或超出顶边，或明显低得多不满足。', PJ)
ev('3.1.2', '下巴约在页面高度的十分之七处', '下巴约在页面高度的十分之七处；明显高得多或低得多不满足。', PJ)
ev('3.1.2', '头宽约为页面宽度的五分之二', '头的最大宽度约为页面宽度的五分之二；明显窄得多或宽得多不满足。', PJ)
ev('3.1.2', '肩部延伸到页面底边，并被底边切断', '1280×900 下，肩部一直延伸到页面底边并被切断；在底边以上就结束不满足。', PJ, key='bottom')
ev('3.1.2', '在底边处宽约为页面宽度的一半', '肩部在页面底边处的宽度约为页面宽度的一半；明显窄得多或宽得多不满足。', PJ)
ev('3.1.2', '整体偏左', '肩部在底边处整体偏页面左侧；左右对称地居中，或偏右不满足。', PJ)
ev('3.1.3', '人像下方也露出编织面', '500×800 下，肩部到页面底边之间还有一段正常的编织面；人像一直拉长到页面底边不满足。', PJ, 'tall')
ev('3.1.3', '人像的下端不封口', '500×800 下，人像的下端没有横着的一排断口把它封起来，左右两条轮廓到肩部下方就停止。', J, 'tall')
ev('3.2.1', '由横、竖和斜 45 度的短折线组成', '轮廓沿织纹的格子走，由横、竖和斜 45 度的短折线组成，像像素画的边缘；轮廓是光滑的曲线、与格子对不上不满足。', J)

req('SR-05', '人像的轮廓形状', 'portrait.contour')
ev('3.2.2', '较平，向两侧斜着下降', '头顶较平，向两侧斜着下降；尖顶，或像方块一样直角拐下去不满足。', J)
ev('3.2.3', '约在头部一半高处向左最突出', '后脑（页面左侧）约在头部一半高处向左最突出；没有突出，或最突出处在头顶附近、脖子附近不满足。', J)
ev('3.2.3', '再往下收进一点后竖直向下', '后脑从最突出处往下收进一点，然后大致竖直地向下到后颈；一直斜着收到后颈不满足。', J)
ev('3.2.3', '到后颈处明显向右凹进', '后颈处轮廓明显向右凹进；后脑直接连到肩背、没有凹进不满足。', J)
ev('3.2.4', '上面一处约在头部的三分之一高处', '脸部（页面右侧）的轮廓在从头顶往下约三分之一的地方有一个向右的小尖凸；没有，或位置明显不对不满足。', J)
ev('3.2.4', '下面一处约在头部的五分之三高处', '脸部（页面右侧）的轮廓在从头顶往下约五分之三的地方另有一个向右的小尖凸；没有，或位置明显不对不满足。', J)
ev('3.2.4', '再往下逐渐向左收到下巴', '脸部下面的轮廓逐渐向左收到下巴；竖直到底没有下巴，或向右撇出不满足。', J)
ev('3.2.5', '下巴下方向左凹进', '下巴下方的轮廓向左凹进，与后颈之间形成脖子；下巴直接连到胸前、没有凹进不满足。', J)
ev('3.2.5', '最窄处约为头宽的一半', '脖子最窄处约为头宽的一半；明显细得多，或和头差不多宽不满足。', PJ)
ev('3.2.6', '左侧的肩背从后颈向左下方长长地斜下去，超出后脑很多', '左侧的肩背从后颈向左下方斜下去一长段，最左端比后脑更靠左很多；肩背平直伸出，或没有超出后脑不满足。', J)
ev('3.2.6', '右侧的胸前先斜向右下', '右侧的胸前从脖子先斜向右下，位置大致在脸的正下方；像左侧肩背那样远远伸出脸外，或缩在脖子下面不满足。', J)
ev('3.2.6', '接近竖直地到页面底边', '肩背和胸前的轮廓在靠近页面底边的一段都接近竖直；继续大幅向外斜不满足。', J, members=['左侧肩背', '右侧胸前'])

req('SR-06', '沿轮廓的织纹断口', 'portrait.gaps')
ev('3.3.1+3.1.1', '断口都在带子的交叉点上，沿人像的轮廓', '沿人像的轮廓有一处处带子断开的断口；只靠颜色显出人像、带子都没有断不满足。', J, key='gaps')
ev('3.3.1', '断口都在带子的交叉点上', '每处断口都以一个交叉点为中心；断在两个交叉点之间的半路上不满足。', J, 'zoom')
ev('3.3.1', '一个挨一个', '断口沿轮廓一个挨一个（上下左右相邻或斜着相邻）连续排列，从左下的肩部绕过头顶到右下的胸前；只有零星几处，或中间缺了明显一段不满足。', J)
ev('3.3.1', '轮廓以内和以外的其他交叉点都是正常的编织', '轮廓以内和以外都是正常的编织，没有散落的断口。', J)
ev('3.3.2', '本来在下面的那根带子照常连续通过，不断开', '每处断口都有一根带子连续通过，只断一根；横竖两根都断开、中间成了空洞不满足。', J, 'zoom', key='through')
ev('3.3.2', '本来压在上面的那根带子断开', '断开的是按编织规律本来压在上面的那根，连续通过的是本来在下面的那根；断的是本来在下面的那根，或断的总是横带、总是竖带不满足。', J, 'zoom')
ev('3.3.3', '圆头', '断头是圆头；平直切断或尖头不满足。', J, 'zoom')
ev('3.3.3', '黑色细边沿圆头连续包住', '黑色细边沿断头连续包住，与带子两侧的黑边连成一条；断头处没有描边不满足。', J, 'zoom')
ev('3.3.4', '断头不碰到中间连续的带子', '断头与中间连续的带子之间有空隙，露出背景色；断头碰到带子，或伸到带子下面不满足。', J, 'zoom', key='clear')
ev('3.3.4', '约半个带宽的空隙', '断头与中间带子之间的空隙约为半个带宽；窄得像一条线，或明显宽得多不满足。', PJ, 'zoom')
ev('3.3.5', '只剩一段两端都是圆头的小短条', '轮廓上有几段孤立的小短条：两端都是圆头，四周都是背景色，不碰到其他带子。有几段、在哪里都不限；轮廓上没有三个断口排成一条直线时，不判不满足。', J, 'zoom')
ev('3.3.6', '明暗变化比正常交叉点弱，没有接近白色的亮斑', '连续通过断口的那一段带子为浅粉白色，明暗比正常交叉点平淡，没有接近白色的亮斑；与正常交叉点一样有明显亮斑，或换成别的颜色不满足。', PJ, 'zoom')

req('SR-07', '轮廓内略深的背景', 'portrait.shade')
ev('3.4.1+3.1.1', '人像轮廓以内的背景比外面略深', '人像轮廓以内的背景比外面深，放在一起能看出来；内外完全一样，或里面更亮不满足。', PJ, key='shade')
ev('3.4.1', '形状与轮廓一致', '深色区域的形状与断口围成的人像轮廓一致；是一个圆形、方形的暗块，或明显错开不满足。', PJ)
ev('3.4.2', '同色系、略暗的深蓝紫色', '深色与外面的背景同色系，是更暗一点的蓝紫色；变成灰色、黑色、紫红或其他色系不满足。', PJ)
ev('3.4.2', '与外面的背景只差一点', '内外的深浅只差一点；一眼看去就是一大块明显的深色不满足。', PJ)
ev('3.4.2', '轮廓内部深浅均匀', '除靠近轮廓的过渡外，深色区域内部深浅均匀；中间深、四周浅，或上下深浅不同不满足。', PJ)
ev('3.4.3', '没有清晰的边界', '深色区域的边缘柔和地过渡到外面的背景色；边缘是清晰的硬边不满足。', PJ, 'zoom', key='soft')
ev('3.4.3', '约一个格子宽的范围内', '过渡的范围约为一个格子宽；明显宽得多，使人像的形状变模糊不满足。', PJ)
ev('3.4.4', '带子的颜色与轮廓外的带子相同，不变暗', '轮廓内带子的颜色与轮廓外的相同；带子也跟着变暗不满足。', PJ, 'zoom')

# facing the wrong way is one fact (SR-04.C2); the left/right shape conditions are then read mirrored
MIRROR = '脸朝左时本条按左右镜像看，朝向只由 SR-04.C2 判。'
for r_ in R:
    for e in r_['mandatory_evidence']:
        if (r_['id'] == 'SR-05' and e['id'] not in ('C1', 'C9')) or (r_['id'], e['id']) == ('SR-04', 'C10'):
            e['check'] = e['check'].replace(MERGE, '') + MIRROR + (MERGE if 'members' in e else '')

# leniency agreed in step 4; notes are sent to the Judge by evaluation_common/judge_notes.py
NOTES = {
    '按大致位置看，差一格左右不算错。': [f'SR-05.C{i}' for i in (2, 3, 4, 5, 6, 7, 8, 10, 11, 12)],
    '看普遍情况，整体正确、只有个别一两处画错时不判不满足。': [f'SR-03.C{i}' for i in range(1, 6)] + [f'SR-06.C{i}' for i in (2, 5, 6, 7, 8, 9, 10)],
}
for text, keys in NOTES.items():
    for key in keys:
        rid, cid = key.split('.')
        e = next(e for r_ in R if r_['id'] == rid for e in r_['mandatory_evidence'] if e['id'] == cid)
        assert 'note' not in e
        e['note'] = text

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


prerequisites = [
    pre(KEYS['weave'], ids('SR-02', 'SR-03', 'SR-06', skip=[KEYS['weave']]) + ['SR-01.C4', 'SR-04.C13', 'SR-07.C8'], '确认没有横竖交织的带子；只缺一组时，只阻断与该组有关的条件和成员'),
    pre(KEYS['grad'], ['SR-02.C13', 'SR-02.C14'], '确认带子没有深浅变化'),
    pre(KEYS['wave'], ['SR-02.C8', 'SR-02.C9', 'SR-02.C10'], '确认带子完全笔直'),
    pre(KEYS['outline'], ['SR-02.C16', 'SR-06.C8'], '确认带子没有黑色描边'),
    pre(KEYS['person'], ids('SR-04', 'SR-05', skip=[KEYS['person']]) + [KEYS['centered'], 'SR-06.C3', 'SR-07.C2'], '确认页面里没有人像；人像只是形状不准时不阻断，逐条照看'),
    pre(KEYS['gaps'], ids('SR-06', skip=[KEYS['gaps'], 'SR-06.C4']), '确认带子没有断口'),
    pre(KEYS['shade'], ids('SR-07', skip=[KEYS['shade'], 'SR-07.C8']), '确认轮廓内外的背景颜色相同'),
]
MODULES = [
    {'id': 'M1', 'name': '页面整体', 'cap': 1.0, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '编织面', 'cap': 3.5, 'requirements': ['SR-02', 'SR-03']},
    {'id': 'M3', 'name': '人像', 'cap': 5.5, 'requirements': ['SR-04', 'SR-05', 'SR-06', 'SR-07']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

# GT self-check 2026-12-27: how to tell which strand was cut (user: “改正并复查”)
six = next(r for r in R if r['id'] == 'SR-06')['mandatory_evidence'][5]
assert six['id'] == 'C6'
six['note'] += '看断口两旁的正常交叉点来分辨：断开的那根在那里钻在下面，连续通过的那根在那里压在上面，就是对的。'

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-259',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '冻结并做到 GT 自检',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。',
               'corrections': [{'date': '2026-12-27', 'user_words': '改正并复查', 'before_outputs': True, 'evidence': 'SR-06.C6',
                                'what': 'GT 自检发现断口处断开的带子写反了：GT 断的是本来压在上面的那根。input.json 第 9 段、input_full.json 3.3.2 和 SR-06.C6 一起改正，条数和上限不变。'}]},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“都按清单改”），来源改为最终 input.json 的段落（F1–F10）。'},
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
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'large': {'width': 1920, 'height': 1080}, 'narrow': {'width': 500, 'height': 800},
                      'note': '铺满、滚动、缩放、居中加看 1920×1080 和 500×800；人像下端两条只看 500×800；其余都在 1280×900 上判。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '普通编织处、头顶、后颈和右下胸前，给 Judge 附 4 倍放大截图（device_scale_factor 4）。',
        'resources': 'JS 开启；允许外部字体。',
    },
    'measure_policy': {
        'left_right': '左右、上下都指页面方向。',
        'approximate': '“约”和比例按清楚可辨的差别判，看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色和滚动由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '取值相同的要求作用在横带和竖带、或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'contour': '人像的形状按断口连成的线和深色区域的边缘看，两者只有一样时按那一样看；允许与格子对齐带来的一格左右的误差。',
        'typical': '交叉和断口的条件看普遍情况；个别一两处画错、整体正确时不判不满足（写在各条 note 里，评测时发给 Judge）。',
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
        'facts': '能独立失败的事实各写一条：有无、数量、位置、大小、形状、颜色、上下顺序分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件，清单见 review.md。',
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“通过，上限按建议”），在任何模型输出生成前设定。模块就是 input_full 的三节：页面整体、编织面、人像。',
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
            '断口处的交叉': 'SR-03 只看断口以外的交叉点；断口处的断开、圆头和空隙只由 SR-06 判。',
            '朝向': '脸朝左只由 SR-04.C2 判，SR-04.C10 和 SR-05 的左右位置按镜像看。',
            '人像的位置': '1280×900 下由 SR-04 判，其余视口由 SR-01.C7 判。',
            '亮斑': '正常交叉点的亮斑由 SR-02.C13 判，断口处没有亮斑由 SR-06.C12 判。',
            '深色': '背景的色系由 SR-01.C1 判；轮廓内是否更深、差多少由 SR-07 判。',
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
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MIRROR, '').replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
