"""Build eval_rules.json and the listing part of review.md for case-268 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-268-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '3.2.1 封口“左右两条斜边各倾斜 45 度”': '由封口与信封同宽、上端靠近上边缘、尖端到正中略偏下（SR-05.C2、C5）带来',
    '3.3.1 折边线“接近封口时略微变平”': '合着时几乎看不出来；打开后就是下方折边的圆尖端，由 DR-03.C6 判',
    '3.4.2 细绳“比折边线粗”': '由细绳和折边线各自的粗细（SR-07.C5、SR-06.C5）带来',
    '3.4.2 “绳尾末端为圆头”': '绳子只有两三个像素粗，看不清，第三步已从 input 里删掉',
    '3.4.5 右边绳圈“比左边的略高、更陡”，3.4.6 左边绳尾“更长，末端也更低”': '两边只差信封高度的百分之二到四，看不准，第三步已从 input 里删掉',
    '3.4.5 “左边绳圈的圆头叠在灰绿色内芯上”': '由绳结位置、绳圈方向和长度、内芯大小带来',
    'M2.3 “轻微的近大远小，右边缘比左边缘略长”': '左右只差约百分之五，看不准，第三步已从 input 里删掉',
    'M4.1 封口“左边露出的比右边多”，M5.1 信纸“略微偏右”': '同一件事，偏移只有信封宽度的百分之三，看不准，第三步已从 input 里删掉',
    '3.1.3 组成，1.2 组成里的提示文字和信封，M2.1 组成': '由各部件自己的条件判',
    'M1.2 “变成下面第 2 至 6 节的打开状态”': '由 DR-02 至 DR-05 逐项判',
}

W = '宽屏 1280×900'
O = '指针移到页面空白处采证'
VP = {
    'wide': (f'{W}合着的状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W}合着的状态，指针停在页面空白处；给 Judge 附信封的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080、375×667 的合着状态，对比尺寸。', 'default', ['wide', 'xwide', 'narrow']),
    'narrow': ('窄屏 375×667 合着的状态。', 'default', ['narrow']),
    'three': (f'{W}、1920×1080 与窄屏 375×667 三个视口合着的状态。', 'default', ['wide', 'xwide', 'narrow']),
    'scroll': (f'{W}、1920×1080 与窄屏 375×667 三个视口，合着和打开两种状态，用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default_and_open', ['wide', 'xwide', 'narrow']),
    'click': (f'{W}；从合着的状态点击信封下部一次，{O}；重新加载后改为点击封口上的灰绿色部分，再采证一次。', 'click', ['wide']),
    'click_out': (f'{W}；从合着的状态先点击提示文字，再点击信封外的空白处，每次点击后各采证一次；然后点击信封打开，再点击信封和信纸旁边的空白处（左右两侧和信封上方各一次），每次点击后各采证一次。', 'click_outside', ['wide']),
    'click_seq': (f'{W}；点击信封打开后，以及再次点击合上后，动作后约 0.1 秒与 1.5 秒各采证一次。', 'click_sequence', ['wide']),
    'keep': (f'{W}；点击信封一次，指针移到空白处，等待 2 秒后采证。', 'clicked', ['wide']),
    'back': (f'{W}；打开后再点击信封下部一次，{O}；重新打开后改为点击信纸一次，再采证，都与最初合着的画面对比。', 'click_twice', ['wide']),
    'idle': (f'{W}；合着和打开两种状态下，指针停在空白处，各间隔 2 秒连续截图。', 'idle', ['wide']),
    'hover': (f'{W}；合着的状态下，指针先停在空白处，再移到信封上，各采证一次。', 'hover', ['wide']),
    'o': (f'{W}；点击信封打开后，{O}。', 'clicked', ['wide']),
    'oz': (f'{W}；点击信封打开后，{O}；给 Judge 附信封和信纸的 3 倍放大截图。', 'clicked', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', members=None, key=None, target=None):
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
    r['source_fields'] += [x for x in fields if x not in r['source_fields']]
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ static: closed envelope
V3 = ['1280×900', '1920×1080', '375×667']

req('SR-01', '背景与页面', 'page', 'region')
ev('1.1', '整页为均匀的浅青色', '整页背景是均匀的浅青色；白色、明显的深色、别的色相，或带渐变、纹理不满足。', PJ)
ev('1.2', '没有标题、按钮、投影和其他元素', '页面上没有明显多余的内容，如标题、说明文字、按钮或另外的物体。信封上的小装饰不影响本条；信封的投影由 SR-04.C7 判。', PJ)
ev('1.5', '页面固定为一屏，不出现滚动条，打开信封后也一样', '三个视口下，合着和打开时都没有滚动条，也不能滚动。', P, 'scroll', members=[f'{v} {s}' for v in V3 for s in ('合着', '打开')])

req('SR-02', '信封和提示文字的位置与大小', 'envelope.placement', 'relation')
ev('1.3', '信封和文字都在页面上水平居中', '信封和提示文字都在页面的水平正中；明显偏左或偏右不满足。', P, 'three', members=[f'{a}（{v}）' for v in V3 for a in ('信封', '提示文字')])
ev('1.3', '信封的中心比页面正中略高', '信封在竖直方向上大致位于页面中部，正中或略偏上都可以；贴近页面顶部或底部不满足。', P)
ev('1.3', '两者之间的间距约为信封高度的五分之一', '提示文字离信封不远也不贴着，间距约为信封高度的五分之一；挨在一起、重叠，或超过信封高度的一半不满足。文字放在信封上方的，只看间距。', P)
ev('1.4', '信封宽度为页面宽度的四分之一', '1280×900 下，信封宽度约为页面宽度的四分之一；超过五分之二或不到七分之一不满足。', P)
ev('1.4', '页面变宽或变窄时，信封和文字的大小都不变', '三个视口下，信封和提示文字的大小都一样；跟着页面放大或缩小不满足。', P, 'xwide', members=['信封', '提示文字'])
ev('1.4', '在 375 宽的手机屏幕上仍然完整，合着的信封左右留有窄边', '375×667 下，信封左右两边都留有窄边，没有被裁掉或贴到屏幕边上。', P, 'narrow')

req('SR-03', '提示文字', 'hint', 'element')
ev('2.1+1.2', '一行“Click the envelope to open”', '页面上有提示文字“Click the envelope to open”，拼写和大小写一致；缺少、多字或改写不满足。', P, key='hint')
ev('2.1', '在信封下方', '提示文字在信封下方；在上方、旁边或压在信封上不满足。', P)
ev('2.1', '一行', '提示文字排成一行；折成两行以上不满足。', P)
ev('2.2', '比信封略窄，宽度约为信封宽度的九成', '提示文字的宽度比信封略窄；超过信封宽度，或不到信封宽度的六成不满足。', P)
ev('2.3', '字母相连的手写英文花体', '提示文字是字母相连的手写花体；印刷体、等宽体或字母互不相连的字体不满足。', PJ, 'zoom')
ev('2.3', '笔画很细', '提示文字的笔画很细，像细笔尖写的；粗重的字不满足。', J, 'zoom')
ev('2.3', '近黑的深灰色', '提示文字是近黑的深灰色，纯黑也可以；浅灰、白色或有别的色彩不满足。', PJ)

req('SR-04', '信封整体', 'envelope', 'element')
ev('3.1.1+1.2+3.1.3', '看到的是有封口的一面，封口在上方', '页面上有一个合着的信封，看到的是有封口的一面；没有信封、只是一张普通卡片，或看到的是没有封口的正面不满足。', J, key='envelope')
ev('3.1.1', '正方形', '信封的外形是正方形；明显是横的或竖的长方形不满足。', P)
ev('3.1.1', '端正地正对观看者', '信封端正地正对观看者，四条边横平竖直；歪斜或有透视变形不满足。', PJ)
ev('3.1.1', '四角没有明显的圆角', '信封的四角是直角，很小的圆角也可以；一眼能看出的圆角不满足。', PJ, 'zoom')
ev('3.1.2', '均匀的淡珊瑚粉色', '信封是淡珊瑚粉色；大红、橙色、玫红或接近白色不满足。', PJ)
ev('3.1.2', '没有渐变和阴影', '信封面是平涂的，没有渐变，封口和折边也没有投下阴影；有一处看得见就不满足。信封整体在背景上的投影由 C7 判。', PJ, 'zoom')
ev('1.2', '投影', '信封在背景上没有投影；四周或下方有看得见的阴影不满足。', PJ, 'zoom')

req('SR-05', '封口与内芯', 'flap', 'element')
ev('3.2.1+3.1.3', '尖端朝下的三角形，盖住信封上部', '信封上方有一片尖端朝下的三角形封口，从信封上边缘盖下来；没有封口，或封口是长方形、半圆形等别的形状不满足。', J, 'zoom', key='flap')
ev('3.2.1', '从信封上边缘一直到正中略偏下', '封口的尖端大约到信封正中，略偏下；不到信封高度的四成，或超过三分之二不满足。', PJ, 'zoom')
ev('3.2.1', '尖端在左右正中', '封口左右对称，尖端在信封的左右正中；明显偏向一边不满足。', PJ, 'zoom')
ev('3.2.1+3.2.3', '是圆的', '封口的尖端和内芯的下端都是圆的；有一处是尖角不满足。', J, 'zoom', members=['封口的尖端', '内芯的下端'])
ev('3.2.1', '上端到信封左右两边、离上边缘很近的位置', '封口上端与信封同宽，两条斜边一直伸到信封左右两边、靠近上边缘的位置；封口明显比信封窄，或斜边从信封中部才开始不满足。', PJ, 'zoom')
ev('3.2.2', '与信封相同的淡珊瑚粉色', '封口外圈的颜色与信封相同；明显更深、更浅或换了颜色不满足。只比较封口和信封是否一致，信封颜色本身由 SR-04.C5 判。', PJ, 'zoom')
ev('3.2.2', '边缘是一条很细的、比信封略深的珊瑚色线', '封口的边缘看得见一条线，能把封口和下面的信封分开；没有线不满足。线很淡、放大后看得见也算。线的粗细和颜色由 SR-06.C5、C6 判。', J, 'zoom', key='flapline')
ev('3.2.3', '封口里面有一块灰绿色的倒三角形', '封口里面另有一块颜色不同的倒三角形内芯；没有内芯不满足。', J, 'zoom', key='lining')
ev('3.2.3', '灰绿色', '内芯是灰绿色；鲜绿、蓝色、白色或与信封同色不满足。', PJ, 'zoom')
ev('3.2.3', '上边与信封上边缘重合，几乎占满信封的宽度', '内芯的上边与信封上边缘重合，几乎占满信封的宽度；与上边缘之间留出一条边，或明显没有占满信封的宽度不满足。', PJ, 'zoom')
ev('3.2.3', '约到信封高度的五分之二', '内芯的下端约到信封高度的五分之二；不到四分之一，或超过一半不满足。内芯整体偏小、宽度也没占满的，由 C10 判，不在本条重复扣分。', PJ, 'zoom')
ev('3.2.3', '两者之间留出一圈宽度均匀的淡珊瑚粉色', '内芯的两条斜边与封口的斜边平行，中间留出一圈宽度均匀的边；贴在一起没有留边，或一头宽一头窄不满足。', J, 'zoom')

req('SR-06', '折边线', 'folds', 'element')
ev('3.3.1+3.1.3', '封口下方还有两条，左右对称', '封口下方有两条左右对称的斜线，各从信封左右两边向内往上走；没有、只有一条，或走向相反（越往里越低）不满足。', J, 'zoom', key='folds')
ev('3.3.1', '各从信封左右两边约五分之四高度处', '两条折边线的外端在信封左右两边、从上往下约五分之四的高度；在信封上半部分，或从底角出发不满足。', PJ, 'zoom')
ev('3.3.1', '倾斜 45 度', '两条折边线都倾斜约 45 度；接近水平或接近竖直不满足。', PJ, 'zoom')
ev('3.3.1', '到封口的斜边为止，被封口压住', '折边线往上走到封口的斜边为止，像被封口压住；画到封口上面，或离封口还有一段就断了不满足。', J, 'zoom')
ev('3.3.2+3.2.2', '与封口边缘的线相同，很细', '封口边缘和折边的线都很细；像粗描边一样明显不满足。', PJ, 'zoom', members=['封口边缘的线', '两条折边线'])
ev('3.3.2+3.2.2', '略深的珊瑚色', '封口边缘和折边的线都是比信封略深一点的珊瑚色；黑色、灰色、白色或对比强烈的颜色不满足。', PJ, 'zoom', members=['封口边缘的线', '两条折边线'])

req('SR-07', '细绳：横绳与整体', 'string', 'element')
ev('3.4.3+3.4.1+3.1.3', '横过信封，两端到信封左右边缘为止', '有一根横绳横过整个信封，两端正好到信封左右边缘；没有、只有一段，或伸出信封外不满足。', PJ, 'zoom', key='rope')
ev('3.4.3', '水平', '横绳是水平的；明显倾斜、下垂或弯成弧线不满足。绳结附近的微弯不影响本条。', PJ, 'zoom')
ev('3.4.3', '高度在信封正中', '横绳在信封高度的正中附近；在上三分之一或下三分之一不满足。', PJ, 'zoom')
ev('3.4.2', '白色', '横绳、绳圈和绳尾都是白色；有别的颜色不满足。', PJ, 'zoom', members=['横绳', '绳圈', '绳尾'])
ev('3.4.2', '粗细均匀', '横绳、绳圈和绳尾粗细一致，都是细线，约为信封宽度的百分之一；像丝带一样宽、一头粗一头细，或细到看不清不满足。', PJ, 'zoom', members=['横绳', '绳圈', '绳尾'])
ev('3.4.7+3.4.3', '细绳在最前面，压住封口和折边线', '细绳画在封口、内芯和折边线的前面，没有被它们盖住。', J, 'zoom')

req('SR-08', '蝴蝶结', 'bow', 'element')
ev('3.4.1', '绳上打着一个蝴蝶结', '横绳上有一个用同一根细绳打成的蝴蝶结；没有，或不止一个不满足。', J, 'zoom', key='bow')
ev('3.4.1+3.4.5', '两个绳圈', '蝴蝶结有两个绳圈；数量不同不满足。', J, 'zoom', key='loops')
ev('3.4.1+3.4.6', '两根绳尾', '蝴蝶结有两根绳尾；没有或数量不同不满足。', J, 'zoom', key='tails')
ev('3.4.4', '绳圈和绳尾都从这一点伸出', '绳圈和绳尾都从横绳上的同一个绳结伸出；与横绳脱开，或各从不同的地方伸出不满足。', J, 'zoom')
ev('3.4.4', '偏右，约在信封宽度从左数的十分之七处', '绳结偏右，约在信封宽度从左数的十分之七处；在左右正中、偏左或紧挨右边缘不满足。', PJ, 'zoom')
ev('3.4.5', '都是水滴形', '两个绳圈都是水滴形，在绳结处收尖，外端圆；是正圆、菱形或两端一样宽不满足。', J, 'zoom', members=['左边绳圈', '右边绳圈'])
ev('3.4.5', '空心线圈', '绳圈是空心的，透过它能看到后面的信封；填成实心色块不满足。', J, 'zoom', members=['左边绳圈', '右边绳圈'])
ev('3.4.5', '左边一个伸向左上方', '左边的绳圈伸向左上方；水平、朝下或接近竖直不满足。', J, 'zoom')
ev('3.4.5', '右边一个伸向右上方', '右边的绳圈伸向右上方；水平、朝下或接近竖直不满足。', J, 'zoom')
ev('3.4.5', '长度都约为信封宽度的四分之一', '两个绳圈的长度都约为信封宽度的四分之一；不到八分之一，或超过四成不满足。', PJ, 'zoom', members=['左边绳圈', '右边绳圈'])
ev('3.4.6', '都略带弧度', '两根绳尾都略带弧度；是笔直的线，或卷成一圈不满足。', J, 'zoom', members=['左边绳尾', '右边绳尾'])
ev('3.4.6', '左边一根伸向左下方，末端约在信封的左右正中', '左边的绳尾伸向左下方，末端大约在信封的左右正中；朝别的方向、只有很短一截，或伸到信封左边缘附近不满足。只因绳结位置偏了造成的，由 C5 判，不在本条重复扣分。', PJ, 'zoom')
ev('3.4.6', '右边一根伸向右下方，末端接近信封右边缘', '右边的绳尾伸向右下方，末端接近信封右边缘；朝别的方向、只有很短一截，或伸出信封外不满足。只因绳结位置偏了造成的，由 C5 判，不在本条重复扣分。', PJ, 'zoom')

# ================================================================ dynamic: opened envelope
req('DR-01', '点击打开与合上', 'toggle', 'interaction', 'dynamic')
ev('M1.1+M1.2', '点击信封的任意位置', '点击信封的任何一处都能打开它；点击后没有变化，或只有某一处能点不满足。打开后的样子由 DR-02 至 DR-05 判。', PJ, 'click', members=['点击信封下部', '点击封口'], key='open')
ev('M1.1', '点击提示文字或空白处没有反应', '合着时点击提示文字或信封外的空白处，信封不打开；打开后点击信封和信纸旁边的空白处，信封不合上。', P, 'click_out', members=['合着时点提示文字', '合着时点空白处', '打开后点空白处'])
ev('M1.2+M1.4', '没有过渡过程', '打开和合上都是立即的，看不到翻开、抽出、旋转或渐变的过程。点击后本就没有变化的，不在本条重复扣分。', P, 'click_seq', members=['打开', '合上'])
ev('M1.3', '打开状态一直保持', '打开后把指针移开，信封仍然开着；自己合上不满足。', P, 'keep')
ev('M1.4+M1.3', '再次点击后立即回到合上的样子，与最初的画面完全相同', '再次点击信封或信纸，信封合上，画面与最初相同；合不上，或留下看得出的差别不满足。边缘上肉眼看不出的渲染细差不计。', P, 'back', members=['点击信封', '点击信纸'])
ev('M7.1', '没有自动播放或循环的动画', '指针不动时，间隔 2 秒的截图相同，没有自动播放或循环的动画。边缘上肉眼看不出的渲染细差不计。', P, 'idle', members=['合着', '打开'])
ev('M7.1', '鼠标移到信封上时没有变化', '指针移到信封上时，画面没有变化；放大、变色或出现阴影不满足。指针样式不计。', P, 'hover')

req('DR-02', '打开后信封的位置与倾斜', 'open_envelope', 'element', 'dynamic')
ev('M2.2', '整体向下移动约信封高度的五分之二', '打开后，信封比合着时低约信封高度的五分之二；几乎没有下移，或下移超过信封高度的七成不满足。', PJ, 'o')
ev('M2.2', '信封仍在左右正中附近', '打开后，信封仍在页面的左右正中附近；明显移到一边不满足。', PJ, 'o')
ev('M2.3', '信封顺时针倾斜', '打开后，信封向右倒，顺时针倾斜；没有倾斜或逆时针倾斜不满足。', PJ, 'o', key='tilt')
ev('M2.3', '约 7 度', '信封倾斜的角度不大，约 7 度；小到几乎看不出来，或超过 15 度不满足。没有倾斜的，由 C3 判，不在本条重复扣分。', PJ, 'o')
ev('M2.3+M5.4', '信纸和封口随信封一起倾斜', '信纸、信纸上的文字和翻开的封口与信封倾斜的角度一致；有一样仍是正的不满足。只看是否一致。', PJ, 'o', members=['信纸', '信纸上的文字', '翻开的封口'])
ev('M2.4', '信封大小与合上时基本相同', '打开后，信封的大小与合着时基本相同；明显放大或缩小不满足。', PJ, 'o')
ev('M2.1', '背景不变', '打开后，页面背景与合着时相同；变色、变暗或多出遮罩不满足。', P, 'o')
ev('M6.1', '横绳和蝴蝶结全部消失', '打开后，横绳和蝴蝶结都看不到；留下一部分不满足。确认合着时就没有细绳的，不在本条重复扣分。', PJ, 'oz', target='string')
ev('M6.2', '全部消失', '打开后，提示文字看不到；仍显示，或从信封边上露出一部分不满足。确认合着时就没有提示文字的，不在本条重复扣分。', P, 'o', target='hint')

req('DR-03', '信封口与折边', 'open_pocket', 'element', 'dynamic')
ev('M3.1', '信封口露出内壁', '信封口露出里面的内壁，在信纸左右两侧各能看到一块；看不到内壁，或直接露出页面背景不满足。因信纸太宽挡住的，由 DR-05.C5 判，不在本条重复扣分。', J, 'oz', members=['信纸左侧', '信纸右侧'], key='inner')
ev('M3.1', '比信封面更深的珊瑚色', '内壁是珊瑚色，比信封面深，能分清里外；与信封面分不出深浅，或换成别的色相不满足。', PJ, 'oz')
ev('M3.2', '各从信封左右两边靠近上端的位置斜向中间的下方，组成一个“V”形的开口', '信封口左右各有一片折边，从信封两边靠近上端的位置斜向中间的下方，合成“V”形的开口；信封口是平的，或只有一侧有折边不满足。', J, 'oz', key='vfold')
ev('M3.2+M5.2+M3.3', '压在信纸前面', '左右折边和下方折边都在信纸前面，挡住信纸的下部；信纸盖在其中一片上面不满足。', J, 'oz', members=['左侧折边', '右侧折边', '下方折边'])
ev('M3.2+M3.3', '淡珊瑚粉色的折边', '左右折边和下方折边都是与合着时信封面相同的淡珊瑚粉色；有一片换了颜色不满足。只比较打开前后是否一致。', PJ, 'oz', members=['左侧折边', '右侧折边', '下方折边'])
ev('M3.3', '上端是居中的圆尖端', '下方有一片折边，上端是左右居中的圆尖端；没有这片折边，或上端是平的、尖角的不满足。', J, 'oz', key='bottom')
ev('M3.3', '约到信封高度的五分之二处', '下方折边的圆尖端约到信封高度的五分之二处（从上往下算）；高到接近信封上边缘，或低到六成以下不满足。', PJ, 'oz')
ev('M3.3', '压在左右折边前面', '下方折边在左右折边的前面；被它们盖住不满足。与信纸的前后由 C4 判。', J, 'oz')
ev('M3.3', '它的边缘就是合上时那两条折边线，颜色和粗细不变', '下方折边的边缘有细线，与合着时的两条折边线在信封上的位置、颜色和粗细一致；消失、移位或变样不满足。只比较打开前后是否一致。折边高低不对由 C7 判；合着时就没有折边线的由 SR-06.C1 判，都不在本条重复扣分。', J, 'oz')

req('DR-04', '翻开的封口', 'open_flap', 'element', 'dynamic')
ev('M4.1', '从信封的上边缘向上翻开', '封口从信封的上边缘向上翻开，不再盖在信封前面；仍盖着、整个消失，或与信封脱开不满足。', J, 'oz', key='flapup')
ev('M4.1', '在信纸后面', '翻开的封口在信纸后面，左右两侧各露出一小块；封口盖在信纸上，或有一侧看不到不满足。因信纸太宽挡住的，由 DR-05.C5 判，不在本条重复扣分。', J, 'oz', members=['左侧', '右侧'])
ev('M4.1', '看不到它的尖端', '封口的尖端被信纸挡住，看不到；尖端从信纸上方露出来不满足。因信纸伸出得太短造成的，由 DR-05.C4 判，不在本条重复扣分。', J, 'oz')
ev('M4.2', '外圈为与内壁相同的深一些的珊瑚色', '翻开的封口外圈是比信封面深的珊瑚色，与内壁相同；仍是淡珊瑚粉色，或换成别的颜色不满足。', PJ, 'oz')
ev('M4.2', '靠内的一小块为灰绿色', '翻开的封口上，靠内的一小块是灰绿色；整片同一种颜色，或换成别的颜色不满足。', PJ, 'oz')

req('DR-05', '信纸', 'letter', 'element', 'dynamic')
ev('M5.1+M2.1', '从信封口向上伸出', '打开后，有一张信纸从信封口向上伸出；没有信纸，或信纸在信封旁边、下方不满足。', J, 'oz', key='letter')
ev('M5.1', '白色', '信纸是白色；米黄、粉色等看得出的颜色不满足。', PJ, 'oz')
ev('M5.1', '四角为直角', '信纸是四角为直角的长方形；上面两角是圆角、卷角，或边缘是波浪形不满足。倾斜带来的轻微变形不影响本条。', J, 'oz')
ev('M5.1', '高出信封上边缘约信封高度的一半', '信纸高出信封上边缘的部分约为信封高度的一半；不到四分之一，或超过八成不满足。', PJ, 'oz')
ev('M5.1', '宽度约为信封的八成', '信纸比信封窄，宽度约为信封的八成；不到六成，或与信封一样宽甚至更宽不满足。', PJ, 'oz')
ev('M5.2', '下端插在信封里，被左右折边和下方折边挡住，看不到下边缘', '信纸的下端插在信封里，看不到它的下边缘；下边缘悬在信封口上方，或从信封下面露出来不满足。信纸盖在折边上面的，由 DR-03.C4 判，不在本条重复扣分。', J, 'oz')
ev('M5.3', '大小写和标点照原样', '信纸上的文字与 input 逐字一致，包括“its”没有撇号、“i”小写；缺字、改写或改正不满足。换行位置不计。', P, 'oz', key='text')
ev('M5.4', '左对齐', '信纸上的文字左对齐；居中、右对齐或两端对齐不满足。', PJ, 'oz')
ev('M5.4', '自动换行为五行', '信纸上的文字排成五行，多一行或少一行也可以；差得更多，或伸出信纸不满足。只因字号不对造成的，由 C14 判，不在本条重复扣分。', PJ, 'oz')
ev('M5.4', '四周留有白边', '文字与信纸的上边和左右两边之间都留有白边；贴着边不满足。', PJ, 'oz')
ev('M5.4', '在信纸的上部', '文字在信纸的上部，下方留出较多空白；放在正中或靠下，或把露出的信纸占满不满足。只因字号不对造成的，由 C14 判，不在本条重复扣分。', PJ, 'oz')
ev('M5.5', '与提示文字相同的手写花体', '信纸上的文字与提示文字是同一种字体；两处字体不同不满足。只看是否相同，字体本身由 SR-03.C5 判。', PJ, 'oz')
ev('M5.5', '深灰色', '信纸上的文字与提示文字颜色相同；两处颜色看得出不同不满足。只看是否相同，颜色本身由 SR-03.C7 判。', PJ, 'oz')
ev('M5.5', '字号约为提示文字的三分之二', '信纸上的文字比提示文字小，约为它的三分之二；一样大或更大，或不到它的四成不满足。', P, 'oz')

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


OPEN = ids('DR-02') + ids('DR-03') + ids('DR-04') + ids('DR-05')
prerequisites = [
    pre(KEYS['envelope'], ['SR-02.C2', 'SR-02.C3', 'SR-02.C4', 'SR-02.C5', 'SR-02.C6', 'SR-03.C2', 'SR-03.C4'] + ids('SR-04', KEYS['envelope']) + ids('SR-05') + ids('SR-06')
        + ids('SR-07') + ids('SR-08') + ids('DR-01', 'DR-01.C6') + OPEN, '确认没有信封；只阻断确实无法观察的条件，样子不对但仍能看的照常判'),
    pre(KEYS['hint'], ids('SR-03', KEYS['hint']) + ['SR-02.C3', 'DR-05.C12', 'DR-05.C14'], '确认没有提示文字；文字有错但仍在的照常判。SR-02.C1、C5 只阻断提示文字这一个成员'),
    pre(KEYS['flap'], ids('SR-05', KEYS['flap']) + ['SR-06.C4', 'DR-04.C1', 'DR-04.C2', 'DR-04.C3', 'DR-04.C4', 'DR-04.C5'], '确认没有封口'),
    pre(KEYS['lining'], ['SR-05.C9', 'SR-05.C10', 'SR-05.C11', 'SR-05.C12'], '确认没有内芯；SR-05.C4 只阻断内芯这一个成员'),
    pre(KEYS['folds'], ['SR-06.C2', 'SR-06.C3', 'SR-06.C4'], '确认没有折边线；SR-06.C5、C6 只阻断折边线这一个成员'),
    pre(KEYS['rope'], ['SR-07.C2', 'SR-07.C3'], '确认没有横绳；SR-07 其余条件只阻断横绳这一个成员'),
    pre(KEYS['bow'], ids('SR-08', KEYS['bow']), '确认没有蝴蝶结'),
    pre(KEYS['loops'], ['SR-08.C6', 'SR-08.C7', 'SR-08.C8', 'SR-08.C9', 'SR-08.C10'], '确认没有绳圈；只是数量不同时照常判'),
    pre(KEYS['tails'], ['SR-08.C11', 'SR-08.C12', 'SR-08.C13'], '确认没有绳尾；只是数量不同时照常判'),
    pre(KEYS['open'], ['DR-01.C4', 'DR-01.C5'] + OPEN, '确认点击后信封没有打开'),
    pre(KEYS['inner'], ['DR-03.C2'], '确认看不到内壁'),
    pre(KEYS['vfold'], ['DR-03.C8'], '确认没有左右折边；DR-03.C4、C5 只阻断左右折边这两个成员'),
    pre(KEYS['bottom'], ['DR-03.C7', 'DR-03.C8', 'DR-03.C9'], '确认没有下方折边；只是上端形状不对时照常判。DR-03.C4、C5 只阻断下方折边这一个成员'),
    pre(KEYS['flapup'], ['DR-04.C2', 'DR-04.C3', 'DR-04.C4', 'DR-04.C5'], '确认封口没有翻开或整个消失'),
    pre(KEYS['letter'], ids('DR-05', KEYS['letter']) + ['DR-03.C4', 'DR-04.C2', 'DR-04.C3'], '确认没有信纸；DR-02.C5 只阻断信纸和文字这两个成员'),
    pre(KEYS['text'], [f'DR-05.C{i}' for i in range(8, 15)], '确认信纸上没有文字；文字有错但仍在的照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps approved by the user, 2026-12-28
    {'id': 'M1', 'name': '背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '合着的信封和提示文字', 'cap': 5.0, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
    {'id': 'M3', 'name': '打开的信封和信纸', 'cap': 4.5, 'requirements': ['DR-01', 'DR-02', 'DR-03', 'DR-04', 'DR-05']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-268',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。2026-12-30 用户原话“都按建议做”：删掉 GT 里多余的一层 body 标签（格式检查 G4），GT 哈希随之更新，规则条件和分值不变。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '用户 2026-12-27 通过第一步（“通过，五处都改”）。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-28：“都按清单改”）后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据（source_basis）。'},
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
                      'note': '1920×1080 和 375×667 只用于大小不变、居中、完整和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '信封约占页面宽度的四分之一，折边线、细绳、信封口和信纸文字给 Judge 附 3 倍放大截图。',
        'resources': '手写花体可以用外部字体。字体因评测环境联网失败没有加载的，字体条件记 UNRESOLVED，不判 FAIL。',
    },
    'measure_policy': {
        'left_right': '上下左右一律按画面方向；打开后信封倾斜，信封的上边缘、左右两边随信封一起算。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用样式、矢量图形、画布或图片画都可以，只看画面。',
        'pointer': '点击信封时点在信封面、封口或信纸上；判断画面前先把指针移到空白处。',
        'members': '同一要求作用在左右两侧、多片折边、细绳的几个部分、两种状态或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-28 定：“通过，上限按建议”。',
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
            '打开后沿用合着时的错误': '信封颜色、折边线、字体在合着时已经错的，只在 SR 条件里扣；打开后的条件只看前后是否一致。',
            '封口边缘的线': '有没有由 SR-05.C7 判；粗细和颜色与折边线合在 SR-06.C5、C6 判。',
            '信纸的大小': '信纸太宽或伸出太短，只由 DR-05.C4、C5 判；因此看不到内壁、封口两侧或露出封口尖端的，不再重复扣分。',
            '信纸与折边的前后': '信纸盖在任何一片折边上面都由 DR-03.C4 判；信纸下边缘悬空由 DR-05.C6 判。',
            '细绳、提示文字缺失': '由 SR-07、SR-08、SR-03 和依赖规则处理；打开后消失（DR-02.C8、C9）不再重复扣分。',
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
