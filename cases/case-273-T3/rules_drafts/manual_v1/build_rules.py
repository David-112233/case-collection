"""Build eval_rules.json and the listing part of review.md for case-273 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs, M prefix = motion_constraints); since step 4 source_refs and
source_quote point to the final input.json, taken from final_sources.py.
Run from the repo root: python cases/case-273-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'4.1', '4.2', '4.3', 'M2.1', 'M2.2'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) ?(.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# facts that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.3 “俯角约 30 度”、“竖直棱边在画面上往下略微收拢”': '由斜上方俯视（SR-02.C1）和近大远小（SR-02.C2）带来，角度本身不单独判',
    '1.4 “最远的一个角在上方，被宝箱挡住”': '由地面的朝向（SR-02.C3）和宝箱的位置带来',
    '1.5 场景的高度约为页面高度的三分之二': '由场景的宽度（SR-03.C3）和视角带来',
    '1.8 “所有的面都是不透明的纯黑色”': '颜色归 SR-06.C8 和 SR-04.C6，不透明归 SR-06.C9',
    '2.1 “正方形”': '由三行三列（SR-04.C2）和每格都是正方形（SR-04.C3）带来',
    '2.4 “远处的线比近处的细”': '由近大远小（SR-02.C2）带来',
    '3.3 “正面都朝向画面右下方”': '盖着时前后看不出区别，由箱盖翻开的方向判（DR-02.C1）',
    '3.4 “列与列之间的空隙约为宝箱前后厚度的一倍半”、3.5 “列与列之间互不遮挡”': '由每格居中（SR-05.C3）、宝箱的长厚比（SR-06.C4）和前后空隙（SR-05.C6）带来',
    '4.1.3、4.2.1 能看到哪些面、各面是长方形或正方形': '由视角、朝向和箱体比例（SR-06.C4、C5）带来',
    '4.2.3 “同一个面的边框粗细一致”': '透视下粗细本来就有变化，只在 SR-07.C3 里判大致粗细',
    '4.3.1 “六块”、4.3.3 “半个十二边形”': '静止画面里只能看到五块，由 SR-08.C2 判；半圆拱的高度由 SR-06.C6 判',
    'M2.1.1 “立起的高度与箱体高度接近”': '由箱盖的厚度与箱体相同（SR-06.C3、C5）和翻开的角度（DR-02.C3）带来',
    'M2.1.3 “顶部能看到一小部分弧面外侧”': '由箱盖的形状和视角带来',
}

W = '宽屏 1280×900'
Z = '给 Judge 附宝箱的 3 倍放大截图（device_scale_factor 3）'
VP = {
    'wide': (f'{W} 默认状态（九个宝箱全部盖着）。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；{Z}。', 'default', ['wide']),
    'pair': (f'{W} 与 1920×1080 两个视口的默认状态。', 'default', ['wide', 'xwide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸。', 'default', ['wide', 'xwide']),
    'small': (f'窄屏 375×667 与矮屏 1280×640 的默认状态，与{W}对比。', 'default', ['wide', 'narrow', 'short']),
    'four': (f'{W}、1920×1080、375×667 与 1280×640 四个视口的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow', 'short']),
    'each': (f'{W}；每次重新加载后点击一个宝箱露在外面的箱体或箱盖，九个各试一次，逐次采证。', 'click', ['wide']),
    'spots': (f'{W}；对画面右下方最近的宝箱，每次重新加载后点一个位置采证；后两个位置先打开宝箱再点。', 'click', ['wide']),
    'seq': (f'{W}；点击最近的宝箱后，以及再次点击后，动作后约 0.1 秒与 1.5 秒各采证一次。', 'click_sequence', ['wide']),
    'keep': (f'{W}；点击最近的宝箱一次，指针移到黑色背景上，等待 2 秒后采证。', 'clicked', ['wide']),
    'back': (f'{W}；点击最近的宝箱一次，再点击一次，指针移到黑色背景上采证，与最初的默认画面对比。', 'click_twice', ['wide']),
    'all': (f'{W}；从默认状态逐个点击九个宝箱，每点一次采证一次，直到全部打开。', 'click_all', ['wide']),
    'allzoom': (f'{W}；九个宝箱全部打开后采证；{Z}。', 'click_all', ['wide']),
    'openzoom': (f'{W}；只打开画面右下方最近的宝箱、指针移到黑色背景上采证，重新加载后再只打开左列最近的宝箱采证；{Z}。', 'clicked', ['wide']),
    'idle': (f'{W}；全部盖着时，以及打开最近的宝箱后，各间隔 2 秒连续截图。', 'idle', ['wide']),
    'hover': (f'{W} 默认状态；指针从黑色背景移到最近的宝箱上，前后各采证一次。', 'hover', ['wide']),
    'blank': (f'{W} 默认状态；分别点击地面上没有宝箱的空地和场景外的黑色背景，前后各采证一次。', 'click', ['wide']),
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
V4 = ['1280×900', '1920×1080', '375×667', '1280×640']
NEAR = '因远近不同造成的大小和粗细差别不影响本条。'

req('SR-01', '背景与页面', 'page', 'region')
ev('1.2', '均匀的纯黑色', '整页背景是均匀的纯黑色；其他颜色、渐变或纹理不满足。', PJ)
ev('1.1', '没有文字、按钮和其他元素', '页面上没有明显多余的内容，如标题、说明文字、按钮或另外的物体。宝箱自身多出的装饰由 SR-06.C7 判。', PJ)
ev('1.7', '页面固定为一屏，不出现滚动条', '四个视口下都没有滚动条，也不能滚动。窄屏、矮屏因为场景没有缩小而能滚动的，由 SR-03.C5 判，不在本条重复扣分。', P, 'four', members=V4)

req('SR-02', '视角', 'scene.view', 'relation')
ev('1.3+4.1.3', '从斜上方俯视', '视线从斜上方俯视：能同时看到宝箱的顶部和侧面，地面是一个铺开的平面；正俯视（看不到箱体侧面）或接近平视（地面压成一条线）不满足。', J)
ev('1.3+3.2+2.1', '有明显的近大远小', '有明显的近大远小：最近的一个宝箱在画面上约为最远一个的两倍大；远近的宝箱看起来一样大，或悬殊到四倍以上不满足。', PJ)
ev('1.4', '一个角朝向观看者', '地面转了一个角度：一个角朝向观看者，在场景的最下方，另外两个角分别在画面左侧和右侧；地面的一条边正对观看者、与页面底边平行不满足。', PJ)
ev('1.4', '位于画面下方偏右', '地面最靠近观看者的角在场景中间偏右，左下方的边因此比右侧的边长；这个角在正中或偏左不满足。没有角朝向观看者的由 C3 判，不在本条重复扣分。', PJ)

req('SR-03', '场景在页面中的位置与大小', 'scene.placement', 'relation')
ev('1.5', '左右大致居中（略偏左）', '场景整体在页面中左右大致居中，略偏左或略偏右都可以；明显靠向一侧不满足。', P)
ev('1.5', '上下居中', '场景整体在页面中上下大致居中；明显靠近页面顶部或底部不满足。', P, 'pair', members=['1280×900', '1920×1080'])
ev('1.5', '场景的宽和高分别约为页面宽和高的三分之二', '1280×900 下，场景的宽度约为页面宽度的三分之二；不到一半，或几乎占满页面宽度不满足。', P)
ev('1.6', '页面更大时，场景大小不变', '页面从 1280×900 变到 1920×1080 时，场景大小不变；跟着放大不满足。', P, 'xwide')
ev('1.6', '页面较窄（宽不足 980）或较矮（高不足 720）时，整个场景等比缩小，不变形', '页面变窄到 375×667、变矮到 1280×640 时，整个场景都等比缩小、完整显示；大小不变而被裁掉，或只压缩一个方向而变形不满足。', PJ, 'small', members=['375×667', '1280×640'])

req('SR-04', '地面', 'ground', 'region')
ev('2.1+1.1', '平放在宝箱下方', '宝箱下方有一块用线条画出的平放的地面；没有地面不满足。', J, key='ground')
ev('2.2', '平分成三行三列，共九个', '地面分成三行三列共九个格子；行数或列数不同不满足。被宝箱挡住的部分按露出的线推断。', J, 'zoom')
ev('2.2+2.1', '大小相同的正方形格子', '九个格子是大小相同的正方形，按透视推断；格子明显是长方形，或大小不一不满足。', J, 'zoom')
ev('2.3', '亮绿色，略微偏黄', '地面的线条是亮绿色，略微偏黄；黄色、青色、暗绿或别的颜色不满足。纯绿到黄绿都可以。', PJ, 'zoom')
ev('2.4', '格子之间的分隔线比最外圈的边线粗，约为两倍', '远近相当的地方相比，格子之间的分隔线比最外圈的边线粗，约为两倍；一样粗，或最外圈更粗不满足。两条线之间极细的暗缝不影响本条。' + NEAR, PJ, 'zoom')
ev('2.5', '格子内部为黑色', '格子内部是黑色，与页面背景分不出来；填了别的颜色、渐变或纹理不满足。', PJ)

req('SR-05', '九个宝箱的排布', 'chests.layout', 'relation')
ev('3.1+1.1', '九个', '页面上有九个宝箱；数量不同不满足。', PJ, key='nine')
ev('3.1+3.4', '每个格子里放一个', '每个格子里放一个宝箱，在画面上从左到右成三列、每列前后三个；有的格子空着、一个格子里有两个，或宝箱压在格子的分隔线上不满足。只是因为宝箱数量不对而多出空格的，由 C1 判，不在本条重复扣分。', J, 'zoom')
ev('3.1', '放在格子的正中央', '宝箱在自己格子的正中央；明显偏向格子的一边或一角不满足。压在分隔线上的由 C2 判，不在本条重复扣分。', PJ, 'zoom')
ev('3.2', '九个宝箱的形状、颜色和实际大小完全相同', '九个宝箱的形状、颜色和实际大小都相同；有的形状、颜色不同，或按远近推断后仍明显更大或更小不满足。', J, 'zoom')
ev('3.3', '长边都沿画面的左下至右上方向', '九个宝箱朝向一致，长边都与地面从左下往右上的一组格线平行；长边沿另一组格线、斜放，或朝向不一不满足。按与格线的关系判；地面自身转的角度不对由 SR-02.C3 判，不在本条重复扣分。', J, 'zoom')
ev('3.4', '约为宝箱长度的四分之一', '同一列前后两个宝箱之间的空隙较小，约为宝箱长度的四分之一；碰在一起，或空隙超过宝箱长度的一半不满足。按地面上的距离推断，不按画面上的遮挡判。', PJ, 'zoom')
ev('3.5', '近处的宝箱挡住后一个宝箱端面的左侧部分', '近处的宝箱画在远处的宝箱前面，挡住后一个宝箱端面的左侧部分；远处的宝箱盖在近处的上面不满足。因为各面透明、能看穿造成的，由 SR-06.C9 判，不在本条重复扣分。', J, 'zoom')

req('SR-06', '宝箱的组成与画法', 'chest', 'element')
ev('4.1.1', '下方是长方体箱体', '宝箱下方是一个立体的长方体箱体；没有箱体、只是平面图形，或是别的形状不满足。', J, 'zoom', key='box')
ev('4.1.1', '上方是拱形箱盖', '宝箱上方有一个向上拱起的箱盖；没有箱盖，或是平盖、尖顶不满足。拱面是折面还是曲面由 SR-08.C1 判。', J, 'zoom', key='lid')
ev('4.1.1', '箱盖正好盖在箱体上，长度和前后厚度都与箱体相同', '箱盖与箱体对齐，长度和前后厚度都与箱体相同，两者之间没有空隙；箱盖悬空、歪斜，或明显伸出、缩进箱体不满足。', PJ, 'zoom')
ev('4.1.2+4.2.1', '箱体的长度约为前后厚度的 2 倍', '箱体的长度约为前后厚度的 2 倍；接近正方，或超过 3 倍不满足。按透视推断。', PJ, 'zoom')
ev('4.1.2+4.2.1', '高度与前后厚度相同', '箱体的高度与前后厚度接近，端面看上去是正方形；高度不到厚度的七成，或超过厚度的 1.4 倍不满足。按透视推断。', PJ, 'zoom')
ev('4.1.2+4.3.1+4.3.3', '箱盖的高度约为箱体高度的一半', '箱盖拱起的高度约为箱体高度的一半，两端是半圆形的轮廓；不到三成（扁平），或与箱体差不多高不满足。没有拱起的由 C2 判，不在本条重复扣分。', PJ, 'zoom')
ev('4.1.1', '没有锁扣、把手、箱脚和花纹', '宝箱上没有锁扣、把手、箱脚和别的花纹；有其中任何一样不满足。边框，以及箱盖上由边框并成的粗条不算花纹。', J, 'zoom')
ev('4.2.2+4.3.2+4.3.4+1.8', '每个面都是黑色', '箱体和箱盖的每个面都是黑色，只有边框带颜色；填了别的颜色，或各面有明暗深浅变化不满足。', PJ, 'zoom', members=['箱体的面', '箱盖的弧面', '箱盖的端面'])
ev('1.8+3.5', '近处的面会挡住后面的线条，不是能看穿的线框', '宝箱的面是不透明的，挡住身后的东西；能透过宝箱看到它背面的棱线、地面线条或后面的宝箱不满足。', J, 'zoom')
ev('1.8', '线条为均匀的纯色，边缘清晰，没有光晕、渐变、投影和明暗变化', '所有线条都是边缘清晰的均匀纯色；带发光、模糊或渐变不满足。边缘轻微的锯齿不影响本条。', PJ, 'zoom', members=['地面的线条', '箱体的边框', '箱盖的边框'])
ev('1.8', '没有光晕、渐变、投影和明暗变化', '宝箱在地面和其他宝箱上没有投影；有看得见的阴影不满足。', J, 'zoom')

req('SR-07', '箱体的边框', 'chest.box', 'element')
ev('4.2.2', '四周有一圈', '箱体的面四周各有一圈完整的边框，棱边都勾出来；缺边不满足。被挡住的部分不计。', J, 'zoom', members=['正面', '端面'])
ev('4.2.2', '蓝紫色', '箱体边框是蓝紫色；纯蓝、天蓝、偏红的紫色或别的颜色不满足。', PJ, 'zoom')
ev('4.2.3', '约为箱体高度的二十分之一', '箱体的边框是细线，近处宝箱上约为箱体高度的二十分之一；粗到十分之一以上，或细到几乎看不清不满足。' + NEAR, PJ, 'zoom')
ev('4.2.3', '两条边框并在一起，看起来更粗', '箱体正面与端面相接的那条竖棱比面上其他的竖边粗；一样粗不满足。两条线之间极细的暗缝不影响本条。', PJ, 'zoom')

req('SR-08', '箱盖的弧面与端面', 'chest.lid', 'element')
ev('4.3.1', '是有棱角的折面，不是光滑的曲面', '箱盖的拱面由平面折成，端面的轮廓能看出折角；是光滑的圆弧不满足。', J, 'zoom')
ev('4.3.1', '能看到其余五块', '箱盖的拱面能看到五块沿长度方向的细长平面，其中最靠后的一块只露出很窄的一条，看到四块或五块都算满足；三块以下或六块以上不满足。做成光滑曲面的由 C1 判，本条按亮蓝色粗条隔出的块数判。', J, 'zoom')
ev('4.3.1', '同样大小', '各块细长平面的实际大小相同，都与宝箱等长；有的明显更宽或更短不满足。因倾斜和远近造成的宽窄差别不影响本条。', J, 'zoom')
ev('4.3.2', '相邻两块的边框并在一起，形成沿宝箱长度方向的亮蓝色粗条，与黑色细长条相间', '拱面上沿宝箱长度方向是粗条和黑色细长条相间，粗条由相邻两块的边框并成，明显比单条边框粗；没有条纹、条纹横着绕过箱盖，或只是一条条细线不满足。颜色由 C5 判。两条线之间极细的暗缝不影响本条。', J, 'zoom', key='stripes')
ev('4.3.2', '亮蓝色（天蓝色）', '拱面边框是亮蓝色（天蓝色）；深蓝、蓝紫、青绿或别的颜色不满足。', PJ, 'zoom')
ev('4.3.3+4.1.3', '底边平直，与箱体端面的顶边等宽并相接，上方的折线与六块平面的边缘重合', '箱盖朝画面左下的一端是封住的：一个底边平直、上缘沿着拱面的端面，正好与箱体端面的顶边相接；一端敞开，或端面与拱面对不上不满足。', J, 'zoom', key='cap')
ev('4.3.4', '深蓝色细边，比弧面的亮蓝色更深', '箱盖端面的边是蓝色，纯蓝到深蓝都可以；天蓝、蓝紫或别的颜色不满足。只判端面的边自己的颜色，不和拱面比。', PJ, 'zoom')
ev('4.3.4', '也比箱体的边框更细', '箱盖端面的边比同一端箱体端面的边框细；一样粗或更粗不满足。', PJ, 'zoom')

# ================================================================ dynamic
NINE = [f'{c}{d}' for c in ('左列', '中列', '右列') for d in ('最近的', '中间的', '最远的')]
req('DR-01', '开关宝箱', 'chest.toggle', 'interaction', 'dynamic')
ev('M1.1+M1.2', '点击任意一个宝箱', '九个宝箱每一个点击后都能打开；有的点了没有反应不满足。', PJ, 'each', members=NINE, key='open')
ev('M1.1+M1.4', '点在箱体或箱盖的任何位置都可以，包括黑色的面', '点在宝箱的不同位置都有效：盖着时点箱体、点箱盖都能打开，打开后点箱体、点翻开的箱盖都能合上；有的位置没有反应不满足。整个宝箱都点不开的由 C1 判，怎么点都合不上的由 C5 判，不在本条重复扣分。', PJ, 'spots', members=['盖着时点箱体的黑色面', '盖着时点箱盖', '打开后点箱体', '打开后点翻开的箱盖'])
ev('M1.2+M1.4', '没有翻动的过程', '打开和合上都是立即的，看不到箱盖翻动的过程。点击后本就没有变化的，不在本条重复扣分。', P, 'seq', members=['打开', '合上'])
ev('M1.3', '鼠标移开后，箱盖保持打开', '点击后把指针移开，箱盖保持打开；自动合上不满足。', P, 'keep')
ev('M1.4', '再次点击同一个宝箱', '再次点击已打开的宝箱，箱盖合上，画面与最初相同；合不上，或合上后留下差别不满足。', P, 'back')
ev('M1.5', '点击一个不会改变其他宝箱', '每个宝箱单独开关：点开一个，其他宝箱不变，九个可以全部打开；点开一个会连带打开别的，或让已打开的合上不满足。', PJ, 'all', key='indep')

req('DR-02', '箱盖翻开的方式', 'chest.lid.open', 'relation', 'dynamic')
ev('M1.2+M2.1.1+3.3', '向后翻开', '箱盖向后翻开，立在箱体的后侧（画面左上方一侧），盖口朝向宝箱正面（画面右下方）；翻到正面一侧、朝端面方向翻，或盖口朝后不满足。', J, 'openzoom')
ev('M2.1.1+M1.2', '底边仍与箱体后侧的上边缘相接', '箱盖以箱体后侧的上边缘为轴，翻开后底边仍与这条边相接；箱盖整个抬起、平移，或与箱体脱开不满足。', J, 'openzoom')
ev('M2.1.1+M1.2', '接近竖直地立着', '箱盖翻开后接近竖直地立着，稍微前倾或后仰都可以；只掀开一条缝或半开（不到约 60 度），或向后倒平不满足。', PJ, 'openzoom')
ev('M1.2+M2.2.3', '箱体不动', '打开后，箱体的正面和端面与盖着时完全相同；箱体移动、变形或变色不满足。', PJ, 'openzoom')

req('DR-03', '打开后的箱盖', 'chest.lid.open', 'element', 'dynamic')
ev('M2.1.2', '能看到箱盖的内壁，是凹进去的折面', '从盖口能看到箱盖的内壁，是向里凹的；盖口被一块平面封住，或箱盖像一块平板不满足。', J, 'openzoom', key='inside')
ev('M2.1.2', '与外侧一样为黑色细长条和亮蓝色粗条相间，条纹沿宝箱长度方向', '箱盖内壁也有黑色与亮蓝色相间、沿宝箱长度方向的条纹；内壁全黑、没有条纹或条纹方向不同不满足。条纹颜色和粗细只看是否与盖着时一致；盖着时就没有条纹的由 SR-08.C4 判，不在本条重复扣分。', PJ, 'openzoom')
ev('M2.1.3+M2.1.2', '靠画面左下方的端面仍然可见', '两个端面都随箱盖一起立起，形状和边的颜色与盖着时一致：画面左下方一端看到外侧，画面右侧一端看到内侧；缺少端面，或端面留在原处不满足。盖着时就没有的端面由 SR-08.C6 判，不在本条重复扣分。', J, 'openzoom', members=['画面左下方的端面', '画面右侧的端面'])
ev('M2.1.4', '挡住它后方的地面线条和宝箱', '立起的箱盖不透明，挡住它后方的地面线条和宝箱；能看穿，或被后面的宝箱盖住不满足。盖着时已因各面透明判 SR-06.C9 不满足的，不在本条重复扣分。', J, 'allzoom')

req('DR-04', '打开后的箱体', 'chest.box.open', 'element', 'dynamic')
ev('M2.2.1', '箱体顶部没有盖板，为长方形开口', '打开后箱体顶部是敞开的长方形开口；顶部仍被一块面封住，看不到里面不满足。', J, 'openzoom', key='mouth')
ev('M2.2.1', '四边为蓝紫色边框', '开口的四条边都有边框，与箱体外侧的边框同色；缺边，或与外侧颜色不同不满足。边框颜色本身准不准由 SR-07.C2 判，不在本条重复扣分。', PJ, 'openzoom')
ev('M2.2.2', '能看到箱体的后壁和远端侧壁的内侧，都为黑色、蓝紫色边框', '从开口能看到两面内壁，都是黑色、有边框，边框与箱体外侧同色；看不到内壁，或内壁没有边框、与外侧颜色不同不满足。边框颜色本身准不准由 SR-07.C2 判，不在本条重复扣分。', J, 'openzoom', members=['后壁', '远端侧壁'])
ev('M2.2.2', '还能看到一部分箱底', '打开画面右下方最近的宝箱，能看到箱内有一定深度，露出一部分带蓝紫色边框的箱底；看不到箱底，或箱底紧贴开口不满足。', J, 'openzoom')
ev('M2.2.2', '箱内是空的，没有宝物', '箱内是空的；出现金币、宝石或其他物品不满足。', J, 'openzoom')

req('DR-05', '页面静止', 'page', 'interaction', 'dynamic')
ev('M3.1', '页面始终静止', '不操作时，间隔 2 秒的截图相同，没有自动播放或循环的动画。', P, 'idle', members=['全部盖着', '有宝箱打开'])
ev('M3.1', '鼠标移入宝箱没有变化', '指针移到宝箱上时画面没有变化；变色、放大、箱盖抬起等不满足。', P, 'hover')
ev('M3.1', '点击空地和黑色背景没有反应', '点击地面空地或黑色背景，画面没有变化。', P, 'blank', members=['地面空地', '黑色背景'])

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


CHEST = [f'SR-{i:02d}' for i in (6, 7, 8)] + [f'DR-{i:02d}' for i in range(1, 5)]
prerequisites = [
    pre(KEYS['ground'], ids('SR-04', KEYS['ground']) + ['SR-02.C3', 'SR-02.C4', 'SR-05.C2', 'SR-05.C3'], '确认没有地面；宝箱的数量、朝向和间距仍能看的照常判'),
    pre(KEYS['nine'], [k for k in ids('SR-05') if k != KEYS['nine']] + [k for r in CHEST for k in ids(r)] + ['DR-05.C2'], '只在确认一个宝箱都没有时阻断；只是数量不同时按在场的宝箱照常判'),
    pre(KEYS['box'], ['SR-06.C3', 'SR-06.C4', 'SR-06.C5'] + ids('SR-07') + ['DR-02.C4'] + ids('DR-04'), '确认没有箱体'),
    pre(KEYS['lid'], ['SR-06.C3', 'SR-06.C6'] + ids('SR-08') + ids('DR-02', 'DR-02.C4') + ids('DR-03'), '确认没有箱盖；平盖、尖顶等只阻断确实无法观察的条件'),
    pre(KEYS['stripes'], ['SR-08.C5'], '确认拱面上没有任何带颜色的边框'),
    pre(KEYS['cap'], ['SR-08.C7', 'SR-08.C8'], '确认箱盖没有端面'),
    pre(KEYS['open'], ['DR-01.C2', 'DR-01.C4', 'DR-01.C5', KEYS['indep']] + ids('DR-02') + ids('DR-03') + ids('DR-04'), '只在确认九个宝箱都点不开时阻断；有的能打开时，用能打开的宝箱照常判'),
    pre(KEYS['inside'], ['DR-03.C2'], '确认看不到箱盖内壁'),
    pre(KEYS['mouth'], ['DR-04.C3', 'DR-04.C4', 'DR-04.C5'], '确认箱体顶部仍被封住'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user, 2026-12-28
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '地面与宝箱排布', 'cap': 2.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05']},
    {'id': 'M3', 'name': '宝箱（盖着、开关和打开后）', 'cap': 7.5,
     'requirements': ['SR-06', 'SR-07', 'SR-08', 'DR-01', 'DR-02', 'DR-03', 'DR-04', 'DR-05']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-273',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '用户 2026-12-28 通过第一步（“通过，按建议改 GT”）。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-28：“都按清单改”）后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据（source_basis）。'},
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
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 375, 'height': 667}, 'short': {'width': 1280, 'height': 640},
                      'note': '1920×1080 只用于大小不变、居中和不滚动；375×667 和 1280×640 只用于等比缩小和不滚动（input 说宽不足 980 或高不足 720 才缩小）；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '单个宝箱在画面上宽一百到两百多像素，边框只有几像素粗，宝箱和地面线条给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '两条并在一起的边框之间放大后可能有一条极细的暗缝，线条边缘可能有轻微锯齿（都是浏览器渲染立体面造成的），不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按画面方向；宝箱的正面指朝画面右下方的长面，端面指朝画面左下方的短面，后侧指画面左上方一侧。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'proportion': '长度、厚度、高度和空隙的比例按立体的实际尺寸推断，不直接量画面上的长度。',
        'implementation': '用立体变换、画布或图形绘制都可以，只看画面和点击结果。',
        'pointer': '只点击当前露在外面的部分；被别的宝箱挡住的地方不点。',
        'members': '同一要求、同一取值作用在多个宝箱、多个面、多个点击位置或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
            '面透明能看穿': '由 SR-06.C9 判；前后遮挡（SR-05.C7）和翻开的箱盖遮挡（DR-03.C4）不重复扣分。',
            '边框颜色': '盖着时由 SR-07.C2、SR-08.C5、C7 判颜色准不准；打开后只看与盖着时是否一致。',
            '拱形': 'SR-06.C2 判有没有拱起的箱盖，C6 判拱起的高度，SR-08.C1 判是折面还是曲面，C2 判块数。',
            '宝箱点不开': '由 DR-01.C1 和依赖规则处理；点击位置、立即变化不重复扣分。',
            '宝箱压在格线上': '由 SR-05.C2 判，居中（C3）不重复扣分。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-28',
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
