"""Build eval_rules.json and the listing part of review.md for case-266 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the
final input.json, taken from final_sources.py. Items of motion_constraints are written with an M prefix.
Run from the repo root: python cases/case-266-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'4.1', '4.2', '4.3', '4.4', '4.5', '4.6', '4.7', '4.8', 'M3.1', 'M3.2', 'M3.3'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) ?(.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# facts that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.3 “卡片右边和内容下方都是空白背景”': '由没有多余内容（SR-01.C2）和开关、卡片的位置（SR-02、SR-06）带来',
    '1.4 “汉堡宽度约为页面宽度的六分之一”': '由卡片宽度（SR-06.C4）和汉堡四周空隙（SR-05.C10）带来',
    '3.1 “默认状态下宽比高略大”': '由汉堡的宽高比（SR-07.C4）和四边空隙相等（SR-05.C9）带来',
    '4.2.3 面包“两侧边缘略暗，往下稍浅”': '与上沿略暗是同一层明暗变化，由 SR-08.C7 判一次',
    '4.3.4 下层面包的芝麻“排得更密”': '数量相近、厚度只有一半，必然更密',
    '4.4.1、4.5.1、4.6.1、4.7.1、4.8.1 各配料在哪两层之间': '与 4.1.2 的上下顺序是同一事实，由 SR-07.C7 判一次',
    '4.5.2 生菜“两个下角为圆角”、4.6.2 芝士“两个上角为圆角”': '在画面上只有几个像素，看不看得清取决于截图，不单独扣分',
    '4.8.2 “左右对称”、4.8.3 “左右一样长”': '两端都缩进、都向下收窄（SR-13.C3、C5）分别判过，左右有一点差别不扣分',
    '4.8.4 “比生菜暗得多”': '酸黄瓜为深绿、生菜为鲜绿分别判过后随之确定（SR-13.C7、SR-10.C6）',
    'M2.3、M2.4 “各控制一层”': '默认显示的由 SR-07.C6 判，默认不显示的由各自的位置条件判',
    'M3.1.3 洋葱“从左到右整体明暗不匀”、M3.2.3 番茄酱“上沿略浅”': '是颜色上的细微变化，不影响认出这层配料，不单独扣分',
    'M3.2.3 番茄酱“比番茄更深更艳”': '番茄偏粉、番茄酱鲜红分别判过后随之确定（SR-12.C2、DR-06.C4）',
    'M4.2 “配料越多越高”': '由合拢（DR-08.C2）和让位（DR-08.C3）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态，指针停在页面空白处；给 Judge 附汉堡的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'szoom': (f'{W} 默认状态，指针停在页面空白处；给 Judge 附开关列的 3 倍放大截图。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸和位置。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 375×667 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'three': (f'{W}、1920×1080 与窄屏 375×667 三个视口的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'click': (f'{W}；从默认状态开始，逐个点击八个滑动开关各一次，每次重新加载；点击后指针移到空白处采证。', 'click', ['wide']),
    'click_name': (f'{W}；从默认状态开始，逐个点击八个配料名各一次，每次重新加载；点击后指针移到空白处采证。', 'click', ['wide']),
    'click_seq': (f'{W}；点击默认打开的 Patty 和默认关闭的 Onion，动作后约 0.1 秒与 1.5 秒各采证一次。', 'click_sequence', ['wide']),
    'keep': (f'{W}；点击一个默认打开的和一个默认关闭的开关，指针移到空白处，等待 2 秒后采证。', 'clicked', ['wide']),
    'back': (f'{W}；逐个开关点击两次，与点击前的画面对比。', 'click_twice', ['wide']),
    'combo': (f'{W}；依次切换几个开关，形成至少三种不同的组合后采证，包括关闭再打开中间一层配料。', 'clicked', ['wide']),
    'all': (f'{W}；点击 Onion、Ketchup、Mustard，八个开关全部打开，指针移到空白处采证；给 Judge 附汉堡的 3 倍放大截图。', 'all_on', ['wide']),
    'none': (f'{W}；把八个开关全部关闭，指针移到空白处采证。', 'all_off', ['wide']),
    'three_states': (f'{W}；默认、全部打开、全部关闭三种状态，对比尺寸和位置。', 'compare_states', ['wide']),
    'idle': (f'{W}；默认状态和全部打开状态下，指针停在空白处，各间隔 2 秒连续截图。', 'idle', ['wide']),
    'hover': (f'{W} 默认状态；指针依次停在开关、配料名、汉堡上，与指针在空白处时对比。', 'hover', ['wide']),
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


# ================================================================ static
V3 = ['1280×900', '1920×1080', '375×667']
NAMES = ['Patty', 'Onion', 'Ketchup', 'Lettuce', 'Cheese', 'Mustard', 'Tomato', 'Pickles']
BUNS = ['上层面包', '下层面包']
PATTY = ['上面一层肉饼', '下面一层肉饼']
LEAF = ['上面一层生菜', '下面一层生菜']

req('SR-01', '背景与页面', 'page', 'region')
ev('1.1', '整页为均匀的深灰色', '卡片以外的页面背景是均匀的深灰色；纯黑、浅色、有别的色彩、有渐变或纹理不满足。卡片周围的投影不影响本条。', PJ)
ev('1.2', '没有标题、说明文字、价格、按钮和其他元素', '页面上没有明显多余的内容，如标题、说明文字、价格、下单按钮或另外的图形。', PJ)
ev('1.6', '不出现滚动条', '三个视口的默认状态下都没有滚动条，也不能滚动。', P, 'three', members=V3)

# ---- 配料开关
req('SR-02', '开关列的位置与排列', 'switch_list', 'relation')
ev('2.1+1.2', '八个', '页面上有八个配料开关；多了或少了不满足。', PJ, key='switches')
ev('2.1', '竖着排成一列，左边缘对齐', '开关从上到下排成一列，左边缘对齐；排成多列、横排或参差不齐不满足。', PJ)
ev('2.1', '间距相等', '相邻两个开关之间的空隙都相等；忽大忽小不满足。', P)
ev('2.1', '相邻两个开关之间的空隙约为开关高度的一倍半多', '相邻两个开关之间留有明显的空隙，约为开关高度的一倍半多；挤得几乎挨着，或空隙超过开关高度的三倍不满足。', P)
ev('1.3', '开关列贴近页面左边', '开关列贴近页面左边；在页面中间或右侧不满足。', PJ)
ev('1.3', '从页面顶部附近开始往下排', '第一个开关在页面顶部附近；整列在页面上下居中或靠下不满足。', PJ)
ev('1.4', '开关列的高度略多于页面高度的一半', '1280×900 下，整列开关的高度约为页面高度的一半；不到三分之一或超过四分之三不满足。只因空隙过大或过小造成、已由 C4 判的，不在本条重复扣分。', P)
ev('2.2', '左边的滑动开关和右边的配料名', '每一行滑动开关在左、配料名在右；左右颠倒或上下叠放不满足。', PJ, members=NAMES)
ev('2.2', '两者上下居中对齐', '每一行的滑动开关和配料名上下居中对齐；一高一低不满足。', PJ, 'szoom', members=NAMES)
ev('2.2', '中间留一小段空隙', '滑动开关与配料名之间留一小段空隙；贴在一起、重叠或离得很远（超过一个半开关的宽度）不满足。', PJ, 'szoom', members=NAMES)

req('SR-03', '配料名', 'switch_list.names', 'element')
ev('2.3', '“Patty”“Onion”“Ketchup”“Lettuce”“Cheese”“Mustard”“Tomato”“Pickles”', '八个配料名的文字与要求一致；拼错、改名、缺少或译成中文不满足。', PJ, members=NAMES, key='names')
ev('2.3', '从上到下依次是', '八个配料名从上到下的先后顺序与要求一致；顺序不同不满足。文字本身的错误由 C1 判。', PJ)
ev('2.3', '白色', '配料名是白色；灰暗或别的颜色不满足。', PJ, 'szoom')
ev('2.3', '常规粗细', '配料名是常规粗细；加粗或极细不满足。', PJ, 'szoom')
ev('2.3', '衬线字体', '配料名用衬线字体；无衬线、等宽或手写字体不满足。具体哪一种衬线字体不作要求。', J, 'szoom')
ev('2.3', '字高略小于开关高度', '配料名的字号略小于开关高度；字号不到开关高度的一半，或明显比开关高不满足。按字号判，不按单个字母的高度判。', PJ, 'szoom')

req('SR-04', '滑动开关的样子', 'switch', 'element')
ev('2.4', '白色的横向胶囊形', '底槽是白色，打开和关闭时都一样；别的颜色，或只有一种状态是白色不满足。', PJ, 'szoom', members=['打开的开关', '关闭的开关'])
ev('2.4', '两端为半圆', '底槽是横向的胶囊形，两端为半圆；直角或小圆角的长方形不满足。', PJ, 'szoom')
ev('2.4', '宽约为高的两倍', '底槽的宽约为高的两倍；接近正方形或超过三倍不满足。', P)
ev('2.5', '横向圆角块', '滑块是横向的圆角块，宽大于高；正圆形、正方形或直角方块不满足。', PJ, 'szoom')
ev('2.5', '宽约为底槽的一半', '滑块的宽约为底槽的一半；不到三分之一或超过三分之二不满足。', P)
ev('2.5', '高约为底槽的三分之二', '滑块的高约为底槽的三分之二；不到一半，或与底槽一样高不满足。', P)
ev('2.5', '上下居中', '滑块在底槽里上下居中；偏上、偏下不满足。', PJ, 'szoom')
ev('2.5', '四周留出白边', '滑块靠左或靠右时，外侧与底槽的端头之间仍留一条白边；贴住端头或伸出底槽不满足。因滑块太高而上下没有白边的，由 C6 判。', PJ, 'szoom')
ev('2.6', '滑块在底槽右侧', '打开的开关，滑块在底槽右侧；在左侧或居中不满足。', PJ, 'szoom')
ev('2.6', '橙红色', '打开的开关，滑块是橙红色；绿色、蓝色、灰色等别的颜色不满足。', PJ, 'szoom')
ev('2.7', '滑块在底槽左侧', '关闭的开关，滑块在底槽左侧；在右侧或居中不满足。', PJ, 'szoom')
ev('2.7', '黑色', '关闭的开关，滑块是黑色；灰色、白色或橙红色不满足。', PJ, 'szoom')
ev('2.8', 'Patty、Lettuce、Cheese、Tomato、Pickles 五个打开，Onion、Ketchup、Mustard 三个关闭', '默认时八个开关的开关状态与要求一致；有一个不一致不满足。', PJ, members=NAMES)

# ---- 卡片
req('SR-05', '卡片', 'card', 'element')
ev('3.1+1.2', '一个圆角长方形', '汉堡后面有一张圆角长方形的卡片，汉堡整个在卡片里；没有卡片或是别的形状不满足。', PJ, key='card')
ev('3.1', '四个圆角大小相同', '卡片四个角都是圆角，大小相同；直角或大小不一不满足。', PJ)
ev('3.2', '近黑色，比页面背景更深', '卡片是近黑色；与深灰色背景一样深浅、比它浅，或有别的色彩不满足。只判卡片自己的颜色，因页面背景画得太黑而分不清的，由 SR-01.C1 判。', PJ)
ev('3.2', '均匀', '卡片底色均匀；有渐变或纹理不满足。', PJ)
ev('3.3', '一圈白色细线', '卡片四周有白色边框；没有边框或是别的颜色不满足。', PJ, key='border')
ev('3.3', '细线，完整连续', '边框是一圈完整连续的细线；很粗、虚线或缺了一边不满足。', PJ)
ev('3.4', '一片柔和的黑色投影', '卡片外面有一片边缘柔和的黑色投影；没有投影、是硬边的色块或彩色光晕不满足。', J, 'zoom', key='shadow')
ev('3.4', '向右下方偏', '投影向右下方偏，右边和下边比左边和上边明显；四周一样或偏向别的方向不满足。', J, 'zoom')
ev('3.5', '上下左右四边留出的空隙相等', '汉堡在卡片正中，四边留出的空隙相等；偏向一边，或左右与上下的空隙明显不同不满足。', PJ)
ev('3.5', '约为汉堡宽度的五分之一', '汉堡与卡片边框之间的空隙约为汉堡宽度的五分之一；几乎贴边，或超过汉堡宽度的五分之二不满足。', P)

req('SR-06', '卡片在页面中的位置与大小', 'card.placement', 'relation')
ev('1.3', '卡片在开关列右边', '卡片在开关列的右边，两者不重叠；在左边、上方或下方不满足。', PJ, key='side')
ev('1.3+1.4', '左边缘约在页面宽度的四分之一处', '卡片的左边缘约在页面宽度的四分之一处；不到七分之一，或超过五分之二不满足。', P, 'xwide', members=['1280×900', '1920×1080'])
ev('1.3', '上下与开关列的中点对齐', '卡片的上下中点与整列开关的上下中点大致对齐；卡片与开关列顶端对齐，或明显偏上、偏下不满足。', P)
ev('1.4', '卡片宽度约为页面宽度的五分之一多一点', '1280×900 下，卡片的宽度约为页面宽度的五分之一多一点；不到七分之一或超过三分之一不满足。', P)
ev('1.4', '页面更宽时，开关、卡片和汉堡的大小不变', '页面从 1280×900 变到 1920×1080 时，开关、卡片和汉堡的大小都不变；跟着放大不满足。', P, 'xwide', members=['开关', '卡片', '汉堡'])
ev('1.5', '开关列和卡片保持左右并排', '375×667 下，开关列和卡片仍然左右并排；改成上下排列不满足。', PJ, 'narrow')
ev('1.5', '整体随页面宽度等比缩小', '375×667 下，开关、配料名、卡片和汉堡一起等比缩小；大小不变而被裁掉或互相重叠，或只压缩一个方向而变形不满足。', PJ, 'narrow')

# ---- 汉堡
req('SR-07', '汉堡的整体与层次', 'burger', 'element')
ev('4.1.1+1.2', '由一层层横条上下叠成', '卡片里有一个汉堡，由面包和夹在中间的一层层横条上下叠成；没有汉堡，或看不出分层不满足。', J, 'zoom', key='burger')
ev('4.1.1', '正面平视的扁平画法', '汉堡是正面平视的扁平画法；画成斜着看、能看到面包顶面或带透视的立体模型不满足。', J, 'zoom')
ev('4.1.1+4.3.2+4.4.2+4.6.2+4.7.2', '左右两边对齐', '这些层都与上层面包同宽，左右两边对齐；明显更宽、更窄或左右错开不满足。生菜和酸黄瓜的宽度由各自的条件判。', PJ, 'zoom', members=['下层面包', '芝士', *PATTY, '番茄'])
ev('4.1.1', '宽约为高的 1.2 倍', '默认状态下汉堡宽比高略大，约为 1.2 倍；高明显超过宽，或宽超过高的 1.6 倍不满足。因缺少或多出配料造成的，由 C5、C6 判。', P)
ev('4.1.2+4.4.1+4.5.1', '肉饼和生菜各有两层', '默认状态下，肉饼和生菜各有两层；只有一层或多于两层不满足。因开关的默认状态不对造成的，由 SR-04.C13 判。', PJ, 'zoom', members=['肉饼', '生菜'], key='double')
ev('4.1.2', '其余各一层', '默认状态下，上下两层面包、芝士、番茄、酸黄瓜都在，各有一层；缺少或多出不满足。因开关的默认状态不对造成的，由 SR-04.C13 判。', PJ, 'zoom', members=['上层面包', '下层面包', '芝士', '番茄', '酸黄瓜'], key='single')
ev('4.1.2+4.4.1+4.5.1+4.6.1+4.7.1+4.8.1', '上层面包、芝士、肉饼、生菜、肉饼、生菜、番茄、酸黄瓜、下层面包', '默认状态下，各层从上到下的先后顺序与要求一致；顺序不同不满足。缺少某一层由 C5、C6 判，本条只看在场各层的顺序。', J, 'zoom')
ev('4.4.2+4.7.2', '两端为圆头', '肉饼和番茄的左右两端为圆头；直角或尖角不满足。', PJ, 'zoom', members=[*PATTY, '番茄'])

req('SR-08', '面包', 'burger.buns', 'element')
ev('4.2.1', '半个椭圆似的拱形', '上层面包是向上拱起的形状，左右两个上角是很大的圆弧，几乎占满整个高度；长方形、小圆角或三角形不满足。顶部平直的一段长短不限。', J, 'zoom')
ev('4.3.1', '与上层面包方向相反', '下层面包的圆弧朝下，左右两个下角是很大的圆弧；圆弧朝上、长方形或只有小圆角不满足。', J, 'zoom')
ev('4.2.1+4.3.1', '底边平直', '上下两层面包朝向配料的那条边都是平直的，两角只有很小的圆角；弯曲或两角也是大圆弧不满足。', J, 'zoom', members=['上层面包的底边', '下层面包的上边'])
ev('4.2.2', '约为汉堡高度的三分之一', '上层面包约为汉堡高度的三分之一；不到五分之一，或超过汉堡高度的一半不满足。', PJ)
ev('4.3.2', '厚度约为它的一半', '下层面包的厚度约为上层面包的一半；与上层一样厚或更厚，或不到上层的四分之一不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ)
ev('4.2.3+4.3.3', '烤面包的金棕色', '面包是金棕色；接近白色、明黄或深褐色不满足。', PJ, members=BUNS)
ev('4.2.3+4.3.3', '上沿和两侧边缘略暗', '面包有明暗变化，上沿比中间略暗；完全平涂的一种颜色不满足。', PJ, 'zoom', members=BUNS)
ev('4.2.4+4.3.4', '奶白色的小圆点', '面包上有奶白色的小圆点作芝麻；没有芝麻，或是别的颜色、长条形不满足。', PJ, 'zoom', members=BUNS, key='seeds')
ev('4.2.4+4.3.4', '约十七粒', '每层面包上的芝麻约十七八粒；不到十粒或超过三十粒不满足。', PJ, 'zoom', members=BUNS)
ev('4.2.4+4.3.4', '大小相同', '芝麻大小相同；明显有大有小不满足。', PJ, 'zoom', members=BUNS)
ev('4.2.4+4.3.4', '分散在整个面上，互不相连', '芝麻分散在整个面包面上，互不相连；挤在一处、连成一片或只有一小块地方有不满足。', J, 'zoom', members=BUNS)

req('SR-09', '肉饼', 'burger.patty', 'element')
ev('4.4.2', '是配料里最厚的', '肉饼是配料里最厚的，约为上层面包厚度的五分之二；比别的配料薄，或与上层面包差不多厚不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'zoom', members=PATTY)
ev('4.4.3', '深棕色', '肉饼是深棕色；浅棕、红色或近黑色不满足。以中间一段的颜色为准，两端更暗属于正常。', PJ, 'zoom', members=PATTY)
ev('4.4.3', '中间稍亮，向左右两端渐暗', '肉饼中间稍亮，向左右两端逐渐变暗；左右明暗没有变化不满足。', PJ, 'zoom', members=PATTY)
ev('4.4.4', '一排等距平行的深色斜纹', '肉饼表面有一排等距平行的深色斜纹；没有斜纹，或疏密杂乱不满足。', PJ, 'zoom', members=PATTY, key='grill')
ev('4.4.4', '从左下斜向右上', '肉饼的斜纹从左下斜向右上，约 45 度；方向相反、水平或竖直不满足。', J, 'zoom', members=PATTY)

req('SR-10', '生菜', 'burger.lettuce', 'element')
ev('4.5.2', '一条很薄的横条', '生菜露出的部分很薄，明显薄于肉饼；与肉饼差不多厚不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'zoom', members=LEAF)
ev('4.5.2', '两端比肉饼略微缩进', '生菜的左右两端比肉饼略微缩进；比肉饼宽，或缩进很多、只剩中间一小段不满足。与肉饼几乎齐平也算满足。', PJ, 'zoom', members=LEAF)
ev('4.5.2', '上边缘是起伏不匀的锯齿形', '生菜的上边缘是锯齿形，有几个尖起和凹下；平直不满足。尖起的个数和大小不作要求。', J, 'zoom', members=LEAF)
ev('4.5.2', '下边缘平直', '生菜的下边缘平直；下边缘也是锯齿或波浪不满足。', J, 'zoom', members=LEAF)
ev('4.5.1+4.5.2', '盖住肉饼的下沿', '生菜画在肉饼前面，尖起处盖住肉饼的下沿；被肉饼盖住，或与肉饼完全分开不满足。凹下处与肉饼之间露出的细缝属于正常。', J, 'zoom', members=LEAF)
ev('4.5.3', '鲜绿色', '生菜是鲜绿色；深绿、灰绿或黄绿到接近黄色不满足。', PJ, 'zoom', members=LEAF)

req('SR-11', '芝士', 'burger.cheese', 'element')
ev('4.6.1', '盖住面包的下沿和肉饼的上沿', '芝士画在面包和肉饼前面，盖住面包的下沿和肉饼的上沿；被其中一个盖住，或与它们分开不满足。', J, 'zoom', members=['面包的下沿', '肉饼的上沿'])
ev('4.6.2', '厚度不到肉饼的一半', '芝士是薄片，厚度不到肉饼的一半左右；与肉饼差不多厚不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'zoom')
ev('4.6.2', '上边缘平直', '芝士的上边缘平直；弯曲或起伏不满足。', J, 'zoom')
ev('4.6.2', '下边缘是浅浅的起伏', '芝士的下边缘有浅浅的起伏，像微微垂下；完全平直，或垂下来盖住大半块肉饼不满足。', J, 'zoom')
ev('4.6.3', '明亮的黄色', '芝士是明亮的黄色；橙红、浅奶白或灰暗的黄色不满足。', PJ, 'zoom')
ev('4.6.3', '上沿偏橙', '芝士的上沿比下面偏橙一点；从上到下完全一种颜色不满足。', PJ, 'zoom')

req('SR-12', '番茄', 'burger.tomato', 'element')
ev('4.7.2', '厚度约为肉饼的一半', '番茄的厚度约为肉饼的一半；与肉饼一样厚或更厚，或薄成一条线不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'zoom')
ev('4.7.3', '偏粉的番茄红', '番茄是偏粉的红色；深红、橙色或粉白色不满足。', PJ, 'zoom')
ev('4.7.3', '正中一段更浅更亮', '番茄正中一段比两边更浅更亮；从左到右没有变化不满足。', PJ, 'zoom')

req('SR-13', '酸黄瓜', 'burger.pickles', 'element')
ev('4.8.1', '上部盖住番茄的下沿', '酸黄瓜画在番茄前面，盖住番茄的下沿，盖住多少不限；被番茄盖住，或与番茄上下分开不满足。', J, 'zoom')
ev('4.8.1', '下部被下层面包挡住', '酸黄瓜的下部被下层面包挡住；盖在面包前面，或悬在面包上方留着缝不满足。', J, 'zoom')
ev('4.8.2', '比番茄略窄，左右两端都缩进一点', '酸黄瓜比番茄略窄，左右两端都缩进一点；与番茄一样宽、更宽，或只有番茄一半宽不满足。', PJ, 'zoom')
ev('4.8.2', '上边缘有浅浅的起伏', '酸黄瓜的上边缘有浅浅的起伏；完全平直不满足。', J, 'zoom')
ev('4.8.2', '两端向下收窄', '酸黄瓜的左右两端向下收窄；两端竖直到底或向下变宽不满足。', J, 'zoom', members=['左端', '右端'])
ev('4.8.3', '各露出一小段卡片的近黑色', '酸黄瓜两端以外，番茄与下层面包之间各露出一小段近黑色；番茄直接贴着面包、看不到空隙不满足。因酸黄瓜与番茄一样宽而没有空隙的，由 C3 判。', J, 'zoom', members=['左边', '右边'])
ev('4.8.4', '深绿色', '酸黄瓜是深绿色；鲜绿、黄绿或近黑色不满足。', PJ, 'zoom')

# ================================================================ dynamic
req('DR-01', '点击开关', 'switch', 'interaction', 'dynamic')
ev('M1.1+M1.2', '点击某个开关的滑动开关', '点击滑动开关后，滑块换到另一侧；点击后滑块不动不满足。', PJ, 'click', members=NAMES, key='toggle')
ev('M1.1', '或它的配料名', '点击配料名，与点击它左边的滑动开关效果相同；点击文字没有反应不满足。', PJ, 'click_name', members=NAMES)
ev('M1.2', '换成对应的颜色', '点击后滑块的颜色随开关状态改变，打开与关闭的颜色不同；滑块移动了但颜色不变不满足。颜色本身准不准由 SR-04 判；打开和关闭本来就画成同一种颜色、已由 SR-04.C10 或 C12 判的，不重复扣分。', PJ, 'click', members=['由关到开', '由开到关'])
ev('M1.2', '没有滑动、淡入等过渡过程', '点击后立即到最终的样子，看不到滑动、淡入淡出或逐渐变高的过程。点击后本就没有变化的，不在本条重复扣分。', P, 'click_seq', members=['滑块', '配料', '卡片'])
ev('M1.3', '切换后的状态一直保持', '点击后把指针移开，开关和汉堡都保持切换后的样子；自动变回去不满足。', P, 'keep', members=['开关', '汉堡'])
ev('M1.4', '开关和汉堡都回到点击前的样子', '再次点击同一个开关，开关和汉堡都回到点击前的样子；回不去或留下差别不满足。', P, 'back', members=['开关', '汉堡'])
ev('M1.5', '八个开关互不影响', '点击一个开关，其他七个开关的状态不变；连带改变别的开关不满足。', P, 'click', members=NAMES)

req('DR-02', '页面静止', 'page', 'interaction', 'dynamic')
ev('M5.1', '开关列的位置不动', '汉堡变高或变矮时，开关列的位置不动；跟着上下移动不满足。', P, 'three_states')
ev('M5.1', '没有自动播放或循环的动画', '指针不动时，间隔 2 秒的截图相同，没有自动播放或循环的动画。', P, 'idle', members=['默认状态', '全部打开'])
ev('M5.1', '鼠标悬停时没有变化', '指针停在开关、配料名或汉堡上时，画面没有变化。鼠标指针自身的样式不计。', P, 'hover', members=['开关', '配料名', '汉堡'])

req('DR-03', '开关与配料的对应', 'burger.mapping', 'relation', 'dynamic')
ev('M2.1+M2.2+M2.5+M1.2', '两层肉饼一起出现或消失', '点击这三个开关，汉堡里对应的两层配料一起出现或消失；没有变化、只变一层或变的是别的配料不满足。肉饼、生菜默认就少一层的，由 SR-07.C5 判，这里只看在场的那层是否跟着变。', PJ, 'click', members=['Patty（两层肉饼）', 'Lettuce（两层生菜）', 'Ketchup（两层番茄酱）'], key='map2')
ev('M2.3+M2.4+M1.2', '分别是芝士、番茄、酸黄瓜', '点击这五个开关，汉堡里对应的那层配料出现或消失；没有变化或变的是别的配料不满足。', PJ, 'click', members=['Cheese（芝士）', 'Tomato（番茄）', 'Pickles（酸黄瓜）', 'Onion（洋葱）', 'Mustard（芥末酱）'], key='map1')
ev('M1.5', '其他开关和其他配料的有无不变', '点击一个开关，不归它管的配料仍然都在或都不在；连带少了或多了别的配料不满足。肉饼关掉后，两层生菜挨在一起、几乎叠成一层，属于正常。', PJ, 'click', members=NAMES)
ev('M2.6+M4.2', '上下两层面包始终存在', '全部关闭时，上下两层面包都还在；少了一层或两层都不见不满足。', PJ, 'none', members=BUNS)
ev('M2.4+M2.5', '默认不显示', '默认状态下，汉堡里没有洋葱、番茄酱和芥末酱；默认就显示不满足。因开关的默认状态不对造成的，由 SR-04.C13 判。', PJ, 'zoom', members=['洋葱', '番茄酱', '芥末酱'])

SAUCE = ['上面一层番茄酱', '下面一层番茄酱', '芥末酱']
req('DR-04', '默认不显示的配料：横条形状', 'burger.extra', 'element', 'dynamic')
ev('M3.1.2+M3.2.2+M3.3.2', '与面包同宽', '洋葱、番茄酱和芥末酱都与面包同宽；明显更宽或更窄不满足。', PJ, 'all', members=['洋葱', *SAUCE])
ev('M3.1.2+M3.2.2+M3.3.2', '两端为圆头', '洋葱、番茄酱和芥末酱的左右两端为圆头；直角或尖角不满足。被别的层盖住的部分不计。', PJ, 'all', members=['洋葱', *SAUCE])
ev('M3.2.2+M3.3.2', '厚度约为肉饼的三分之一', '番茄酱和芥末酱是细横条，厚度约为肉饼的三分之一；超过肉饼的三分之二，或薄成一条线不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'all', members=SAUCE)

req('DR-05', '洋葱', 'burger.onion', 'element', 'dynamic')
ev('M3.1.1+M3.4', '紧接在上层面包下方，芝士的上方', '洋葱紧接在上层面包下方、芝士上方；在别的位置不满足。', J, 'all')
ev('M3.1.1', '下沿被芝士盖住', '芝士画在洋葱前面，盖住洋葱的下沿；洋葱盖住芝士，或两者分开不满足。', J, 'all')
ev('M3.1.2', '厚度约为肉饼的一半', '洋葱是薄横条，露出的部分明显薄于肉饼；与肉饼一样厚，或薄成一条线不满足。因作参照的那一层自己太厚或太薄造成的，由那一层的条件判，不在本条重复扣分。', PJ, 'all')
ev('M3.1.3', '银灰色', '洋葱是银灰色；紫色、黄色等别的色彩，或纯白一片不满足。', PJ, 'all')
ev('M3.1.3', '一排深浅相间的灰白斜纹', '洋葱由一排深浅相间的斜纹组成；没有斜纹不满足。', PJ, 'all', key='onion_lines')
ev('M3.1.3', '斜纹从左上斜向右下', '洋葱的斜纹从左上斜向右下，约 45 度；方向相反、水平或竖直不满足。', J, 'all')

req('DR-06', '番茄酱', 'burger.ketchup', 'element', 'dynamic')
ev('M3.2.1+M3.4', '一层在上面的肉饼与它下方的生菜之间', '上面一层番茄酱在上面的肉饼与它下方的生菜之间；在别的位置不满足。少一层由 DR-03.C1 判。', J, 'all')
ev('M3.2.1+M3.4', '另一层紧贴在番茄上方', '下面一层番茄酱紧贴在番茄上方；在别的位置不满足。少一层由 DR-03.C1 判。', J, 'all')
ev('M3.2.1', '下沿被生菜的尖起处盖住', '生菜画在上面一层番茄酱前面，尖起处盖住它的下沿，盖住多少不限；番茄酱盖住生菜，或两者完全分开不满足。', J, 'all')
ev('M3.2.3', '鲜红色', '番茄酱是鲜红色；粉色、橙色或暗褐色不满足。', PJ, 'all', members=SAUCE[:2])

req('DR-07', '芥末酱', 'burger.mustard', 'element', 'dynamic')
ev('M3.3.1+M3.4', '紧接在下面一层生菜的下方；番茄酱也打开时，在下面那层番茄酱的上方', '芥末酱一层，在下面一层生菜与下面那层番茄酱之间；不止一层或在别的位置不满足。', J, 'all')
ev('M3.3.3', '黄色', '芥末酱是黄色；橙红、奶白或褐色不满足。', PJ, 'all')
ev('M3.3.3', '边缘模糊的橙黄色斜纹', '芥末酱上能看到偏橙的斜纹，深浅柔和过渡；完全一种颜色，或是边缘锐利的条纹不满足。', J, 'all')

req('DR-08', '汉堡和卡片随配料变化', 'burger.reflow', 'relation', 'dynamic')
ev('M4.1', '各层的上下顺序不变', '切换成不同的组合后，在场各层的先后顺序不变；关闭再打开的配料要回到原来的位置，跑到最上面或最下面不满足。默认状态就错的顺序由 SR-07.C7 判。', J, 'combo')
ev('M4.1+M4.2', '某一层消失后，它上下的层合拢，不留空位', '某一层消失后，上下的层合拢；原处留着空位、面包不靠过来不满足。全部关闭时两层面包直接贴在一起。生菜凹下处的细缝和酸黄瓜两端的空隙属于正常。', PJ, 'combo', members=['关闭一种配料', '全部关闭'])
ev('M4.1', '某一层出现时，上下的层让出位置', '某一层出现时，上下的层让出位置，汉堡随之变高；新的一层叠在别的配料上面、把它盖住不满足。芝士、生菜、酸黄瓜按要求盖住相邻层的边沿，属于正常。', PJ, 'combo')
ev('M4.3', '高度随汉堡一起变高或变矮，汉堡四周的空隙不变', '卡片的高度随汉堡一起变化，汉堡四周的空隙与默认状态相同；卡片高度不变，或空隙明显变大变小不满足。汉堡高度本就没有变化的，由 C2、C3 判。', P, 'three_states', members=['全部打开', '全部关闭'])
ev('M4.3', '宽度不变', '卡片的宽度始终不变；随配料变宽或变窄不满足。', P, 'three_states', members=['全部打开', '全部关闭'])
ev('M4.4', '卡片的上下中点位置不变', '卡片变高或变矮时，上下中点的位置不变，向上和向下各伸缩一半；只向下或只向上伸缩不满足。卡片高度没有变化的，不在本条重复扣分。默认就没有与开关列中点对齐的，由 SR-06.C3 判。', P, 'three_states', members=['全部打开', '全部关闭'])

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
for r in R:
    for e in r['mandatory_evidence']:
        paras, quote, basis = FS[f"{r['id']}.{e['id']}"]
        paras, parts = paras.split('+'), quote.split('；；')
        assert all(any(q in PARA[x] for x in paras) for q in parts), (r['id'], e['id'])
        e['source_refs'] = paras
        e['source_quote'] = '；'.join(parts)
        e['source_fields'] = sorted({MC if x.startswith('M') else FR for x in paras})
        e['source_basis'] = '推断：' + basis if basis else '明确写出'
    r['source_fields'] = sorted({f for e in r['mandatory_evidence'] for f in e['source_fields']})


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


def after(*keys):
    return [KEYS[k] for k in keys]


BURGER = [f'SR-{i:02d}' for i in range(7, 14)] + [f'DR-{i:02d}' for i in range(3, 9)]
prerequisites = [
    pre(KEYS['switches'], ids('SR-02', KEYS['switches']) + ids('SR-03') + ids('SR-04') + ids('DR-01') + ['DR-02.C1', 'SR-06.C1', 'SR-06.C3'], '确认没有配料开关；只是数量不同或样子不同时照常判'),
    pre(KEYS['names'], ['SR-03.C2', 'DR-01.C2'], '确认没有配料名；只是文字有错时照常判'),
    pre(KEYS['card'], ids('SR-05', KEYS['card']) + ids('SR-06') + ['DR-08.C4', 'DR-08.C5', 'DR-08.C6'], '确认没有卡片；汉堡的位置和大小仍能看的照常判'),
    pre(KEYS['border'], ['SR-05.C6'], '确认没有边框'),
    pre(KEYS['shadow'], ['SR-05.C8'], '确认卡片没有投影'),
    pre(KEYS['burger'], ['SR-05.C9', 'SR-05.C10'] + [k for r in BURGER for k in ids(r) if k != KEYS['burger']], '确认没有分层的汉堡；只阻断确实无法观察的条件'),
    pre(KEYS['double'], ids('SR-09') + ids('SR-10'), '只在确认肉饼或生菜一层都没有时，阻断这种配料的条件；少一层时按在场的一层判'),
    pre(KEYS['single'], ids('SR-08') + ids('SR-11') + ids('SR-12') + ids('SR-13'), '只阻断确认缺少的那一层的条件或成员'),
    pre(KEYS['seeds'], ['SR-08.C9', 'SR-08.C10', 'SR-08.C11'], '确认没有芝麻'),
    pre(KEYS['grill'], ['SR-09.C5'], '确认肉饼没有斜纹'),
    pre(KEYS['toggle'], ['DR-01.C3'], '确认点击后滑块不动；汉堡是否变化由 DR-03 起照常判'),
    pre(KEYS['map2'], ids('DR-06') + ['DR-04.C1', 'DR-04.C2', 'DR-04.C3'], '只在确认番茄酱始终不出现时，阻断番茄酱的条件或成员'),
    pre(KEYS['map1'], ids('DR-05') + ids('DR-07') + ['DR-04.C1', 'DR-04.C2', 'DR-04.C3', 'DR-08.C2', 'DR-08.C3'], '只在确认洋葱或芥末酱始终不出现时，阻断这种配料的条件或成员；所有开关都不起作用时才阻断 DR-08'),
    pre(KEYS['onion_lines'], ['DR-05.C6'], '确认洋葱没有斜纹'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user, 2026-12-28
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '配料开关', 'cap': 2.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'DR-01', 'DR-02']},
    {'id': 'M3', 'name': '卡片和汉堡', 'cap': 7.5,
     'requirements': ['SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13', 'DR-03', 'DR-04', 'DR-05', 'DR-06', 'DR-07', 'DR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-266',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '用户 2026-12-27 通过第一步（“通过，两处都修，开始第二步”）。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-28：“都按清单改”）后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据（source_basis）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 只用于第四步核对和评测前的自检，不作要求来源。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 375, 'height': 667},
                      'note': '1920×1080 只用于大小不变、卡片左边缘位置和不滚动；375×667 只用于并排、等比缩小和不滚动（input 说不足 560 才缩小）；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '汉堡约占页面宽度的六分之一，各层只有几到二十几个像素厚，汉堡和开关列给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '生菜凹下处与肉饼之间、生菜与下一层之间可能露出极细的暗缝，不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按画面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'thickness': '各层的厚度按画面上露出的部分判；被相邻的层盖住一点属于正常。',
        'implementation': '开关用复选框、按钮或脚本都可以，汉堡用页面元素、图形或画布都可以，只看画面和点击结果。',
        'pointer': '只点击滑动开关和配料名；同一行的空白处是否响应不作要求。',
        'members': '同一要求、同一取值作用在多个开关、多层配料或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动点击、悬停或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-28 定：“通过，按建议分值，开始第三步”（建议值 0.5 / 2 / 7.5）。',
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
            '开关没有反应': '滑块由 DR-01.C1 判，汉堡里的配料由 DR-03.C1、C2 判，是开关和汉堡两个对象各自的变化。',
            '各层的顺序': '默认状态由 SR-07.C7 判；切换后只看相对顺序有没有被打乱（DR-08.C1）；默认不显示的三种配料由各自的位置条件判。',
            '缺少某层配料': '由 SR-07.C5、C6 判，顺序条件不重复扣分。',
            '过渡、保持和恢复': '开关和汉堡合在 DR-01.C4 至 C6 里各判一次，不在 DR-03 重复。',
            '两层面包合拢': 'DR-08.C2 判合拢，DR-03.C4 只判面包还在。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of the final input.json paragraphs', 'step-4 consistency review against GT renders (user: 都按清单改)', 'every input_full item is referenced by at least one condition',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['independent review', 'GT self-test', 'Judge run', 'API calls']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in sorted((r for r in R if r['id'] in m['requirements']), key=lambda r: m['requirements'].index(r['id'])):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input 段落 | 来源 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {('推断：' if e['source_basis'] != '明确写出' else '') + e['source_quote'] + ('（' + e['source_basis'][3:] + '）' if e['source_basis'] != '明确写出' else '')} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
