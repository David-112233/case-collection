"""Build eval_rules.json and the listing part of review.md for case-249 (step 2 of case-construction, DEC-054).
Every condition cites input_full.json by item number (source_refs) and a literal quote from the first cited item.
Run from the repo root: python cases/case-249-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = Path(__file__).resolve().parent
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
ITEMS = {}
HEADERS = set()
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m:
            ITEMS[tag + m[1]] = (f, m[2])
            # 3.1-3.8 are section headings of the walkman (3.7 内腔 too); 3.7.1 carries the content
            if f == FR and re.fullmatch(r'3\.\d', m[1]):
                HEADERS.add(m[1])

VP = {
    'wide': ('宽屏 1280×800 默认状态，指针停在页面空白处。', 'default', ['desktop']),
    'both': ('宽屏 1280×800 与窄屏 500×800 两个视口的默认状态。', 'default', ['desktop', 'narrow']),
    'playing': ('宽屏；从默认状态点击播放键一次，指针移到空白处，等待 1 秒后采证，与默认状态对比。', 'playing', ['desktop']),
    'toggle': ('宽屏默认状态；点击播放键一次、等待 1 秒采证，再点一次、等待 1 秒采证，整个过程做两遍。', 'toggle', ['desktop']),
    'back': ('宽屏；进入播放状态后再点一次播放键，指针移到空白处，等待 1 秒后采证，与初始默认状态对比。', 'back_to_default', ['desktop']),
    'switch': ('宽屏；点击播放键进入播放状态、再点击还原，每次点击后 0、100、200、400 毫秒连续采证。', 'switching', ['desktop']),
    'idle': ('宽屏；默认和播放两种状态各间隔 2 秒连续采证，指针停在空白处。', 'idle', ['desktop']),
    'drag': ('宽屏默认状态；在随身听上按住鼠标横向拖动约 200 像素后松开，拖动前后各截图对比。', 'drag', ['desktop']),
    'sound': ('宽屏；载入页面、点击播放键、再点击还原，全程记录页面有没有播放声音（媒体元素播放事件和 Web Audio 输出）。', 'sound', ['desktop']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R = []
KEYS = {}


def req(rid, desc, target, typ='element', dim='static'):
    R.append({'id': rid, 'dimension': dim, 'type': typ, 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, objs=None, note=None, members=None, key=None):
    """ref: input_full item number(s) joined by +; quote: literal text inside the first item;
    members: the parallel objects / viewports / states merged into this one condition."""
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
         'decider': decider, 'viewport': 'desktop', 'state': state,
         'required_objects': objs or [target], 'sample_viewports': samples}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    for x in fields:
        if x not in r['source_fields']:
            r['source_fields'].append(x)
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS, key
        KEYS[key] = f"{r['id']}.{e['id']}"

# ================================================================ M1 页面与背景
req('SR-01', '页面与背景', 'page', 'region')
ev('1.1', '整页为纯色浅天蓝', '页面背景为单一的浅天蓝色；白色、深蓝、渐变或花纹不满足。', PJ)
ev('1.2', '没有标题、说明文字和其他元素', '页面上没有明显多出来的内容：标题、说明文字、按钮、其他物体或第二台随身听。随身听本身多出的小装饰不影响本条。', PJ,
   note='随身听身上的文字（SONY、WALKMAN、侧面小字等）是 input 要求的，不算多余。')
ev('1.4', '整个页面在一屏内完整显示，不出现滚动条', '两个视口下全部内容都在一屏内，没有滚动条，也不能滚动。', P, 'both', members=['宽屏', '窄屏'])

# ================================================================ M2 投影
req('SR-02', '地面投影', 'shadow')
ev('2.1+1.2+1.3', '从随身听底部沿地面向页面右侧伸出', '地面上有随身听的投影，从随身听底部向页面右侧伸出；没有投影或伸向页面左侧不满足。', J, key='shadow')
ev('2.1', '与左侧面的底边相接', '投影与随身听左侧面（画面上靠右的那个侧面）的底边相接；与机身脱开不满足。', J)
ev('2.2', '越远越窄', '投影离随身听越远越窄；等宽的长条或越远越宽不满足。', J)
ev('2.2', '远端的角略圆', '投影远端收成一个尖角（边缘可以模糊）；方角或圆头不满足。', J,
   note='第四步按 GT 改：GT 的远端是尖角，input 原写“角略圆”，用户同意改为“远端收成一个尖角”。')
ev('2.2', '边缘略模糊', '投影边缘略模糊；边缘像刀切一样锐利不满足。', J)
ev('2.2', '伸出的长度约为随身听高度的一半', '投影伸出机身的长度约为随身听高度的一半；只露出窄窄一圈，或比随身听本身还长，不满足。', PJ)
ev('2.3', '比背景深得多的灰蓝色', '投影为比背景深得多的灰蓝色；黑色、灰褐色或与背景几乎一样浅不满足。', PJ)
ev('2.3', '靠近随身听处最深，越远越浅', '投影靠近随身听处最深，越远越浅；均匀一色或越远越深不满足。', PJ)
ev('2.3', '随身听底边四周还有一圈很细的深色阴影', '随身听底边四周能看到一圈很细的深色阴影。', J)

# ================================================================ M3 随身听
req('SR-03', '随身听的位置、大小、形状与视角', 'walkman', 'region')
ev('1.3', '随身听位于页面正中，水平和垂直方向都大致居中', '随身听机身在页面中水平、垂直都大致居中（投影和声波条不计入外接框）。', PJ)
ev('1.4', '高度约为页面宽、高中较短一边的三分之二', '随身听（不含投影）的高度约为页面宽、高中较短一边的三分之二；不到三分之一或超出页面不满足。', PJ, 'both', members=['宽屏', '窄屏'])
ev('1.4', '随页面大小等比缩放', '页面从宽屏换到窄屏后，随身听整体大致同比例缩小，形状和部件位置关系不变；尺寸固定、只缩一个方向或部件散开不满足。', PJ, 'both')
ev('3.1.3+3.1.1+1.2', '能看到顶面、正面和左侧面', '随身听是立体的长方体，正面（有仓门和 SONY 字样的一面）朝向页面左前方：画面上同时看到顶面、正面和随身听自身的左侧面，左侧面在画面上位于正面的右边。平面图形、纯正视或看到另一个侧面不满足。', J, key='body')
ev('3.1.1', '棱角分明，没有圆角', '机身棱角分明，没有圆角。', J)
ev('3.1.1', '高度约为宽度的 1.3 倍', '机身竖立，高度大于宽度，约为宽度的 1.3 倍；横放、接近正方形或高是宽的两倍以上不满足。', PJ, note='正面在画面上因转角变窄，按还原后的比例判。')
ev('3.1.1', '厚度约为宽度的十分之三', '机身是扁的，厚度不到宽的三分之一，但看得出厚度；薄片或厚度接近宽度不满足。', PJ)
ev('3.1.3', '几乎没有近大远小', '同方向的棱边大致平行，没有明显的近大远小。', J)
ev('3.1.3', '正面在画面上的宽度约为左侧面的 5 倍', '画面上正面宽、左侧面窄，正面宽度约为左侧面的 5 倍；两面差不多宽，或左侧面窄到几乎看不见，不满足。', PJ)
ev('3.1.3', '顶面只露出较窄的一条', '能看到顶面，但只露出较窄的一条；看不到顶面或顶面露出一大片不满足。', PJ)
ev('3.1.4+3.1.1', '竖直的棱边在画面上保持竖直', '机身竖立，竖直的棱边在画面上保持竖直，没有歪倒。', PJ)
ev('3.1.4', '正面的上下边缘向下斜，约 17 度', '沿画面从左到右，正面的上下边缘向下斜；向上斜或水平不满足。不判具体角度。', PJ)
ev('3.1.4', '左侧面的上下边缘向上斜，约 10 度', '沿画面从左到右，左侧面的上下边缘向上斜；向下斜或水平不满足。不判具体角度。', PJ)

req('SR-04', '机身的两段与各面颜色', 'walkman.body', 'region')
ev('3.1.2+3.3.1+3.5.2', '右边约四分之三是蓝色主体，左边约四分之一是浅色端块', '机身沿宽度分成两段：随身听自身的右边是蓝色主体，左边是浅色端块（画面上蓝色主体在页面左侧，浅色端块靠近左侧面）。只有一段或左右对调不满足。', J, key='segments')
ev('3.1.2+3.5.2', '右边约四分之三是蓝色主体，左边约四分之一是浅色端块', '蓝色主体约占宽度的四分之三，浅色端块约占四分之一；两段差不多宽或端块只是一条细边不满足。', PJ)
ev('3.1.2', '两段等高', '两段等高，顶面齐平。', PJ)
ev('3.1.2', '前后齐平，拼成一个整体', '两段前后齐平，正面在同一平面上，拼成一个整体。', J)
ev('3.2.1+3.5.3+3.6.2', '正面为中蓝色', '蓝色主体的正面为中蓝色，横带和仓门都是。', PJ, target='walkman.blue.front', objs=['band', 'door'], members=['横带', '仓门'])
ev('3.2.1+3.6.2', '靠底部略深', '蓝色主体的正面（仓门）靠底部颜色略深；上下完全一色或上深下浅不满足。', PJ, target='door')
ev('3.2.1', '顶面为稍浅的蓝色', '蓝色主体的顶面为蓝色，比正面稍浅。', PJ, target='walkman.blue.top')
ev('3.2.2+3.5.2', '正面为近白的淡青色', '浅色端块的正面为近白的淡青色。', PJ, target='walkman.end.front')
ev('3.2.2', '顶面为白色', '浅色端块的顶面为白色。', PJ, target='walkman.end.top')
ev('3.2.2', '左侧面为浅灰蓝色，三面中最暗', '左侧面为浅灰蓝色，是浅色端块三个面中最暗的。', PJ, target='walkman.end.side')
ev('3.3.5', '前后分成两块，中间有一条细接缝', '浅色端块的顶面前后分成两块，中间有一条细接缝。', J, target='walkman.end.top')

req('SR-05', '顶面的耳机插孔', 'jacks')
ev('3.3.2+3.3.1', '两个，大小相同，左右并排', '顶面有两个耳机插孔，左右并排。', PJ, key='jacks')
ev('3.3.2', '大小相同', '两个插孔大小相同。', PJ)
ev('3.3.2', '位于顶面前后居中略靠前处', '两个插孔都在顶面前后居中略靠前处。', PJ, members=['左边的插孔', '右边的插孔'])
ev('3.3.2', '在整个顶面宽度的中部略偏左', '插孔在整个顶面宽度的中部略偏左（随身听自身的左，画面上略偏页面右侧）。', PJ)
ev('3.3.2', '都是圆形', '插孔是圆形。', J, members=['左边的插孔', '右边的插孔'])
ev('3.3.2', '直径约为随身听宽度的十二分之一', '插孔直径约为随身听宽度的十二分之一；大到占顶面一半或小到只剩一个点不满足。', PJ, members=['左边的插孔', '右边的插孔'])
ev('3.3.2', '中间是近黑的深蓝色圆孔', '插孔中间是近黑的深蓝色圆孔。', PJ, members=['左边的插孔', '右边的插孔'])
ev('3.3.2', '外面一圈白色圆环', '圆孔外面有一圈白色圆环。', J, members=['左边的插孔', '右边的插孔'])
ev('3.3.2', '最外是一圈细的灰绿色边', '白色圆环外面是一圈细的灰绿色边。', J, members=['左边的插孔', '右边的插孔'])

req('SR-06', '顶面的按键', 'top_key')
ev('3.3.3+3.3.1', '一个，在插孔右边', '顶面有一个按键，在插孔的右边（随身听自身的右，画面上在插孔的页面左侧）。', J, key='top_key')
ev('3.3.3', '距顶面右端约为随身听宽度的十分之三', '按键中心距顶面右端（画面上靠页面左侧的一端）约为随身听宽度的十分之三。', PJ,
   note='第四步写明按中心量（近边约五分之一）。')
ev('3.3.3', '前后居中略靠前', '按键在顶面前后居中略靠前处。', PJ)
ev('3.3.3', '嵌在一个比它略大的深色长方形凹槽里', '按键嵌在一个比它略大的深色长方形凹槽里。', J)
ev('3.3.3', '凸出顶面一小截', '按键凸出顶面一小截，看得出高度；平贴在顶面或高高竖起不满足。', J)
ev('3.3.3', '上窄下宽的扁方块', '按键是上窄下宽的扁方块。', J)
ev('3.3.3', '宽度约为随身听宽度的六分之一', '按键宽度约为随身听宽度的六分之一。', PJ)
ev('3.3.3', '金黄色', '按键为金黄色。', PJ)
ev('3.3.3', '顶部布满整齐排列的小凹点', '按键顶部布满整齐排列的小凹点。', J)

req('SR-07', '顶面的标签', 'top_label')
ev('3.3.4+3.3.1', '紧挨在按键后方', '顶面上紧挨在按键后方有一块标签。', J, key='top_label')
ev('3.3.4', '白色长方形', '标签是白色长方形。', PJ)
ev('3.3.4', '带小圆角', '标签带小圆角。', J)
ev('3.3.4', '上面是蓝色文字', '标签上的文字为蓝色。', PJ)
ev('3.3.4', '只露出末尾的“INE”', '露出的文字是“HOT LINE”的末尾“INE”；能看到的字母与 HOT LINE 末尾不一致不满足。', J, key='top_label_text')
ev('3.3.4', '大半被按键挡住', '在当前视角下标签大半被按键挡住；整块标签完整露出不满足。', J)

req('SR-08', '左侧面的分列与排列顺序', 'side', 'region')
ev('3.4.1', '中间隔着一条贯穿上下的细竖槽', '左侧面沿前后分成两列，中间隔着一条贯穿上下的细竖槽。', J, key='side_cols')
ev('3.4.1', '靠前的一列较宽，约占侧面的一半多', '靠前（画面上靠近正面）的一列较宽，约占侧面的一半多；靠后的一列略窄。', PJ)
ev('3.4.3', '从上到下依次为', '前列从上到下依次为 MIC 字样、话筒孔、弹出键和 EJECT 字样、电源插孔和 DC IN 3V 字样。', J)
ev('3.4.3', '弹出键与电源插孔之间是大段空白', '前列的弹出键与电源插孔之间是大段空白。', J)
ev('3.4.8', '从上到下依次为', '后列从上到下依次为三个格纹按键、两列横向条孔、两个音量滑块和 VOLUME 字样。', J)

req('SR-09', '左侧面的文字', 'side.texts')
ev('3.4.2', '深灰蓝色', '侧面上的文字为深灰蓝色。', PJ, members=['MIC', 'EJECT', 'DC IN 3V', 'VOLUME'])
ev('3.4.2', '大写', '侧面上的文字都是大写字母。', J, members=['MIC', 'EJECT', 'DC IN 3V', 'VOLUME'])
ev('3.4.2', '小字', '侧面上的文字是小字，明显小于仓门上的标志。', PJ, members=['MIC', 'EJECT', 'DC IN 3V', 'VOLUME'])

req('SR-10', '左侧面前列的部件', 'side.front')
ev('3.4.4', '在前列顶端', '前列顶端有“MIC”字样。', J, key='mic_text')
ev('3.4.4', '左右居中', 'MIC 字样在前列中左右居中。', PJ)
ev('3.4.5', '在 MIC 字样下方', 'MIC 字样下方有一片话筒孔，由小孔横竖对齐、等距排列而成。', J, key='mic')
ev('3.4.5', '小方孔', '话筒孔是小方孔；圆孔或长条不满足。', J)
ev('3.4.5', '近黑', '话筒孔是近黑色。', PJ)
ev('3.4.5', '共 6 列 6 行', '话筒孔为 6 列 6 行。', PJ, note='行列数与等距共同决定整体接近正方形，不另设条件。')
ev('3.4.5', '宽度约为前列宽度的四分之三', '话筒孔整体宽度约为前列宽度的四分之三。', PJ)
ev('3.4.6', '在话筒孔下方', '话筒孔下方有一个弹出键。', J, key='eject')
ev('3.4.6', '凸出侧面', '弹出键凸出侧面，看得出厚度；平贴的色块不满足。', J)
ev('3.4.6', '竖长方体', '弹出键是竖长的，高大于宽。', J)
ev('3.4.6', '高度约为侧面高度的五分之一', '弹出键高度约为侧面高度的五分之一。', PJ)
ev('3.4.6', '表面是浅灰蓝色', '弹出键表面是浅灰蓝色。', PJ)
ev('3.4.6', '布满整齐的细小方格纹', '弹出键表面布满整齐的细小方格纹。', J)
ev('3.4.6', '朝前的窄面颜色更浅', '弹出键朝前的窄面颜色比它的表面更浅。', J)
ev('3.4.6', '键的下方是“EJECT”字样', '弹出键下方有“EJECT”字样。', J)
ev('3.4.7', '在前列底部附近', '前列底部附近有一个电源插孔。', J, key='dc')
ev('3.4.7', '圆形插孔', '电源插孔是圆形。', J)
ev('3.4.7', '近黑的圆孔', '电源插孔中间是近黑的圆孔。', PJ)
ev('3.4.7', '外有一圈白边', '圆孔外有一圈白边。', J)
ev('3.4.7', '直径约为前列宽度的一半', '电源插孔直径约为前列宽度的一半。', PJ)
ev('3.4.7', '插孔下方是“DC IN 3V”字样', '电源插孔下方有“DC IN 3V”字样。', J)

req('SR-11', '左侧面后列的部件', 'side.back')
ev('3.4.9', '竖向排着三个', '后列有三个格纹按键。', PJ, key='side_keys')
ev('3.4.9', '后列上部竖向排着三个', '三个按键在后列上部竖向排成一列。', J)
ev('3.4.9', '都凸出侧面', '三个按键都凸出侧面，看得出厚度。', J, members=['第一个按键', '第二个按键', '播放键'])
ev('3.4.9', '表面布满细小方格纹', '三个按键表面都布满细小方格纹。', J, members=['第一个按键', '第二个按键', '播放键'])
ev('3.4.9', '颜色与侧面相近', '三个按键的颜色与侧面相近。', PJ, members=['第一个按键', '第二个按键', '播放键'])
ev('3.4.9', '上面两个是小方块', '上面两个按键是小方块。', J, members=['第一个按键', '第二个按键'])
ev('3.4.9', '第三个是播放键，是一根竖长条', '第三个按键（播放键）是一根竖长条。', J, key='play_key')
ev('3.4.9', '长度约为小方块的两倍多', '播放键的长度约为小方块的两倍多。', PJ)
ev('3.4.9', '顶端斜切', '播放键顶端斜切。', J)
ev('3.4.9', '三个键合起来约占侧面高度的上三分之一', '三个按键合起来约占侧面高度的上三分之一。', PJ)
ev('3.4.10', '左右两列短横条孔', '按键下方有左右两列短横条孔。', J, key='slots')
ev('3.4.10', '每列 7 条', '条孔每列 7 条。', PJ, members=['左列条孔', '右列条孔'])
ev('3.4.10', '等距排列', '每列条孔等距排列。', PJ, members=['左列条孔', '右列条孔'])
ev('3.4.10', '颜色比侧面深', '条孔颜色比侧面深。', PJ)
ev('3.4.11', '两根并排的竖长条', '条孔下方有两根并排的竖长条音量滑块。', J, key='sliders')
ev('3.4.11', '凸出侧面', '两根滑块都凸出侧面，看得出厚度。', J, members=['左滑块', '右滑块'])
ev('3.4.11', '长度约为侧面高度的六分之一', '滑块长度约为侧面高度的六分之一。', PJ, members=['左滑块', '右滑块'])
ev('3.4.11', '颜色比侧面略深', '滑块颜色比侧面略深。', PJ, members=['左滑块', '右滑块'])
ev('3.4.11', '滑块下方是“VOLUME”字样', '音量滑块下方有“VOLUME”字样。', J)

req('SR-12', '正面布局与横带', 'front', 'region')
ev('3.5.2+3.5.1', '上部是一条横带，横带下面是仓门', '蓝色主体的正面上部是一条横带，横带下面是仓门。', J, key='band')
ev('3.5.3', '横贯蓝色主体', '横带横贯整个蓝色主体的宽度。', PJ)
ev('3.5.3', '高度约为机身高度的七分之一', '横带高度约为机身高度的七分之一。', PJ)
ev('3.5.3', '与下面的仓门之间有一条细缝', '横带与下面的仓门之间有一条细缝。', J)

req('SR-13', '仓门', 'door')
ev('3.6.1', '一块有一定厚度的竖长方形平板', '蓝色主体正面有一扇仓门。', J, key='door')
ev('3.6.1', '有一定厚度', '仓门是有一定厚度的平板；纸一样薄不满足。', J)
ev('3.6.1', '竖长方形', '仓门是竖长方形。', PJ)
ev('3.6.1', '宽度与蓝色主体相同', '仓门宽度与蓝色主体相同。', PJ)
ev('3.6.1', '高度约为机身高度的六分之五', '仓门高度约为机身高度的六分之五。', PJ)
ev('3.6.2', '四周边缘略浅', '仓门左右和上边缘的颜色比中间略浅；底边不判（仓门靠底部变深，由 SR-04.C6 判）。', PJ,
   note='第四步按 GT 改：GT 只有左、右、上三边略浅，底边变深。')
ev('3.6.3', '竖长方形的透空开口', '仓门上有一个透空的窗口，能看到后面的东西。', J, key='window')
ev('3.6.3', '竖长方形的透空开口', '窗口是竖长方形。', PJ)
ev('3.6.3', '宽度约为仓门宽度的五分之二', '窗口宽度约为仓门宽度的五分之二。', PJ)
ev('3.6.3', '高度约为仓门高度的一半', '窗口高度约为仓门高度的一半。', PJ)
ev('3.6.3', '上下居中', '窗口在仓门上上下居中。', PJ)
ev('3.6.3', '左右略偏右', '窗口左右略偏右（随身听自身的右，画面上略偏页面左侧）。', PJ)
ev('3.6.4', '窗口上方、仓门左右居中处是白色衬线粗体的“SONY”标志', '窗口上方有“SONY”标志。', J, key='sony')
ev('3.6.4', '仓门底部左右居中处是白色圆润粗线条的“WALKMAN”标志', '仓门底部有“WALKMAN”标志。', J, key='walkman')
ev('3.6.4', '左右居中', '两个标志在仓门上左右居中。', PJ, members=['SONY', 'WALKMAN'])
ev('3.6.4', '白色', '两个标志都是白色。', PJ, members=['SONY', 'WALKMAN'])
ev('3.6.4', '白色衬线粗体', 'SONY 标志是衬线粗体。', J)
ev('3.6.4', '宽度略大于仓门宽度的一半', 'SONY 标志宽度略大于仓门宽度的一半。', PJ)
ev('3.6.4', '白色圆润粗线条', 'WALKMAN 标志是圆润的粗线条字形。', J)
ev('3.6.4', '宽度约为仓门宽度的三分之二', 'WALKMAN 标志宽度约为仓门宽度的三分之二。', PJ)
ev('3.6.5', '以仓门右边（页面左侧）的竖边为轴向外转开', '默认状态仓门打开：以随身听自身右边（画面上靠页面左侧）的竖边为轴向外转开，左边缘离开机身向前伸出，右边缘留在机身上。合上、整块平移、以底边或顶边为轴翻开、或以另一条竖边为轴不满足。', PJ, key='door_open',
   note='顶边和底边高度不变是绕竖边转开的结果，不另设条件。程序报告仓门四角相对机身正面的偏移供 Judge 参考。')
ev('3.6.5', '向外转开约 20 度', '仓门转开的角度约为 20 度；几乎贴着机身或转开到接近 90 度不满足。', PJ)
ev('3.6.5', '仓门底边旁的地面上有一小块深色阴影', '打开的仓门底边旁的地面上有一小块深色阴影。', J)

req('SR-14', '内腔与磁带标签', 'cavity')
ev('3.7.1', '露出磁带仓的内腔', '默认状态仓门左边缘与浅色端块之间露出磁带仓的内腔。', J, key='cavity')
ev('3.7.1', '近黑的深蓝色', '内腔为近黑的深蓝色。', PJ)
ev('3.7.1', '内腔底部边沿有一条浅蓝色细边', '内腔底部边沿有一条浅蓝色细边。', J)
ev('3.8.2', '透过仓门窗口能看到磁带的灰色标签', '默认状态透过仓门窗口能看到一块灰色标签。', J, 'wide', 'tape.label', key='label')
ev('3.8.2', '标签是一块竖长方形', '标签是竖长方形。', PJ, 'wide', 'tape.label')
ev('3.8.2', '宽约为窗口宽度的一半', '标签宽约为窗口宽度的一半。', PJ, 'wide', 'tape.label')
ev('3.8.2', '高度约占窗口高度的五分之三', '标签高度约占窗口高度的四分之三；只占窗口一小段或比窗口还高不满足。', PJ, 'wide', 'tape.label',
   note='第四步按 GT 改：GT 约占四分之三到五分之四，input 改为“四分之三”。')
ev('3.8.2', '靠窗口右侧（页面左侧）', '标签靠窗口右侧（随身听自身的右，画面上靠页面左侧）。', PJ, 'wide', 'tape.label')
ev('3.8.2', '“MIX TAPE”', '标签上的文字为“MIX TAPE”。', J, 'wide', 'tape.label', key='label_text')
ev('3.8.2', '竖排', '文字竖排，从上往下读，字头朝页面右侧。', J, 'wide', 'tape.label')
ev('3.8.2', '深色手写体文字', '标签文字为深色。', PJ, 'wide', 'tape.label')
ev('3.8.2', '深色手写体文字', '标签文字为手写体。', J, 'wide', 'tape.label', note='云端没有手写字体时 GT 也显示为衬线体；评测前在本地核对 GT 的显示。')
ev('3.8.2', '窗口的其余部分为深色', '默认状态窗口里标签以外的部分为深色。', PJ, 'wide', 'window')

# ================================================================ interaction, grouped by owning object
req('DR-01', '页面静止与切换方式', 'page', 'interaction', 'dynamic')
ev('M3.1+M1.5', '没有自动播放或循环的动画', '默认与播放两种状态下，间隔 2 秒的截图相同，没有自动播放或循环的动画；播放状态下声波条长度固定。', P, 'idle', members=['默认状态', '播放状态'])
ev('M3.1', '不能拖动旋转', '在随身听上按住拖动，视角不变，随身听不转动。', P, 'drag')
ev('M3.1', '也没有声音', '载入页面和点击播放键、再点击还原时，页面都没有播放声音。', P, 'sound')
ev('M2.2', '上述变化都是立即完成的', '点击后约 100 毫秒的截图已与终态相同，没有渐变过渡。', P, 'switch', members=['点击播放', '点击还原'])

req('DR-02', '播放键、仓门与磁带的交互', 'walkman', 'interaction', 'dynamic')
ev('M1.1+M2.1', '点击左侧面的播放键', '点击播放键能进入播放状态，再点能还原，并可反复切换。播放键、仓门、声波条任一有变化即算切换，变化是否正确由对应条件判。', P, 'toggle', 'play_key', key='click')
ev('M1.2', '向机身内缩进一小段', '播放状态下播放键被按下，向机身内缩进一小段；没有位移、向外凸出或只变色不满足。', PJ, 'playing', 'play_key', key='key_in')
ev('M1.2', '其他按键不动', '播放状态下其他按键的位置和外观不变。', P, 'playing', 'keys.others', members=['顶面按键', '弹出键', '后列上面两个小方块按键', '两根音量滑块'])
ev('M1.3', '合上，变为竖直，盖住内腔', '播放状态下仓门合上，变为竖直，盖住内腔；仍然打开、消失或错位不满足。', PJ, 'playing', 'door', key='door_shut')
ev('M1.3', '与正面齐平', '合上的仓门与机身正面齐平；陷进去或凸出来不满足。', PJ, 'playing', 'door')
ev('M1.3+3.8.1', '透过窗口能看到磁带正面：近黑的深蓝色', '播放状态下透过窗口能看到磁带正面，为近黑的深蓝色，与内腔颜色相近。', PJ, 'playing', 'tape')
ev('M1.3+3.8.1', '上下各一个卷轴', '播放状态下窗口里能看到两个卷轴，上下各一个（磁带竖放）；左右排列或只有一个不满足。', J, 'playing', 'tape.reels', key='reels')
ev('M1.3', '靠窗口左侧（页面右侧）', '卷轴靠窗口左侧（随身听自身的左，画面上靠页面右侧）。', PJ, 'playing', 'tape.reels')
ev('M1.3', '大小相同', '两个卷轴大小相同。', PJ, 'playing', 'tape.reels')
ev('M1.3', '左右对齐', '两个卷轴左右对齐，上下在同一竖线上。', PJ, 'playing', 'tape.reels')
ev('M1.3', '分别在窗口高度约四分之一和四分之三处', '上面的卷轴在窗口高度约四分之一处。', PJ, 'playing', 'tape.reels')
ev('M1.3', '分别在窗口高度约四分之一和四分之三处', '下面的卷轴在窗口高度约四分之三处。', PJ, 'playing', 'tape.reels')
ev('M1.3', '卷轴是灰色粗圆环', '卷轴是粗圆环。', J, 'playing', 'tape.reels', members=['上卷轴', '下卷轴'])
ev('M1.3', '卷轴是灰色粗圆环', '卷轴圆环为灰色。', PJ, 'playing', 'tape.reels', members=['上卷轴', '下卷轴'])
ev('M1.3', '中间是深色轴心', '卷轴中间是深色轴心。', J, 'playing', 'tape.reels', members=['上卷轴', '下卷轴'])
ev('M1.3', '轴心上有一道浅色斜纹', '轴心上有一道浅色斜纹。', J, 'playing', 'tape.reels', members=['上卷轴', '下卷轴'])
ev('M1.3', '窗口右边缘（页面左侧）露出一条灰色竖条', '播放状态下窗口右边缘（画面上靠页面左侧）露出一条灰色竖条。', J, 'playing', 'window')
ev('M2.1', '播放键复位，仓门打开，声波条消失，恢复默认状态', '再次点击后，播放键、仓门、声波条都与初始默认状态相同。按字面判：播放时本就没变的，不在本条重复扣分。', PJ, 'back',
   objs=['play_key', 'door', 'waves'], members=['播放键', '仓门', '声波条'])

req('DR-03', '声波条', 'waves', 'interaction', 'dynamic')
ev('M1.4', '正面前方的地面上出现 7 条声波条', '播放状态下正面前方的地面上出现一排声波条。', J, 'playing', key='waves')
ev('M1.4', '出现 7 条声波条', '默认状态下没有声波条，只在播放状态下出现。', P, 'playing')
ev('M1.4', '7 条', '声波条共 7 条。', PJ, 'playing')
ev('M1.4', '平铺在地面上', '声波条平铺在地面上；竖立的柱子不满足。', J, 'playing')
ev('M1.4', '从正面底边沿地面向前（页面左下方）伸出', '声波条从正面底边起，沿地面向前（画面上向页面左下方）伸出。', J, 'playing')
ev('M1.4', '等宽', '7 条声波条等宽。', PJ, 'playing')
ev('M1.4', '紧挨着排成一排', '声波条紧挨着排成一排，中间没有空隙。', J, 'playing')
ev('M1.4', '合起来与正面等宽', '一排声波条合起来与正面等宽。', PJ, 'playing')
ev('M1.4', '颜色与投影相同', '声波条颜色与投影相同。', PJ, 'playing')
ev('M1.4', '正中一条最长', '声波条长短不一，正中一条最长。', PJ, 'playing')
ev('M1.4', '约为机身厚度的九成', '最长一条约为机身厚度的九成。', PJ, 'playing')
ev('M1.4', '第 1、7 条约为最长一条的四分之三', '从页面左侧数起第 1、7 条约为最长一条的四分之三。', PJ, 'playing', members=['第 1 条', '第 7 条'])
ev('M1.4', '第 2、3、6 条约为七成', '从页面左侧数起第 2、3、6 条约为最长一条的七成。', PJ, 'playing', members=['第 2 条', '第 3 条', '第 6 条'])
ev('M1.4', '第 5 条约为八成', '从页面左侧数起第 5 条约为最长一条的八成。', PJ, 'playing')

# ================================================================ sources in the final input.json (step 4)
# evidence -> list of (paragraph, literal quote); INFER names the conditions (or the part of them) that are inferred.
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
SRC = {
    'SR-01': [[('F1', '页面是浅天蓝色的纯色背景')], [('F1', '正中间立着一台立体的磁带随身听，地上有它的影子')], [('F1', '所有内容一屏放下，不出现滚动条')]],
    'SR-02': [[('F2', '随身听在地上投下一大片灰蓝色的影子'), ('F2', '伸向页面右侧')], [('F2', '从随身听左侧面的底边伸向页面右侧')], [('F2', '越远越窄')],
              [('F2', '远端收成一个尖角')], [('F2', '边缘有点模糊')], [('F2', '伸出的长度大约是随身听高度的一半')], [('F2', '灰蓝色的影子，比背景深得多')],
              [('F2', '越远越窄、越淡')], [('F2', '机身底边四周还压着一圈很细的深色阴影')]],
    'SR-03': [[('F1', '正中间立着一台立体的磁带随身听')], [('F1', '随身听的高度大约是页面宽、高中较短那一边的三分之二')], [('F1', '跟着页面一起缩放')],
              [('F3', '有仓门、印着 SONY 的一面是正面'), ('F3', '它的正面朝着页面左前方'), ('F3', '看到的主要是正面，左侧面很窄')], [('F3', '棱角分明')],
              [('F3', '高比宽多出三成左右')], [('F3', '厚度不到宽的三分之一')], [('F3', '几乎没有近大远小')], [('F3', '左侧面很窄，大约只有正面的五分之一宽')],
              [('F3', '顶面只露出较窄的一条')], [('F3', '竖着立在地上的扁盒子'), ('F3', '几乎没有近大远小')], [('F3', '正面的上下边沿从左往右往下斜')], [('F3', '左侧面的则往上斜')]],
    'SR-04': [[('F4', '右边大约四分之三是蓝色的主体，左边四分之一是浅色的端块')], [('F4', '右边大约四分之三是蓝色的主体，左边四分之一是浅色的端块')], [('F4', '两段一样高')],
              [('F4', '前后齐平，拼成一个整体')], [('F4', '蓝色主体的正面是中蓝色'), ('F8', '蓝色主体上部是一条横带')], [('F4', '越往下越深一点')], [('F4', '顶面是浅一些的蓝')],
              [('F4', '端块的正面是近白的淡青色')], [('F4', '顶面是白色')], [('F4', '左侧面是浅灰蓝色'), ('F4', '端块的左侧面在它三个面里最暗')], [('F4', '端块的顶面前后分成两块，中间有一条细缝')]],
    'SR-05': [[('F5', '两个一样大的圆形耳机插孔左右并排')], [('F5', '两个一样大')], [('F5', '插孔和按键都在顶面前后居中略靠前的位置')], [('F5', '在整个顶面宽度的中部略偏左')],
              [('F5', '圆形耳机插孔')], [('F5', '直径大约是机身宽度的十二分之一')], [('F5', '中间是近黑的深蓝色圆孔')], [('F5', '外面一圈白环')], [('F5', '最外是一圈细细的灰绿色边')]],
    'SR-06': [[('F5', '插孔右边有一个金黄色的按键')], [('F5', '按键中心离顶面右端大约是机身宽度的十分之三')], [('F5', '插孔和按键都在顶面前后居中略靠前的位置')],
              [('F5', '嵌在一个比它稍大的深色长方形凹槽里')], [('F5', '凸出顶面一小截')], [('F5', '上窄下宽的扁方块')], [('F5', '宽约为机身宽度的六分之一')], [('F5', '金黄色的按键')],
              [('F5', '顶上布满整齐的小凹点')]],
    'SR-07': [[('F5', '按键后面紧挨着一块带小圆角的白色标签')], [('F5', '白色标签')], [('F5', '带小圆角')], [('F5', '写着蓝色的“HOT LINE”')], [('F5', '只露出末尾的“INE”')], [('F5', '大半被按键挡住')]],
    'SR-08': [[('F6', '被一条从上通到下的细竖槽分成前后两列')], [('F6', '前列略宽，占一半多')], [('F6', '前列从上到下')], [('F6', '然后是大段空白')],
              [('F7', '后列上部竖着排了三个格纹按键'), ('F7', '按键下面是左右两列短横条孔'), ('F7', '再下面是两根并排的竖长条音量滑块')]],
    'SR-09': [[('F6', '侧面上的字都是深灰蓝色的小字')], [('F6', '顶端居中写着“MIC”'), ('F6', '键下面写着“EJECT”'), ('F6', '下面写着“DC IN 3V”'), ('F7', '滑块下面写着“VOLUME”')], [('F6', '深灰蓝色的小字')]],
    'SR-10': [[('F6', '顶端居中写着“MIC”')], [('F6', '顶端居中写着“MIC”')], [('F6', '下面是一片近黑的小方孔，6 列 6 行，横竖对齐、等距排开')], [('F6', '一片近黑的小方孔')],
              [('F6', '近黑的小方孔')], [('F6', '6 列 6 行')], [('F6', '宽度大约是前列的四分之三')], [('F6', '再往下是弹出键')], [('F6', '一个凸出侧面的竖长方块')], [('F6', '竖长方块')],
              [('F6', '高约为侧面高度的五分之一')], [('F6', '浅灰蓝色，表面布满整齐的细小方格纹')], [('F6', '表面布满整齐的细小方格纹')], [('F6', '朝前的窄面颜色更浅')], [('F6', '键下面写着“EJECT”')],
              [('F6', '前列底部附近有一个圆形电源插孔')], [('F6', '圆形电源插孔')], [('F6', '近黑的圆孔')], [('F6', '外有一圈白边')], [('F6', '直径约为前列宽度的一半')], [('F6', '下面写着“DC IN 3V”')]],
    'SR-11': [[('F7', '竖着排了三个格纹按键')], [('F7', '后列上部竖着排了三个格纹按键')], [('F7', '都凸出侧面')], [('F7', '表面布满细小方格纹')], [('F7', '颜色和侧面差不多')],
              [('F7', '上面两个是小方块')], [('F7', '第三个就是播放键，是一根竖长条')], [('F7', '长度是小方块的两倍多')], [('F7', '顶端斜切')], [('F7', '三个键合起来大约占侧面的上三分之一')],
              [('F7', '按键下面是左右两列短横条孔')], [('F7', '每列 7 条')], [('F7', '等距排开')], [('F7', '颜色比侧面深')], [('F7', '再下面是两根并排的竖长条音量滑块')],
              [('F7', '音量滑块，凸出侧面')], [('F7', '长约为侧面高度的六分之一')], [('F7', '颜色比侧面略深')], [('F7', '滑块下面写着“VOLUME”')]],
    'SR-12': [[('F8', '蓝色主体上部是一条横带'), ('F8', '下面是仓门')], [('F8', '蓝色主体上部是一条横带'), ('F8', '和蓝色主体一样宽')], [('F8', '高约为机身高度的七分之一')], [('F8', '两者之间有一条细缝')]],
    'SR-13': [[('F8', '下面是仓门')], [('F8', '仓门是一块有点厚度的竖长方形板子')], [('F8', '竖长方形板子')], [('F8', '和蓝色主体一样宽')], [('F8', '高约为机身的六分之五')],
              [('F8', '左右和上边缘颜色略浅')], [('F8', '门上开着一个竖长方形的透空窗口')], [('F8', '竖长方形的透空窗口')], [('F8', '宽约为门宽的五分之二')], [('F8', '高约为门高的一半')],
              [('F8', '上下居中')], [('F8', '左右略偏右')], [('F8', '窗口上方居中印着白色衬线粗体的“SONY”标志')], [('F8', '门的底部居中印着白色圆润粗线条的“WALKMAN”标志')],
              [('F8', '窗口上方居中'), ('F8', '门的底部居中')], [('F8', '白色衬线粗体'), ('F8', '白色圆润粗线条')], [('F8', '衬线粗体')], [('F8', '宽度略大于门宽的一半')],
              [('F8', '圆润粗线条')], [('F8', '宽约为门宽的三分之二')], [('F9', '仓门平时是开着的：以右边的竖边为轴向外转开'), ('F9', '左边缘离开机身伸向前方')],
              [('F9', '向外转开大约 20 度')], [('F9', '门底边旁的地上有一小块深色的影子')]],
    'SR-14': [[('F9', '门的左边缘和端块之间露出磁带仓近黑深蓝的内腔')], [('F9', '近黑深蓝的内腔')], [('F9', '内腔底部边沿有一条浅蓝色细边')], [('F9', '透过门上的窗口，能看到磁带的灰色标签')],
              [('F9', '一块竖长方形')], [('F9', '宽约为窗口的一半')], [('F9', '高约占窗口的四分之三')], [('F9', '靠窗口右侧')], [('F9', '竖着写着“MIX TAPE”')],
              [('F9', '竖着写着“MIX TAPE”，从上往下读，字头朝页面右侧')], [('F9', '深色手写体')], [('F9', '深色手写体')], [('F9', '窗口其余部分是深色的')]],
    'DR-01': [[('M3', '除了这些变化，画面一直是静止的'), ('M3', '没有任何动画')], [('M3', '随身听不能拖动旋转')], [('M3', '也没有声音')], [('M2', '切换都是一下子完成的，没有过渡')]],
    'DR-02': [[('M1', '点击侧面的播放键，随身听切换到播放的样子，并一直保持'), ('M2', '再点一次播放键，全部恢复原样')], [('M1', '播放键按进机身里一小段')], [('M3', '除了这些变化，画面一直是静止的')],
              [('M1', '仓门合上，竖直盖住内腔')], [('M1', '和正面齐平')], [('M1', '透过窗口看到的是磁带正面，近黑的深蓝色')], [('M1', '上下各有一个一样大的卷轴')],
              [('M1', '靠窗口左侧')], [('M1', '一样大的卷轴')], [('M1', '上下对齐')], [('M1', '分别在窗口高度约四分之一和四分之三处')], [('M1', '分别在窗口高度约四分之一和四分之三处')],
              [('M1', '卷轴是灰色的粗圆环')], [('M1', '卷轴是灰色的粗圆环')], [('M1', '中间是深色轴心')], [('M1', '轴心上有一道浅色斜纹')], [('M1', '窗口右边缘露出一条灰色竖条')],
              [('M2', '再点一次播放键，全部恢复原样')]],
    'DR-03': [[('M1', '正面前方的地上同时出现 7 条声波条')], [('M1', '正面前方的地上同时出现 7 条声波条')], [('M1', '7 条声波条')], [('M1', '平铺在地面上')], [('M1', '从正面底边向前（页面左下方）伸出')],
              [('M1', '一样宽')], [('M1', '紧挨着排成一排')], [('M1', '合起来和正面一样宽')], [('M1', '颜色和影子相同')], [('M1', '正中一条最长')], [('M1', '约为机身厚度的九成')],
              [('M1', '第 1、7 条约为它的四分之三')], [('M1', '第 2、3、6 条约七成')], [('M1', '第 5 条约八成')]],
}
INFER = {
    'SR-01.C2': '页面内容已逐一列出（背景、随身听、影子），页面级的标题、说明和其他控件不在其中',
    'SR-03.C5': '棱角分明即没有圆角',
    'SR-03.C11': '立着的盒子在几乎没有近大远小时，竖棱在画面上竖直',
    'SR-04.C5': '横带和仓门就是蓝色主体的正面',
    'SR-09.C2': '四处文字都按原样写成大写',
    'SR-12.C2': '横带在与蓝色主体等宽的仓门上方，又是主体上部的一条，必然横贯',
    'DR-01.C1': '部分推断：播放状态下声波条长度固定，由画面一直静止推出',
    'DR-02.C1': '部分推断：恢复原样后再点就是重新开始，所以可以反复切换',
    'DR-02.C3': '没有列出的部分都不变',
    'DR-02.C6': '部分推断：功能第 9 段把内腔也写成“近黑深蓝”，两者颜色相近',
    'DR-03.C2': '部分推断：声波条在点击后才“出现”，默认状态没有',
}
for r in R:
    assert len(SRC[r['id']]) == len(r['mandatory_evidence']), (r['id'], len(SRC[r['id']]), len(r['mandatory_evidence']))
    r['source_fields'] = []
    for e, cites in zip(r['mandatory_evidence'], SRC[r['id']]):
        eid = f"{r['id']}.{e['id']}"
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['input_full_refs'] = e['source_refs']
        e['input_full_quote'] = e['source_quote']
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = '推断：由“' + e['source_quote'] + '”推出，' + INFER[eid] if eid in INFER else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]
assert set(INFER) <= {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used and k not in HEADERS]
assert not missing, f'input_full items without a rule: {missing}'

STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'desktop', 'downstream': [d for d in dict.fromkeys(down) if d != up], 'when': when}


def F(rid, text):
    hit = [k for k in EV if k.startswith(rid + '.') and text in EV[k]['check']]
    assert len(hit) == 1, (rid, text, hit)
    return hit[0]


def K(*keys):
    return [KEYS[k] for k in keys]


def after(key, *until):
    """conditions of the same Requirement from the one after `key` up to (not including) the first key in `until`"""
    rid, cid = KEYS[key].split('.')
    out, on = [], False
    stop = set(K(*until))
    for k in ids(rid):
        if k in stop:
            break
        if on:
            out.append(k)
        if k == KEYS[key]:
            on = True
    return out


prerequisites = [
    pre(KEYS['shadow'], ids('SR-02', KEYS['shadow']), '确认没有任何投影；只是方向不对时照常判'),
    pre(KEYS['body'], ids('SR-03', KEYS['body'])[2:] + ids('SR-04') + [F('SR-08', '沿前后分成两列')], '确认没有立体的随身听（只有平面图形）；只看不到某个面时只阻断该面的条件'),
    pre(KEYS['segments'], ids('SR-04', KEYS['segments'])[:3], '确认机身没有分成两段'),
    pre(KEYS['jacks'], ids('SR-05', KEYS['jacks']), '确认顶面没有插孔；只有一个时照常判'),
    pre(KEYS['top_key'], ids('SR-06', KEYS['top_key']) + [KEYS['top_label']], '确认顶面没有按键'),
    pre(KEYS['top_label'], ids('SR-07', KEYS['top_label']), '确认顶面没有标签'),
    pre(KEYS['side_cols'], [F('SR-08', '约占侧面的一半多')], '确认左侧面没有分成两列'),
    pre(KEYS['mic_text'], [F('SR-10', 'MIC 字样在前列中左右居中')], '确认没有 MIC 字样'),
    pre(KEYS['mic'], after('mic', 'eject'), '确认没有话筒孔'),
    pre(KEYS['eject'], after('eject', 'dc'), '确认没有弹出键'),
    pre(KEYS['dc'], after('dc'), '确认没有电源插孔'),
    pre(KEYS['side_keys'], after('side_keys', 'slots') + K('click', 'key_in'), '确认后列没有格纹按键'),
    pre(KEYS['play_key'], [F('SR-11', '两倍多'), F('SR-11', '顶端斜切')] + ids('DR-02') + ids('DR-03', F('DR-03', '默认状态下没有声波条')) + [F('DR-01', '没有渐变过渡')],
        '确认没有播放键（没有竖长条按键）；没有入口时点击后的条件一并阻断'),
    pre(KEYS['slots'], after('slots', 'sliders'), '确认没有条孔'),
    pre(KEYS['sliders'], after('sliders'), '确认没有音量滑块'),
    pre(KEYS['band'], ids('SR-12', KEYS['band']), '确认正面没有横带'),
    pre(KEYS['door'], ids('SR-13', KEYS['door']) + ids('SR-14') + ids('DR-02')[3:17], '确认没有仓门'),
    pre(KEYS['window'], after('window', 'sony') + ids('SR-14')[3:] + ids('DR-02')[5:17], '确认仓门上没有窗口'),
    pre(KEYS['sony'], [F('SR-13', '两个标志在仓门上左右居中'), F('SR-13', '两个标志都是白色'), F('SR-13', '衬线粗体'), F('SR-13', 'SONY 标志宽度')], '确认没有 SONY 标志'),
    pre(KEYS['walkman'], [F('SR-13', '两个标志在仓门上左右居中'), F('SR-13', '两个标志都是白色'), F('SR-13', '圆润的粗线条'), F('SR-13', 'WALKMAN 标志宽度')], '确认没有 WALKMAN 标志'),
    pre(KEYS['door_open'], [F('SR-13', '约为 20 度'), F('SR-13', '底边旁的地面上')] + ids('SR-14'), '确认默认状态仓门没有打开；内腔和标签条件只在完全看不到时阻断'),
    pre(KEYS['cavity'], ids('SR-14', KEYS['cavity'])[:2], '确认没有露出内腔'),
    pre(KEYS['label'], after('label'), '确认窗口里没有标签'),
    pre(KEYS['click'], ids('DR-02', KEYS['click']) + ids('DR-03', F('DR-03', '默认状态下没有声波条')) + [F('DR-01', '没有渐变过渡')], '确认点击播放键无法进入播放状态'),
    pre(KEYS['door_shut'], ids('DR-02')[4:17], '确认播放状态下仓门没有合上，窗口里看不到磁带正面'),
    pre(KEYS['reels'], ids('DR-02')[7:16], '确认窗口里没有卷轴'),
    pre(KEYS['waves'], ids('DR-03', KEYS['waves'])[1:], '确认播放状态没有声波条'),
]

n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面与背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '投影', 'cap': 1, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '随身听', 'cap': 8.5,
     'requirements': ['SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13', 'SR-14', 'DR-02', 'DR-03']},
]
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)
assert sum(m['cap'] for m in MODULES) == 10

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-249',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user', 'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题', 'before_outputs': True,
               'note': '用户 09:07Z 确认第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三个被测模型的输出走 Judge API，每份上限 3 元（用户原话）。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_full_sha256': hashlib.sha256(INPUT.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs、input_full_quote）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=交互），推断出的条件在 source_basis 写明依据。'},
    'consistency_review': {'date': '2026-12-22', 'record': 'consistency_review.md', 'user': '按照你的建议和方案改',
                           'changes': ['input 改 5 处：影子远端尖角、标签高约四分之三、仓门左右和上边缘略浅、明暗句改为段内比较、顶面按键按中心量', 'SR-02.C4、SR-06.C2、SR-13.C6、SR-14.C7 随 input 同步', 'SR-03.C7、C12、C13 放宽：厚度不到宽的三分之一，边缘倾斜只判方向', '左侧面细节用 2 倍像素裁图判', '全部条件来源改为最终 input']},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。',
        'gt': 'ground_truth.html（2026-12-22 按用户要求删去音频后的版本）是写 input_full.json 的来源；规则草稿不从 GT 补条件。',
        'model_outputs': 'No model output exists or was read when drafting these rules.',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'desktop': [1280, 800], 'narrow': [500, 800],
                      'note': '窄屏只用于按较短一边缩放、完整显示和不滚动；其余在宽屏核对。'},
        'states': ['default', 'playing', 'toggle', 'back_to_default', 'switching', 'idle', 'drag', 'sound'],
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'device_scale_factor': 1,
        'detail_crop_device_scale_factor': 2,
        'resources': 'JS 开启。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '随身听及其部件的左右以随身听自身为准（有仓门和 SONY 字样的一面是正面，正面朝前，它的左手边为左）；检查文字同时注明画面方向。投影、声波条的序号和“页面左侧/右侧”按画面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；看得出接近即满足。',
        'program_first': '颜色、几何、像素对比、滚动、显隐和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'detail_crops': '顶面和左侧面的部件很小，给 Judge 附顶面、左侧面和仓门窗口的放大裁图，裁图按 2 倍像素（device_scale_factor 2）另行渲染：左侧面的 MIC、EJECT、DC IN 3V、VOLUME 在 1280×800 的 1 倍截图里只有 5 到 7 像素高，认不出（用户 2026-12-22 同意保留这些细节、用 2 倍裁图判）。其余条件用 1 倍截图。',
        'play_key': '播放键在画面上很窄，采证先用命中测试找到落在它上面的点再点击（见 review_20261222/shot_gt.py）。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动点击、拖动或连续采证。'},
    'granularity_policy': {
        'facts': '能独立失败的事实各写一条：有无与位置、数量、大小、形状、颜色、纹理、方向、状态分开；文字的内容、颜色、字形分开。数值不同的要求（如正面 17 度与侧面 10 度、上卷轴四分之一与下卷轴四分之三、声波条的三组长度）各写一条。',
        'parallel': '同一要求作用在并列对象、视口或状态上时合为一条，只判一次、定一档；成员见各条 members。要求不同的不合并。不同部件的同色（如话筒孔、电源插孔、耳机插孔的近黑）不合并。',
        'consequences': '由另一条件必然带来的结果不重复设条件，见各条 note（话筒孔整体接近正方形、仓门顶边底边高度不变）。',
        'duplicates': 'input_full 里重复说的同一事实只设一条：端块正面淡青色（3.2.2 与 3.5.2）、仓门中蓝色与靠底部渐深（3.2.1 与 3.6.2）、端块顶面白色（3.2.2 与 3.3.5）、磁带近黑深蓝与竖放（3.8.1 与 M1.3）、播放状态静止（M1.5 与 M3.1）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定上限：问“模块上限按 0.5、1、8.5 定吗？”，用户答“可以，继续进行第三步”。页面与背景 0.5、投影 1、随身听 8.5。模块按 input_full 1.2 列出的组成部分（投影、随身听）划分，背景单列；点击后的变化按所属对象归入模块，声波条归随身听。',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050、DEC-053）。',
        'assignment': '模块由整条 Requirement 组成，每条恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
        'modules': MODULES,
        'timing': '规则草稿阶段，尚无模型输出。',
    },
    'dependency_policy': {
        'version': 'model-dependency-fail/1.0',
        'rule': 'Confirmed missing model prerequisite that actually blocks another independent mandatory condition: both FAIL (DEC-029). Locator, network or collection failure: UNRESOLVED. Unblocked members/conditions still evaluated.',
        'prerequisites': prerequisites,
    },
    'attribution_policy': {
        'direct_duplicates': '同一事实只扣一次；门禁与 Evidence 不重复。',
        'shared': {
            '多余元素': '只由 SR-01.C2 判页面级多余内容；缺少的部件由各自的存在条件判。',
            '机身颜色': '蓝色主体和浅色端块各面的颜色只由 SR-04 判；横带、仓门的条件不再看主色。',
            '默认打开 / 点击后合上': '仓门的两个状态分别判（SR-13、DR-02）。',
            '默认标签 / 播放时的灰条': '默认状态窗口里的标签由 SR-14 判，播放状态窗口右边缘的灰条由 DR-02 判。',
            '点击能否切换 / 切换结果': '点击能否切换只由 DR-02.C1 判，切换后各对象的样子由各自条件判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'Claude implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of the cited final input.json paragraphs', 'input_full quotes are literal substrings of the cited input_full items', 'every input_full item except the section headings is covered by at least one rule', 'module and dependency IDs resolve', 'step-4 consistency check against GT rendering'],
                     'not_performed': ['independent review', 'pipeline GT self-test (runs after freeze)']},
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
            lines.append(f"| {e['id']} | {'、'.join(dict.fromkeys(e['source_refs']))} | {e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单（生成）\n\n| 条件 | 合并的对象 | 共同检查 |\n|---|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} | {e['check'].replace(MERGE, '')} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else '# case-249 manual_v1 采分点审核稿\n\n'
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
by = {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}
print('merged', sum('members' in e for e in EV.values()))
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, by)
for m in MODULES:
    print(m['id'], m['name'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
for r in R:
    print(r['id'], len(r['mandatory_evidence']), r['description'])
