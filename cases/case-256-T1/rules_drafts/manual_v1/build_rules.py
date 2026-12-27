"""Build eval_rules.json and the listing part of review.md for case-256.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F9, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-256-T1/rules_drafts/manual_v1/build_rules.py"""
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

L4 = ['O', 'K', 'A', 'Y']
W2 = ['1280 宽', '768 宽']
VP = {
    'wide': ('1280×900 默认状态，整页截图。', ['wide']),
    'zoom': ('1280×900 默认状态，整页截图；给 Judge 附相关部位的 3 倍放大截图。', ['wide']),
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
req('SR-01', '页面与底面', 'page', 'region')
ev('1.2', '海报占满页面宽度，四周不留空', '海报的左、右和顶边都贴着页面边缘，没有留白；海报居中摆在更大的页面里、两侧露出别的底色不满足。', P, 'both', members=W2)
ev('1.2', '高度约为宽度的 1.4 倍', '海报是竖版，高度约为宽度的 1.4 倍；接近正方形、横版或明显更细长不满足。', P, 'both', members=W2)
ev('1.2', '海报连同边框、字母随页面宽度等比缩放', '页面从 1280 宽变到 768 宽时，边框和字母跟着海报大致同比例缩小，字母的位置和叠压关系不变；边框或字母的大小固定、字母被挤散或换行不满足。', PJ, 'both')
ev('1.3', '需要上下滚动才能看到下行的字母', '1280×900 下页面能上下滚动，滚到底能看到海报底边；内容被锁在一屏里滚不动不满足。', P)
ev('1.3', '左右不能滚动', '页面没有横向滚动条，也不能左右滚动。', P, 'both', members=W2)
ev('1.1', '没有其他文字、图案和按钮', '海报上除底面、边框和四个字母外，没有明显多出来的内容：标题、小字、图案、按钮或多余的字母。', PJ)
ev('1.4', '深蓝紫色', '底面为很暗的深蓝紫色；纯黑、灰色、明亮的蓝色或其他色系不满足。', PJ, target='background')
ev('1.4+1.5', '没有渐变和纹理', '底面是均匀的一种颜色，没有渐变、花纹或纹理。', PJ, target='background')

# ================================================================ M2 border
req('SR-02', '边框', 'border')
ev('2.1+1.1', '一圈，紧贴海报的四条边', '海报有一圈边框，上下左右四边都有；没有边框或缺边不满足。被字母盖住的部分不算缺。', PJ, key='border')
ev('2.1', '紧贴海报的四条边', '边框贴着海报的边缘，外侧没有露出底面或留白。', P, members=['上边', '下边', '左边', '右边'])
ev('2.2', '四边一样粗', '四条边的粗细大致相同。', P)
ev('2.2', '约为海报宽度的十三分之一', '边框是一圈宽边，粗细约为海报宽度的十三分之一；细得像一条线，或明显粗得多不满足。', P)
ev('2.3', '外缘和内缘都是直角矩形', '边框的外缘和内缘都是直角，没有圆角。', PJ, members=['外缘', '内缘'])
ev('2.4', '亮青蓝色', '边框为亮青蓝色；深蓝、绿色或其他色系不满足。', PJ)
ev('2.4+1.5', '均匀的亮青蓝色', '边框是均匀的一种颜色，没有渐变或深浅分面。', PJ)

# ================================================================ M3 letters
req('SR-03', '四个字母的字形、大小与倾斜方向', 'letters')
ev('1.1+6.2+7.2', '四个立体大写字母', '海报上有 O、K、A、Y 四个大写字母，各一个，都认得出来；缺字、小写或认不出不满足。', PJ, members=L4, key='letters')
ev('3.1', '无衬线的大写字母', '字母是无衬线体；衬线体、手写体或像素字不满足。', J, members=L4)
ev('3.1', '笔画特别粗，约为字母高度的三分之一', '笔画特别粗，约为字母高度的三分之一；看上去只是普通粗体或更细不满足。', PJ, members=L4)
ev('3.1', '笔画末端平直', '笔画的末端是平直切断的；圆头或尖头不满足。', J, members=['K', 'A', 'Y'], note='O 没有笔画末端。被边框或页面边缘切掉的末端不看。')
ev('3.1', '转角为尖角', '笔画的转角是尖角，没有倒圆角。', J, members=['K', 'A', 'Y'], note='O 没有转角。')
ev('3.2', '四个字母字号相同', '四个字母大小相同，摆正后的高度大致相等；一个明显比另一个大不满足。', PJ)
ev('3.2', '高度约为海报高度的五分之二', '字母很大，高度约为海报高度的五分之二；明显小得多或大得多不满足。', PJ, members=L4)
ev('3.2', '宽度都超过海报宽度的一半', '每个字母的宽度（含被边框盖住或被页面边缘切掉的部分）超过海报宽度的一半；窄长的字体不满足。', PJ, members=L4)
ev('4.3+5.2+6.3', '整个字母顺时针转了约 10 度', 'O、K、A 三个字母都整体顺时针倾斜；摆正或逆时针倾斜不满足。', PJ, members=['O', 'K', 'A'], key='tilt',
   note='O 看孔的长轴：上端偏右。没有倾斜只由本条判，不再判角度条。')
ev('1.5', '边缘清晰的纯色色块，没有渐变、高光、描边', '字母的边缘清晰，没有另加的描边或轮廓线。', J, 'zoom', members=L4)
ev('1.5', '模糊的阴影', '字母周围没有模糊的阴影或发光。', J, 'zoom', members=L4)

req('SR-04', '四个字母的立体侧面', 'letters.side')
ev('3.4+1.1', '由一个正面和沿斜向伸出的侧面组成', '字母有厚度：正面之外能看到沿斜向伸出的侧面；平面字母没有侧面不满足。', J, members=L4, key='side')
ev('3.4', '侧面与正面相连，从正面的边缘整齐地向一个斜向平移', '侧面从正面的边缘连续伸出，是完整的一块；与正面脱开、露出缝隙，或明显断成一层层重影不满足；轻微的锯齿不扣分。', J, 'zoom', members=L4)
ev('3.4', '不变大也不变小，没有近大远小', '侧面平行伸出，远端轮廓和正面一样大，没有透视收缩或放大。', J, members=L4)
ev('3.5', '四个字母的厚度相同', '四个字母侧面伸出的长度大致相同。', PJ)
ev('3.5', '约为笔画粗细的四分之一', '侧面伸出的长度约为笔画粗细的四分之一；薄得像一条线，或明显厚得多不满足。', PJ, members=L4)
ev('3.6+1.5', '每个字母的正面是一种均匀的颜色', '每个字母的正面是均匀的一种颜色，没有渐变、高光或纹理。', PJ, members=L4)
ev('3.6+1.5', '侧面各处颜色相同，不分明暗', '每个字母的侧面（含孔内的内壁）从头到尾是同一种颜色，没有渐变，不同朝向的侧面也不分深浅。', PJ, members=L4)

req('SR-05', '四个字母的配色', 'letters.color')
ev('4.4+6.4', '明黄色', 'O 和 A 的正面为明黄色；橙色、米黄或其他色系不满足。', PJ, members=['O 正面', 'A 正面'])
ev('5.3', '橙色', 'K 的正面为橙色，与明黄、橙红都分得开。', PJ)
ev('7.4', '橙红色', 'Y 的正面为橙红色，与橙色分得开；大红偏紫、橙色不满足。', PJ)
ev('5.4+7.5', '明黄色', 'K 和 Y 的侧面为明黄色。', PJ, members=['K 侧面', 'Y 侧面'])
ev('6.5', '橙色', 'A 的侧面为橙色。', PJ)
ev('4.5', '橙红色', 'O 的侧面为橙红色。', PJ)

req('SR-06', '字母 O', 'letter.o')
ev('4.1+3.3+1.1', '在海报左上部', 'O 在海报的左上部，K 的左边、A 的上方。', PJ)
ev('4.1', '比 K 略低', 'O 的顶端比 K 的顶端低一些；与 K 平齐或比 K 高不满足。', PJ)
ev('4.1', '左端压在左边框上，没有碰到页面左边缘', 'O 的左端伸进左边框的范围，但没有碰到页面左边缘；完全在边框以内，或被页面左边缘切掉不满足。', PJ)
ev('4.2', '接近正圆、略宽的椭圆环', 'O 的外形接近正圆、略宽；竖长的椭圆、明显扁长或方圆形不满足。', PJ)
ev('4.2', '位于正中', 'O 中间的孔位于字母正中。', PJ)
ev('4.2', '宽度约为字母宽度的五分之二', '孔的宽度约为字母宽度的五分之二。', PJ, note='按正面的孔量，不扣除孔内露出的内壁。')
ev('4.2', '高度接近字母高度的一半', '孔的高度接近字母高度的一半。', PJ, note='按正面的孔量，不扣除孔内露出的内壁。')
ev('4.3', '约 10 度', 'O 倾斜的角度约 10 度；几乎看不出，或明显斜得多不满足。只看大小，方向由 SR-03.C9 判。', PJ, 'zoom')
ev('4.5', '向右下方伸出', 'O 的侧面伸向右下方，外圈的右侧和下侧露出一道月牙形的侧面；伸向别的方向不满足。', J)
ev('4.5', '孔内在左上侧露出一道月牙形的内壁', 'O 的孔内左上侧能看到一道内壁；孔内没有内壁，或内壁在别的位置不满足。', J, 'zoom')
ev('4.6', '透过孔能看到深蓝紫色的底面', 'O 的孔是通的，内壁以外的部分能看到后面；孔被填实不满足。', PJ,
   note='孔里能看到后面的什么不限；GT 看到的是底面。')

req('SR-07', '字母 K', 'letter.k')
ev('5.1+3.3+1.1', '在海报右上部，O 的右边', 'K 在海报的右上部，O 的右边。', PJ)
ev('5.1', '顶端碰到上边框，侧面的左上角被上边框切掉一点', 'K 的顶端碰到上边框的内缘，最多被切掉一点；与上边框之间明显留空，或正面被切掉一大截不满足。', PJ, 'zoom')
ev('5.5+5.1', '右上斜笔和右下斜笔的末端都被右边框竖直切断', 'K 的右上斜笔和右下斜笔都一直伸到右边框，在边框内缘处中断；在碰到边框之前就结束不满足。', PJ, members=['右上斜笔', '右下斜笔'], key='k_arms',
   note='只判有没有伸到边框；K 画在边框上面由 SR-10.C2 判。')
ev('5.5', '竖笔的底端只在 O 的右下方露出一小角', 'K 竖笔的底端在 O 的右下方露出一小角；完全看不到或露出一大截不满足。', J, 'zoom')
ev('5.2', '顺时针转了约 13 度', 'K 倾斜的角度约 13 度；几乎看不出，或明显斜得多不满足。只看大小，方向由 SR-03.C9 判。', PJ)
ev('5.4', '向左上方伸出', 'K 的侧面伸向左上方，露在竖笔的左侧和顶端、右上斜笔的上侧、右下斜笔的左侧；伸向别的方向不满足。', J)

req('SR-08', '字母 A', 'letter.a')
ev('6.1+3.3+1.1', '在海报左下部，O 的下方', 'A 在海报的左下部，O 的下方。', PJ)
ev('6.1+8.1', '与 O 之间留有一条窄缝，不相碰', 'A 的顶端与 O 的下沿之间有一条窄缝；两者相碰、叠在一起，或隔开一大段不满足。', PJ, 'zoom')
ev('6.2', '顶端是平的，不是尖顶', 'A 的顶端是平的。', J)
ev('6.2', '横笔上方有一个小三角形的孔', 'A 的横笔上方有一个小三角形的孔；没有孔或孔的形状不对不满足。', J, 'zoom', key='a_hole')
ev('6.3', '顺时针转了约 11 度', 'A 倾斜的角度约 11 度；几乎看不出，或明显斜得多不满足。只看大小，方向由 SR-03.C9 判。', PJ)
ev('6.5', '向右上方伸出', 'A 的侧面伸向右上方，露在字母的顶端、右腿的右侧和左腿的右侧；伸向别的方向不满足。', J)
ev('6.5', '三角孔内在左侧和下侧露出内壁', 'A 的三角孔内左侧和下侧能看到内壁；孔内没有内壁，或内壁在别的位置不满足。', J, 'zoom')
ev('6.6', '左脚的末端被页面左边缘切断', 'A 的左脚一直伸到页面左边缘，末端被切掉；左脚完整露在页面里不满足。', PJ)
ev('6.6', '右脚压在下边框上，没有碰到页面底边', 'A 的右脚伸进下边框的范围，但没有碰到页面底边；完全在边框以内，或被页面底边切掉不满足。', PJ)

req('SR-09', '字母 Y', 'letter.y')
ev('7.1+3.3+1.1', '在海报右下部，A 的右边', 'Y 在海报的右下部，A 的右边。', PJ)
ev('7.1', '比 A 略高', 'Y 的整体位置比 A 高一些；与 A 平齐或更低不满足。', PJ)
ev('7.3+7.2', '没有旋转', 'Y 没有旋转：两臂的顶端在同一条水平线上，竖笔的底端也是水平的。', PJ)
ev('7.3', '略微向右倾斜', 'Y 像斜体字那样向右倾斜，竖笔的上端比下端偏右；竖笔笔直或向左斜不满足。', PJ, 'zoom', note='没有倾斜只由本条判，不再判角度条。')
ev('7.3', '约 4 度', 'Y 的倾斜很轻微，约 4 度；一眼看去就是很斜的斜体不满足。只看大小，方向由上一条判。', PJ, 'zoom')
ev('7.5', '向左下方伸出', 'Y 的侧面伸向左下方，露在左臂的左侧、右臂靠缺口的一侧、竖笔的左侧和底端；伸向别的方向不满足。', J)
ev('7.6', '右臂顶端的尖角被页面右边缘切掉一点', 'Y 的右臂一直伸到页面右边缘，顶端的尖角被切掉一点；没有伸到页面右边缘，或右臂被切掉一大截不满足。', PJ, 'zoom')
ev('7.6', '竖笔底端没有碰到下边框', 'Y 竖笔的底端与下边框之间留有间隔。', PJ)

req('SR-10', '前后叠压', 'overlap', 'relation')
ev('8.2+8.1+4.1+6.6+7.6', 'O、A、Y 都盖在边框上面', 'O、A、Y 与边框重叠的地方，字母盖住边框；边框盖住字母不满足。', PJ, members=['O', 'A', 'Y'],
   note='某个字母没有伸到边框时，由它的位置条件判，本条不判它。')
ev('8.2+8.1+5.1+5.5', 'K 在边框下面', 'K 与边框重叠的地方，边框盖住 K，边框上和边框外看不到 K；K 压在边框上面不满足。', PJ,
   note='K 没有伸到边框时，由 SR-07 的位置条件判，本条不判。')
ev('8.3+5.5+3.3', 'O 的正面和侧面盖住 K 的左侧', 'O 与 K 有重叠，O 在前面，O 的正面和侧面盖住 K 竖笔的左侧和下部；两个字母分开不重叠，或 K 在前面不满足。', J)
ev('8.4+8.1+3.3', 'Y 左臂的侧面盖住 A 的右上角，Y 竖笔的左下角盖住 A 右腿侧面的一小段', 'Y 与 A 在这两处都有重叠，而且都是 Y 在前面；分开不重叠，或 A 在前面不满足。', J, 'zoom', members=['Y 左臂与 A 右上角', 'Y 竖笔与 A 右腿'])
ev('8.5+8.1', 'Y 左臂的顶端盖住 O 下沿侧面的一小块', 'Y 左臂的顶端与 O 的下沿有一小块重叠，Y 在前面；两者隔开，或 O 在前面不满足。', J, 'zoom',
   note='Y 的正面与 O 的侧面同为橙红色，相接处看不出分界，看 Y 左臂的黄色侧面压住 O。')
ev('8.5+8.1', '右臂的顶端与 K 右下斜笔的最低处相接', 'Y 右臂的顶端与 K 右下斜笔的最低处碰在一起，中间没有空隙；明显隔开，或 K 压在 Y 上面不满足。', J, 'zoom')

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
assert KEYS['tilt'] == 'SR-03.C9'


def ids(*rids, skip=()):
    return [k for k in EV if k.split('.')[0] in rids and k not in skip]


def pre(up, down, when):
    assert all(k in EV for k in [up, *down]) and up not in down
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'wide', 'downstream': down, 'when': when}


