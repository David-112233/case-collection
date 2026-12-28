"""Build eval_rules.json and the listing part of review.md for case-265.
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-265-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'1.8', '2.2', '2.3', '2.4', '2.5'}  # wording note and section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.2 画面里有哪些东西、“里面是冬夜的画面”': '由各部分自己的条件带来',
    '1.3 “层次感靠颜色深浅和柔和的阴影表现”': '由各层的颜色（SR-03）和阴影（SR-03、SR-09）带来',
    '1.8 “左右都指页面方向”': '写法说明，不是画面要求',
    '2.1 “中心大致重合”、2.3.1“与第一层的轮廓不平行”': '前者由四层逐层套在里面、边带的宽窄（SR-03）带来；后者与第一层边带宽窄不均是同一件事',
    '3.4 “伸进月亮约三分之一宽”': '枝条伸进多少跟着树和月亮的位置走，只判有没有枝条挡在月亮前面',
    '6.2 树尖的小碎片、枝条间的小镂空': '描图留下的细节，不要求逐枝一致；枝条参差由 SR-07 判',
    '6.3 左边一棵露出的高度': '由右边一棵的大小、两棵的大小关系和左下被切掉（SR-07）带来',
    '7.2 鹿的宽度': '由鹿的高度和姿势（SR-08）带来',
    '7.9 三只蹄底被切平一点': '与“站在第二层洞口的下沿”是同一件事，合在 SR-08 一条里',
    '7.10 “鹿角正好落在这棵树的枝叶上”': '由鹿和后排右边那棵树的位置（SR-06、SR-08）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应部位的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'big': (f'{W} 与 1920×1080 的默认状态，对比纸雕的尺寸。', 'default', ['wide', 'xwide']),
    'three': (f'{W}、1920×1080 与窄屏 500×800 的默认状态；滚动用真实的鼠标滚轮和键盘（End、方向键）试，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'shrink': (f'窄屏 500×800 与矮屏 844×390 的默认状态，与{W}对比。', 'default', ['narrow', 'short']),
    'narrow': ('窄屏 500×800 的默认状态。', 'default', ['narrow']),
    'idle': (f'{W}；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': (f'{W}；指针依次悬停在鹿、月亮、四棵树和夜空上，再各点击一次，每次采证后移回空白处，与默认状态对比。', 'hover_click', ['wide']),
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



# ================================================================ M1 page background
req('SR-01', '页面背景：颜色、多余内容、滚动', 'page', 'region')
ev('1.1', '整页为均匀的浅蓝紫色', '纸雕以外的页面背景为很浅的蓝紫色；白色、灰色、深蓝或其他色系不满足。', PJ)
ev('1.1', '没有渐变和纹理', '页面背景是均匀的一种颜色，没有渐变、纹理或图案。', PJ)
ev('1.2', '没有文字、按钮和其他元素', '画面上没有明显多余的内容，如标题、说明文字、按钮、房子或人物。', PJ)
ev('1.7', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=['1280×900', '1920×1080', '500×800'])

req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '整个画面始终静止', '页面加载后间隔 2 秒的截图相同：雪点不飘落，树和鹿不动，没有其他动画。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在鹿、月亮、树和夜空上，以及点击它们之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

# ================================================================ M2 papercut, moon, snow
req('SR-02', '纸雕整体：画法、位置、大小与缩放', 'papercut', 'region')
ev('1.3', '全部是边缘清晰的纯色剪影，没有描边', '树、鹿、月亮和各层纸都是边缘清晰的色块，没有用线条勾边；整体是线稿，或边缘普遍模糊不满足。', J)
ev('1.4', '纸雕在页面水平和垂直方向都居中', '纸雕在页面正中，左右、上下的空白各自大致相等；明显偏向一边不满足。', P, 'three', members=['1280×900', '1920×1080', '500×800'])
ev('1.5', '宽约为高的 1.4 倍', '纸雕整体是横向的，宽约为高的 1.4 倍；宽高差不多、竖长，或扁成长条不满足。', P)
ev('1.5', '宽度略多于页面宽度的一半，高度略多于页面高度的一半', '1280×900 下纸雕的宽和高都略多于页面的一半，四周留有大片空白；只占一小块，或几乎铺满页面不满足。', P)
ev('1.6', '页面宽度足够时纸雕的大小固定，不随页面变大', '1920×1080 下纸雕的大小与 1280×900 时相同；跟着页面明显放大不满足。', P, 'big')
ev('1.6', '整幅画等比缩小到能完整放下', '页面比纸雕窄或矮时，纸雕缩小到能完整放下；左右或上下被页面切掉不满足。', P, 'shrink', members=['窄屏 500×800', '矮屏 844×390'], key='fit')
ev('1.6', '内部的比例和相对位置不变', '缩小后纸雕的宽高比、树、月亮和鹿的相对大小与位置同 1280×900 时一致；被压扁，或各部分错位不满足。', PJ, 'shrink', members=['窄屏 500×800', '矮屏 844×390'])
ev('1.6', '页面偏窄时左右两边仍留一点空白', '窄屏下纸雕的左右两边与页面边缘之间都留有一点空白；贴住页面边缘不满足。', P, 'narrow')

req('SR-03', '四层纸：形状、颜色、边带与阴影', 'layers', 'element')
ev('2.1+1.2', '四层，由外到内一层套一层，每一层都比外面一层小', '纸雕由四层组成，由外到内一层套一层，每层都完全落在外面一层里面；没有分层，或层数不是四层不满足。', PJ, key='layers')
ev('2.2.1', '不规则的圆润蛋形，没有尖角', '第一层（最外层）是不规则的圆润蛋形；长方形、正圆、规整的椭圆，或带尖角不满足。', J, key='egg')
ev('2.2.1', '长的方向从左上斜到右下：左端最突出的地方偏上，右端最突出的地方偏下', '第一层的长轴从左上斜向右下，左端最突出处偏上，右端最突出处偏下；方向相反不满足。外形太规整、看不出方向的，已由“蛋形”那一条判，本条不重复扣。', PJ, key='tilt')
ev('2.3.1+2.4.1', '不规则的圆润形状', '第二、第三层都是不规则的圆润形状；规整的椭圆、圆或长方形不满足。', J, members=['第二层', '第三层'], key='irregular')
ev('2.3.1', '顶部有一段水平的直边', '第二层的顶部有一段看得出来的水平直边；顶部是尖的或一路弯下去不满足。这一层画成规整的椭圆或圆时，已由“第二、第三层都是不规则的圆润形状”那一条判，本条算满足。', J, 'zoom', key='l2')
ev('2.4.1', '左上的弧线更长更缓，最高处偏右', '第三层的左上是一段长而缓的弧线，最高处在中间偏右；最高处明显偏左不满足。这一层画成规整的椭圆或圆时，已由“第二、第三层都是不规则的圆润形状”那一条判，本条算满足。', PJ, 'zoom', key='l3')
ev('2.5.1', '左右对称的横向椭圆', '第四层（最里层）是左右对称的横向椭圆；正圆、不规则形状不满足。被树和鹿挡住的部分按露出的边缘判断。', PJ, key='inner_shape')
ev('2.5.1', '宽约为纸雕总宽的三分之二，高约为纸雕总高的十分之七', '第四层约占纸雕总宽的三分之二、总高的十分之七；缩成中间一小块，或几乎占满纸雕不满足。', P, key='inner_size')
ev('2.2.2', '明亮的宝蓝色', '第一层为明亮的宝蓝色；浅蓝、暗蓝、紫色或其他色系不满足。', PJ, key='l1c')
ev('2.3.2+2.4.2+2.5.2', '比第一层深的蓝色', '四层都是蓝色系，从外到里一层比一层深，相邻两层看得出分界；深浅顺序颠倒，或相邻两层同色不满足。', PJ, members=['第二层比第一层深', '第三层比第二层深', '第四层比第三层深'], key='depth')
ev('2.5.2', '接近黑色的深藏蓝色', '第四层为接近黑色的深藏蓝色；中等明度的蓝色，或不带蓝的纯黑不满足。', PJ, key='sky')
ev('2.6', '每圈在顶部的宽度相近，约为纸雕高度的二十分之一', '外面三层在顶部各露出一条窄边，三条的宽度相近；有一层在顶部看不到，或宽度相差悬殊不满足。', PJ, members=['第一层', '第二层', '第三层'], key='top_rim')
ev('2.6', '最明显的是第一层：左上、右侧和右下宽，右上和左下窄', '第一层露出的边带宽窄不均：左上、右侧和右下宽，右上和左下窄；整圈一样宽，或宽窄的位置相反不满足。左下被白树挡住的部分不判。第一层外形规整、边带因此均匀时，已由“第一层是蛋形”那一条判，本条算满足。', PJ, key='rim')
ev('2.7', '每一层都沿自己的洞口边缘向内有一圈柔和的深色阴影', '四层沿各自的边缘向内都有一圈深色阴影；没有阴影，或阴影落在这一层外面不满足。', PJ, 'zoom', members=['第一层', '第二层', '第三层', '第四层'], key='shadow')
ev('2.7', '紧贴边缘处最深，向里很快变淡', '各层边缘内侧的阴影是柔和的，紧贴边缘处最深，向里变淡；是一圈边缘清晰的硬边不满足。', J, 'zoom', members=['第一层', '第二层', '第三层', '第四层'], key='soft')
ev('2.7', '最里层的阴影明显更宽、更柔和，使夜空的四周比中间暗', '最里层的阴影比外面三层更宽，夜空四周比中间暗；与外面几层一样窄不满足。', PJ, 'zoom', key='wide_shadow')

req('SR-04', '月亮', 'moon', 'element')
ev('3.1+1.2', '一个，在夜空的左上部', '夜空里有一个月亮；没有月亮或不止一个不满足。', PJ, key='moon')
ev('3.1', '纸雕的左起约三分之一、上起约三分之一处', '月亮在夜空的左上部，约在纸雕左起三分之一、上起三分之一处；在正中、右侧或下半部不满足。', P, key='moon_pos')
ev('3.2', '正圆形', '月亮是正圆形的满月；弯月或明显的椭圆不满足。被枝条挡住的部分不判。', PJ, key='moon_round')
ev('3.2', '直径约为纸雕宽度的七分之一', '月亮的直径约为纸雕宽度的七分之一；小得像一颗星，或占了大半个夜空不满足。', P, key='moon_size')
ev('3.3', '纯白', '月亮为纯白色；黄色、灰色或其他颜色不满足。', PJ, key='moon_c')
ev('3.3', '没有纹理、光晕和明暗变化', '月亮是一块平的颜色，没有环形山、光晕和渐变；树枝投在上面的影子不算。', J, 'zoom', key='moon_plain')
ev('3.4', '左边缘被后排左边那棵树的几根枝条挡住', '后排左边那棵树有几根枝条挡在月亮的左边缘前面；月亮与树完全分开，或月亮画在树的前面不满足。', J, 'zoom', key='moon_occ')

req('SR-05', '雪点', 'snow', 'element')
ev('4.1+1.2', '十几个', '夜空里有零星的雪点，十几个上下；没有雪点、只有两三个，或密密麻麻铺满夜空不满足。很淡的雪点也算。', PJ, 'zoom', key='snow')
ev('4.1', '零散地分布在夜空里，没有规律，主要在上半部和中部', '雪点零散地分布在夜空里；排成行列、挤在一角，或只在最底部不满足。', J, 'zoom', key='snow_dist')
ev('4.2', '都是很小的圆点', '雪点都是很小的圆点，比月亮小得多；画成雪花图案、星形、线条，或大得像小球不满足。', J, 'zoom', key='snow_dot')
ev('4.2', '大小不一', '雪点有大有小；全部一样大不满足。', PJ, 'zoom', key='snow_size')
ev('4.3', '白色', '雪点为白色，半透明的看起来发灰也可以；黄色、彩色不满足。', PJ, 'zoom', key='snow_c')
ev('4.3', '亮度不一，有的很亮，有的半透明、发灰', '雪点有的亮、有的暗；全部一样亮不满足。', PJ, 'zoom', key='snow_alpha')
ev('4.4', '只在最里层的夜空中，在树、鹿和月亮的后面', '雪点只在最里层的夜空里，被树、鹿和月亮挡住；落在外面三层纸上，或盖在树、鹿、月亮上不满足。从枝条缝隙里露出来的可以。', J, 'zoom', key='snow_layer')

# ================================================================ M3 trees and deer
req('SR-06', '后排的两棵深色树', 'back_trees', 'element')
ev('5.1+1.2', '两棵，在夜空和第三层的前面', '白树的后面有两棵深色的树，立在夜空和第三层纸的前面；没有深色的树、数量不是两棵，或被夜空盖住不满足。', PJ, key='back')
ev('5.1', '左边一棵紧靠月亮的左侧', '左边的深色树紧靠在月亮的左侧；离月亮很远，或在月亮右侧不满足。', PJ, key='back_l')
ev('5.1', '右边一棵在纸雕中间偏右，鹿的背后', '右边的深色树在纸雕中间偏右，立在鹿的背后；贴着纸雕的右边，或与鹿完全错开不满足。', PJ, key='back_r')
ev('5.2', '两棵的形状和大小相同', '两棵深色树的形状和大小相同；明显一大一小或样子不同不满足。只比较没有被挡住、也没有被切掉的部分。', PJ, key='back_same')
ev('5.2', '高度约为纸雕高度的三分之二', '深色树的高度约为纸雕高度的三分之二；明显矮一大截，或顶到纸雕外沿不满足。', P, members=['左边一棵', '右边一棵'], key='back_h')
ev('5.3', '左边一棵的位置比右边一棵略高', '左边深色树的树尖比右边的略高；右边更高，或高出一大截不满足。', P, key='back_high')
ev('5.4', '均匀的暗蓝紫色', '深色树为暗蓝紫色；绿色、灰色、黑色、白色不满足。', PJ, members=['左边一棵', '右边一棵'], key='back_c')
ev('5.4', '比夜空亮一点，与夜空的反差不大，但能看清轮廓', '深色树比夜空亮一点，看得清轮廓，但不抢眼；与夜空混成一片，或亮得像前景不满足。颜色本身就不对（如白色、绿色）时，已由“深色树为暗蓝紫色”那一条判，本条算满足。', J, members=['左边一棵', '右边一棵'], key='back_contrast')
ev('5.5', '两棵树都不超出第三层的洞口，底部被洞口的下沿切掉一点', '深色树不超出第三层的轮廓，底部被第三层的下边缘切掉；树盖到第二层纸上，或底部悬在夜空里不满足。', J, 'zoom', members=['左边一棵', '右边一棵'], key='back_clip')

req('SR-07', '前排的两棵白色树，以及四棵树共同的树形', 'front_trees', 'element')
ev('6.1+1.2', '两棵，在纸雕的左右两边各一棵', '纸雕的左右两边各有一棵白色的树；没有白树、只有一棵，或都在同一边不满足。', PJ, key='front')
ev('6.1', '压在四层纸的前面', '白树压在四层纸的前面，能盖住层与层之间的分界；被某一层纸盖住一部分不满足。', J, 'zoom', members=['左边一棵', '右边一棵'], key='front_top')
ev('6.2+5.2', '下宽上尖的针叶树剪影', '四棵树都是上尖下宽的针叶树剪影；圆冠树、棕榈树、光秃的树枝不满足。', J, members=['后排两棵', '前排两棵'], key='conifer')
ev('6.2+5.2', '两侧枝条细碎、参差不齐', '四棵树的两侧都有一层层参差不齐的枝条；边缘光滑的三角形，或整齐的锯齿不满足。', J, 'zoom', members=['后排两棵', '前排两棵'], key='ragged')
ev('6.2', '两棵的形状相同', '两棵白树的树形相同；样子明显不同不满足。只比较没有被切掉的部分。', J, key='front_same')
ev('6.2+5.2', '比后排的树宽大饱满', '白树比后排的深色树更宽、更饱满，深色树显得瘦高；两排一样胖瘦，或后排更宽不满足。', PJ, key='compare')
ev('6.3', '右边一棵的高度约为纸雕高度的七成，最宽处略多于纸雕宽度的四分之一', '右边白树的高度约为纸雕高度的七成，最宽处约为纸雕宽度的四分之一；明显矮小，或高过纸雕不满足。', P, key='front_size')
ev('6.3', '右边一棵比左边略大', '右边的白树比左边略大；两棵一样大、左边更大，或大小悬殊不满足。按最宽处或树尖部分比较，不看被切掉多少。', PJ, key='front_bigger')
ev('6.4', '右边一棵的树尖比左边的高', '右边白树的树尖比左边的高；一样高或更低不满足。', P, key='front_high')
ev('6.5', '纯白', '前排的树为纯白色；灰色、浅蓝、绿色不满足。', PJ, members=['左边一棵', '右边一棵'], key='front_c')
ev('6.5', '内部没有明暗和纹理', '白树内部是一整片平的颜色，没有明暗、线条和纹理。枝条间露出后面颜色的小镂空不算。', J, 'zoom', members=['左边一棵', '右边一棵'], key='front_plain')
ev('6.6', '两棵树都不超出第一层的蛋形轮廓', '两棵白树都不伸到纸雕外面，靠外的下角沿纸雕外沿的弧线被切掉；树伸到纸雕外面，或完整地立在纸雕里、没有被切不满足。', J, 'zoom', members=['左边一棵', '右边一棵'], key='cut')
ev('6.6', '左边一棵的左下部分被轮廓的弧线斜着切掉一大块，看不到完整的底部；右边一棵只有右下角被弧线切掉，左下方的枝条完整', '两棵白树被切的多少不同：左边切掉左下一大块，看不到完整的底部；右边只切掉右下角，左下方的枝条完整。两棵切得一样多，或左右相反不满足。两棵都没有被切时，已由“两棵白树都不伸到纸雕外面”那一条判，本条算满足。', J, 'zoom', key='cut_diff')
ev('6.6', '底部露出一小截树干', '右边白树的底部露出一小截树干；没有树干，或树干很长不满足。', J, 'zoom', key='trunk')
ev('6.7+6.1', '左边一棵挡住后排左边那棵树的左下部分', '白树挡在后排的深色树前面：左边一棵挡住左侧深色树的左下部分，右边一棵挡住右侧深色树右边的一点枝条；两排完全错开，或深色树在前不满足。', J, 'zoom', members=['左边一对', '右边一对'], key='occ_front')

req('SR-08', '鹿', 'deer', 'element')
ev('7.1+1.2', '一头', '画面里有一头鹿，一眼能认出是鹿；没有、不止一头，或认不出是什么动物不满足。', PJ, key='deer')
ev('7.1', '在纸雕的中间偏右，紧挨着前排右边那棵树的左侧', '鹿在纸雕的中间偏右，紧挨着右边白树的左侧；在左半边、正贴着左边白树，或被白树挡住大半不满足。', PJ, key='deer_pos')
ev('7.1', '站在画面底部，脚落在第二层洞口的下沿', '鹿站在画面底部，脚落在第二层的下边缘附近；悬在夜空里，或踩到纸雕外面不满足。', PJ, 'zoom', key='deer_stand')
ev('7.2', '从蹄到角尖的高度约为纸雕高度的一半', '鹿连角的高度约为纸雕高度的一半；小得只占一角，或高过两棵白树不满足。', P, key='deer_h')
ev('7.3', '纯白的侧面剪影', '鹿为纯白色；棕色、灰色、深蓝不满足。', PJ, key='deer_c')
ev('7.3', '没有画眼睛、斑纹和明暗', '鹿的身上没有画眼睛、斑纹和明暗。角根和耳朵之间露出背景的小缺口不算。', J, 'zoom', key='deer_plain')
ev('7.4', '身体侧对画面，臀部在左、胸部在右', '鹿侧身站立，臀部在左，胸部和前腿在右；身体方向相反，或正对画面不满足。', J, key='deer_body')
ev('7.4+7.5', '头向后转，脸朝左', '鹿的脸和嘴鼻朝左；脸朝右或正对画面不满足。身体方向由“臀部在左”那一条判，本条只看脸的朝向。', J, key='deer_face')
ev('7.5', '脖子粗壮，从胸部向上竖起', '脖子粗壮，从胸部向上竖起；细长、平伸，或低头不满足。', J, 'zoom', key='neck')
ev('7.5', '头的右侧有一只竖起、向右上方伸出的大耳朵', '头的右侧有一只明显的大耳朵，向右上方伸出；没有不满足。', J, 'zoom', key='ear')
ev('7.6', '一对，从头顶向左右两边展开', '鹿头顶有一对角，向左右两边展开；没有角或只有一支不满足。', J, 'zoom', key='antler')
ev('7.6', '每支角分出四个细长的尖', '每支角都分出几个细长的尖，四个上下；是一根不分叉的角，或只有两个尖不满足。', J, 'zoom', members=['左边一支', '右边一支'], key='antler_n')
ev('7.6', '像两把张开的弧形树杈', '鹿角是弧形的，尖端向上弯；直直的短棍，或向下垂不满足。', J, 'zoom', members=['左边一支', '右边一支'], key='antler_up')
ev('7.6', '两支角合起来的宽度约为鹿身宽度的一半，高度约为鹿总高的四分之一', '鹿角高约为鹿总高的四分之一，合起来的宽度约为鹿身宽度的一半；小得几乎看不见，或比身体还大不满足。', PJ, 'zoom', key='antler_size')
ev('7.7', '背部接近水平，臀部圆润', '鹿的背部接近水平，臀部圆润；背部拱起、塌陷，或身体是方块、椭圆拼成的不满足。', J, 'zoom', key='back_line')
ev('7.7', '后面有一个很小的短尾尖', '臀部后面有一个很小的短尾巴；没有，或是一条长尾巴不满足。', J, 'zoom', key='tail')
ev('7.8', '四条，都能分清', '能分清四条腿；条数不对，或几条腿粘成一片不满足。', J, 'zoom', key='legs')
ev('7.8', '两条前腿在右边，并排竖直站立，靠得很近', '右边的两条前腿竖直并排，靠得很近，中间只有一条细缝；叉得很开，或明显弯折不满足。', J, 'zoom', key='fore')
ev('7.8', '靠左的一条向左后方斜着伸出', '左边两条后腿前后分开，靠左的一条向左后方斜着伸出；竖直站立，或两条后腿并在一起不满足。', J, 'zoom', key='hind_l')
ev('7.8', '靠右的一条膝盖处弯折', '靠右的那条后腿在关节处弯折；是一条直棍不满足。', J, 'zoom', key='hind_r')
ev('7.9', '靠右的那条后腿的蹄子完整，没有碰到洞口下沿，中间隔着一小条', '靠右的那条后腿的蹄子完整，没有碰到第二层的下边缘，中间隔着一小条；蹄子被切掉，或与下边缘贴住不满足。', J, 'zoom', key='hoof')
ev('7.10', '鹿在后排右边那棵树的前面，挡住它的中下部', '鹿挡在后排右边那棵深色树的前面，盖住它的中下部；树画在鹿的前面不满足。', J, 'zoom', key='occ_deer')

req('SR-09', '树和鹿投下的影子', 'cast_shadows', 'relation')
ev('5.6+6.8+7.11+3.4', '很窄的深色投影', '树和鹿的下方轮廓旁都有很窄的深色影子，落在后面的纸层、树或月亮上；没有影子不满足。', PJ, 'zoom', members=['后排的树（包括落在月亮上的影子）', '前排的树', '鹿'], key='cast')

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
    pre(KEYS['layers'], after('top_rim', 'rim', 'depth', 'inner_shape', 'inner_size', 'sky', 'shadow', 'soft', 'wide_shadow', 'l2', 'l3'), '确认没有一层套一层的纸雕；只是层数不对时，能对应上的照常判'),
    pre(KEYS['shadow'], after('soft', 'wide_shadow'), '确认各层都没有洞口内的阴影；只是最里层没有时，只阻断关于最里层的一条'),
    pre(KEYS['moon'], after('moon_pos', 'moon_round', 'moon_size', 'moon_c', 'moon_plain', 'moon_occ'), '确认没有月亮'),
    pre(KEYS['snow'], ids('SR-05', KEYS['snow']), '确认没有雪点；只是数量偏多或偏少时照常判'),
    pre(KEYS['back'], ids('SR-06', KEYS['back']) + after('moon_occ', 'occ_front', 'occ_deer', 'compare'), '确认没有后排的树；只缺一棵时只阻断那一棵的条件和成员'),
    pre(KEYS['front'], ids('SR-07', KEYS['front'], KEYS['conifer'], KEYS['ragged']), '确认没有前排的树；只缺一棵时只阻断那一棵的条件和成员；针叶树形和枝条按还在的树判'),
    pre(KEYS['deer'], ids('SR-08', KEYS['deer']), '确认没有鹿；画得不像时，能对应上的部位照常判'),
    pre(KEYS['antler'], after('antler_n', 'antler_up', 'antler_size'), '确认没有鹿角；只画了一支时只阻断缺少的那一支'),
    pre(KEYS['legs'], after('fore', 'hind_l', 'hind_r', 'hoof'), '确认分不出四条腿；仍能看出的腿照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user, 2026-12-28
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '纸雕层次、月亮和雪点', 'cap': 3.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05']},
    {'id': 'M3', 'name': '树和鹿', 'cap': 6.5, 'requirements': ['SR-06', 'SR-07', 'SR-08', 'SR-09']},
]
# input_full sections each module may draw from; section 1 holds both the page background and the papercut as a whole
SECTION = {'M1': {'1', 'M1'}, 'M2': {'1', '2', '3', '4'}, 'M3': {'5', '6', '7'}}
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-265',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-28“都按清单改”），来源改为最终 input.json 的段落（F1–F11、M1）。'},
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
                      'short': {'width': 844, 'height': 390},
                      'note': '1920×1080、500×800 和 844×390 只用于居中、大小、缩小和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '雪点、枝条、鹿角、鹿腿和阴影较细，给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '树是描图得来的，有零星碎片、小镂空和个别竖直的枝条切口；白树贴着纸雕外沿处有不到 1 像素的浅蓝细线。都不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按页面方向，鹿的部位也一样；层从外往里数。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用元素、内嵌 SVG 或画布绘制都可以，只看画面。',
        'members': '同一要求作用在几层纸、几棵树或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-28 定：“通过，上限按建议，开始第三步”。',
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
            '缩放': '不同视口下的大小和比例只由 SR-02 判，其余条件只看 1280×900。',
            '投影': '后排树、前排树和鹿投在后面的影子，包括落在月亮上的，只由 SR-09 判一次；各层边缘内侧的阴影由 SR-03 判。',
            '前后遮挡': '枝条挡月亮由 SR-04 判，前排树挡后排树由 SR-07 判，鹿挡后排树由 SR-08 判，雪点在后面由 SR-05 判，各判一次。',
            '树形': '四棵树的上尖下宽和枝条参差由 SR-07 判一次；后排的瘦高与前排的宽大由“前排更宽大”一条判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is referenced by at least one condition',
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
