"""Build eval_rules.json and the listing part of review.md for case-270 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-270-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.3', '3.5', '4.1', '4.2', '4.3', '1.8'}  # section titles and the note on left/right
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# content that carries no condition of its own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.3 “俯角约 30 度”“水平转了约 30 度”': '数值不单判；只判是不是俯视（SR-02.C1）和朝向（SR-02.C2）',
    '1.6 “底座的画面宽度略多于页面宽度的三分之一，爱心的画面宽度约为底座的一半多一点”': '由摆件总高占页面的比例（SR-02.C6）、底座与爱心的比例（SR-03.C4）和朝向带来',
    '2.4 “一行”': '由按钮的文案和大小带来',
    '3.1.2 顶面在画面上的形状、3.1.3 能看到的面': '由俯视和朝向（SR-02.C1、C2）带来',
    '3.3.1 “整体比顶面略暗”': '与 3.1.5 “面与面之间靠明暗差别分得开”是同一件事，由 SR-03.C7 判',
    '3.3.2 “略粗的”': '字很小，粗细在画面上难以分辨',
    '3.4 “没有文字”': '多余的文字由 SR-01.C3 合判',
    '4.1.1 “27 个”': '六行的格数定下后总数随之确定（SR-07），不再单数一遍',
    '4.1.3 “最宽处 7 个方块”': '由第二、三行占满 7 格（SR-07.C3）带来',
    '4.3.1 颜色的规律、内外圈的个数': '由九种颜色各在哪几格（SR-08.C1 至 C9）带来；外圈的顺序由 SR-08.C10 判',
    'M3.3 “左右两端与线框齐平”': '由线框 7 格宽（DR-03.C2）和爱心嵌在格子里（DR-03.C6）带来',
    'M3.4 “重叠的地方略亮”': '由半透明的线条带来',
    'M3.5 “底座表面没有横向的格线”': '是来源画法留下的细节，画不画都不影响线框的样子，不作要求；第三步已从 input 里删去',
}

W = '宽屏 1280×900'
Z = '给 Judge 附摆件的 3 倍放大截图（device_scale_factor 3）'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态，指针停在页面空白处；{Z}。', 'default', ['wide']),
    'btn': (f'{W} 默认状态，指针停在页面空白处；给 Judge 附按钮的 3 倍放大截图。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 375×667 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'small': (f'窄屏 375×667 与矮屏 1280×640 的默认状态，分别与{W}对比。', 'default', ['wide', 'narrow', 'short']),
    'center': (f'{W}、1920×1080 与窄屏 375×667 三个视口的默认状态。', 'default', ['wide', 'xwide', 'narrow']),
    'scroll': (f'{W}、1920×1080、窄屏 375×667 与矮屏 1280×640 的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow', 'short']),
    'hover': (f'{W}；指针先停在页面空白处采证，再移到按钮上采证；给 Judge 附按钮的 3 倍放大截图。', 'hover', ['wide']),
    'leave': (f'{W}；指针移到按钮上，再移回页面空白处采证，与最初的画面对比。', 'hover_then_leave', ['wide']),
    'hover_seq': (f'{W}；指针移到按钮上和移开时，动作后约 0.1 秒与 1 秒各采证一次。', 'hover_sequence', ['wide']),
    'on': (f'{W}；点击按钮一次，指针移到页面空白处采证。', 'clicked', ['wide']),
    'onz': (f'{W}；点击按钮一次，指针移到页面空白处采证；{Z}。', 'clicked', ['wide']),
    'onb': (f'{W}；点击按钮一次，指针移到页面空白处采证；给 Judge 附按钮的 3 倍放大截图，与默认、悬停时并排。', 'clicked', ['wide']),
    'keep': (f'{W}；点击按钮一次，指针移到页面空白处，等待 2 秒后采证。', 'clicked', ['wide']),
    'click_seq': (f'{W}；点击按钮后，以及再次点击后，动作后约 0.1 秒与 1.5 秒各采证一次。', 'click_sequence', ['wide']),
    'back': (f'{W}；点击按钮两次，指针移到页面空白处采证，与最初的默认画面对比。', 'click_twice', ['wide']),
    'idle': (f'{W}；默认状态和线框打开后，指针停在空白处，各间隔 2 秒连续截图。', 'idle', ['wide']),
    'else': (f'{W} 默认状态；指针依次移到爱心、底座和背景空白处，并各点击一次，每步采证。', 'pointer_elsewhere', ['wide']),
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
HAIR = '方块接缝处一两像素以内的极细拼接线不影响本条。'
NAME = '按方块的整体颜色认，正面、侧面因明暗变深不算；所在位置没有方块的，由 SR-07 判，不在本条重复扣分。'

req('SR-01', '背景与页面', 'page', 'region')
ev('1.2', '铺满整页的深色渐变', '整页背景是很深的颜色，从暗蓝灰到接近黑色；浅色、中等亮度或鲜艳的颜色不满足。', PJ)
ev('1.2', '页面底部正中最亮，为暗蓝灰色，向四周逐渐变暗', '背景是平滑的渐变，底部正中最亮，往两侧和顶部逐渐变暗；纯色、最亮处在别的位置或有明显色带边界不满足。放大后才看得出的细微色阶不影响本条。', PJ)
ev('1.1', '没有其他文字、图标和元素', '页面上除了摆件和左上角的按钮，没有明显多余的内容，如标题、说明文字、另外的按钮或物体。主体自身的小装饰不影响本条。', PJ)
ev('1.7', '页面固定为一屏，不出现滚动条', '各视口下都没有滚动条，也不能滚动。', P, 'scroll', members=['1280×900', '1920×1080', '375×667', '1280×640'])

req('SR-02', '视角与摆放', 'scene.view', 'relation')
ev('1.3+3.1.3', '从斜上方俯视', '视线从斜上方俯视摆件：底座和方块的顶面看得到，竖直的面也看得到；平视（看不到顶面）或正俯视（看不到爱心的正面）不满足。', J)
ev('1.3+3.1.2+3.1.3', '摆件水平转了约 30 度，正面朝向画面左下方', '摆件斜放：正面朝画面左下方，同时能看到朝画面右侧的侧面，底座最近的一个角在前方偏右；正对着观看者，或正面朝向画面右下方不满足。', J, key='yaw')
ev('1.4', '离观看者近的一端（画面右侧）的方块比远的一端（画面左侧）略大', '有近大远小：爱心离观看者近的一端的方块比远的一端略大；两端一样大，或变形夸张不满足。按摆件自己的朝向判，朝向画错的由 C2 判，不在本条重复扣分。', PJ, 'zoom')
ev('1.5', '左右大致居中', '摆件在页面左右大致居中；明显偏向一边不满足。', P, 'center', members=['1280×900', '1920×1080', '375×667'])
ev('1.5', '上下明显偏下，上方是大片空白背景', '摆件在页面里偏下，上方留出的空白明显比下方多；上下居中或偏上不满足。', P)
ev('1.6', '总高约为页面高度的一半', '1280×900 下，摆件（爱心加底座）的总高约为页面高度的一半；不到三分之一或超过七成不满足。', P)
ev('1.6', '页面更宽、更高时大小不变', '页面从 1280×900 变到 1920×1080 时，摆件大小不变；跟着放大不满足。', P, 'xwide')
ev('1.6', '页面较窄（宽度不足 560）或较矮（高度不足 800）时，摆件等比缩小，不变形，底座不会被页面边缘切掉', '页面变窄到 375×667、变矮到 1280×640 时，摆件都等比缩小，底座完整；底座被页面边缘切掉，或只压缩一个方向而变形不满足。', PJ, 'small', members=['375×667', '1280×640'])

req('SR-03', '底座', 'base', 'element')
ev('3.1.1', '一块，扁平的正方形台子', '爱心下面有一块扁平的正方形底座；没有底座，或是圆形、明显的长条形不满足。', J, key='base')
ev('3.1.1', '四周的侧面向外倾斜，底面比顶面略大一圈', '底座的侧面向外倾斜，底面比顶面大一圈，像削平的矮棱台；侧面竖直或向内收不满足。', J, 'zoom')
ev('3.1.1', '没有圆角', '底座的边和角是尖锐的直棱；有明显圆角不满足。', J, 'zoom')
ev('3.1.4', '顶面的边长约为爱心宽度的 1.3 倍', '底座顶面的边长比爱心宽一些，约为爱心宽度的 1.3 倍；比爱心还窄，或达到两倍以上不满足。', PJ)
ev('3.1.4', '约为一个方块高度的三分之二', '底座很薄，厚度不到一个方块；比一个方块还厚，或薄得看不出厚度不满足。', PJ, 'zoom')
ev('3.1.5+3.2+3.3.1+3.4', '整体为黑色，各面都是深灰到黑色', '底座的顶面、正面和侧面都在深灰到黑色之间；有别的色彩，或出现中灰、浅色不满足。', PJ, 'zoom', members=['顶面', '正面', '侧面'])
ev('3.1.5+3.3.1', '面与面之间靠明暗差别分得开', '底座的顶面、正面和侧面之间有明暗差别，看得出面的分界；糊成一片黑、分不出面不满足。', J, 'zoom')
ev('3.2+3.3.1', '画面左侧的角最亮，为深灰色，向画面右侧逐渐变成纯黑色', '底座的顶面和正面都是平滑渐变，画面左侧较亮，向右逐渐变黑；纯色或方向相反不满足。', PJ, 'zoom', members=['顶面', '正面'])
ev('3.4', '靠近观看者的一端为很深的灰色，往远处渐变到黑色', '底座的侧面靠近观看者的一端略亮，往远处渐变到黑色；方向相反不满足。差别本来就很小，看不清的不因此判不满足。', PJ, 'zoom')
ev('3.2', '没有纹理和网格', '默认状态下底座顶面是光滑的，没有纹理和网格。', J, 'zoom')

req('SR-04', '底座上的文字', 'base.title', 'element')
ev('3.3.2', '“Heart”', '底座上有文字“Heart”，拼写和大小写一致；没有或写错不满足。', PJ, 'zoom', key='title')
ev('3.3.2', '在这一面的正中', '文字在底座正面（朝画面左下的那一面）上，左右、上下都居中；在顶面、别的侧面或明显偏向一端不满足。', J, 'zoom')
ev('3.3.2', '文字贴在斜面上，随这一面一起倾斜，左高右低', '文字贴在底座的斜面上，跟着所在的这一面一起倾斜；水平摆正、浮在底座前面不满足。摆件朝向画错、使倾斜方向相反的，由 SR-02.C2 判，不在本条重复扣分。', J, 'zoom')
ev('3.3.2', '字高约为这一面高度的三分之一', '文字很小，字高约为这一面高度的三分之一；几乎占满或超出这一面不满足。', PJ, 'zoom')
ev('3.3.2', '中灰色', '文字是中灰色；白色、有别的色彩，或暗到认不出来不满足。', PJ, 'zoom')
ev('3.3.2', '无衬线字体', '文字是无衬线字体；衬线体或手写体不满足。', J, 'zoom')

req('SR-05', '底座下方的影子', 'base.shadow', 'element')
ev('3.5.1', '一片，在底座的下方', '底座下方有一片影子；没有不满足。', PJ, 'zoom', key='shadow')
ev('3.5.1', '只在正面和右侧面的下边外侧露出一窄条', '影子沿看得到的两个侧面的下边露出来；只露在一侧，或露在底座后面、上方不满足。摆件朝向画错的由 SR-02.C2 判，不在本条重复扣分。', J, 'zoom', members=['正面下边', '另一个侧面的下边'])
ev('3.5.2+3.5.1', '露出的部分宽度与底座侧面的高度差不多', '影子与底座底面差不多大，露出的一条与底座侧面的高度差不多宽；大片铺开，或只剩一条细线不满足。', PJ, 'zoom')
ev('3.5.2', '比背景暗，与底座之间能看出分界', '影子比周围的背景暗，和底座之间能看出分界；比背景亮、与底座连成一片分不开，或淡得看不出来不满足。', PJ, 'zoom')
ev('3.5.2', '边缘清晰', '影子的边缘清晰，是一条直边；边缘明显模糊、散开不满足。', J, 'zoom')

req('SR-06', '爱心的组成与姿态', 'heart', 'element')
ev('4.1.1', '正方体紧挨着拼成一颗像素风格的爱心', '底座上有一颗由彩色正方体拼成的像素风格立体爱心；没有爱心，或是光滑的、平面的爱心不满足。具体每行几格由 SR-07 判。', J, key='heart')
ev('4.1.1', '大小相同的正方体', '每个方块都是大小相同的正方体；有的明显更大，或是长方体不满足。近大远小造成的差别不算。', PJ, 'zoom')
ev('4.1.1', '紧挨着', '相邻的方块紧挨着，之间没有空隙；露出缝隙或背景不满足。' + HAIR, J, 'zoom')
ev('4.1.1', '只有一个方块厚', '爱心从前到后只有一个方块厚；更厚，或薄成一片不满足。', J, 'zoom')
ev('4.1.2', '竖直立在底座顶面', '爱心竖直立着，尖朝下；平躺、斜靠或倒置不满足。', J)
ev('4.1.2', '正中', '爱心立在底座顶面的正中；明显偏向一边或一角不满足。', J, 'zoom')
ev('4.1.2', '最下面的一个方块落在底座上，其余方块悬空', '爱心最下面的方块正好落在底座顶面上；整颗悬空，或陷进底座不满足。', J, 'zoom')
ev('4.1.2+1.3', '爱心的面与底座的正面平行', '爱心的正面与底座有文字的一面朝向相同，和底座的边平行；与底座成斜角，或转到侧对着文字的方向不满足。', J, 'zoom')
ev('4.1.4', '露在外面的顶面；露在外面的朝画面右侧的侧面', '方块是实心的：露在外面的顶面和侧面都画出来了；缺面、能看穿不满足。朝向或视角画错、使某一面看不到的，由 SR-02 判，不在本条重复扣分。', J, 'zoom', members=['顶面', '侧面'])
ev('4.1.5', '顶面最亮，正面次之，侧面最暗', '同一个方块的三个面是同一种颜色的深浅变化，顶面最亮、正面次之、侧面最暗；三面一样亮或顺序不同不满足。', PJ, 'zoom')
ev('4.1.5', '每个面都是均匀的纯色', '方块的每个面都是均匀的纯色；有渐变、高光或纹理不满足。', PJ, 'zoom')
ev('4.1.5', '没有描边', '默认状态下方块没有描边；看得见边框线不满足。' + HAIR, J, 'zoom')
ev('4.1.6', '爱心没有在底座上投下影子', '底座顶面上没有爱心的影子；有看得见的投影不满足。', J, 'zoom')
ev('4.4', '爱心挡住底座顶面远处的一部分边缘', '前后遮挡正确：爱心在前，挡住它后面的底座边缘；底座盖住了爱心不满足。', J, 'zoom')

req('SR-07', '爱心每行的方块', 'heart.shape', 'element')
ev('4.1.3', '高 6 个方块', '爱心从上到下只有 6 行方块；多出别的行不满足。缺少的行由 C2 至 C6 判，不在本条重复扣分。', PJ, 'zoom')
ev('4.2.1', '4 个，在第 2、3、5、6 格，中间空一格', '最上面一行有 4 个方块，两个一组，两组之间空一格，两端也各空一格；个数或位置不同不满足。', PJ, 'zoom')
ev('4.2.2+4.2.3+4.1.3', '7 个，占满', '第二、第三行都是 7 个方块，占满整个宽度；个数不同或中间有空缺不满足。', PJ, 'zoom', members=['第二行', '第三行'])
ev('4.2.4', '5 个，两端各空一格', '第四行有 5 个方块，两端各空一格；个数或位置不同不满足。', PJ, 'zoom')
ev('4.2.5', '3 个，在正中三格', '第五行有 3 个方块，在正中；个数或位置不同不满足。', PJ, 'zoom')
ev('4.2.6', '1 个，在正中一格', '最下面一行只有 1 个方块，在正中，形成爱心的尖；个数或位置不同不满足。', PJ, 'zoom')

RING = '只因整遍排反或错开造成的，由 C10 判，不在本条重复扣分。'
req('SR-08', '方块的颜色', 'heart.colors', 'element')


def color(name, ref, quote, bad, cells, ring=True):
    ev(ref, quote, f'下列方块是{name}：{"、".join(cells)}（行从上到下，格从画面左边到右边数）；{bad}不满足。{NAME}' + (RING if ring else ''), PJ, 'zoom', members=cells)


color('粉色', '4.3.3+4.3.4+4.3.5+4.3.6+4.3.1', '粉色', '明显是别的颜色',
      ['第二行第 2、6 格', '第三行第 2 至 6 格', '第四行第 3、5 格', '第五行第 4 格'], ring=False)
color('玫红色', '4.3.8+4.3.3+4.3.5', '玫红色共三个，比粉色更深、更鲜艳', '不比粉色更深，或明显是别的颜色', ['第二行第 3 格', '第二行第 5 格', '第四行第 4 格'], ring=False)
color('薄荷绿', '4.3.2+4.3.3', '薄荷绿', '明显是别的颜色，或是深绿、荧光绿', ['第一行第 2 格', '第二行第 1 格'])
color('浅青色', '4.3.2+4.3.4', '浅青色', '明显是别的颜色，或与薄荷绿、天蓝色分不开', ['第一行第 3 格', '第三行第 1 格'])
color('天蓝色', '4.3.3+4.3.5', '天蓝色', '明显是别的颜色，或是深蓝', ['第二行第 4 格', '第四行第 2 格'])
color('淡紫色', '4.3.2+4.3.6', '淡紫色', '明显是别的颜色，或是深紫', ['第一行第 5 格', '第五行第 3 格'])
color('浅黄色', '4.3.2+4.3.7', '浅黄色', '明显是别的颜色，或是橙黄、荧光黄', ['第一行第 6 格', '第六行第 4 格'])
color('浅粉橙色', '4.3.3+4.3.6', '浅粉橙色', '明显是别的颜色，或与珊瑚红色分不开', ['第二行第 7 格', '第五行第 5 格'])
color('珊瑚红色', '4.3.4+4.3.5', '珊瑚红色', '明显是别的颜色，或与粉色分不开', ['第三行第 7 格', '第四行第 6 格'])
ev('4.3.1+4.3.2+4.3.3+4.3.4+4.3.5+4.3.6+4.3.7', '两边都依次是绿、青、蓝、紫、黄、粉橙、红', '外圈方块的排列顺序：上沿从第一行最左边的方块到第三行最右边的方块，下沿从第二行最左边的方块绕过尖到第四行最右边的方块，两遍都从画面左边往右依次为薄荷绿、浅青色、天蓝色、淡紫色、浅黄色、浅粉橙色、珊瑚红色；有一遍整个排反、错开，或没有按顺序排不满足。只判排列，个别方块颜色不对由 C3 至 C9 判，缺方块由 SR-07 判，都不在本条重复扣分。', PJ, 'zoom', members=['上沿一遍', '下沿一遍'])

req('SR-09', '按钮', 'button', 'element')
ev('1.1+2.1', '页面左上角有一个按钮', '页面上有一个按钮；没有不满足。', PJ, key='button')
ev('2.1', '在页面左上角，与左边、上边的距离相等', '按钮在页面左上角，离左边和上边都是差不多的一小段距离；在别的位置，或紧贴页面边缘不满足。', P)
ev('2.2', '宽为高的 5 倍', '按钮是横长方形，宽约为高的 5 倍；接近方形，或细长到 9 倍以上不满足。', P)
ev('2.2', '圆角很小', '按钮的四角是很小的圆角；完全直角，或两端是半圆不满足。', PJ, 'btn')
ev('2.3', '叠在背景上呈均匀的深灰色', '默认时按钮底色是均匀的深灰色，比背景略亮；纯白、有别的色彩、带渐变或与背景分不开不满足。背景透出来的极轻微深浅变化不影响本条。', PJ, 'btn')
ev('2.3', '没有边框', '按钮没有看得见的边框线。', J, 'btn')
ev('2.3', '阴影', '按钮没有看得见的投影或外发光。', J, 'btn')
ev('2.4', '“Wire frame”', '按钮文字是“Wire frame”，拼写、大小写和空格一致。', P, 'btn', key='label')
ev('2.4', '水平、垂直都居中', '文字在按钮里水平、垂直都居中；明显偏向一边不满足。', PJ, 'btn', members=['水平', '垂直'])
ev('2.4', '较小的', '文字较小，四周留有明显的空白；几乎撑满按钮的高度不满足。', PJ, 'btn')
ev('2.4', '常规粗细', '文字是常规粗细；明显的粗体不满足。', PJ, 'btn')
ev('2.4', '无衬线字体', '文字是无衬线字体；衬线体或手写体不满足。', PJ, 'btn')
ev('2.4', '浅灰白色', '默认时文字是浅灰白色；深色，或有别的色彩不满足。', PJ, 'btn')
ev('2.2', '页面变窄时大小不变', '页面变窄到 375×667 时，按钮大小不变；跟着缩小或放大不满足。', P, 'narrow')

# ================================================================ dynamic
req('DR-01', '按钮的悬停', 'button.hover', 'interaction', 'dynamic')
ev('M1.2+M1.1', '按钮底色立即变亮一些，成为中灰色', '指针移到按钮上时，按钮底色变亮一些，仍是灰色；没有变化、变暗或变成别的颜色不满足。', PJ, 'hover', key='hover')
ev('M1.2', '文字颜色不变', '悬停时文字颜色不变；变成别的颜色不满足。', P, 'hover')
ev('M1.2', '移开后立即恢复', '指针移开后按钮恢复原样；停在变亮的状态不满足。悬停时本就没有变化的，不在本条重复扣分。', P, 'leave')
ev('M1.2', '立即变亮一些，成为中灰色，文字颜色不变；移开后立即恢复', '变亮和恢复都是立即的，没有渐变过程。悬停时本就没有变化的，不在本条重复扣分。', P, 'hover_seq', members=['变亮', '恢复'])

req('DR-02', '线框的开关', 'toggle', 'interaction', 'dynamic')
ev('M2.3+M2.1', '爱心周围立即出现一个立方体形状的线框', '点击按钮后，爱心周围出现一个立方体形状的线框；没有出现，或只给方块加了描边不满足。', PJ, 'on', key='grid')
ev('M2.2', '底色立即变成浅灰色，比悬停时更亮', '点击后按钮底色变成浅灰色，比默认和悬停时都亮；没有变化，或变成别的颜色不满足。', PJ, 'onb', key='active')
ev('M2.2', '文字变为黑色', '点击后按钮文字变成黑色；仍是浅色，或变成别的颜色不满足。', PJ, 'onb')
ev('M2.3+M2.2+M2.5', '没有过渡', '线框的出现和消失、按钮颜色的变化都是立即的，没有渐变或移动的过程。本就没有变化的，不在本条重复扣分。', P, 'click_seq', members=['线框出现', '线框消失', '按钮变色'])
ev('M2.4', '鼠标移开后，线框和按钮的浅灰底黑字都保持不变', '指针移开后，线框仍然显示，按钮仍是选中的样子；自动消失或恢复不满足。本就没有变化的，不在本条重复扣分。', P, 'keep', members=['线框', '按钮'])
ev('M2.5', '再次点击按钮，线框消失，按钮回到原来的底色和文字颜色，画面与最初完全相同', '再次点击后线框消失，按钮恢复，画面与最初相同；线框关不掉，或留下差别不满足。', P, 'back')

req('DR-03', '线框的样子', 'grid', 'element', 'dynamic')
ev('M3.1', '由大小与爱心方块相同的格子组成', '线框由一个个小立方体格子组成，格子与爱心的方块一样大；明显更大或更小不满足。只有外框、没有格子的，由 C3 判，不在本条重复扣分。', J, 'onz')
ev('M3.1', '长、宽、高都是 7 格', '线框的长、宽、高都是 7 格；有一个方向格数不同不满足。只有外框、没有格子的，由 C3 判，不在本条重复扣分。', PJ, 'onz', members=['长', '宽', '高'])
ev('M3.1', '每个格子的边都画出来，能透过前面的线看到后面的线', '线框里面的格子也画了出来，能透过前面的线看到后面层层的线；只有外框，或只有最外面一层格子不满足。', J, 'onz')
ev('M3.2', '立在底座顶面的正中，四边与底座的边平行，每边离底座边缘约一格', '线框立在底座顶面的正中，四周与底座边缘之间留出差不多一格；偏向一边，或伸出底座不满足。只因线框的格数不对造成的，由 C2 判，不在本条重复扣分。', J, 'onz')
ev('M3.2', '四边与底座的边平行', '线框的边与底座的边平行，和摆件一起呈现立体透视；斜着放，或只是贴在屏幕上的平面网格不满足。', J, 'onz')
ev('M3.3', '爱心正好嵌在线框的格子里', '爱心的方块正好落在格子里，方块的边与格线对齐；错开不满足。只因格子大小不对造成的，由 C1 判，不在本条重复扣分。', J, 'onz')
ev('M3.3', '位于从前往后数的第 4 层', '爱心在线框前后方向的正中一层，前面和后面都有格子；贴在最前面或最后面不满足。', J, 'onz')
ev('M3.3', '爱心顶上还有一层空格', '线框比爱心高出一层空格；与爱心齐平，或高出两层以上不满足。只因线框的格数不对造成的，由 C2 判，不在本条重复扣分。', J, 'onz')
ev('M3.4', '很细的直线', '格线是很细的直线；粗线条、虚线不满足。', J, 'onz')
ev('M3.4', '半透明的白色，很淡', '格线是很淡的半透明白色；不透明的亮白、深色或有别的色彩不满足。', PJ, 'onz')
ev('M3.4', '格子里没有填色', '格子是空的，没有填色；格子蒙上一层看得见的颜色不满足。', PJ, 'onz')
ev('M3.5', '最下面一层格子的竖线一直落到底座上', '线框最下面落在底座的顶面上；整个悬空，或穿到底座下面不满足。最下面有没有贴着底座的一圈横线都不影响本条。', J, 'onz')
ev('M3.6', '爱心前面的线从方块上面横过', '爱心前面的格线从方块表面上横过，看得到淡淡的线；爱心把前面的线全部挡掉不满足。', J, 'onz')
ev('M3.6', '爱心后面的线被方块挡住', '爱心后面的格线被方块挡住，爱心仍是不透明的；后面的线透过方块显出来不满足。', J, 'onz')

req('DR-04', '保持静止与不变的内容', 'page', 'interaction', 'dynamic')
ev('M4.1', '没有自动播放或循环的动画', '指针不动时，间隔 2 秒的截图相同：摆件不旋转、不晃动，没有自动播放或循环的动画。', P, 'idle', members=['默认状态', '线框打开后'])
ev('M4.1', '鼠标在画面其他位置移动或点击时没有任何变化', '指针在爱心、底座和背景上移动或点击时，画面没有变化；摆件跟着转动或倾斜不满足。', P, 'else', members=['移动', '点击'])
ev('M4.1', '除上述变化外，页面始终静止', '打开线框后，爱心、底座和背景的位置、大小和颜色都不变，只多出线框；镜头转动或摆件移动不满足。方块边缘一两像素的变化不影响本条。', PJ, 'on')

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


prerequisites = [
    pre(KEYS['heart'], ['SR-02.C3', 'SR-03.C4'] + ids('SR-06', KEYS['heart']) + ids('SR-07') + ids('SR-08')
        + ['DR-03.C1', 'DR-03.C6', 'DR-03.C7', 'DR-03.C8', 'DR-03.C13', 'DR-03.C14'], '确认没有用方块拼成的立体爱心；只阻断确实无法观察的条件，形状不对但仍能看的照常判'),
    pre(KEYS['base'], ids('SR-03', KEYS['base']) + ids('SR-04') + ids('SR-05') + ['SR-06.C6', 'SR-06.C7', 'SR-06.C8', 'DR-03.C4', 'DR-03.C12'], '确认没有底座；文字写在别处的，SR-04.C1 照常判'),
    pre(KEYS['title'], ids('SR-04', KEYS['title']), '确认底座上没有文字；只是拼写不同时照常判'),
    pre(KEYS['shadow'], ids('SR-05', KEYS['shadow']), '确认没有影子'),
    pre(KEYS['button'], ids('SR-09', KEYS['button']) + ids('DR-01') + ids('DR-02') + ids('DR-03'), '确认没有按钮；线框由别的方式打开的，DR-03 照常判'),
    pre(KEYS['label'], [f'SR-09.C{i}' for i in range(9, 14)] + ['DR-02.C3'], '确认按钮没有文字；只是文案不同时照常判'),
    pre(KEYS['grid'], ids('DR-03'), '确认点击后没有出现线框；只有外框的照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '按钮与线框', 'cap': 2.5, 'requirements': ['SR-09', 'DR-01', 'DR-02', 'DR-03', 'DR-04']},
    {'id': 'M3', 'name': '爱心摆件（爱心、底座和影子）', 'cap': 7.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-270',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '用户 2026-12-27 通过第一步（“通过，三处都改”）；GT 三处瑕疵已改，完整版相应的句子已同步。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-28：“都按清单改”）后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据。'},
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
                      'note': '1920×1080 只用于大小不变、左右居中和不滚动；375×667 与 1280×640 只用于等比缩小和不滚动（375×667 另核对左右居中和按钮大小）；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '方块、底座文字、影子和格线都较细，给 Judge 附摆件和按钮的 3 倍放大截图。',
        'resources': '按钮文字的 Lato 字体从外部加载；加载不到时用系统无衬线字体，不因此判不满足。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '方块接缝处可能有极细的拼接线，打开线框时方块边缘可能有一两像素的变化（都是浏览器渲染立体面造成的），不作要求，也不因此判不满足；相关条件的正文里已写明。',
    },
    'measure_policy': {
        'left_right': '左右、上下一律按画面方向；方块的格数按画面从左到右数。底座有文字的一面为正面。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'three_d': '用立体变换、画布或图形绘制都可以，只看画面。',
        'pointer': '点击和悬停在按钮正中操作；其他位置只用于核对没有变化。',
        'members': '同一要求作用在多个方块、多个面、多行、多个方向或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-28 定（“通过，上限按建议”）。M1 = 功能第 1 节的背景、多余内容和滚动；M2 = 功能第 2 节和动效全部；M3 = 功能第 3、4 节，加上第 1 节里摆件的视角、位置和大小。',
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
            '方块的格数与颜色': '位置上有没有方块由 SR-07 判；颜色由 SR-08.C1 至 C9 按同色分组判，外圈的顺序由 C10 判；缺方块的位置不再扣颜色。',
            '近大远小与方块大小': 'SR-02.C3 判有没有透视；SR-06.C2 判方块本身是否一样大，透视造成的差别不算。',
            '底座的颜色': 'SR-03.C6 判各面是不是深灰到黑色，C8、C9 判渐变方向，C7 判面与面能不能分开。',
            '没有变化的交互': '悬停或点击没有效果，由 DR-01.C1、DR-02.C1、DR-02.C2 判；立即、保持、恢复不再重复扣分。',
            '线框缺失': '由 DR-02.C1 和依赖规则处理。',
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
