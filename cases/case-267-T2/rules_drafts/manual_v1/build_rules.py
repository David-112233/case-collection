"""Build eval_rules.json and the listing part of review.md for case-267 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs, motion items with an M prefix); since step 4 source_refs and
source_quote point to the final input.json, taken from final_sources.py.
Run from the repo root: python cases/case-267-T2/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'6.3', 'M1.4', 'M1.5', 'M1.6'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) ?(.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# facts that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.4 “四周大片留白”': '由三明治的大小（SR-05.C2、C3）和位置（SR-05.C1）带来',
    '3.2 “越往外越淡”、3.3 “紧贴面包底边处略深”': '是同一层由深到浅的变化，由 SR-04.C3 判一次',
    '5.1 “略偏右”': '由左前侧面比右前侧面宽一倍（SR-07.C4）带来',
    '6.1 “在番茄下面”、6.2 “在奶酪下面”、6.3.1 “紧挨在上层面包下面”': '与 4.3 的上下顺序是同一事实，由 SR-06.C5 判一次',
    'M1.2 “从上到下的层次不变”': '合拢时的顺序由 SR-06.C5 判；散开后只看有没有被打乱（DR-03.C3）',
    'M1.3 “上移最多，约为合拢时三明治的高度”': '由散开后总高度约为 2 倍（DR-03.C2）和层次不变（DR-03.C3）带来',
    'M1.4.1 “露出几乎整片”': '由各层主要的面都看得清（DR-03.C4）判',
    'M1.4.1 “左前角为下垂的圆角”': '与合拢时奶酪左端的圆角是同一处，由 SR-10.C3 判一次',
    'M1.4.2 “大小不一”': '由最大的一个和细长的一个（DR-05.C8 至 C10）带来',
    'M1.5.1 “靠前的边缘下方露出暗红色的侧面”、M1.5.2 “外圈为鲜红色”': '与合拢时露出的两条红色是同一处，由 SR-09.C3、C4 判一次',
    'M1.6.1 “中间靠后的部分被番茄挡住”': '由层次和遮挡（DR-03.C3、C4）带来；挡得多一点少一点不扣分',
    'M1.6.2 生菜的颜色和窄边': '与合拢时相同，由 SR-08.C2、C4 判一次',
}

W = '宽屏 1280×900'
Z = '给 Judge 附三明治的 3 倍放大截图（device_scale_factor 3）'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态，指针停在页面空白处；{Z}。', 'default', ['wide']),
    'bzoom': (f'{W} 默认状态，指针停在页面空白处；给 Judge 附气泡的 3 倍放大截图。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸和位置。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 375×667 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'three': (f'{W}、1920×1080 与窄屏 375×667 三个视口的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'both': (f'{W}；默认状态和悬停散开后的状态一起看，{Z}。', 'compare_states', ['wide']),
    'hover': (f'{W}；指针移到三明治正中，画面稳定后采证。', 'hover', ['wide']),
    'hzoom': (f'{W}；指针移到三明治正中，画面稳定后采证；{Z}。', 'hover', ['wide']),
    'seq': (f'{W}；指针移到三明治正中、再移到页面空白处，两次动作后约 0.1 秒与 1.5 秒各采证一次。', 'hover_sequence', ['wide']),
    'hold': (f'{W}；指针先移到三明治正中停 2 秒，再直接移到升起的上层面包上停 2 秒，两处停留期间连续采证。', 'hover', ['wide']),
    'leave': (f'{W}；指针移到三明治正中，散开后移到页面空白处，与移入前的画面对比。', 'after_leave', ['wide']),
    'again': (f'{W}；连续移入、移开三次，每次都采证。', 'after_leave', ['wide']),
    'idle': (f'{W}；默认状态（指针在空白处）和散开状态（指针不动）下，各间隔 2 秒连续截图。', 'idle', ['wide']),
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


# ================================================================ static
V3 = ['1280×900', '1920×1080', '375×667']
BUNS = ['上层面包', '下层面包']

req('SR-01', '背景与页面', 'page', 'region')
ev('1.1', '整页纯白', '页面背景是均匀的白色；有颜色、明显发灰、有渐变或纹理不满足。三明治下方的投影不影响本条。', PJ)
ev('1.2', '没有标题、按钮和其他元素', '除气泡、三明治和投影外，页面上没有明显多余的内容，如标题、说明文字、按钮、盘子或桌面。', PJ)
ev('1.6', '不出现滚动条', '三个视口的默认状态下都没有滚动条，也不能滚动。', P, 'three', members=V3)

# ---- 气泡
req('SR-02', '提示气泡', 'bubble', 'element')
ev('2.1+1.2', '一个', '页面上有一个提示气泡；没有，或多于一个不满足。', PJ, key='bubble')
ev('2.1+1.3', '在三明治左上方', '气泡在合拢的三明治左上方；在右侧、正上方、正下方，或压在三明治上不满足。', PJ)
ev('2.1', '气泡底边略低于三明治的最高处', '气泡底边的高度与三明治最高处接近，略低一点；整个气泡高高悬在三明治上方，或降到三明治的下半部不满足。气泡不在三明治左上方造成的，由 C2 判，不在本条重复扣分。', P)
ev('1.4', '气泡宽度约为三明治宽度的三分之一', '气泡宽度约为合拢的三明治宽度的三分之一；不到五分之一或超过一半不满足。', P)
ev('2.2', '横向的椭圆', '气泡主体是椭圆；圆角矩形、云朵形或别的形状不满足。', PJ, 'bzoom')
ev('2.2', '宽约为高的 1.4 倍', '气泡主体宽大于高，约为 1.4 倍；正圆、竖长，或宽超过高的两倍不满足。', P)
ev('2.2', '伸出一个小尖角', '气泡边缘伸出一个小尖角；没有尖角，或用几个小圆点代替不满足。', PJ, 'bzoom', key='tail')
ev('2.2', '右下边缘伸出一个小尖角，朝向三明治', '小尖角在气泡的右下边缘，朝向三明治；在左侧、上方或指向别处不满足。', J, 'bzoom')
ev('2.3', '均匀的浅灰色', '气泡是均匀的浅灰色；白色到与背景分不开、深灰、有别的色彩或有渐变不满足。', PJ)
ev('2.3', '没有描边和阴影', '气泡没有描边，也没有阴影。', PJ, 'bzoom', members=['描边', '阴影'])

req('SR-03', '气泡里的文字', 'bubble.text', 'element')
ev('2.4', '一行“hover!”', '气泡里写着一行“hover!”；拼写、大小写不同，缺少叹号或译成中文不满足。', PJ, 'bzoom', key='text')
ev('2.4', '气泡正中', '文字在气泡主体里左右、上下都居中；明显偏向一边不满足。', PJ)
ev('2.4', '手写风格的字体', '文字是手写风格的字体；普通的无衬线、衬线或等宽字体不满足。具体哪一种手写字体不作要求。', J, 'bzoom')
ev('2.4', '灰褐色', '文字是灰褐色；黑色、纯灰或鲜艳的颜色不满足。', PJ, 'bzoom')
ev('2.4', '宽度约为气泡宽度的一半', '文字宽度约为气泡宽度的一半；不到三分之一，或几乎撑满气泡不满足。', P)

# ---- 投影
req('SR-04', '地面上的投影', 'shadow', 'element')
ev('3.1', '只在三明治最下面那片面包的下方', '最下面那片面包的下方有投影，与面包底边相接；没有投影，或投影与面包脱开不满足。', PJ, key='shadow')
ev('3.1', '主要偏向页面右下方；左侧只露出窄窄一条', '投影主要偏向页面右下方，左侧露得很少；左右对称、偏向左侧或只在上方不满足。', PJ)
ev('3.2', '边缘柔和模糊，越往外越淡', '投影边缘柔和，从面包底边向外由深变淡；边缘清晰的实心色块不满足。', PJ, 'zoom')
ev('3.2', '向右超出面包约七分之一个面包宽', '投影向右超出面包一小截，约为面包宽度的七分之一；右侧完全看不到，或超出面包宽度的三分之一不满足。投影的方向不对（偏向左侧或左右对称）造成的，由 C2 判，不在本条重复扣分。', PJ, 'zoom')
ev('3.3', '浅灰色', '投影是浅灰色；接近黑色或带明显色彩不满足。', PJ)

# ---- 三明治：位置大小、整体
req('SR-05', '三明治的位置、大小和缩放', 'sandwich.placement', 'relation')
ev('1.3', '三明治大致在页面正中', '合拢的三明治大致在页面正中，左右、上下都没有明显偏离；贴着页面一边或明显偏在一侧不满足。', P)
ev('1.4', '合拢的三明治宽度约为页面宽度的四分之一', '1280×900 下，合拢的三明治宽度约为页面宽度的四分之一；不到六分之一或超过五分之二不满足。', P)
ev('1.4', '高度约为页面高度的五分之一', '1280×900 下，合拢的三明治高度约为页面高度的五分之一；不到八分之一或超过三分之一不满足。三明治整体放大或缩小造成、已由 C2 判的，不在本条重复扣分。', P)
ev('1.5', '较宽的页面上，气泡和三明治大小不变', '页面从 1280×900 变到 1920×1080 时，气泡和三明治的大小不变，仍在页面正中；跟着放大或偏到一边不满足。1280×900 下就没有居中的，由 C1 判，不在本条重复扣分。', P, 'xwide', members=['气泡', '三明治'])
ev('1.5', '气泡和三明治作为整体随页面宽度等比缩小，相对位置不变', '375×667 下，气泡和三明治一起等比缩小，相对位置与宽屏相同；大小不变而溢出或被裁、只缩小其中一个，或气泡挪到别处不满足。', PJ, 'narrow')

req('SR-06', '三明治整体与层次', 'sandwich', 'element')
ev('4.2+1.2', '合拢，各层叠在一起', '默认状态下有一个三明治，各层贴着叠在一起；层与层之间留有空当、已经散开，或没有三明治不满足。', PJ, 'zoom', key='sandwich')
ev('4.1', '能看到面包朝上的一面', '从斜上方看过去，能看到上层面包朝上的一整面；只画出正侧面不满足。', J, 'zoom')
ev('4.1+5.1', '朝左前和朝右前的两个侧面', '面包有一个角朝向页面下方，能同时看到朝左前和朝右前的两个侧面；只有一个正对着的侧面，或没有侧面不满足。', J, 'zoom')
ev('4.3', '共五层', '五层齐全：上层面包、奶酪、番茄、生菜、下层面包；缺少任何一层，或多出肉饼等别的一层不满足。', PJ, 'both', members=['上层面包', '奶酪', '番茄', '生菜', '下层面包'], key='layers')
ev('4.3', '从上到下依次为上层面包、奶酪、番茄、生菜、下层面包', '合拢时从上到下依次为上层面包、奶酪、番茄、生菜、下层面包；顺序不同不满足。缺少某一层由 C4 判。', J, 'zoom', key='order')
ev('4.4', '夹在中间的三层只露出靠前和两侧的边缘', '合拢时上面的层盖住下面的层，奶酪、番茄、生菜只露出边缘；能看到其中某一层的大半个面不满足。默认就散开造成的，由 C1 判，不在本条重复扣分。', J, 'zoom')
ev('4.5', '上层面包比下层面包向右下歪约 5 度', '合拢时两片面包没有对齐，上层面包比下层面包向右下歪一点，两片面包的边不平行；完全平行，或歪向左下不满足。', PJ, 'zoom', key='skew')
ev('4.5', '向右下歪约 5 度', '两片面包相差的角度很小，约 5 度；超过约 15 度不满足。完全没有歪由 C7 判。', P, 'zoom')

# ---- 面包
req('SR-07', '面包', 'sandwich.bread', 'element')
ev('5.1', '上下两片大小和形状相同', '上下两片面包大小和形状相同；一大一小，或形状不同不满足。', PJ, 'both')
ev('5.1', '圆角的方形厚片', '面包朝上的一面是方形；圆形、三角形或明显的长条形不满足。', J, 'both', members=BUNS)
ev('5.1', '圆角的方形厚片', '面包的几个角是圆角；棱角尖锐不满足。', J, 'both', members=BUNS)
ev('5.2', '露出的宽度约为朝右前侧面的 2 倍', '朝左前的侧面比朝右前的侧面长，露出的宽度约为它的 2 倍；两个侧面差不多宽、右侧更宽，或相差超过四倍不满足。只看得到一个侧面，或没有侧面的，由 SR-06.C3 判，不在本条重复扣分。', PJ, 'both', members=BUNS)
ev('5.1', '厚度约为面包宽度的十分之一', '面包有明显的厚度，约为面包宽度的十分之一；薄得像纸，或超过宽度的五分之一不满足。完全没有侧面的，由 SR-06.C3 判，不在本条重复扣分。', PJ, 'both', members=BUNS)
ev('5.2', '外缘有一圈很细、颜色更深的面包边', '朝上的一面外缘有一圈颜色更深的面包边；没有，或只有一部分不满足。', J, 'both', members=BUNS, key='crust')
ev('5.2', '一圈很细', '面包边很细，朝上的一面绝大部分是面包心；面包边宽得像相框不满足。', J, 'both', members=BUNS)
ev('5.3', '朝上的一面为浅米黄色', '上层面包朝上的一面是浅米黄色；白色、深褐色或别的颜色不满足。', PJ)
ev('5.3', '靠后的边缘附近略微更亮', '上层面包朝上的一面，靠后（页面上方）的边缘附近比中间略亮；整面颜色一样，或亮在别处不满足。差别很小，放大后看得出就算满足。', PJ, 'zoom')
ev('5.3', '面包边为浅褐色', '上层面包的面包边是浅褐色；深褐、黑色或别的颜色不满足。', PJ, 'zoom')
ev('5.3', '左前侧面为浅桃色', '上层面包朝左前的侧面是浅桃色（偏橙粉的浅色）；深褐、灰色或别的颜色不满足。', PJ)
ev('5.3', '右前侧面略深', '朝右前的侧面比朝左前的侧面略深；一样深、更浅，或深得像另一种颜色不满足。', PJ, 'both', members=BUNS)
ev('5.3', '两个侧面在圆角处柔和过渡', '上层面包两个侧面的颜色在圆角处柔和过渡；中间有一条生硬的分界线或描边不满足。', J, 'zoom')
ev('5.4', '各面与上层面包同一色系，但都更深一点', '下层面包的各个面与上层面包是同一色系，都比上层对应的面深一点；颜色完全相同、更浅，或深得像烤焦不满足。', PJ, 'both', members=['朝上的一面', '面包边', '两个侧面'])
ev('5.5', '两个侧面大部分可见', '合拢时，下层面包的两个侧面大部分看得见；被垂下来的夹层盖住大半不满足。', J, 'zoom')
ev('5.5', '只在前角附近和右后角各露出一小块', '合拢时，下层面包朝上的一面在前角附近和右后角各露出一小块；某一处完全看不到不满足。面积很小，放大后看得见就算满足。', J, 'zoom', members=['前角附近', '右后角'])

# ---- 夹层
req('SR-08', '生菜', 'sandwich.lettuce', 'element')
ev('6.1', '从番茄两侧露出来', '合拢时，番茄的左右两侧都能看到生菜；只在一侧露出不满足。', J, 'zoom')
ev('6.1+M1.6.2', '浅绿色', '生菜是浅绿色；深绿、黄绿发黄或别的颜色不满足。', PJ, 'both')
ev('6.1+M1.6.1', '外缘呈起伏的波浪形', '生菜的外缘有大小不一的起伏，像不规则的叶片；光滑的椭圆或直边的方片不满足。两种状态合判一次。', J, 'both')
ev('6.1+M1.6.2', '下缘有一条略深的绿色窄边', '生菜靠前的下缘有一条略深的绿色窄边；没有，或宽得像另一层不满足。两种状态合判一次。', J, 'both')

req('SR-09', '番茄', 'sandwich.tomato', 'element')
ev('6.2', '靠前的一道弧形边缘', '合拢时，番茄露出的是一道向下弯的弧形边缘，中间最宽、向两端变窄；直条，或上下一样宽的横带不满足。', J, 'zoom')
ev('6.2+M1.5.1', '左右宽度约为面包宽度的三分之二', '番茄比面包窄，宽度约为面包宽度的三分之二；不到一半，或与面包一样宽不满足。两种状态合判一次。', PJ, 'both')
ev('6.2+M1.5.2', '上面一条为鲜红色', '番茄朝上的一面靠外的部分是鲜红色；粉色、橙色或暗红不满足。两种状态合判一次。', PJ, 'both')
ev('6.2+M1.5.1', '下面一条为暗红色，像有厚度的圆片', '番茄靠前的边缘下方有一条暗红色的侧面，看得出厚度；没有这条，或与上面同色不满足。两种状态合判一次。', PJ, 'both')

req('SR-10', '奶酪', 'sandwich.cheese', 'element')
ev('6.3.1', '没有厚度的薄片', '奶酪是薄片，看不出侧面的厚度；画成厚块或有明显的侧面不满足。', J, 'both')
ev('6.3.1', '左端伸出面包之外约十分之一个面包宽', '合拢时，奶酪左端伸到面包外面一小截，约为面包宽度的十分之一；没有伸出，或伸出超过四分之一不满足。', PJ, 'zoom')
ev('6.3.1+M1.4.1', '末端为圆角并略微下垂', '奶酪左前的一角是圆角，略微往下垂；是尖角、直角，或平直不下垂不满足。两种状态合判一次。', J, 'both')
ev('6.3.1', '前缘大致水平', '合拢时，奶酪的前缘大致水平；明显斜着，或跟着面包的角折下来不满足。中间往下鼓的一段不影响本条。', J, 'zoom')
ev('6.3.1', '中间一段呈弧形向下鼓出', '合拢时，奶酪前缘中间有一段向下鼓出的弧形；整条是直线不满足。', J, 'zoom')
ev('6.3.1', '右端在上层面包右下方露出一个圆角', '合拢时，上层面包的右下方能看到奶酪露出的一角；右侧完全看不到奶酪不满足。', J, 'zoom')
ev('6.3.2', '均匀的亮黄色', '奶酪是均匀的亮黄色；橙色、浅得发白，或有渐变花纹不满足。上层面包投下的阴影不影响本条。', PJ, 'both')
ev('6.3.2', '紧贴上层面包下沿处有一条柔和的阴影', '合拢时，奶酪上紧贴上层面包下沿的地方有一条柔和的阴影；没有，或是生硬的深色条不满足。', PJ, 'zoom', key='cheese_shadow')
ev('6.3.3', '露出的部分只能看到一个孔', '合拢时，奶酪露出的部分能看到一个孔；一个也没有，或有好几个不满足。', J, 'zoom', key='hole')
ev('6.3.3', '在靠左的位置', '合拢时看得到的孔在奶酪靠左的位置；在中间或右侧不满足。', J, 'zoom')
ev('6.3.3', '很小的横向扁椭圆', '合拢时看得到的孔是很小的横向扁椭圆；正圆，或大得占去露出部分的一大块不满足。', J, 'zoom')
ev('6.3.3', '透出下面番茄的红色', '合拢时，孔里透出下面番茄的红色；是白色、深黄色或别的填色不满足。孔边带一点生菜的绿色不影响本条。只因各层的顺序不对、下面不是番茄造成的，由 SR-06.C5 判，不在本条重复扣分。', PJ, 'zoom')

# ================================================================ dynamic
FOUR = ['上层面包', '奶酪', '番茄', '生菜']
req('DR-01', '悬停散开与还原', 'sandwich.hover', 'interaction', 'dynamic')
ev('M1.1', '三明治从合拢变为各层上下散开', '指针移到三明治上时，各层上下分开；没有变化，或只是整体放大、移动不满足。', PJ, 'hover', key='spread')
ev('M1.1+M2.1', '直接切换，没有过渡过程', '散开和合拢都直接切换；动作后约 0.1 秒还停在中间位置、慢慢滑到位的不满足。', P, 'seq', members=['散开', '合拢'])
ev('M1.1', '鼠标停在散开的三明治上时保持散开', '指针停在散开的三明治上时一直保持散开；自己合拢，或来回跳动不满足。', P, 'hold', members=['停在正中', '停在升起的上层面包上'])
ev('M2.1', '鼠标离开三明治后，各层立即回到合拢状态', '指针离开后回到合拢状态，与移入前的画面相同；保持散开，或有某一层没有还原不满足。投影里零星几个像素的差别不影响本条。', P, 'leave')
ev('M2.1', '可以反复切换', '连续移入、移开三次，每次移入都能散开；第二次起不再散开不满足。移开后没有还原的，由 C4 判，不在本条重复扣分。', P, 'again')

req('DR-02', '静止的部分', 'page', 'interaction', 'dynamic')
ev('M3.1+M1.2+M1.7', '气泡、投影、下层面包和背景始终静止', '散开前后，气泡、投影和下层面包的位置、大小、角度都不变；其中任何一个跟着移动、变形或消失不满足。', PJ, 'hover', members=['气泡', '投影', '下层面包'])
ev('M3.1', '没有自动播放或循环的动画', '指针不动时画面完全静止；默认或散开状态下有浮动、摇晃、闪烁不满足。悬停引起的来回跳动由 DR-01.C3 判，不在本条重复扣分。', P, 'idle', members=['默认状态', '散开状态'])

req('DR-03', '散开后的整体', 'sandwich.spread', 'relation', 'dynamic')
ev('M1.2', '上面四层都向上移', '散开后，上层面包、奶酪、番茄、生菜都比合拢时高；其中某一层留在原处、往下移，或只往旁边移不满足。转动带来的左右偏移不影响本条。', PJ, 'hover', members=FOUR)
ev('M1.2+M1.3', '散开后总高度约为合拢时的 2 倍', '散开后的总高度约为合拢时的 2 倍；不到 1.4 倍，或超过 3 倍不满足。只因上层面包没有上移造成的，由 C1 判，不在本条重复扣分。', P, 'hover')
ev('M1.2', '从上到下的层次不变', '散开后从上到下仍是上层面包、奶酪、番茄、生菜、下层面包，靠上的一层压在靠下的一层前面；次序或遮挡被打乱不满足。合拢时就错的顺序由 SR-06.C5 判。', J, 'hzoom')
ev('M1.2+M1.4.1', '上面四层互相只遮住靠边的一部分，朝上的面都能看到大半', '散开后，上面四层互相只遮住靠边的一部分，朝上的面都能看到大半；某一层被上面的层挡住一大半不满足。完全不互相遮挡也算满足。某一层没有上移造成的，由 C1 判；没有画出朝上的一面的，由 SR-06.C2 判，都不在本条重复扣分。', J, 'hzoom', members=FOUR, key='faces')
ev('M1.7', '朝上的面露出靠前和靠右的一大块', '散开后，下层面包朝上的一面露出靠前和靠右的一大块，能看到面包心；仍被生菜几乎全部盖住不满足。', J, 'hzoom')

req('DR-04', '散开后的上层面包', 'spread.top_bread', 'element', 'dynamic')
ev('M1.3', '同时转成向左下略歪', '散开后，上层面包比合拢时向左转了一点，右端翘起；角度没有变化，或反而更向右下歪不满足。', PJ, 'both', key='turn')
ev('M1.3', '右端比原来翘起约 8 度', '上层面包转动的幅度很小，约 8 度；超过约 20 度不满足。没有转动由 C1 判。', P, 'both')
ev('M1.3', '它投在奶酪上的阴影消失', '散开后，奶酪上不再有上层面包投下的阴影。', PJ, 'hzoom')

req('DR-05', '散开后的奶酪', 'spread.cheese', 'element', 'dynamic')
ev('M1.4.1', '边缘起伏的不规则四边形薄片', '奶酪大致是四边形，边缘有起伏、不规整；正圆，或笔直规整的方片不满足。', J, 'hzoom')
ev('M1.4.1', '宽度与面包接近', '奶酪和面包差不多宽；明显窄一大截，或宽出一大截不满足。', PJ, 'hzoom')
ev('M1.4.1', '右端收成一个尖角', '奶酪的右端收成一个尖角；是平的一条边或大圆弧不满足。角尖略微带圆不影响本条。', J, 'hzoom')
ev('M1.4.2', '共五个', '奶酪上有五个孔；多了或少了不满足。', J, 'hzoom', key='holes')
ev('M1.4.2', '都是横向的扁椭圆', '奶酪上的孔都是横向的扁椭圆，与奶酪平放的角度相符；画成正圆或竖长不满足。', J, 'hzoom')
ev('M1.4.2', '透出后面的白色背景', '孔里透出后面的白色背景；填成深黄、橙色等颜色不满足。孔后面正好是番茄或面包而透出它们的颜色，也算满足。', PJ, 'hzoom')
ev('M1.4.2', '左侧从后到前排着三个', '奶酪左侧的孔从后到前排成一列；左侧没有孔，或横着排成一行不满足。孔的数量不对由 C4 判，不在本条重复扣分。', J, 'hzoom')
ev('M1.4.2', '中间偏右一个最大', '最大的一个孔在奶酪中间偏右；孔都一样大，或最大的在左侧不满足。', PJ, 'hzoom', key='big_hole')
ev('M1.4.2', '宽度约为奶酪宽度的五分之一', '最大的孔宽度约为奶酪宽度的五分之一；不到十分之一，或超过三分之一不满足。', P, 'hzoom')
ev('M1.4.2', '它的后方还有一个细长的小孔', '最大的孔后方（靠页面上方）有一个细长的小孔；没有，或与最大的孔差不多大不满足。总数不对、正好缺这一个的，由 C4 判，不在本条重复扣分。', J, 'hzoom')

req('DR-06', '散开后的番茄', 'spread.tomato', 'element', 'dynamic')
ev('M1.5.1', '看上去为横向的椭圆', '番茄是一片圆片，斜看成横向的椭圆；正圆、方形或半圆不满足。', J, 'hzoom')
ev('M1.5.1', '向右下倾斜约 8 度', '番茄向右下倾斜，左端高、右端低；水平，或向左下倾斜不满足。', PJ, 'hzoom', key='tomato_tilt')
ev('M1.5.1', '倾斜约 8 度', '番茄倾斜的幅度不大，约 8 度；超过约 20 度不满足。没有倾斜由 C2 判。', P, 'hzoom')
ev('M1.5.2', '里面是一大块颜色略深的红色椭圆', '鲜红色的外圈里面是一大块颜色略深的红色椭圆；整面同色，或只有很小一块不满足。', J, 'hzoom')
ev('M1.5.2', '正中有一个与外圈同色的心形', '番茄切面正中有一个心形；没有，或画成圆形、星形不满足。', J, 'hzoom', key='heart')
ev('M1.5.2', '与外圈同色', '心形的红色与番茄外圈相同，比四周的深红色亮；与四周同色到看不清，或用别的颜色不满足。', PJ, 'hzoom')
ev('M1.5.2', '缺口朝后', '心形的缺口朝后（页面上方）；倒过来或横着不满足。跟着番茄一起略微倾斜，或下端是圆的，都不影响本条。', J, 'hzoom')
ev('M1.5.3', '左右两侧各三粒', '心形的左右两侧各有三粒籽；数量不同不满足。', J, 'hzoom', members=['左侧', '右侧'], key='seeds')
ev('M1.5.3', '比四周浅一点的粉红色', '籽是比四周浅一点的粉红色；黄色、绿色、白色，或比四周更深不满足。', PJ, 'hzoom')
ev('M1.5.3', '小椭圆', '籽是小椭圆；大得像孔洞，或画成水滴、方块不满足。画成小圆点也算满足。', J, 'hzoom')
ev('M1.5.3', '各排成一列，向外侧弯成弧形', '每侧的籽前后排成一列，中间一粒更靠外，像向外弯的弧；横着排成一行、散乱或向内弯不满足。', J, 'hzoom', members=['左侧', '右侧'])

req('DR-07', '散开后的生菜', 'spread.lettuce', 'element', 'dynamic')
ev('M1.6.1', '宽度与面包接近', '生菜和面包差不多宽；明显窄一大截，或宽出一大截不满足。', PJ, 'hzoom')
ev('M1.6.1', '左低右高', '生菜整体左低右高；水平，或左高右低不满足。', PJ, 'hzoom')
ev('M1.6.3', '颜色比叶片更浅', '生菜上有颜色比叶片更浅的叶脉；没有叶脉，或叶脉更深不满足。', J, 'hzoom', key='veins')
ev('M1.6.3', '主脉从前缘偏左处斜向右后方，伸到番茄下面', '有一条主脉从前缘偏左的地方斜着伸向右后方；水平横贯、竖直居中，或斜向左后方不满足。', J, 'hzoom', key='main_vein')
ev('M1.6.3', '主脉左右两侧各分出两条', '主脉左右两侧都分出侧脉，左侧看得到两条，右侧至少看得到一条；只有一侧有，或多得像羽毛不满足。', J, 'hzoom', key='side_veins')
ev('M1.6.3', '较细的侧脉', '侧脉比主脉细；一样粗或更粗不满足。', J, 'hzoom')

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['source_refs']}
missing = sorted(set(ITEMS) - used)
assert not missing, missing
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}
sys.path.insert(0, str(OUTDIR))
sys.dont_write_bytecode = True
from final_sources import FS  # noqa: E402
assert set(FS) == set(EV), set(FS) ^ set(EV)
for k, (paras, quote, basis) in FS.items():
    e = EV[k]
    e['input_full_refs'] = e['source_refs']
    e['source_refs'], e['source_quote'] = paras.split('+'), quote.replace('；；', '；')
    e['source_fields'] = sorted({FR if p[0] == 'F' else MC for p in e['source_refs']})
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
    pre(KEYS['bubble'], ids('SR-02', KEYS['bubble']) + ids('SR-03'), '确认没有气泡；文字直接写在页面上时，文字的条件照常判'),
    pre(KEYS['tail'], ['SR-02.C8'], '确认气泡没有尖角'),
    pre(KEYS['text'], ids('SR-03', KEYS['text']), '确认气泡里没有文字；只是文字有错时照常判'),
    pre(KEYS['shadow'], ids('SR-04', KEYS['shadow']), '确认没有投影'),
    pre(KEYS['sandwich'], ids('SR-05') + ids('SR-06', KEYS['sandwich']) + ids('SR-07') + ids('SR-08') + ids('SR-09') + ids('SR-10'), '确认没有三明治；默认就是散开的，只阻断确实无法观察的条件'),
    pre(KEYS['layers'], ids('SR-08') + ids('SR-09') + ids('SR-10') + ids('DR-05') + ids('DR-06') + ids('DR-07'), '只阻断确认缺少的那一层的条件或成员'),
    pre(KEYS['crust'], ['SR-07.C7', 'SR-07.C10'], '确认没有面包边'),
    pre(KEYS['hole'], ['SR-10.C10', 'SR-10.C11', 'SR-10.C12'], '确认合拢时一个孔也看不到；有好几个时按最明显的一个判'),
    pre(KEYS['spread'], ['DR-01.C2', 'DR-01.C3', 'DR-01.C4', 'DR-01.C5'] + ids('DR-03') + ids('DR-04') + ids('DR-05') + ids('DR-06') + ids('DR-07'), '确认悬停后不散开；默认就散开、各层都看得清的，外观条件照常判'),
    pre(KEYS['holes'], ['DR-05.C5', 'DR-05.C6', 'DR-05.C7', 'DR-05.C8', 'DR-05.C9', 'DR-05.C10'], '只在确认奶酪上一个孔也没有时阻断；数量不同时照常判'),
    pre(KEYS['big_hole'], ['DR-05.C9'], '确认孔都一样大'),
    pre(KEYS['heart'], ['DR-06.C6', 'DR-06.C7'], '确认番茄上没有心形'),
    pre(KEYS['seeds'], ['DR-06.C9', 'DR-06.C10', 'DR-06.C11'], '只在确认一粒籽也没有时阻断；数量不同时照常判'),
    pre(KEYS['veins'], ['DR-07.C4', 'DR-07.C5', 'DR-07.C6'], '只在确认没有叶脉时阻断；叶脉颜色不对时照常判'),
    pre(KEYS['side_veins'], ['DR-07.C6'], '确认没有侧脉'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user on 2026-12-28
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '合拢的三明治、气泡和投影', 'cap': 4.5,
     'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10']},
    {'id': 'M3', 'name': '悬停散开的三明治', 'cap': 5.0,
     'requirements': ['DR-01', 'DR-02', 'DR-03', 'DR-04', 'DR-05', 'DR-06', 'DR-07']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-267',
    'tier': 'T2',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256((CASE / 'input.json').read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-28“都按清单改”），来源改为最终 input.json 的段落（F1–F10、M1–M6）。'},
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
                      'note': '1920×1080 只用于大小不变、居中和不滚动；375×667 只用于等比缩小和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '合拢的三明治约占页面宽度的四分之一，夹层只露出几到二十几个像素，三明治和气泡给 Judge 附 3 倍放大截图。',
        'resources': '手写字体可以外链；字体没有加载成功而退回普通字体时，先排除环境的网络问题，环境造成的记 UNRESOLVED。',
        'known_artifacts': '上层面包右侧下角有一个很小的折角，放大截图的投影里可能有几个孤立的深色像素，都不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按画面方向；“前”指靠近页面下方，“后”指靠近页面上方。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'hover': '悬停一律用真实的鼠标移动触发，落点取合拢的三明治正中。三明治附近的空白处是否触发、只指着奶酪伸出的左端是否触发，都不作要求。',
        'two_states': '同一个部件在合拢和散开时都有的颜色和形状只判一次，任一状态不符即不满足。',
        'implementation': '用页面元素、图形或画布都可以，散开用样式或脚本都可以，只看画面和悬停结果。',
        'members': '同一要求、同一取值作用在多层、多个状态或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停或连续采证。'},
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
            '缺少某一层': '由 SR-06.C4 判，顺序条件不重复扣分。',
            '各层的顺序': '合拢时由 SR-06.C5 判；散开后只看有没有被打乱（DR-03.C3）。',
            '两种状态共有的外观': '番茄和奶酪的颜色、厚度，生菜的颜色、起伏和窄边，都在 SR-08 至 SR-10 判一次，散开后不重复扣分。',
            '散开的幅度': '总高度由 DR-03.C2 判；上层面包移动多少不单独扣分。',
            '某一层没有移动': '由 DR-03.C1 判；因此挡住别的层时，DR-03.C4 不重复扣分。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-28',
                     'checked': ['source quotes are literal substrings of input.json paragraphs', 'every input_full item is referenced by at least one condition',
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
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input.json 段落 | input_full 条目 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
