"""Build eval_rules.json and the listing part of review.md for case-269.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F10, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-269-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

from final_sources import FS, paragraphs

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
FINAL = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR = 'functional_requirements'
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+\.\d+) (.+)', line)
    if m:
        ITEMS[m[1]] = (FR, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.4 375 宽的屏幕上约占五分之四': '由大小不变（SR-01.C9）带来',
    '2.1 天空约占画面高度的五分之三': '天空的下沿就是远层的浪，与远层的位置（SR-03.C4）是同一件事',
    '3.3 “越近越深”': '由三层各自的颜色（SR-03.C7 至 C9）带来',
    '3.6、3.7 “是远层的 2 倍”“是中层的 2 倍”，中层五个浪峰': '由各层圆弧的宽度（SR-04）带来',
    '4.4 从上到下为烟囱、船舱、船身': '由烟囱立在舱顶（SR-06.C2）、船舱在船身上面（SR-07.C1）带来',
    '7.3 后段连着船舱底边、延伸到船尾': '由船舱在船身上面（SR-07.C1）和船身贯穿整个船长（SR-10.C1）带来',
    '7.7 三个浪谷': '由中层圆弧的宽度（SR-04.C2）和饰带被隔成四段（SR-11.C9）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应部位的 4 倍放大截图（device_scale_factor 4）。', 'default', ['wide']),
    'size': (f'{W}、1920×1080 与窄屏 375×667 的默认状态，对比插画的尺寸。', 'default', ['wide', 'xwide', 'narrow']),
    'three': (f'{W}、1920×1080 与窄屏 375×667 的默认状态；滚动用真实的鼠标滚轮和键盘（End、方向键）试，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element'):
    R.append({'id': rid, 'dimension': 'static', 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='zoom', members=None, note=None, key=None, target=None):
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
         'kind': KIND[decider], 'decider': decider, 'viewport': samples[0], 'state': state,
         'required_objects': [target], 'sample_viewports': samples}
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


VIEWS = ['1280×900', '1920×1080', '375×667']
WAVES = ['远层', '中层', '近层']
STACKS = ['靠船头一根', '靠船尾一根']

# ================================================================ M1 page, picture frame and sky
req('SR-01', '页面与画面：底色、位置、大小、形状、画法', 'picture', 'region')
ev('1.1', '白色页面', '插画以外的页面为白色；灰色、蓝色或其他颜色不满足。', PJ, 'wide')
ev('1.1', '没有文字、按钮和其他元素', '页面上没有明显多余的内容，如标题、说明文字、按钮、灯塔、小岛或第二幅画；天空里多画的东西由 SR-02.C5 判。', PJ, 'wide')
ev('1.2', '正方形', '插画的画面为正方形；明显的长方形、圆形，或海天铺满整个页面不满足。', P, 'wide', key='square')
ev('1.2', '四角圆润，圆角半径约为边长的十分之一', '画面的四个角都是圆角，大小适中；直角、只有几个角是圆的，或圆得接近圆形不满足。', PJ, 'wide', key='corner')
ev('1.2', '天空和海水都铺满画面，超出圆角的部分被裁掉', '天空和海水一直铺到画面的边缘；画面里露出空白边，或海浪、船伸到画面的左右两边外面不满足。只是某一层浪没铺到边的，由 SR-03.C3 判。', PJ, 'wide', key='fill')
ev('1.2', '没有边框和投影', '画面四周没有边框，也没有投影。', PJ, 'wide', key='frame')
ev('1.3', '水平居中', '画面在页面左右居中；明显偏向一边不满足。', P, 'three', members=VIEWS, key='center')
ev('1.3', '紧靠页面顶部，只留一条很窄的空隙', '画面靠在页面顶部，上面只留很窄的一条空隙；画面在页面的上下正中，或上面空出一大块不满足。', P, 'wide', key='top')
ev('1.4', '页面变宽或变窄时，画面大小不变', '1920×1080 和 375×667 下画面的大小与 1280×900 时相同；跟着页面变大或变小不满足。', P, 'size', members=['1920×1080', '375×667'], key='fixed')
ev('1.4', '边长不到页面宽度的四分之一，约为页面高度的三分之一', '1280×900 下画面较小，边长约为页面高度的三分之一；占到页面高度的一半以上，或小得像图标不满足。', P, 'wide', key='size')
ev('1.5', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=VIEWS)
ev('1.6', '每个色块都是均匀的纯色', '海浪和船的每个色块都是一块平的颜色，没有渐变、高光、阴影和纹理。', PJ, 'zoom', members=['海浪', '船'], key='flat')
ev('1.6', '没有描边', '海浪和船都没有勾出轮廓线。船身、窗户本来就是黑色，不算描边。', J, 'zoom', key='outline')

req('SR-02', '天空', 'sky', 'region')
ev('2.2', '上深下浅的蓝色渐变', '天空为蓝色的渐变，上面深、下面浅；单一颜色，或上浅下深不满足。', PJ, 'wide', key='grad')
ev('2.2', '均匀的中蓝色', '天空的上部为中等明度的蓝色；藏青、紫色、浅天蓝或其他色系不满足。', PJ, 'wide', key='sky_top')
ev('2.2', '上面大约一半是均匀的中蓝色，往下逐渐变浅', '天空上面约一半颜色基本不变，下面一半才逐渐变浅；从顶边就开始均匀变浅，或只在贴近海面处才变不满足。没有渐变的已由 SR-02.C1 判，本条不重复扣。', PJ, 'wide', key='grad_hold')
ev('2.2', '到海面附近为浅天蓝色', '海面附近的天空为浅天蓝色；接近白色、橙色、粉色不满足。没有渐变的已由 SR-02.C1 判，本条不重复扣。', PJ, 'wide', key='sky_low')
ev('2.3', '没有云、太阳和海鸟', '天空里没有云、太阳、海鸟等多余的东西。', PJ, 'wide', key='sky_clean')

# ================================================================ M2 waves
req('SR-03', '三层海浪：层数、前后、位置、颜色、浪形', 'waves', 'element')
ev('3.1', '由远到近共三层', '海浪分三层，看得出三种颜色的浪；只有一两层，或多于三层不满足。', PJ, key='layers')
ev('3.1', '近的一层压在远的一层前面', '靠下的一层压在靠上的一层前面，浪尖盖住后面的一层；前后颠倒，或几层半透明地透在一起不满足。', J, key='order')
ev('3.1', '三层都横贯画面左右', '三层浪都从画面的左边铺到右边；有一层只在一侧，或到不了边不满足。远层被船挡住的一段不判。', PJ, members=WAVES, key='span')
ev('3.2+2.1', '远层的浪尖在画面高度约五分之三处', '远层的浪尖约在画面从上往下的五分之三处，上面都是天空；在画面正中以上，或低到画面高度的四分之三以下不满足。', P, 'wide', key='far_y')
ev('3.2', '中层比远层略低', '中层的浪尖比远层的略低，两层挨得很近，中间露出一条远层；一样高或更高不满足。', PJ, key='mid_y')
ev('3.2', '近层的浪尖在画面高度约十分之七处', '近层的浪尖约在画面从上往下的十分之七处；高到画面正中，或只剩底边窄窄一条不满足。盖到船身上由 SR-05.C9 判。', P, 'wide', key='near_y')
ev('3.3', '远层为偏紫的亮蓝色', '远层的浪为偏紫的亮蓝色；与天空同色、天蓝、绿色或藏青不满足。', PJ, key='far_c')
ev('3.3', '中层为深蓝色', '中层的浪为深蓝色，看得出是蓝的；浅蓝、天蓝、绿色或接近黑色不满足。', PJ, key='mid_c')
ev('3.3', '近层为接近黑色的藏青色', '近层的浪为很深的藏青色；中等明度的蓝色、绿色不满足。', PJ, key='near_c')
ev('3.4', '由一排相同的下凹圆弧首尾相接而成', '每层的上边缘都是下凹的圆弧，浪谷圆润，相邻两段在顶上接成朝上的尖峰；圆顶向上的波浪、起伏平滑的正弦线，或三角形锯齿不满足。浪峰顶端有极小的平头不算。', J, members=WAVES, key='shape')
ev('3.4', '一排相同的下凹圆弧', '同一层的圆弧一样宽；宽窄不一不满足。被船挡住和被画面边缘切断的圆弧不判。', PJ, members=WAVES, key='even_w')
ev('3.4', '同一层的浪峰一样高', '同一层的浪峰在一条水平线上；高低起伏不满足。', PJ, members=WAVES, key='even_h')

req('SR-04', '各层浪的大小', 'wave_sizes', 'element')
ev('3.5', '每个圆弧的宽度约为画面宽度的十分之一', '远层的每个圆弧约为画面宽度的十分之一；宽到五分之一，或细碎得像锯齿不满足。', P, key='far_w')
ev('3.6', '每个圆弧的宽度约为画面宽度的五分之一', '中层的每个圆弧约为画面宽度的五分之一；窄到十分之一，或宽到三分之一以上不满足。', P, key='mid_w')
ev('3.7', '每个圆弧的宽度约为画面宽度的五分之二', '近层的每个圆弧约为画面宽度的五分之二；窄到四分之一以下，或整个画面只有一个大弧不满足。', P, key='near_w')
ev('3.7', '画面内有两个浪峰，中间是一个完整的浪谷，左右各有一个被画面边缘切断的浪谷', '近层在画面中间是一个完整的浪谷，两个浪峰分在左右；画面中间是浪峰不满足。近层圆弧太窄、浪峰多于两个的，已由上一条判，本条不重复扣。', PJ, key='near_phase')
ev('3.7', '弧形比前两层扁', '近层的圆弧比远层和中层更扁、更平缓；一样弯，或近层反而更弯不满足。', PJ, key='flatness')
ev('3.8', '近层浪谷以下全部是藏青色，一直铺到画面底边', '近层的浪谷以下是一整片近层的颜色，一直铺到画面底边；露出别的颜色、空白或又一层浪不满足。', PJ, key='near_fill')

# ================================================================ M3 ship
req('SR-05', '轮船整体：位置、大小、朝向、与海浪的前后关系', 'ship', 'element')
ev('4.1', '一艘', '画面里有一艘轮船，一眼能认出是船；没有船，或不止一艘不满足。', PJ, 'wide', key='ship')
ev('4.1', '在画面中部，左右大致居中', '船在画面的左右居中，两边都留有一段海面；贴着一侧，或被画面边缘切断不满足。', P, 'wide', key='ship_x')
ev('4.2', '船长约为画面宽度的十分之七', '船长约为画面宽度的十分之七；不到一半，或几乎顶到两边不满足。', P, 'wide', key='ship_w')
ev('4.2', '从烟囱顶到露出水面的船底，高度约为画面高度的十分之三', '船露出水面的部分（到烟囱顶）约为画面高度的十分之三；矮到五分之一以下，或高到一半不满足。', P, 'wide', key='ship_h')
ev('4.3', '正侧面', '船是正侧面，只看到一个侧面；画出甲板顶面或带透视的斜侧面不满足。', J, key='side')
ev('4.3', '船头朝页面左侧', '船头朝左；朝右不满足。', J, 'wide', key='face')
ev('4.5', '远层的浪在船后面，只在船头和船尾两侧露出来', '远层的浪在船的后面，被船挡住；远层的浪画在船身前面不满足。', J, key='occ_far')
ev('4.5', '中层的浪在船前面，盖住船底', '中层的浪在船的前面，盖住船身的底部；船浮在浪的上面、船底全部露出，或浪都在船后面不满足。', J, key='occ_mid')
ev('4.5', '近层的浪比船底低，不碰到船', '近层的浪尖低于露出的船底，中间隔着中层的浪；近层的浪也盖到船身上不满足。', PJ, key='occ_near')

req('SR-06', '两根烟囱', 'stacks', 'element')
ev('5.1', '两根', '船上有两根烟囱；没有烟囱，或数量不是两根不满足。', PJ, key='stacks')
ev('5.1', '立在白色船舱的顶上，底部紧贴舱顶', '烟囱立在白色船舱的顶上，底部贴着舱顶；悬空，或立在黑色船身上不满足。', PJ, members=STACKS, key='stack_on')
ev('5.1', '两根合起来大致在舱顶中间、略偏船尾', '两根烟囱在舱顶的中间一带；挤在舱顶最前端或最后端，或分立在两头不满足。', P, key='stack_x')
ev('5.1', '间距很窄，约为一根烟囱宽度的四分之一', '两根烟囱挨得很近，中间只有一条窄缝；隔开一根烟囱那么宽，或连在一起不满足。', P, key='stack_gap')
ev('5.2', '两根完全相同', '两根烟囱的高度、粗细和样子相同；一高一低，或样子不同不满足。', PJ, key='stack_same')
ev('5.2', '高度约为宽度的 1.5 倍', '烟囱较粗短，高约为宽的 1.5 倍；细长的管子，或宽比高大不满足。', P, members=STACKS, key='stack_ratio')
ev('5.2', '比白色船舱高', '烟囱的高度大于白色船舱的高度；比船舱矮不满足。', P, key='stack_tall')
ev('5.2', '顶边和底边水平，两侧互相平行', '烟囱的轮廓是四边形，顶边水平、两侧平行；上细下粗、顶端是圆口或斜切不满足。', PJ, members=STACKS, key='stack_shape')
ev('5.2', '整体向船尾方向倾斜约 12 度', '烟囱向船尾一侧倾斜；直立，或倒向船头不满足。', PJ, members=STACKS, key='stack_lean')
ev('5.2', '倾斜约 12 度', '烟囱只是稍微倾斜；斜得像要倒下不满足。直立或方向相反的已由上一条判，本条不重复扣。', P, members=STACKS, key='stack_angle')
ev('5.3', '顶部约五分之二为鲜红色', '烟囱的顶部为鲜红色；没有红色，或是橙色、粉色、暗红不满足。', PJ, members=STACKS, key='stack_red')
ev('5.3', '下面为黑色', '烟囱红色以下的部分为黑色；其他颜色不满足。', PJ, members=STACKS, key='stack_black')
ev('5.3', '顶部约五分之二', '红色占烟囱高度的将近一半；只有顶端一条细边，或占了大半根不满足。', P, members=STACKS, key='stack_share')
ev('5.3', '分界线水平', '红色与黑色的分界线是水平的；随烟囱斜着，或是弧线不满足。', PJ, members=STACKS, key='stack_line')

req('SR-07', '白色船舱', 'cabin', 'element')
ev('6.1+4.4', '在烟囱和船身之间', '黑色船身的上面有一层船舱，紧贴船身；没有船舱、分成好几层，或悬在船身上方不满足。', PJ, key='cabin')
ev('6.2', '白色', '船舱为白色；灰色、黄色或其他颜色不满足。', PJ, key='cabin_c')
ev('6.1', '长度约为船长的五分之三', '船舱的长度约为船长的五分之三；不到五分之二，或几乎与船一样长不满足。', P, key='cabin_w')
ev('6.1', '船尾一侧留出一段没有船舱的船身，约为船长的五分之一', '船舱后面留出一段没有船舱的船身，约为船长的五分之一；船舱一直顶到船尾，或后面空出一大半不满足。船舱太长造成的已由上一条（SR-07.C3）判，本条不重复扣。', P, key='cabin_x')
ev('6.2', '上窄下宽的梯形', '船舱是上窄下宽的梯形；长方形、圆弧顶，或上宽下窄不满足。前下角被船头挡住不算。', PJ, key='cabin_shape')
ev('6.2', '前后两侧对称地向内倾斜', '船舱前后两侧倾斜的程度相同；一侧直立一侧倾斜，或明显一缓一陡不满足。不是梯形的已由上一条判，本条不重复扣。', PJ, key='cabin_sym')

req('SR-08', '圆形舷窗', 'portholes', 'element')
ev('6.3', '三个', '船舱上有三个舷窗；没有舷窗，或数量不是三个不满足。驾驶室窗不算在内。', PJ, key='ports')
ev('6.3', '在船舱中段排成水平的一行', '三个舷窗在船舱的中段；挤在最前端或最后端不满足。', P, key='port_x')
ev('6.3', '水平的一行', '三个舷窗排成水平的一行；高低错开不满足。', P, key='port_row')
ev('6.3', '上下居中', '舷窗在船舱高度的中间；贴着舱顶或舱底不满足。', P, key='port_y')
ev('6.3', '大小相同', '三个舷窗一样大。', P, key='port_same')
ev('6.3', '直径约为船舱高度的三分之一', '舷窗的直径约为船舱高度的三分之一；小得像一个点，或几乎顶满船舱不满足。', P, key='port_d')
ev('6.3', '间隔基本相等', '三个舷窗的间隔基本相等；一宽一窄不满足。', P, key='port_even')
ev('6.3', '约等于一个舷窗的直径', '舷窗之间的空隙约为一个舷窗的直径；挨在一起，或隔得很开、铺满整个船舱不满足。', P, key='port_gap')
ev('6.3', '黑色实心圆', '舷窗都是圆形；方形或长圆形不满足。', PJ, key='port_round')
ev('6.3', '黑色实心', '舷窗是实心的黑色；空心圆环，或蓝色、黄色等其他颜色不满足。', PJ, key='port_c')

req('SR-09', '驾驶室窗', 'bridge_window', 'element')
ev('6.4', '一个，在船舱靠船头一端的上半部分', '船舱靠船头的一端有一个驾驶室窗；没有，或在船尾一端不满足。', PJ, key='bridge')
ev('6.4', '上半部分', '驾驶室窗在船舱的上半部分；在下半部分不满足。', P, key='bridge_y')
ev('6.4', '前端贴着船舱的前侧斜边', '驾驶室窗的前端贴着船舱的前侧斜边，看上去开在船舱的最前面；与斜边之间隔着一段白色不满足。稍微伸出斜边一点可以。窗不在船头一端的已由 SR-09.C1 判，本条不重复扣。', J, key='bridge_front')
ev('6.4', '横向的细长平行四边形，长度约为高度的 3 倍', '驾驶室窗是横向的细长条，长约为高的 3 倍；圆形、方块或竖长条不满足。', PJ, key='bridge_ratio')
ev('6.4', '高度约为船舱高度的四分之一', '驾驶室窗的高度约为船舱高度的四分之一；细成一条线，或占了船舱一半高不满足。', P, key='bridge_h')
ev('6.4', '上端向船尾方向倾斜，与船舱前侧斜边的倾斜方向一致', '驾驶室窗的两端是斜的，上端偏向船尾，与船舱前侧斜边同向；两端竖直，或斜向相反不满足。', PJ, key='bridge_lean')
ev('6.4', '黑色', '驾驶室窗为黑色；其他颜色不满足。', PJ, key='bridge_c')

req('SR-10', '船身的轮廓', 'hull', 'element')
ev('7.1', '在船舱下面，横贯整个船长', '船舱下面是一条船身，从船头一直贯穿到船尾；没有船身，或断成几截不满足。', PJ, key='hull')
ev('7.1', '黑色', '除红色饰带外，船身为黑色；蓝色、棕色、灰色不满足。', PJ, key='hull_c')
ev('7.1', '前缘从最前端的尖角向后下方斜着收进水里', '船头的最前端是上面的一个尖角，前缘从这里向后下方斜着收进水里；船头是竖直的、圆的，或下面比上面更靠前不满足。', PJ, key='bow')
ev('7.1', '约 45 度', '船头前缘的斜度约为 45 度；陡得接近竖直，或平缓得接近水平不满足。前缘不是斜的已由上一条判，本条不重复扣。', P, key='bow_angle')
ev('7.1', '船尾的边缘竖直', '船尾的边缘是竖直的；斜的或圆弧形不满足。', PJ, key='stern')
ev('7.2', '靠船头的一段比后面高出一截', '船身靠船头的一段比后面高出一截；整条船身一样高，或后面更高不满足。', PJ, key='fore')
ev('7.2', '约为船长的十分之三', '高出的一段约为船长的十分之三；只有船头一小点，或超过船长的一半不满足。', P, key='fore_len')
ev('7.2+7.3', '顶边水平', '船头高出的一段和后段的顶边都是水平的；弯曲或向一头翘起不满足。', PJ, members=['船头一段', '后段'], key='top_flat')
ev('7.2', '用一小段斜线降到后面船身的高度', '高出的一段在后端用一小段斜线降下来；是竖直的台阶，或从船头一路缓缓降到船尾不满足。', J, key='fore_slope')
ev('7.2', '挡住了白色船舱前下方的一角', '高出的一段挡住白色船舱前下方的一角；船舱完整地露在前面，或两者完全错开不满足。没有高出一段的已由 SR-10.C6 判，本条不重复扣。', J, key='fore_occ')

req('SR-11', '船身上的红色饰带', 'stripe', 'element')
ev('7.4', '一条，从船头前缘水平地延伸到船尾', '船身上有一条饰带，从船头前缘一直到船尾；没有饰带、有好几条，或只有半截不满足。被浪尖隔断不算断开。', PJ, key='stripe')
ev('7.5+7.4', '前后两段的下边缘在同一条水平线上', '饰带是水平的，前后两段的下边缘在同一条水平线上；倾斜、弯曲，或下边缘有台阶不满足。', PJ, key='stripe_flat')
ev('7.4', '与烟囱顶部同样的鲜红色', '饰带为鲜红色，与烟囱顶部的红色相同；橙色、暗红、白色或其他颜色不满足。', PJ, key='stripe_c')
ev('7.5', '船头一段较粗，约为后段的 2 倍', '饰带在船头一段明显比后段粗，约为 2 倍；前后一样粗，或后段更粗不满足。', PJ, key='stripe_w')
ev('7.5', '粗细变化处的上边缘是一小段斜线，与船头甲板后端的斜线方向一致', '饰带由粗变细的地方，上边缘是一小段斜线，从前上斜到后下；是竖直的台阶，或整条慢慢变细不满足。前后一样粗的已由上一条判，本条不重复扣。', J, key='stripe_step')
ev('7.6', '上面的黑色比饰带宽', '饰带上面留有一段黑色船身，比饰带宽；饰带贴着船身的上边缘，或上面只剩一条细黑边不满足。', PJ, key='stripe_top')
ev('7.7+7.6', '只在三个浪谷里露出弧形的黑色船底', '饰带下面还有黑色的船底，在浪谷里露出弧形的一块；浪谷里只看到红色，或看不到船底不满足。', J, key='bottom')
ev('7.7', '三个浪峰向上伸到红色饰带', '中层的浪峰向上伸到饰带上，把它隔断；浪尖都在饰带下面，或把饰带整条盖住不满足。浪都在船后面的已由 SR-05.C8 判，本条不重复扣。', PJ, key='cut')
ev('7.7', '把饰带隔成四段', '饰带被三个浪峰隔成四段；段数明显不对不满足。中层圆弧宽度不对（SR-04.C2）、浪都在船后面（SR-05.C8）或浪尖没有伸到饰带（SR-11.C8）造成的，本条不重复扣。', PJ, key='cut_n')

# ================================================================ dependencies, modules, output
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}
PARA = paragraphs(CASE)
assert list(FS) == list(EV)
for k, e in EV.items():
    para, quote, basis = FS[k]
    refs = para.split('+')
    assert all(any(q in PARA[p] for p in refs) for q in quote.split('；；')), (k, quote)
    e['input_full_refs'] = e['source_refs']
    e['source_refs'], e['source_quote'] = refs, quote
    e['source_basis'] = ('推断：' + basis) if basis else '明确写出'


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


def after(*keys):
    return [KEYS[k] for k in keys]


SHIP = [k for rid in ('SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11') for k in ids(rid)]
prerequisites = [
    pre(KEYS['ship'], [k for k in SHIP if k != KEYS['ship']], '确认没有船；只是画得不像时，能对应上的部位照常判'),
    pre(KEYS['layers'], after('order', 'mid_y', 'near_y', 'mid_c', 'near_c', 'mid_w', 'near_w', 'near_phase', 'flatness', 'near_fill', 'occ_far', 'occ_mid', 'occ_near', 'bottom', 'cut', 'cut_n'),
        '确认缺少某一层浪；只阻断缺少的那一层对应的条件，多出一层时照常判'),
    pre(KEYS['stacks'], ids('SR-06', KEYS['stacks']), '确认没有烟囱；只缺一根时只阻断缺少的那一根，两根之间的比较和间距也算阻断'),
    pre(KEYS['cabin'], after('cabin_c', 'cabin_w', 'cabin_x', 'cabin_shape', 'cabin_sym', 'fore_occ', 'stack_on', 'stack_x', 'stack_tall') + ids('SR-08') + ids('SR-09'), '确认没有船舱；船舱分成好几层时按最下面一层照常判'),
    pre(KEYS['ports'], ids('SR-08', KEYS['ports']), '确认没有舷窗；只是数量不对时照常判'),
    pre(KEYS['bridge'], ids('SR-09', KEYS['bridge']), '确认没有驾驶室窗；只是位置不对时照常判'),
    pre(KEYS['hull'], ids('SR-10', KEYS['hull']) + ids('SR-11'), '确认没有船身'),
    pre(KEYS['fore'], after('fore_len', 'fore_slope'), '确认船头没有高出的一段'),
    pre(KEYS['stripe'], ids('SR-11', KEYS['stripe'], KEYS['bottom']), '确认没有饰带；有几条时按最明显的一条照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
MODULES = [  # caps set by the user 2026-12-28
    {'id': 'M1', 'name': '页面与天空', 'cap': 1.0, 'requirements': ['SR-01', 'SR-02']},
    {'id': 'M2', 'name': '海浪', 'cap': 3.0, 'requirements': ['SR-03', 'SR-04']},
    {'id': 'M3', 'name': '轮船', 'cap': 6.0, 'requirements': ['SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11']},
]
SECTION = {'M1': {'1', '2'}, 'M2': {'3'}, 'M3': {'4', '5', '6', '7'}}  # whole input_full sections
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-269',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。评测做到 GT 自检停。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-28“都按清单改”），来源改为最终 input.json 的段落（F1–F10）。'},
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
                      'note': '1920×1080 和 375×667 只用于居中、大小不变和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '插画只有约 300 像素见方，窗户、饰带和浪尖都很小，给 Judge 附整幅插画和船的 4 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '远层的浪尖放大后是一小段平顶（约 2 像素），驾驶室窗的左上角比船舱斜边伸出约 1 像素。都不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '船头朝页面左侧；“前”指船头方向，“后”指船尾方向。海浪的远层在最上面，近层在最下面。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用元素、内嵌 SVG 或画布绘制都可以，只看画面。',
        'members': '同一要求作用在几层浪、两根烟囱或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-28 定：“通过，按建议分值”。',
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
            '大小': '不同视口下的大小由 SR-01.C9 判，其余大小和比例只看 1280×900。',
            '浪的位置': '远层浪尖的高度就是天空的下沿，只由 SR-03.C4 判。',
            '前后遮挡': '三层浪之间由 SR-03.C2 判；船与各层浪由 SR-05.C7 至 C9 判；浪尖隔断饰带由 SR-11.C8、C9 判。',
            '没有渐变或倾斜时': '方向已经不满足的，程度不再另扣，见 SR-02.C3、C4，SR-06.C10，SR-07.C6，SR-10.C4，SR-11.C5。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-28',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is referenced by a condition or listed in granularity_policy.consequences',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['independent review', 'GT self-test', 'Judge run', 'API calls']},
    'evidence_count': {'static': len(EV), 'dynamic': 0, 'total': len(EV)},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input 段落 | input_full 条目 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])}{'（推断）' if e['source_basis'] != '明确写出' else ''} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
used = {x for e in EV.values() for x in e['input_full_refs']}
print('items without a condition:', sorted(set(ITEMS) - used))
print('requirements', len(R), 'evidence', len(EV), 'merged', sum('members' in e for e in EV.values()),
      {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
