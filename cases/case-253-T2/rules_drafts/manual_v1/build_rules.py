"""Build eval_rules.json and the listing part of review.md for case-253 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-253-T2/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4', '3.5', '3.6', '3.7'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])

KEYS13 = ['7', '8', '9', '4', '5', '6', '1', '2', '3', '0', '.', '+', '-']
WHITE = ['7', '8', '9', '4', '5', '6', '1', '2', '3', '0', '.']
VP = {
    'wide': ('宽屏 1280×800 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': ('宽屏 1280×800 默认状态；给 Judge 附小键盘区域的 2 倍放大截图（device_scale_factor 2）。', 'default', ['wide']),
    'fixed': ('宽屏 1280×800 与 1920×1080 两个视口的默认状态，对比小键盘在画面上的尺寸。', 'default', ['wide', 'xwide']),
    'narrow': ('窄屏 375×667 默认状态，与宽屏 1280×800 对比。', 'default', ['wide', 'narrow']),
    'all': ('宽屏 1280×800、1920×1080 与窄屏 375×667 三个视口的默认状态。', 'default', ['wide', 'xwide', 'narrow']),
    'press': ('宽屏 1280×800；页面获得焦点后，用真实键盘依次按住主键区的 5、0、.、+、- 和数字区的 5（数字区在 NumLock 打开的状态下测：发出字符为 5、键位为 Numpad5 的按键事件；评测浏览器默认 NumLock 关闭，直接按 Numpad5 发出的不是“5”），每个按住约 0.3 秒时采证、松开后再采证，与默认状态对比。', 'key_hold', ['wide']),
    'hold': ('宽屏 1280×800；按住主键区的 5 约 1.5 秒，按下后 0.3 秒与 1.2 秒各采证一次；再同时按住 5 和 + 采证。', 'key_hold_long', ['wide']),
    'fast': ('宽屏 1280×800；按下 5 后约 30 毫秒采证，再在 0.3 秒时采证，比较两张；松开后约 30 毫秒采证，与默认状态比较。', 'key_hold_fast', ['wide']),
    'other': ('宽屏 1280×800；依次按住字母键 A、空格键约 0.3 秒，按住时与松开后各采证，与默认状态对比。', 'key_other', ['wide']),
    'idle': ('宽屏 1280×800；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×800；指针悬停在 5 的键帽和外壳上、再各点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, members=None, note=None, key=None, basis=None):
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
         'required_objects': [target], 'sample_viewports': samples,
         'input_full_refs': refs, 'source_basis': ('推断：' + basis) if basis else '明确写出'}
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
req('SR-01', '页面背景、组成、位置、大小与滚动', 'page', 'region')
ev('1.1', '整页为纯色的浅灰蓝色', '整页背景为单一的浅灰蓝色；白色、深色、其他色系不满足。', PJ)
ev('1.1', '没有渐变和纹理', '背景是均匀的平色，没有渐变、花纹或纹理（小键盘的投影不算）。', P)
ev('1.2', '没有文字、标题、说明、按钮或其他元素', '页面上除小键盘和它的投影外没有明显多出来的内容：标题、说明文字、按钮、显示屏或第二个键盘。键盘本身多出的小装饰不影响本条。', PJ)
ev('1.3', '水平和垂直都居中', '小键盘（外壳及键帽，不含投影）在页面中水平、竖直都大致居中。', PJ, 'all', members=['1280×800', '1920×1080', '375×667'])
ev('1.4', '宽度约占页面宽度的五分之三', '1280×800 下，小键盘在画面上的宽度约为页面宽度的五分之三；只占页面一小块，或几乎撑满页面宽度不满足。', PJ)
ev('1.4', '小键盘大小固定，不随页面变大', '1920×1080 下小键盘在画面上的大小与 1280×800 下大致相同，没有随页面变宽而放大。', P, 'fixed',
   note='“高度约占页面高度的一半”由画面宽度、正方形外壳和视角（SR-03）必然带来，不另设条件。')
ev('1.4', '小键盘整体按页面宽度等比缩小，宽度约占页面宽度的四分之三', '375×667 下小键盘整体等比缩小，形状和各部分的比例不变，宽度约为页面宽度的四分之三；尺寸不变被裁、只缩一个方向或部件错位不满足。', PJ, 'narrow')
ev('1.5', '小键盘都完整显示，不出现滚动条', '每个视口下小键盘完整可见，页面不出现横向或纵向滚动条，也不能滚动。', P, 'all', members=['1280×800', '1920×1080', '375×667'])

req('SR-02', '地面投影', 'shadow')
ev('2.1+1.2', '在外壳底下，贴着外壳的外缘', '外壳底下有投影，贴着外壳外缘；没有投影或投影与外壳脱开不满足。', J, 'zoom', key='shadow')
ev('2.1', '主要露在外壳页面下方的那个角和页面左下方那面侧壁的外侧', '投影主要露在外壳页面下方的角和页面左下方侧壁的外侧；只出现在页面上方或右侧不满足。', J, 'zoom')
ev('2.2', '很淡的一圈，边缘模糊', '投影很淡，边缘模糊；边缘清晰的实色块不满足。', J, 'zoom')
ev('2.2', '伸出外壳的距离很短，约为侧壁高度的一半', '投影伸出外壳的距离很短，约为侧壁高度的一半；伸出得明显比侧壁还长不满足。', PJ, 'zoom')
ev('2.3', '比背景略深的灰蓝色', '投影是比背景略深的灰蓝色；黑色、浓重的深灰或暖色不满足。', PJ, 'zoom')

req('SR-03', '小键盘的视角与朝向', 'keypad', 'region')
ev('3.1.2+3.1.4+3.1.1', '从小键盘的右前方斜上方俯视', '小键盘是立体的，从它的右前方斜上方俯视：画面上能看到顶面、前侧面（朝页面左下方）和右侧面（朝页面右下方），看不到后侧面和左侧面。平面图形、正上方俯视或看到另外两个侧面不满足。', J, 'zoom')
ev('3.1.2', '视线与小键盘所在的平面约成 30 度', '视线与键盘平面约成 30 度：正方形外壳在画面上被压扁成横放的菱形；接近正方形（正上方俯视）或压成一条窄带不满足。', PJ, 'zoom')
ev('3.1.2', '几乎没有近大远小', '同方向的棱边大致平行，前后键帽大小相同，没有明显的近大远小。', J, 'zoom')
ev('3.1.3', '四个角分别朝向页面的上下左右', '小键盘在画面上转了约 45 度，外壳的四个角分别朝向页面的上、下、左、右；外壳的边与页面边缘平行不满足。', PJ, 'zoom')
ev('3.1.3', '后左角（7 所在的角）在页面正上方', '四个角的对应：7 所在的后左角在页面上方，“-”所在的前右角在页面下方，0 所在的前左角在页面左侧，“+”后端所在的后右角在页面右侧；整体转到别的角朝上或左右镜像不满足。', J, 'zoom')

req('SR-04', '外壳', 'keypad.shell')
ev('3.2.1+3.1.1+3.1.5', '轮廓为正方形的浅托盘', '有一个装着键帽的浅托盘外壳，轮廓为正方形；没有外壳（键帽直接立在背景上）或轮廓明显是长方形不满足。', J, 'zoom', key='shell')
ev('3.2.1', '四角为大圆角', '外壳四角是明显的大圆角；直角或很小的圆角不满足。', J, 'zoom')
ev('3.2.1', '侧壁高度约为一个方形键帽顶面边长的一半', '外壳有明显厚度，侧壁高度约为一个方形键帽顶面边长的一半；薄得像一张卡片或高过键帽边长不满足。', PJ, 'zoom')
ev('3.2.1', '外壳上沿是一圈窄而圆润的边沿', '外壳上沿是一圈窄而圆润的边沿；宽大的平台或尖锐的棱边不满足。', J, 'zoom')
ev('3.2.1', '托盘内部比上沿低', '托盘内部比上沿低，形成浅槽，键帽立在槽里；键帽放在平板上面不满足。', J, 'zoom')
ev('3.2.2', '外壳为浅灰白色', '外壳（上沿和右侧面）为浅灰白色；深色、彩色或纯黑不满足。', PJ, 'zoom')
ev('3.2.2', '右侧面为均匀的浅灰白色', '外壳右侧面颜色均匀，没有明显的暗影或渐变。', PJ, 'zoom')
ev('3.2.2', '上沿外侧有一圈更亮的近白色细高光', '上沿外侧有一圈比外壳更亮的近白色细高光。', J, 'zoom')
ev('3.2.3', '键帽几乎占满托盘', '键帽几乎占满托盘，键帽与外壳内沿之间只露出窄缝；托盘里留出大片空地不满足。', J, 'zoom')
ev('3.2.3', '缝隙里是灰蓝色的托盘内侧，沿后侧和左侧内沿最明显', '缝隙里露出灰蓝色的托盘内侧，沿后侧和左侧内沿能看到一条细的灰蓝色边；缝隙是外壳同色或黑色不满足。', PJ, 'zoom')
ev('3.2.3', '右后角（“+”后端旁边）的缝隙颜色更深', '右后角（“+”后端旁边）的缝隙颜色更深，为深灰蓝色。', J, 'zoom')

req('SR-05', '前侧面上的暗影', 'keypad.shell_shade')
ev('3.3.1+3.1.5', '在外壳的前侧面上，从前左角开始', '外壳前侧面上有一片暗影，从前左角开始；没有暗影、或暗影在右侧面上不满足。', J, 'zoom', key='shade')
ev('3.3.1', '向右延伸到前侧面约四分之三处', '暗影向右延伸到前侧面约四分之三处；只在左端占一小块，或均匀铺满整个前侧面不满足。', PJ, 'zoom')
ev('3.3.1', '上下占满侧面', '暗影上下占满前侧面的高度；只是一条细线不满足。', J, 'zoom',
   note='“上端略微压到上沿下方”过细，不单独设条件；第三步可考虑从 input 删去。')
ev('3.3.2', '一大片边缘模糊的暗影', '暗影边缘模糊，没有清楚的边界；边界清楚的色块不满足。', J, 'zoom')
ev('3.3.2', '越靠右越淡，最后融入侧面', '暗影越靠右越淡，最后融入侧面；左右一样深或右边更深不满足。', J, 'zoom',
   note='“最深处在前侧面左半部分”由越靠右越淡必然带来，不另设条件。')
ev('3.3.3', '灰蓝色，比外壳明显深', '暗影是灰蓝色，比外壳明显深；黑色或暖色不满足。', PJ, 'zoom')

req('SR-06', '键位', 'keypad.layout')
ev('3.4.1+3.1.1', '13 个键帽', '共有 13 个键帽：数字 0 到 9、小数点、“+”“-”；缺少、多出（如回车、Num Lock、“/”“*”）不满足。', PJ, 'zoom', key='keys')
ev('3.4.2', '从后往前依次为', '左边数字区从后往前依次是 7、8、9 一排，4、5、6 一排，1、2、3 一排，最前是 0 和小数点；前后顺序颠倒（如 1、2、3 在最后）不满足。', J, 'zoom')
ev('3.4.2', '第一排 7、8、9', '每排从小键盘自身的左到右数字递增（7、8、9；4、5、6；1、2、3）；左右镜像不满足。画面上看，同一排从页面上方向右下方排开。', J, 'zoom')
ev('3.4.2', '在 1、2 的前方', '0 在最前一排左边，位于 1、2 的前方。', J, 'zoom')
ev('3.4.2', '小数点在 3 的前方', '小数点位于 3 的前方、0 的右边。', J, 'zoom')
ev('3.4.2', '最右边一列是两个前后方向的长键', '数字区右边（小键盘自身的右边）一列是“+”和“-”：“+”在后，与 9、6 并排；“-”在前，与 3、小数点并排；两者对调、放到别处或横排不满足。', J, 'zoom')
ev('3.4.3', '键帽横竖对齐、间距相同', '键帽横竖对齐成网格，间距相同；错位或间距明显不一不满足。', PJ, 'zoom')
ev('3.4.3', '相邻键帽之间只露出很窄的缝隙', '画面上相邻键帽之间只露出很窄的缝隙；键帽之间隔开明显的空地不满足。', J, 'zoom')

req('SR-07', '键帽外形与颜色', 'keypad.keys')
ev('3.5.1', '10 个白色键帽大小相同', '除 0 以外的 10 个白色键帽（1–9、小数点）大小相同。', PJ, 'zoom')
ev('3.5.1', '顶面是圆角正方形，边角柔和', '方形键帽顶面是圆角正方形，边角柔和；直角或圆形不满足。', J, 'zoom')
ev('3.5.1', '高出外壳上沿很多', '键帽高高凸起，顶面高出外壳上沿很多；与上沿平齐或低于上沿不满足。', J, 'zoom')
ev('3.5.1', '侧面高度约为顶面边长的一半', '键帽侧面高度约为顶面边长的一半；扁平得几乎看不到侧面或高过顶面边长不满足。', PJ, 'zoom')
ev('3.5.2', '0 是左右方向的长条', '0 是沿小键盘左右方向的长条（画面上从页面左侧向右下方伸长）；方向弄反或做成方形不满足。', J, 'zoom')
ev('3.5.2', '“+”“-”是前后方向的长条', '“+”“-”是沿小键盘前后方向的长条（画面上从页面右上方向左下方伸长）；方向弄反或做成方形不满足。', J, 'zoom', members=['+', '-'])
ev('3.5.2', '长度都约为两个方形键帽加一条缝隙', '长键的长度约为两个方形键帽加一条缝隙，与所跨的两个键位对齐。', PJ, 'zoom', members=['0', '+', '-'])
ev('3.5.2', '宽度和高度与方形键帽相同', '长键的宽度和高度与方形键帽相同。', PJ, 'zoom', members=['0', '+', '-'])
ev('3.5.3+3.4.1', '顶面浅灰白色', '数字 0–9 和小数点的键帽顶面为浅灰白色。', PJ, 'zoom', members=WHITE)
ev('3.5.3', '中部带柔和的白色高光，边缘略微发虚', '白色键帽顶面中部有柔和的白色高光，边缘略微发虚，不是生硬的平色块。', J, 'zoom', members=WHITE)
ev('3.5.3', '侧面上部近白，向下渐变为浅灰', '白色键帽侧面上部近白，向下渐变为浅灰。', J, 'zoom', members=WHITE)
ev('3.5.4+3.4.1', '顶面为橙色', '“+”“-”两个键帽顶面为橙色；其他颜色不满足。', PJ, 'zoom', members=['+', '-'])
ev('3.5.4', '前侧面（朝页面左下方的一小段）为较深的橙色', '橙色键帽前侧面（朝页面左下方的一小段）为比顶面深的橙色。', J, 'zoom', members=['+', '-'])
ev('3.5.4', '右侧面上部为浅橙色，向下渐变为淡黄色', '橙色键帽右侧面上部为浅橙色，向下渐变为淡黄色。', J, 'zoom', members=['+', '-'])
ev('3.5.5', '默认所有键帽都抬起，高度一致', '默认状态所有键帽都抬起，高度一致，没有按下的键。', PJ, 'zoom')
ev('3.7.1+3.7.2', '在键帽底部与托盘之间、相邻键帽之间', '键帽底部与托盘之间、相邻键帽之间有阴影，使键帽看起来立在托盘里；完全没有阴影不满足。', J, 'zoom', key='keyshadow')
ev('3.7.2', '柔和、边缘模糊', '键帽的阴影柔和、边缘模糊；边界清楚的实色块不满足。', J, 'zoom')
ev('3.7.2', '浅灰色阴影', '键帽的阴影是浅灰色；浓黑色不满足。', PJ, 'zoom')

req('SR-08', '键帽上的字符', 'keypad.chars')
ev('3.6.1+3.1.1', '每个键帽顶面中央印一个字符', '每个键帽顶面都印有一个字符：没有空白的键帽，也没有一个键帽印几个字符。每个键帽印的是哪个字符由 SR-06 的键位条件判，本条不判。', PJ, 'zoom', members=KEYS13, key='chars',
   note='各键帽的字符取值不同，不按“字符与键位一致”合为一条；字符对不对已由 SR-06.C1–C6 按字符核对键位，不重复计。')
ev('3.6.1', '每个键帽顶面中央', '字符位于键帽顶面中央；明显偏到一边或印在侧面不满足。', J, 'zoom', members=KEYS13)
ev('3.6.2', '所有字符大小相同', '所有字符大小相同（长键上的字符不放大）。', PJ, 'zoom')
ev('3.6.2', '数字高度约为方形键帽顶面边长的一半', '数字高度约为方形键帽顶面边长的一半；小到只占键面一角，或超出键面不满足。', PJ, 'zoom')
ev('3.6.3', 'BioRhyme 粗体', '字符使用 BioRhyme 粗体（宽而粗的衬线字体）：页面实际应用了该字体；无衬线体或其他衬线字体不满足。', PJ, 'zoom',
   note='字体从 Google Fonts 加载；加载失败属于环境问题，记 UNRESOLVED。')
ev('3.6.4', '字符平躺在键帽顶面上，随小键盘一起旋转和倾斜', '字符平躺在键帽顶面上，随小键盘一起旋转和倾斜；竖直立着、正对页面不随键盘转不满足。', J, 'zoom')
ev('3.6.4', '字头朝小键盘后方', '从小键盘正前方看字符是正的，字头朝小键盘后方（画面上朝页面右方，略微向上斜）；倒过来或侧着不满足。', J, 'zoom')
ev('3.6.5', '字身为中灰蓝色', '字身为中灰蓝色；黑色、白色或彩色不满足。', PJ, 'zoom')
ev('3.6.5', '靠页面下方的边缘露出一道近黑的深蓝色薄边', '字的页面下方边缘露出一道近黑的深蓝色薄边，像微微凸起的立体字；平印没有厚度不满足。', J, 'zoom')

# ================================================================ dynamic
req('DR-01', '按键时键帽按下', 'keypad.keys', 'interaction', 'dynamic')
ev('M1.1', '小键盘上对应的那个键帽被按下', '按住主键区的 5、0、.、+、- 和数字区的 5 时，小键盘上字符相同的那个键帽被按下；没有反应或按下了别的键帽按出错的按键计。', PJ, 'press',
   members=['主键区 5', '主键区 0', '主键区 .', '主键区 +', '主键区 -', '数字区 5'], key='press')
ev('M1.2', '向下移动约为方形键帽顶面边长的五分之一', '被按的键帽在画面上向下移动约为方形键帽顶面边长的五分之一，顶面低于相邻键帽，看起来陷进托盘；只变色、缩小、向上移动，或移得很远、离开了原来的键位不满足。', PJ, 'press')
ev('M1.2', '没有过渡动画', '按下后约 30 毫秒的画面已与 0.3 秒时相同；松开后约 30 毫秒已回到原位，没有可见的过渡动画。', P, 'fast')
ev('M1.3', '只有被按的键帽变化', '按住时只有被按的键帽变化，其他键帽、外壳、投影和背景都不动。', P, 'press')
ev('M1.4', '按住期间一直保持按下状态', '按住 5 期间，0.3 秒和 1.2 秒时都保持按下状态，没有自动弹回。', P, 'hold')
ev('M1.4', '同时按住几个键时，对应的几个键帽都处于按下状态', '同时按住 5 和 + 时，两个键帽都处于按下状态。', PJ, 'hold')
ev('M1.5', '松开按键后，该键帽立即回到原位', '松开按键后，该键帽回到原位，画面与默认状态相同。', P, 'press')
ev('M1.6', '画面没有任何变化', '按住字母键 A 或空格键时画面没有任何变化。', P, 'other', members=['A', '空格'])

req('DR-02', '页面静止', 'page', 'interaction', 'dynamic')
ev('M2.1', '没有自动播放或循环的动画', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M2.1', '鼠标悬停和点击都不改变画面', '指针悬停在键帽和外壳上、点击它们之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- step 4: sources in the final input.json
# Conditions were drafted from input_full.json (input_full_refs). After the consistency review (user: “可以”),
# every condition cites a paragraph of the final input.json (F = functional, M = motion): a literal quote, or an inference with its basis.
FINAL_PATH = CASE / 'input.json'
final = json.loads(FINAL_PATH.read_text(encoding='utf-8'))
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
INFER = {
    'SR-01.C2': '“浅灰蓝色的纯色背景”：纯色即没有渐变和纹理',
    'SR-01.C3': '第 1–7 段逐一写了页面内容，没有标题、说明或控件；只判页面级的明显多余内容',
    'SR-03.C1': '“从它的右前方斜上方往下看”：视角定下后看到的是顶面、前侧面和右侧面',
    'SR-06.C1': '“13 个键帽”及第 4 段逐个列出的键位：数量明写，多出的按键会改变键位',
    'DR-01.C8': '只列出 0 到 9、小数点、加号、减号会触发，加上第 2 段“除此之外，画面一直是静止的”',
}
FINAL = {
    'SR-01.C1': ('F1', '浅灰蓝色的纯色背景'), 'SR-01.C2': ('F1', '浅灰蓝色的纯色背景'), 'SR-01.C3': ('F1', '正中间放着一个立体的数字小键盘'),
    'SR-01.C4': ('F1', '正中间'), 'SR-01.C5': ('F1', '小键盘大约占页面宽度的五分之三'), 'SR-01.C6': ('F1', '页面再宽，它也不再变大'),
    'SR-01.C7': ('F1', '它整体按比例缩小，宽度大约占页面的四分之三'), 'SR-01.C8': ('F1', '任何宽度下小键盘都完整显示，不出现滚动条'),
    'SR-02.C1': ('F3', '托盘底下有一圈很淡、边缘模糊的影子'), 'SR-02.C2': ('F3', '主要从页面下方那个角和左下方那面侧壁外面露出来'),
    'SR-02.C3': ('F3', '很淡、边缘模糊'), 'SR-02.C4': ('F3', '只伸出侧壁高度的一半左右'), 'SR-02.C5': ('F3', '比背景略深的灰蓝色'),
    'SR-03.C1': ('F2', '从它的右前方斜上方往下看'), 'SR-03.C2': ('F2', '视线和桌面大约成 30 度'), 'SR-03.C3': ('F2', '几乎没有近大远小'),
    'SR-03.C4': ('F2', '画面上它转了 45 度，像一块横放的菱形'), 'SR-03.C5': ('F2', '7 所在的后左角朝上'),
    'SR-04.C1': ('F3', '外壳是一只浅灰白色的浅托盘，轮廓是正方形'), 'SR-04.C2': ('F3', '四个角是大圆角'), 'SR-04.C3': ('F3', '侧壁大约有半个键帽宽那么高'),
    'SR-04.C4': ('F3', '上沿是一圈窄窄的圆边'), 'SR-04.C5': ('F3', '托盘里面比上沿低'), 'SR-04.C6': ('F3', '浅灰白色的浅托盘'),
    'SR-04.C7': ('F3', '右侧面是均匀的浅灰白色'), 'SR-04.C8': ('F3', '外侧有一道近白的细高光'), 'SR-04.C9': ('F4', '几乎把托盘塞满'),
    'SR-04.C10': ('F4', '缝里露出灰蓝色的托盘内侧，后边和左边的内沿最明显'), 'SR-04.C11': ('F4', '右后角“+”后端旁边的缝颜色更深'),
    'SR-05.C1': ('F3', '从左端开始有一大片边缘模糊的灰蓝色暗影'), 'SR-05.C2': ('F3', '到大约四分之三处融进侧面'), 'SR-05.C3': ('F3', '上下占满侧面'),
    'SR-05.C4': ('F3', '边缘模糊的灰蓝色暗影'), 'SR-05.C5': ('F3', '往右越来越淡'), 'SR-05.C6': ('F3', '明显比外壳深'),
    'SR-06.C1': ('F4', '托盘里装着 13 个键帽'), 'SR-06.C2': ('F4', '从后往前每排从左到右依次是 7、8、9，4、5、6，1、2、3'),
    'SR-06.C3': ('F4', '每排从左到右依次是'), 'SR-06.C4': ('F4', '0 有两个键那么宽，在 1、2 前面'), 'SR-06.C5': ('F4', '小数点在 3 前面'),
    'SR-06.C6': ('F4', '“+”在后，和 9、6 并排，“-”在前，和 3、小数点并排'), 'SR-06.C7': ('F4', '键帽横竖对齐，间距一样'), 'SR-06.C8': ('F4', '只剩窄窄的缝'),
    'SR-07.C1': ('F5', '除了 0，数字和小数点的键帽一样大'), 'SR-07.C2': ('F5', '高高凸起的圆角方块'), 'SR-07.C3': ('F5', '比托盘上沿高出很多'),
    'SR-07.C4': ('F5', '侧面大约有顶面边长的一半高'), 'SR-07.C5': ('F5', '0 是左右方向的长键'), 'SR-07.C6': ('F5', '“+”“-”是前后方向的长键'),
    'SR-07.C7': ('F5', '都是两个键帽加一条缝那么长'), 'SR-07.C8': ('F5', '宽和高跟普通键帽一样'), 'SR-07.C9': ('F6', '数字和小数点的键帽是浅灰白色'),
    'SR-07.C10': ('F6', '顶面中间有柔和的白色高光，边缘有点发虚'), 'SR-07.C11': ('F6', '侧面上面近白、往下慢慢变成浅灰'), 'SR-07.C12': ('F6', '“+”“-”的顶面是橙色'),
    'SR-07.C13': ('F6', '前侧面那一小段是深一些的橙色'), 'SR-07.C14': ('F6', '右侧面从浅橙渐变到淡黄'), 'SR-07.C15': ('F5', '平时所有键帽都抬着，一样高'),
    'SR-07.C16': ('F6', '键帽脚下和键帽之间有柔和的浅灰色阴影'), 'SR-07.C17': ('F6', '柔和的浅灰色阴影'), 'SR-07.C18': ('F6', '浅灰色阴影'),
    'SR-08.C1': ('F7', '每个键帽顶面正中印着它的字符'), 'SR-08.C2': ('F7', '顶面正中'), 'SR-08.C3': ('F7', '所有字符一样大'),
    'SR-08.C4': ('F7', '数字大约有键帽边长的一半高'), 'SR-08.C5': ('F7', 'BioRhyme 粗体'), 'SR-08.C6': ('F7', '字平躺在键面上，跟着小键盘一起转、一起倾斜'),
    'SR-08.C7': ('F7', '从小键盘正前方看是正的'), 'SR-08.C8': ('F7', '字身是中灰蓝色'), 'SR-08.C9': ('F7', '靠页面下方的边缘露出一道近黑的深蓝色薄边'),
    'DR-01.C1': ('M1', '画面里同样字符的键帽就被按下去'), 'DR-01.C2': ('M1', '大约下沉键帽边长的五分之一'), 'DR-01.C3': ('M1', '没有过渡动画'),
    'DR-01.C4': ('M1', '只有被按的那个键帽会动'), 'DR-01.C5': ('M1', '按住多久就一直按着'), 'DR-01.C6': ('M1', '同时按住几个就有几个按下去'),
    'DR-01.C7': ('M1', '松开后立刻回到原位'), 'DR-01.C8': ('M1', '按住 0 到 9、小数点、加号或减号'),
    'DR-02.C1': ('M2', '画面一直是静止的'), 'DR-02.C2': ('M2', '鼠标悬停和点击都不会改变画面'),
}
_all = {f"{r['id']}.{e['id']}": (r, e) for r in R for e in r['mandatory_evidence']}
assert set(FINAL) == set(_all), set(_all) ^ set(FINAL)
assert set(INFER) <= set(FINAL)
for k, (r, e) in _all.items():
    para, quote = FINAL[k]
    f, body = PARA[para]
    assert quote in body, (k, para, quote)
    e['source_fields'] = [f]
    e['source_refs'] = [para]
    e['source_quote'] = quote
    e['source_basis'] = ('推断：' + INFER[k]) if k in INFER else '明确写出'
for r in R:
    r['source_fields'] = sorted({f for e in r['mandatory_evidence'] for f in e['source_fields']})

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used]
assert not missing, f'input_full items without a rule: {missing}'
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when, vp='wide'):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': vp, 'downstream': down, 'when': when}


prerequisites = [
    pre(KEYS['shadow'], ids('SR-02', KEYS['shadow']), '确认外壳底下没有任何投影'),
    pre(KEYS['shell'], ids('SR-04', KEYS['shell']) + ids('SR-05'), '确认没有外壳；只是轮廓不是正方形时照常判'),
    pre(KEYS['shade'], ids('SR-05', KEYS['shade']), '确认前侧面上没有暗影；只是位置不对时照常判'),
    pre(KEYS['keyshadow'], [k for k in ids('SR-07') if k.split('.C')[1] in ('17','18')], '确认键帽没有任何阴影'),
    pre(KEYS['keys'], ids('SR-07', KEYS['keyshadow']) + ids('SR-08') + ids('DR-01'), '确认缺少某个键帽时，只阻断与该键帽有关的成员'),
    pre(KEYS['chars'], ids('SR-08', KEYS['chars']), '确认某个键帽上没有字符时，只阻断与该键帽有关的成员'),
    pre(KEYS['press'], ids('DR-01', KEYS['press'], 'DR-01.C8'), '确认所有按键都没有让任何键帽按下；有一个能按下就经它采证'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面背景、位置、大小、滚动与静止', 'cap': 0.5, 'requirements': ['SR-01', 'DR-02']},
    {'id': 'M2', 'name': '地面投影', 'cap': 0.5, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '小键盘', 'cap': 9.0, 'requirements': ['SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'DR-01']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-253',
    'tier': 'T2',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 09:08Z 看过第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，之后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三个被测模型的输出走 Judge API，每份上限 3 元。'},
    'input_sha256': hashlib.sha256(FINAL_PATH.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户：“可以”）后，来源改为最终 input.json 的段落（F=功能，M=交互），source_basis 写明明确写出或推断依据。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input_full.json 的全部需求，每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 按用户意见去掉 React 与音效、内联重置样式、窄屏等比缩小）只用于第四步自测，不作要求来源。',
        'model_outputs': '冻结时尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 800}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 375, 'height': 667},
                      'note': '1920×1080 只用于大小固定、居中和不滚动；375×667 只用于等比缩小、居中和不滚动；其余在 1280×800 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '外壳、暗影、键帽和字符细节较小，给 Judge 附小键盘区域的 2 倍放大截图。',
        'resources': 'BioRhyme 字体外链 Google Fonts；加载失败属于环境问题，记 UNRESOLVED。',
        'interaction': '按键用真实键盘事件（Playwright keyboard.down/up），采证前先点击页面空白处让页面获得焦点。',
    },
    'measure_policy': {
        'left_right': '小键盘及其部件的前后左右以小键盘自身为准（数字 0 所在的一排在前，人的左手边为左）；检查文字同时注明画面上的位置。投影和页面按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符（第四步已去掉 input 没有的数值界限）。',
        'program_first': '尺寸、位置、颜色、滚动、字体和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '同一要求作用在多个键帽、按键或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动按键、悬停/点击或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求作用在多个键帽（13 个字符、11 个白色键帽、2 个橙色键帽、3 个长键）、多个按键或多个视口上时合为一条，只判一次、定一档；成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件只判一个事实，并列合一只合并同一事实的多个成员。',
        'consequences': '由另一条件必然带来的结果不重复设条件：小键盘高度约占页面一半（由宽度、正方形外壳和视角带来）；暗影最深处在左半（由越靠右越淡带来）；按下时侧面被前面的键帽挡住（由向下移动带来）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（对“页面 0.5、投影 0.5、小键盘 9”回复“可以”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分（小键盘、投影）划分，页面整体与背景单列；按键交互归入小键盘，页面静止归入页面。',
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
            '多余元素': '只由 SR-01.C3 判；多余按键由 SR-06.C1 判；缺少的部件由其存在条件判。',
            '键帽颜色': '白、橙两组各由 SR-07 的顶面颜色条判；哪几个键是橙色也在这两条里，SR-06.C1 只数个数。',
            '外壳颜色 / 前侧面暗影': 'SR-04 只判上沿和右侧面；前侧面的暗色由 SR-05 判。',
            '默认抬起 / 按下': 'SR-07.C15 判默认状态，DR-01 判按键后的状态。',
            '大小固定 / 窄屏缩小 / 不滚动': 'SR-01.C6 比较宽屏两视口尺寸，SR-01.C7 看窄屏缩放，SR-01.C8 看各视口能否滚动。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'every input_full item is covered by at least one rule',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'consistency_review': {'date': '2026-12-22', 'record': 'consistency_review.md', 'user': '可以',
                                            'changes': ['字头方向改为“页面右方，略微向上斜”（input、input_full、SR-08.C7）', 'DR-01.C1 数字区按键在 NumLock 打开的状态下采证', 'SR-01.C5、SR-02.C4、SR-03.C2、SR-05.C2、SR-06.C8、SR-08.C4、DR-01.C2 去掉 input 没有的数值界限', '来源改到最终 input.json，5 条标为推断']},
                     'not_performed': ['independent review', 'GT self-test', 'Judge run', 'freeze', 'API calls']},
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
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单\n\n| 条件 | 合并的对象 |\n|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, 'merged', sum('members' in e for e in EV.values()),
      {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
