"""Build eval_rules.json and the listing part of review.md for case-258 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-258-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = set()  # section titles without a fact of their own (none here: titles carry no item number with two levels)
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.4 “四周是大片黑色”': '由背景（SR-01.C1）和场景大小（SR-01.C4、C5）带来',
    '2.1 “越往右上靠得越近”、2.7 “越远越小越密”、3.2 “越往右上间距越小”、3.3 “越往右上越小”': '同一个近大远小，由 SR-02.C3 合判一次',
    '2.5 “圆点之间的地面略暗”': '与“圆点比周围地面亮”是同一处明暗差（SR-04.C5）',
    '3.1 “这一列在画面上约上斜 15 度”': '沿地面长边方向排列（SR-05.C3），长边斜度又已由 SR-03.C6、C7 定下，这个角度随之确定',
    '4.3 最右边盒子的阴影几乎看不出来': '地面很暗的结果，写在 SR-10.C1 的宽免里',
    '5.3 “第二个，位于地面最亮处的右上方”、5.4 “第三个，所在的地面为中灰到深灰”、5.5 “第四个，位于地面右端接近全黑的地方”、6.1 “第一个，在最左下方”': '由盒子顺序（SR-05.C2）、间距（SR-05.C6）和光照（SR-03）带来',
    '6.5 “盒盖最低处与盒口齐平，悬在地面上方”': '由盒盖连在盒口边（SR-08.C10）并竖直立着（SR-08.C11）带来',
    '6.6 “盒盖顶端高于小盒子的顶面”': '由盒盖大小（SR-08.C8）和小盒子大小（SR-09.C4）带来',
    '7.3 “比橙黄色盒子暗得多，但比最右边的深蓝紫色盒子亮”': '由几个盒子各自的颜色带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应盒子的 6 倍放大截图（device_scale_factor 6）。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 500×800 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'three': (f'{W}、1920×1080 与窄屏 500×800 三个视口的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'idle': (f'{W}；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': (f'{W}；指针依次悬停在五个盒子和地面上，再各点击一次，每次采证后移回空白处，与默认状态对比。', 'hover_click', ['wide']),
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


def verbatim(ref, who, what, text, vp='wide', members=None):
    ev(ref, f'{what}“{text}”', f'{who}的{what}逐字为“{text}”；缺失、错字或改写不满足。', P, vp, members)


# ================================================================ M1 page
# ================================================================ static
req('SR-01', '页面整体：背景、位置、大小与滚动', 'page', 'region')
ev('1.1', '整页为纯黑色，没有渐变和纹理', '地面以外的页面背景是均匀的纯黑色；其他颜色、渐变、星点或纹理不满足。', PJ)
ev('1.2', '没有文字、按钮和其他元素', '页面上没有明显多余的内容，如标题、说明文字、按钮或另外的物体。盒子和地面自身多出的小装饰不影响本条。', PJ)
ev('1.4', '整个场景在页面正中', '地面看得见的部分在页面中水平、竖直都大致居中；明显偏向一边或一角不满足。', PJ, 'three', members=['1280×900', '1920×1080', '500×800'])
ev('1.5', '约占页面宽度的四分之三', '地面看得见的部分约占页面宽度的四分之三；不到一半，或铺到页面左右边缘不满足。', PJ)
ev('1.5', '高度的不到一半', '地面看得见的部分的高度不到页面高度的一半；明显超过一半不满足。', PJ)
ev('1.5', '每个大盒子的宽度约为页面宽度的二十分之一', '1280×900 下大盒子的宽度约为页面宽度的二十分之一；超过十分之一或不到四十分之一不满足。', P, target='boxes', key='box_w')
ev('1.6', '页面更宽时，场景大小不变', '页面从 1280×900 变到 1920×1080 时，场景大小不变；跟着放大不满足。', P, 'xwide')
ev('1.6', '页面更窄时，整个场景等比缩小', '页面变窄到 500×800 时，整个场景等比缩小，各部分的相对位置和比例不变；大小不变而被裁掉、只压缩一个方向或盒子散开不满足。', PJ, 'narrow')
ev('1.7', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=['1280×900', '1920×1080', '500×800'])

req('SR-02', '视角与透视', 'scene.view', 'relation')
ev('1.3', '从斜上方俯视', '视线从斜上方俯视场景：地面和盒子顶面都能看到，盒子的侧面也能看到；正俯视（看不到侧面）或平视（看不到顶面）不满足。', J)
ev('1.3', '俯角约 30 度', '俯角约 30 度，盒子顶面在画面上是压扁的菱形；顶面接近正方形或只剩一条线不满足。', PJ)
ev('1.3+2.1+2.7+3.2+3.3', '近大远小明显', '场景有明显的近大远小，左下近、右上远：越往右上，地面两条长边靠得越近、盒子越小、盒子间距越小、圆点越小越密。没有近大远小或方向相反不满足。', PJ,
   members=['地面两条长边', '四个大盒子的大小', '盒子间距', '地面圆点'], key='persp')

req('SR-03', '地面的形状与光照', 'floor', 'region')
ev('2.1+1.2', '一块平整的长方形', '场景里有一块平整的长方形地面；没有地面，或地面是圆形、起伏的不满足。', PJ, key='floor')
ev('2.1', '看得见的部分长约为宽的两倍', '地面看得见的部分是长条形，长约为宽的 2 倍（按地面上的实际长宽，不按截图上的外框）；接近正方形不满足。', PJ)
ev('2.1+1.4', '长边从页面左下伸向右上', '地面的长边从页面左下伸向右上；水平、竖直或从左上伸向右下不满足。', PJ)
ev('2.1', '没有厚度', '地面是一个平面，看不到侧边的厚度。', J)
ev('2.1', '两条长边都是清晰的直线', '地面的两条长边都是笔直的；弯曲或锯齿状不满足。边缘与背景的明暗分界由 C13 判。', PJ, members=['上方长边', '下方长边'])
ev('2.1', '上方那条约上斜 12 度', '上方长边从左向右约上斜 12 度；接近水平或超过 20 度不满足。', P)
ev('2.1', '下方那条约上斜 19 度', '下方长边从左向右约上斜 19 度；不到 12 度或超过 30 度不满足。', P)
ev('2.2', '浅灰白色', '地面被照亮的部分是中性的浅灰白色；偏蓝、偏黄等明显有色彩的不满足。', PJ)
ev('2.3', '最亮处接近白色', '地面最亮的地方接近白色；最亮处仍是中灰或更暗不满足。', PJ)
ev('2.3', '在页面正中略偏上，位于黄色盒子和珊瑚红色盒子之间，更靠近珊瑚红色盒子', '地面最亮处在橙黄色盒子和珊瑚红色盒子之间，更靠近珊瑚红色盒子；在地面一端或别的盒子旁边不满足。', PJ)
ev('2.3', '从这里向四周均匀变暗', '地面从最亮处向四周逐渐变暗，经过中灰、深灰；整片一样亮、只朝一个方向变暗，或亮处边缘是一圈硬边不满足。', PJ, key='light')
ev('2.4', '左端和右端都暗到与黑色背景融为一体，看不到地面的短边', '地面左右两端都暗到与黑色背景融为一体，看不到短边；短边清楚可见不满足。', PJ, members=['左端', '右端'], key='ends')
ev('2.4', '两条长边的中段仍是灰色，与黑色背景的分界清楚', '两条长边的中段仍是灰色，与黑色背景的分界清楚；在到达长边之前就暗成黑色、看不出边缘不满足。', PJ, members=['上方长边', '下方长边'])
ev('2.4', '暗部的边界呈弧形', '地面两端没入黑暗的边界是弧形；是直线不满足。', J, members=['左端', '右端'])

req('SR-04', '地面的圆点花纹', 'floor.dots', 'element')
ev('2.5', '整片地面布满大小相同的浅色小圆点', '照亮的地面上布满小圆点；没有花纹，花纹是方格线、条纹，或圆点只在一小块区域不满足。', PJ, key='dots')
ev('2.5', '大小相同', '圆点实际大小相同，画面上的大小差别只来自远近；大小混杂不满足。', J)
ev('2.5', '圆点很小', '圆点很小，直径明显小于大盒子的边长；有边长的一半大，或小到看不见不满足。', PJ, 'zoom')
ev('2.5', '边缘柔和', '圆点边缘柔和，向周围淡开；边缘是清晰的硬边不满足。', J, 'zoom')
ev('2.5', '比周围地面亮', '圆点比周围的地面亮；是深色圆点或凹洞不满足。', PJ, 'zoom')
ev('2.6', '同一行相邻两点的距离约等于大盒子的边长', '圆点等距排列，同一行相邻两点的距离约等于大盒子的边长。和盒底同方向的边比，不和盒子看上去的宽度比；疏密不均，或间距不到边长的一半、超过两倍不满足。', PJ, 'zoom')
ev('2.6', '每四个点围成的方格中央还有一个点，形成交错的点阵', '圆点排成交错的点阵：每四个点围成的方格中央还有一个点；只是普通的方格点阵或随机散点不满足。', J, 'zoom')
ev('2.7', '圆点贴在地面上，看起来是扁的椭圆', '圆点贴在地面上，在画面上是压扁的椭圆；仍是正圆、像浮在画面上不满足。', J, 'zoom')
ev('2.7', '随地面一起变暗，到两端看不见', '圆点随地面一起变暗，到两端看不见；在黑暗的两端仍明亮可见不满足。', PJ)

req('SR-05', '四个大盒子的排列与大小', 'boxes.layout', 'relation')
ev('3.1+1.2', '四个大盒子', '地面上有四个大盒子；数量不是四个不满足。装在里面的小盒子不计入。', PJ, key='four')
ev('3.1+5.3+5.4+5.5+6.1', '从左下到右上依次为橙黄色、珊瑚红色、紫红色、接近黑色的深蓝紫色', '四个大盒子从左下到右上依次为橙黄色、珊瑚红色、紫红色、深蓝紫色。只比较已出现的盒子的先后，颜色是否准确由各盒子自己的条件判。', PJ)
ev('3.1', '沿地面长边方向排成一条直线', '四个大盒子排成一条直线，方向与地面长边一致；错落摆放、横排或与地面长边明显不平行不满足。', PJ)
ev('3.1', '位于地面宽度的正中', '这一列盒子位于地面宽度的正中（按透视判，画面上离上方长边略近）；贴着一条长边不满足。', PJ)
ev('3.2', '相邻两个大盒子的间距相等', '相邻两个大盒子的实际间距相等，画面上只因近大远小而逐渐变小；忽远忽近不满足。', PJ)
ev('3.2', '中间的地面上还能再放下约三个同样的盒子', '按地面上的实际距离，相邻两个大盒子之间还能再放下约三个同样的盒子。因为斜着看，截图上的空隙只有盒子看上去宽度的 1 到 1.5 倍，这样的画面满足；几乎挨着，或空隙明显超过盒子看上去宽度的 3 倍不满足。', PJ)
ev('3.3', '四个大盒子实际大小相同', '四个大盒子实际大小相同，画面上只因远近而略有差别；某个盒子明显大一号或小一号不满足。', PJ)

req('SR-06', '盒子的朝向、可见面与立体明暗', 'boxes.form', 'element')
ev('3.4+7.2', '所有盒子朝向一致，边与地面的边平行', '五个盒子（含小盒子）朝向一致，底边与地面的边平行；有盒子转了别的角度不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'])
ev('3.4', '每个盒子都有一条竖棱朝向观察者，能看到顶面、朝左下的侧面和朝右下的侧面', '每个盒子都有一条竖棱朝向观察者，能看到朝左下和朝右下的两个侧面；合着的盒子还能看到顶面。只看到一个侧面，或只是平面方块不满足。', J, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'])
ev('3.5', '橙黄色盒子朝右下的侧面约为朝左下侧面的 2 倍宽', '画面上，越靠左的盒子，朝右下的侧面比朝左下的侧面宽得越多；左边的盒子两面差不多宽，或朝左下的更宽不满足。', PJ, 'zoom')
ev('3.5', '最右边的盒子两个侧面差不多宽', '画面上，最右边盒子的两个侧面差不多宽；一面明显比另一面宽不满足。', PJ, 'zoom')
ev('3.6', '橙黄色盒子的竖棱在画面上接近竖直', '橙黄色盒子的竖棱在画面上接近竖直；明显歪斜不满足。', PJ, 'zoom')
ev('3.6', '最右边的盒子上端向右歪约 10 度', '画面上，越往右的盒子看上去越向右歪；都完全直立，或向左歪不满足。不判具体角度。', PJ, 'zoom')
ev('3.7', '棱角分明，没有圆角', '盒子棱角分明；有明显圆角不满足。', J, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'])
ev('3.8', '每个盒子各面是同一种颜色', '每个盒子的各个面是同一种颜色；某一面换成另一种颜色不满足。明暗差别由下一条判。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'])
ev('3.8', '三个面的亮度差不多', '每个盒子三个面的整体亮度差不多；顶面很亮而一个侧面很暗这类明显的受光、背光差别不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'])
ev('3.8', '每个面中间最亮，靠近边缘时柔和地变暗', '每个面中间最亮，靠近边缘时柔和地变暗，棱边处形成一圈暗影；整面是均匀纯色，或只有一道硬边线不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子', '小盒子'], note='深蓝紫色盒子很暗，差别很小，看放大截图和像素采样；仍看不清的不因此判不满足。')

req('SR-07', '三个合着的盒子', 'closed_boxes', 'element')
ev('5.1', '都是正方体', '三个合着的盒子都是正方体，长、宽、高相等；明显扁或明显高不满足。', PJ, 'zoom', members=['珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'])
ev('5.1', '完全合拢', '三个盒子都完全合拢；盒盖翘起、错开或敞口不满足。', J, 'zoom', members=['珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'])
ev('5.2', '两个侧面的正中各有一条水平的柔和暗带', '每个盒子的两个侧面上各有一条横贯的暗带，看得出盒身和盒盖相接；没有暗带不满足。暗带的高低由下一条判。', PJ, 'zoom', members=['珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'], key='seam', note='深蓝紫色盒子的暗带几乎看不出，看放大截图和像素采样；仍看不清的不因此判不满足。')
ev('5.2', '两者高度相同', '暗带在侧面高度的正中，上下两截一样高；偏在上部（像一个浅盖）或下部不满足。', PJ, 'zoom', members=['珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'], key='seam_mid')
ev('5.2', '柔和暗带', '暗带是柔和的渐暗，与上下两截自然过渡；是一条清晰的硬线或一道缝不满足。', J, 'zoom', members=['珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'], key='seam_soft')
ev('5.3', '颜色鲜亮', '第二个盒子是鲜亮的珊瑚红色；橙色、深红或粉白不满足。', PJ)
ev('5.4', '颜色偏暗', '第三个盒子是偏暗的紫红色；鲜艳的亮紫、纯红或蓝紫不满足。', PJ)
ev('5.5', '颜色接近黑色', '第四个盒子是接近黑色的深蓝紫色；明显的亮蓝、亮紫或灰色不满足。', PJ)
ev('5.5', '仍能看出它的轮廓和三个面', '第四个盒子虽然很暗，仍能看出轮廓和三个面；与黑色背景混成一片、看不出盒子不满足。', J, 'zoom', key='dark_visible')

req('SR-08', '打开的橙黄色盒子', 'open_box', 'element')
ev('6.2+1.2', '下半截的盒身、翻开的盒盖', '橙黄色盒子是打开的：有盒身，也有翻开的盒盖；盒子合着或只有盒身没有盒盖不满足。', PJ, 'zoom', key='open')
ev('6.1', '位于页面中央偏左', '橙黄色盒子位于页面中央偏左；在页面右半边或靠近页面左边缘不满足。', P)
ev('6.2+6.7', '盒身和盒盖都是橙黄色', '盒身、盒盖的外壁和内壁都是鲜亮的橙黄色；某一部分是别的颜色，或整体偏棕、偏柠檬黄不满足。', PJ, 'zoom', members=['盒身外壁', '盒身内壁', '盒盖外壁', '盒盖内壁'])
ev('6.3', '没有顶的方盒', '盒身是没有顶的空心方盒，从盒口能看到一部分内壁；是实心方块不满足。', J, 'zoom', key='body')
ev('6.3', '高度为宽度的一半', '盒身高度约为宽度的一半；接近正方体或薄成一片不满足。', PJ, 'zoom')
ev('6.3', '放在地面上', '盒身放在地面上；悬空或陷入地面不满足。', J, 'zoom')
ev('6.4', '同样有四面侧壁', '盒盖是有四面侧壁的空心方盒，不是一块平板。', J, 'zoom', key='lid_box')
ev('6.4+6.6', '与盒身一样大', '盒盖与盒身一样大：立起的高度等于盒子的宽度，约为盒身高度的 2 倍；明显比盒身大或小不满足。', PJ, 'zoom')
ev('6.4', '深度为宽度的一半', '盒盖深度约为宽度的一半，与盒身一样深；浅盖或接近正方体不满足。', PJ, 'zoom', key='lid_depth')
ev('6.5', '盒盖与盒身右上方的盒口边相连', '盒盖的一条边与盒身右上方的盒口边相连；与盒身脱开、落在地上或连在别的边上不满足。', J, 'zoom')
ev('6.5', '向外翻开约 90 度，竖直立着', '盒盖翻开约 90 度，竖直立着；只掀开一条缝、斜着半开或翻到平躺不满足。', PJ, 'zoom')
ev('6.5', '盖口朝向页面左下方，对着小盒子', '盒盖的盖口朝向页面左下方，对着小盒子；盖口朝外、朝上或朝下不满足。', J, 'zoom')
ev('6.7', '朝上的窄侧壁、朝右下的侧壁', '能看到盒盖外面的两面侧壁：朝上的一面窄的和朝右下的一面。', J, 'zoom', members=['朝上的侧壁', '朝右下的侧壁'], key='lid_out')
ev('6.7', '从盖口看进去的两面内壁', '从盖口能看进盒盖里面，看到远处一侧和底部的两面内壁；盖口被封住或看不到里面不满足。', J, 'zoom', members=['远处一侧的内壁', '底部的内壁'], key='lid_in')
ev('6.7', '转角处较暗', '盒盖内壁的转角处较暗，看得出向里凹；内壁是一整块均匀颜色、分不出两面不满足。', PJ, 'zoom', key='lid_in_dark')

req('SR-09', '小盒子', 'small_box', 'element')
ev('7.1+1.2', '放在橙黄色盒身里', '橙黄色盒身里装着一个小盒子；没有小盒子、数量不是一个，或放在盒外不满足。', PJ, 'zoom', key='small')
ev('7.1', '位于正中，四周与盒壁之间留有等宽的空隙', '小盒子在盒身正中，四周与盒壁之间留有等宽的空隙；贴着一边或塞满盒身不满足。', J, 'zoom')
ev('7.2', '完整合着的正方体', '小盒子是合着的正方体；敞口、扁片或长条不满足。被盒身挡住的下半截按露出部分推断。', J, 'zoom')
ev('7.2', '边长约为大盒子的四分之三', '小盒子的边长约为大盒子的四分之三；与大盒子一样大或不到一半不满足。', PJ, 'zoom')
ev('7.3', '深蓝色，略偏青', '小盒子是略偏青的深蓝色；黑色、紫色、亮蓝或绿色不满足。', PJ, 'zoom')
ev('7.4', '顶面高出盒口', '小盒子的顶面高出盒口；与盒口齐平或沉在盒里不满足。', J, 'zoom')
ev('7.4', '被橙黄色盒身靠近观察者的两面盒壁挡住', '盒身靠近观察者的两面盒壁挡住小盒子的下部；小盒子整个浮在盒身前面、或从盒壁里穿出来不满足。', J, 'zoom', key='occl')
ev('7.4', '两个侧面的上半截', '小盒子的两个侧面约露出上半截；几乎全露出来或只露出顶面不满足。', PJ, 'zoom')
ev('7.5', '小盒子挡住盒口里面的大部分内壁，只在左右两侧露出一点橙黄色内壁', '小盒子挡住盒身的大部分内壁，只在左右两侧露出一点橙黄色内壁；内壁盖在小盒子上，或左右都看不到内壁不满足。', J, 'zoom')
ev('7.5', '它的右上部挡住盒盖内壁的左下部', '小盒子的右上部挡住盒盖内壁的左下部；盒盖画在小盒子前面，或两者在画面上完全分开不满足。', J, 'zoom', key='small_lid')

req('SR-10', '盒子底部的阴影', 'shadows', 'element')
ev('4.1+1.2', '四个大盒子底部的地面上各有一片', '大盒子底部的地面上各有一片阴影；没有阴影不满足。最右边盒子的阴影落在很暗的地面上，看不出来不算不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子', '深蓝紫色盒子'], key='shadow')
ev('4.1', '以盒子为中心，从盒底四周露出来', '阴影以盒子为中心，从盒底四周露出来；只朝一个方向拖出去，或与盒底错开不满足。', J, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'])
ev('4.2', '没有清晰的轮廓', '阴影没有清晰的轮廓；是硬边的色块不满足。', J, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'])
ev('4.2', '紧贴盒底处最深', '阴影紧贴盒底处最深，向外逐渐变淡；深浅一样或外圈更深不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'])
ev('4.2', '向外约半个盒子宽的范围内逐渐淡出', '阴影向外伸出约半个盒子的宽度；只有贴边一线，或超过一个盒子宽不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'])
ev('4.3', '半透明的黑色', '阴影是黑灰色的；带有盒子颜色或其他色彩不满足。', PJ, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'])
ev('4.3', '透过它能看到地面的花纹', '阴影半透明，透过它还能看到地面的圆点；是盖住花纹的实色不满足。', J, 'zoom', members=['橙黄色盒子', '珊瑚红色盒子', '紫红色盒子'], key='shadow_through')

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '整个画面始终静止', '页面加载后间隔 2 秒的截图相同：盒子不移动，盒盖不开合，地面花纹不滚动。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在盒子和地面上，以及点击盒子和地面后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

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


BOXES = ids('SR-06') + ids('SR-07')
prerequisites = [
    pre(KEYS['floor'], ids('SR-03', KEYS['floor']) + ids('SR-04') + ids('SR-10') + ['SR-05.C3', 'SR-05.C4', 'SR-06.C1'], '确认没有地面；盒子自身的条件照常判'),
    pre(KEYS['dots'], ids('SR-04', KEYS['dots']) + [KEYS['shadow_through']], '确认地面上没有圆点'),
    pre(KEYS['four'], [KEYS['box_w']] + ids('SR-05', KEYS['four']) + BOXES + ids('SR-10'), '确认缺少某个大盒子时，只阻断与它有关的条件和成员；只是数量偏多时照常判'),
    pre(KEYS['seam'], after('seam_mid', 'seam_soft'), '确认盒子侧面没有暗带'),
    pre(KEYS['open'], ['SR-08.C7', 'SR-08.C8', 'SR-08.C9', 'SR-08.C10', 'SR-08.C11', 'SR-08.C12', 'SR-08.C13', 'SR-08.C14', 'SR-08.C15', KEYS['small_lid']], '确认没有翻开的盒盖；盒身的条件照常判'),
    pre(KEYS['lid_box'], after('lid_depth', 'lid_in', 'lid_in_dark'), '确认盒盖是一块平板；朝向和位置照常判'),
    pre(KEYS['body'], [KEYS['occl'], 'SR-09.C9'], '确认盒身是实心方块，没有盒口'),
    pre(KEYS['small'], ids('SR-09', KEYS['small']), '确认没有小盒子；只是位置不对时照常判颜色、形状和大小'),
    pre(KEYS['shadow'], ids('SR-10', KEYS['shadow']), '确认盒子底部没有阴影'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面整体', 'cap': 1.0, 'requirements': ['SR-01', 'SR-02', 'DR-01']},
    {'id': 'M2', 'name': '地面和阴影', 'cap': 3.0, 'requirements': ['SR-03', 'SR-04', 'SR-10']},
    {'id': 'M3', 'name': '所有盒子', 'cap': 6.0, 'requirements': ['SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09']},
]
# every condition's module is the one its input_full section belongs to (user 2026-12-27)
SECTION = {'M1': {'1', 'M1'}, 'M2': {'2', '4'}, 'M3': {'3', '5', '6', '7'}}
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-258',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '仿照case-255继续进行下一步评测。',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户在“要冻结 case-258 吗？”之后按原话要求继续评测，GT、input.json、规则和模块上限随之冻结；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '用户 2026-12-27 通过第一步（“通过，开始第二步”）。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据（source_basis）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 只用于第四步核对和评测前的自测，不作要求来源。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 500, 'height': 800},
                      'note': '1920×1080 只用于大小不变、居中和不滚动；500×800 只用于等比缩小、居中和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '盒子只有页面宽度的二十分之一，盒子、接缝、盒内遮挡和阴影给 Judge 附 6 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': 'GT 在部分环境下会有少量一两像素的暗点（浏览器拼接相交的立体面留下的缝），不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '盒子没有正反面之分，左右一律按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'three_d': '尺寸、间距、朝向说的是立体场景里的实际关系，画面上按透视换算后判；用立体变换、画布或图形绘制都可以，只看画面。',
        'members': '同一要求作用在多个盒子、地面两端、两条长边或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-27 定（“按照我说的划分模块：页面整体1分、地面和阴影3分、所有盒子6分”）。每个模块对应 input_full 的整节：页面整体=第 1 节和动效字段，地面和阴影=第 2、4 节，所有盒子=第 3、5、6、7 节。',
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
            '近大远小': '整个场景只由 SR-02.C3 判一次；地面、圆点、盒子大小和间距各自的条件不再因没有透视扣分。',
            '盒子缺失与顺序': '缺少大盒子只由 SR-05.C1 和依赖规则处理，顺序条件只比较已出现的盒子。',
            '颜色与明暗': '各盒子是什么颜色由 SR-07、SR-08、SR-09 判；各面是否同色、明暗如何由 SR-06 判。',
            '地面边缘': '长边是否笔直由 SR-03.C5 判，中段与背景的分界由 SR-03.C13 判，两端没入黑暗由 SR-03.C12 判。',
            '小盒子的朝向和共同特征': '由 SR-06 与大盒子一起判，SR-09 不再重复。',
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
    for r in (r for r in R if r['id'] in m['requirements']):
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