prerequisites = [
    pre(KEYS['letters'], ids('SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', skip=[KEYS['letters']]), '确认缺少某个字母时，只阻断与该字母有关的条件和成员'),
    pre(KEYS['side'], ids('SR-04', skip=[KEYS['side'], 'SR-04.C6']) + ['SR-05.C4', 'SR-05.C5', 'SR-05.C6', 'SR-06.C9', 'SR-06.C10', 'SR-07.C6', 'SR-08.C6', 'SR-08.C7', 'SR-09.C6'], '确认某个字母没有侧面时，只阻断与该字母有关的条件和成员'),
    pre(KEYS['border'], ids('SR-02', skip=[KEYS['border']]) + ['SR-06.C3', 'SR-07.C2', 'SR-07.C3', 'SR-08.C9', 'SR-10.C1', 'SR-10.C2'], '确认没有边框'),
    pre(KEYS['a_hole'], ['SR-08.C7'], '确认 A 没有三角孔'),
]
MODULES = [
    {'id': 'M1', 'name': '页面与底面', 'cap': 1.0, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '边框', 'cap': 0.5, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '四个字母', 'cap': 8.5, 'requirements': [f'SR-{i:02d}' for i in range(3, 11)]},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-256',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '好的，可以冻结。然后请你复述下一步评测流程',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。评测待用户另行指示开始。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“按方案改”），来源改为最终 input.json 的段落（F1–F9）。'},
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
                      'note': '除占满宽度、宽高比、等比缩放、横向滚动四条外，都在 1280×900 的整页截图上判。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '孔内内壁、K 的顶端和竖笔底角、A 与 O 的窄缝、Y 与各字母的相接处、Y 右臂尖角，给 Judge 附 3 倍放大截图。',
        'resources': 'JS 开启；允许外部字体。',
    },
    'measure_policy': {
        'left_right': '左右、上下都指画面方向。',
        'approximate': '“约”和比例按清楚可辨的差别判，看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色和滚动由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '取值相同的要求作用在多个字母、边或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'letter_size': '字母的高度、宽度和笔画按摆正后的正面量，不含侧面；被边框盖住或被页面边缘切掉的部分按完整字形估计。',
        'font': '只判是否为特粗的无衬线体，不判具体字体。',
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
        'status': '用户 2026-12-27 定（“通过，上限按建议”），在任何模型输出生成前设定。模块按 input_full 1.1 的组成部分（底面、边框、四个字母）划分，页面整体与底面合为一个。',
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
            '倾斜': 'O、K、A 有没有顺时针倾斜只由 SR-03.C9 判；SR-06.C8、SR-07.C5、SR-08.C5 只判角度大小，字母没有倾斜时不判。Y 同理：SR-09.C4 判方向，C5 判大小。',
            '边框叠压': '字母有没有伸到边框由各字母的位置条件判；重叠处谁在前面由 SR-10.C1、C2 判。',
            '颜色': '正面和侧面的色系只由 SR-05 判；是否均匀由 SR-04.C6、C7 判。',
            '侧面方向': '有没有侧面由 SR-04.C1 判，伸向哪里由各字母的条件判。',
            '多余元素': '只由 SR-01.C6 判；缺字由 SR-03.C1 判。',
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
