"""Build eval_rules.json and the listing part of review.md for case-231 from one table.
Rules were derived from input_full.json (step 2); after step 4 every condition cites the final input.json (SRC below),
either literally or as an inference with its basis sentence.
Run from the repo root: python build_rules.py cases/case-231-T3"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(sys.argv[1])
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
ITEMS = {}
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and re.fullmatch(r'4\.\d+', m[1])):
            ITEMS[tag + m[1]] = (f, m[2])

VP = {
    'wide': ('宽屏默认状态，指针停在页面空白处。', 'default', ['wide']),
    'both': ('宽屏与半宽两个视口的默认状态。', 'default', ['wide', 'narrow']),
    'tape': ('宽屏；默认与打开两张截图合看，任一状态下能看清即按看清的结果判；点击不起作用时只按默认状态判。', 'default_and_playing', ['wide']),
    'hover': ('宽屏默认状态；指针分别移到喇叭图标和橙色按键上采证，再移到空白处采证。', 'hover_then_leave', ['wide']),
    'toggle': ('宽屏默认状态；点击入口一次、等待 1 秒采证，再点同一入口一次、等待 1 秒采证，整个过程做两遍。', 'toggle_sequence', ['wide']),
    'playing': ('宽屏；从默认状态点击一次可用入口，指针移到空白处，等待 1.5 秒后采证，与默认状态对比。', 'playing', ['wide']),
    'back': ('宽屏；点击后再次点击可用入口，指针移到空白处，等待 1 秒后采证，与初始默认状态对比。', 'back_to_default', ['wide']),
    'idle': ('宽屏；默认与点击后两种状态各间隔 2 秒连续采证，指针停在空白处。', 'idle', ['wide']),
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
    """ref: input_full item number(s); quote: literal text inside the first item;
    members: names of the parallel objects/viewports/states merged into this one condition."""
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
         'decider': decider, 'viewport': 'wide', 'state': state,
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
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ static
req('SR-01', '页面与背景', 'page', 'region')
ev('1.1', '整页为纯色暖黄', '页面背景为单一的暖黄色（偏橙的黄）；渐变、花纹或其他色系不满足。', PJ)
ev('1.2', '没有文字和其他元素', '页面上没有明显多出来的内容：标题、说明文字、其他控件或第二台收音机。收音机本身多出的小装饰（旋钮、标识、天线等）不影响本条。', PJ)
ev('1.4', '整个页面在一屏内完整显示，不出现滚动条', '两个视口下全部内容都在一屏内，没有滚动条，也不能滚动。', P, 'both', members=['宽屏', '半宽屏'])

req('SR-02', '喇叭图标', 'icon')
ev('1.3+1.2', '喇叭图标位于页面顶部', '页面顶部有一个喇叭图标，与收音机之间留有大片空白；没有图标或紧挨收音机不满足。', PJ, key='icon')
ev('1.3', '水平居中', '图标在页面中水平居中。', PJ)
ev('1.4', '喇叭图标很小', '图标明显小于收音机，是一个小图标。', PJ)
ev('1.4', '大小固定', '页面宽度减半后，图标大小不变。', P, 'both')
ev('2.1', '白色', '图标为白色。', PJ)
ev('2.1', '细线条勾出', '图标由细线条勾出，不是实心填充。', J)
ev('2.1', '喇叭轮廓，左边是小方块，右边是向右张开的喇叭口', '图标是喇叭的形状：左边小方块连着向右张开的喇叭口。', J)
ev('2.2', '静音样式，喇叭口右侧有一个小“×”', '默认状态喇叭口右侧有一个小“×”，此时不显示声波。', J)

req('SR-03', '投影', 'shadow')
ev('3.1+1.2', '沿地面向页面右侧伸出', '地面上有投影，向页面右侧伸出；没有投影或方向相反不满足。', J, key='shadow')
ev('3.1', '与机身底部相接', '投影从机身底部起，与机身底部相接；与机身脱开不满足。', J, key='shadow_touch')
ev('3.2', '离机身越远越窄，末端收成一个尖角', '投影离机身越远越窄，末端收成尖角；椭圆形、等宽条形不满足。', J, key='shadow_shape')
ev('3.2', '边缘清晰', '投影边缘清晰，没有模糊或渐隐。', J, key='shadow_edge')
ev('3.2', '伸出机身的长度约为收音机宽度的五分之三', '投影伸出机身的长度比半台收音机长一点；只露出一小圈或长过整台收音机不满足。', PJ, key='shadow_len')
ev('3.3', '比背景深的黄褐色', '投影为比背景深的黄褐色；黑色、灰色或冷色不满足。', PJ, key='shadow_color')
ev('3.3', '机身底边下方还露出一条很细的、颜色更深的阴影', '机身底边下方能看到一条很细的深色阴影，比主投影更深。', J, target='shadow.edge')

req('SR-04', '收音机的位置、大小、形状与视角', 'radio', 'region')
ev('1.3+1.2', '收音机位于页面正中', '收音机机身在页面中水平、竖直都大致居中（投影不计入外接框）。', PJ)
ev('1.4', '收音机宽度约为页面宽度的四分之一', '机身在画面上的宽度约为页面宽度的四分之一；明显接近一半或不到八分之一不满足。', PJ)
ev('1.4', '随页面宽度等比缩放', '页面宽度减半后，收音机整体大致同比例缩小，形状和部件位置关系不变；尺寸固定、只缩一个方向或部件散开不满足。', PJ, 'both')
ev('4.1.2+4.1.1+1.2', '能看到顶面、左侧面和正面', '收音机是立体长方体，正面朝向页面左前方：画面上同时看到顶面、正面和收音机自身的左侧面，左侧面在画面上位于正面的右边。平面图形、纯正视或看到另一侧面不满足。', J)
ev('4.1.1', '棱角分明，没有圆角', '机身棱角分明，没有圆角。', J)
ev('4.1.1', '宽度约为高度的 1.9 倍', '机身是扁长的，正面宽度接近高度的 2 倍；接近正方形或长条形不满足。', PJ, note='正面在画面上因转角变窄，按还原后的比例判。')
ev('4.1.1', '厚度约为高度的五分之二', '机身厚度不到高度的一半，但不是薄片。', J)
ev('4.1.2', '正面占画面的大部分，宽度约为左侧面的 5 倍', '画面上正面占大部分、左侧面窄；两面差不多宽，或左侧面窄到几乎看不见，都不满足。', PJ)
ev('4.1.2', '顶面只露出窄窄一条', '能看到顶面，但只露出窄窄一条；看不到顶面或顶面露出一大片不满足。', PJ)
ev('4.1.2', '几乎没有近大远小', '同方向的棱边大致平行，没有明显的近大远小。', J)
ev('4.1.3+4.1.1', '竖直的棱边在画面上保持竖直', '机身直立，竖直的棱边在画面上保持竖直，没有歪倒。', PJ)
ev('4.1.3', '正面的上下边缘略微下斜，约 8 度，左侧面的上下边缘略微上斜，约 12 度', '沿画面从左到右，正面上下边缘略微下斜，左侧面上下边缘略微上斜；方向相反、完全水平或斜得很陡不满足。', PJ, members=['正面边缘', '左侧面边缘'])

req('SR-05', '收音机的颜色', 'radio.color')
ev('4.2.1', '正面为米白色，最亮', '正面为米白色，是三个面里最亮的。', PJ, target='radio.front')
ev('4.2.1', '顶面为稍暗的米白色', '顶面为米白色，比正面稍暗，能区分开。差别较小，以像素采样为准。', PJ, target='radio.top')
ev('4.2.1', '左侧面为中灰色，最暗', '左侧面为中灰色，是三个面里最暗的。', PJ, target='radio.side')
ev('4.2.1', '每个面都是均匀的纯色', '三个面各自是均匀的纯色，没有明显渐变或纹理。', PJ, target='radio.faces', members=['正面', '顶面', '左侧面'])
ev('4.6.3+4.4.3+4.10.3+4.10.5', '近黑的深灰色', '以下部件都是近黑色或近黑的深灰色：扬声器小孔、侧面滑块、磁带正面外框、两个卷轴。只判已出现的部件。', PJ, 'tape', 'parts.dark',
   objs=['speaker.holes', 'slider.knob', 'tape.frame', 'tape.reels'], members=['扬声器小孔', '侧面滑块', '磁带外框', '卷轴'])
ev('4.7.4+4.9.2+4.10.3', '其余三个为米白色，与机身接近', '以下部件都是与机身接近的米白色：橙色按键以外的三个按键、仓门边框、磁带窗口。只判已出现的部件。', PJ, 'tape', 'parts.light',
   objs=['buttons.light', 'door.frame', 'tape.window'], members=['三个浅色按键', '仓门边框', '磁带窗口'])
ev('4.7.4+4.10.4', '最左边一个为橙色', '以下部件为橙色：以收音机自身为准最左边的按键（画面上看是最靠近扬声器孔阵的那个）、磁带窗口里的细带。只判已出现的部件。', PJ, 'tape', 'parts.orange',
   objs=['buttons.play', 'tape.line'], members=['最左边的按键', '磁带细带'])

req('SR-06', '顶面与左侧面的部件', 'radio.details')
ev('4.3.1+4.4.2+4.4.1', '前后居中处有一条贯穿左右的细接缝，颜色比顶面略深', '顶面和左侧面的前后居中处各有一条贯穿整个面的细接缝，颜色比所在面略深。', J, target='seams', objs=['seam.top', 'seam.side'], members=['顶面接缝', '左侧面接缝'],
   note='GT 的接缝在 1440 宽下很淡、有时断续；用户确认能看到，保留。')
ev('4.4.3+4.4.1', '位于接缝和正面之间、侧面的上部', '左侧面上部、靠正面的一半里有一个竖直的小滑块。', J, target='slider.knob', key='knob')
ev('4.4.3', '凸出于侧面', '滑块是凸出于侧面的小长方体，看得出厚度；平贴的色块不满足。', J, target='slider.knob', key='knob_3d')
ev('4.4.3', '高度约为机身高度的十二分之一', '滑块是个小滑块；高度超过机身高度的五分之一不满足。', PJ, target='slider.knob', key='knob_h')
ev('4.4.4+4.4.1', '从滑块下端竖直向下延伸', '有一条竖槽从滑块下端竖直向下延伸。', J, target='slider.track', key='track')
ev('4.4.4', '比滑块略窄', '竖槽比滑块略窄。', J, target='slider.track', key='track_w')
ev('4.4.4', '深灰色', '竖槽为深灰色，比侧面深。', PJ, target='slider.track', key='track_c')
ev('4.4.4', '露出的长度约为滑块高度的 3 倍', '竖槽露出的长度约为滑块高度的 3 倍；与滑块差不多长或贯穿整个侧面不满足。', PJ, target='slider.track', key='track_l')

req('SR-07', '正面布局', 'front', 'region')
ev('4.5.2+4.5.1', '扬声器孔阵在左半部分；按键和磁带仓在右半部分', '以收音机自身为准，扬声器孔阵在正面左半、按键和磁带仓在右半；即画面上看，孔阵在靠近左侧面的那一半，按键和磁带仓在另一半。左右对调不满足。', J)
ev('4.5.3', '从上到下依次为留白、磁带仓、留白、按键', '右半部分从上到下依次为留白、磁带仓、留白、按键。', PJ)
ev('4.5.3', '两处留白高度相同，约为磁带仓高度的一半', '磁带仓上方和下方的留白高度都约为磁带仓高度的一半。', PJ, members=['仓上方留白', '仓下方留白'])
ev('4.5.2', '左右两端对齐', '按键组与磁带仓的左右两端大致对齐。', PJ, members=['左端', '右端'])
ev('4.5.2', '与机身右边缘之间留有一条窄边', '按键组和磁带仓与机身右边缘（画面上正面的左边缘）之间留有一条窄边。', PJ, members=['按键组', '磁带仓'])

req('SR-08', '扬声器孔阵', 'speaker')
ev('4.6.2', '大小相同的小方孔横竖对齐、等距排列而成', '有一片由大小相同的小孔横竖对齐、等距排成的孔阵；错位、同心圆、条纹或随机散点不满足。', J, key='speaker')
ev('4.6.2', '小方孔', '孔是小方形；圆孔或长条不满足。', J)
ev('4.6.2', '共 9 列 8 行', '孔阵为 9 列 8 行。', PJ, note='程序从宽屏截图放大图数行列。行列数、方孔和等距共同决定整体接近正方形，不另设条件。')
ev('4.6.2', '孔与孔的间距和孔的边长相同', '孔的间距与孔的边长大致相同；孔几乎相连或非常稀疏不满足。', PJ)
ev('4.6.2', '高度约为机身高度的一半', '孔阵高度约为机身高度的一半。', PJ)
ev('4.6.1', '左右居中、上下大致居中，四周留有米白色边距', '孔阵在所在半边内左右、上下大致居中，四周留有边距。', PJ)

req('SR-09', '按键', 'buttons')
ev('4.7.1', '四个，横向排成一行', '正面有横向一行共四个按键。', PJ, key='buttons')
ev('4.7.1', '位于正面最下方，下端接近机身底边', '按键在正面最下方，下端接近机身底边。', PJ)
ev('4.7.2', '四个大小相同', '四个按键大小相同。', PJ, members=['四个按键'])
ev('4.7.2', '横向长方形，宽约为高的 1.6 倍', '按键是宽大于高的横向长方形；竖长、圆形或很扁的长条不满足。', PJ, members=['四个按键'], note='按键在画面上因转角变窄，按还原后的比例判。')
ev('4.7.2', '高度约为机身高度的八分之一', '按键高度约为机身高度的八分之一。', PJ, members=['四个按键'])
ev('4.7.3', '按键之间、按键与上方机身之间只有很细的灰色缝隙', '按键之间、按键与上方机身之间紧挨着，只有很细的灰色缝隙。', PJ, members=['按键之间的三处缝隙', '按键与上方机身的缝隙'])
ev('4.7.5', '四个按键齐平，都没有按下', '默认状态四个按键齐平，没有哪个陷入或凸出。', PJ, members=['四个按键'])

req('SR-10', '磁带仓与仓门', 'bay')
ev('4.8.1', '向内凹进', '磁带仓是正面上向机身内凹进的开口，看得出深度；画在表面的平面图形不满足。', J, key='bay')
ev('4.8.1', '横向长方形开口，宽度约为高度的 2 倍', '开口是横向长方形，宽约为高的 2 倍。', PJ, key='bay_ratio')
ev('4.8.1', '面积约为正面的五分之一', '开口面积约为正面的五分之一。', PJ, key='bay_area')
ev('4.8.3', '开口右侧的灰色内壁', '默认状态能看到开口右侧（画面上看是开口的左侧）的灰色内壁。', J, key='bay_wall')
ev('4.9.1+4.8.2', '四周为等宽的边框', '仓口前有一扇仓门，四周是等宽的边框。', J, 'tape', 'door', key='door')
ev('4.9.1', '与磁带仓开口大小相同', '仓门与磁带仓开口大小相同。', PJ, 'tape', 'door', key='door_size')
ev('4.9.2', '外缘有细的浅灰色轮廓', '仓门外缘有细的浅灰色轮廓，能与机身区分开。', J, 'tape', 'door', key='door_outline')
ev('4.9.2+4.9.1', '中间透明，能看到后面的磁带', '仓门中间是透明的长方形区域，能看到后面的磁带。', J, 'tape', 'door', key='door_clear')
ev('4.9.3', '下沿留在仓口下沿，上沿向外翻出', '默认状态仓门打开：下沿留在仓口下沿，上沿离开机身向外翻出。贴合仓口、向内倒、上沿固定下沿翻起或整块平移不满足。', PJ, target='door', key='door_open',
   note='上边框挡住窗口上部是打开的结果，不另设条件。方向由程序报告门板上下沿与仓口的偏移供 Judge 参考（case-228、230 中 Judge 误判过空间方向）。')
ev('4.9.3', '整扇门向前倾斜约 20 度', '打开的角度约为 20 度；几乎合上或翻到接近水平不满足。', PJ, target='door', key='door_angle')

req('SR-11', '磁带', 'tape')
ev('4.10.1+4.8.2', '竖直放在磁带仓内', '磁带仓内竖直放着一盒磁带。', J, 'tape', key='tape')
ev('4.10.1', '几乎占满仓口', '磁带几乎占满仓口；明显过小或超出仓口不满足。', J, 'tape')
ev('4.10.1', '正面比机身正面略微靠里', '磁带正面略低于机身正面，没有凸出。', J, 'tape', key='tape_recess')
ev('4.10.2', '仓门打开时能看到它的顶面和左侧面', '磁带有厚度：默认状态能看到它的顶面和左侧面（画面上看在磁带正面的右边）。', J, members=['磁带顶面', '磁带左侧面'], key='tape_3d')
ev('4.10.2', '颜色比正面的外框更深', '磁带的顶面和左侧面颜色比正面外框更深。', PJ, members=['磁带顶面', '磁带左侧面'], key='tape_dark')
ev('4.10.3', '边框，框内是一块米白色的横向长方形窗口', '磁带正面是一圈边框围着一块横向长方形窗口。', J, 'tape')
ev('4.10.4', '窗口下部居中的一条橙色横向细条', '窗口下部居中有一条横向细条。', J, 'tape', 'tape.line', key='line')
ev('4.10.4', '两端为圆头', '细条两端为圆头。', J, 'tape', 'tape.line', key='line_round')
ev('4.10.4', '长度约为窗口宽度的一半', '细条长度约为窗口宽度的一半。', PJ, 'tape', 'tape.line', key='line_len')
ev('4.10.5', '细带上方左右各一个，大小相同、高度相同的实心圆', '窗口内、细带上方左右各有一个实心圆卷轴，大小和高度相同。', J, 'tape', 'tape.reels', members=['左卷轴', '右卷轴'], key='reels')
ev('4.10.5', '直径约为窗口高度的一半', '卷轴直径约为窗口高度的一半。', PJ, 'tape', 'tape.reels', members=['左卷轴', '右卷轴'], key='reels_size')

# ================================================================ driven by interaction, grouped by owning object
req('DR-01', '页面静止', 'page', 'interaction', 'dynamic')
ev('M4.1', '没有自动播放或循环的动画', '默认与打开两种状态下，间隔 2 秒的截图相同，没有自动播放或循环的动画。切换瞬间的一次性过渡不算。', P, 'idle', members=['默认状态', '打开状态'])

req('DR-02', '喇叭图标的交互', 'icon', 'interaction', 'dynamic')
ev('M1.1', '图标放大到约 1.1 倍', '悬停喇叭图标时图标略微放大；不变、缩小或放大到 1.5 倍以上不满足。', P, 'hover')
ev('M1.1', '移开后还原', '指针移开后图标大小还原。按字面判：悬停时本就没有变化的，不在本条重复扣分。', P, 'hover')
ev('M2.1+M3.1', '点击喇叭图标或橙色按键', '点击喇叭图标能打开，再点（换样后的）图标能还原，并可反复切换。图标、仓门、按键任一有变化即算切换，变化是否正确由对应条件判。', P, 'toggle', key='click_icon')
ev('M2.2', '“×”换成三条由小到大的弧形声波', '打开后图标的“×”消失，喇叭口右侧变为三条由小到大的弧形声波。', J, 'playing', key='icon_on')
ev('M3.1', '图标、仓门和按键都恢复默认状态', '再次点击后图标换回初始的静音样式。按字面判：打开时本就没变的，不在本条重复扣分。', PJ, 'back')

req('DR-03', '收音机的交互', 'radio', 'interaction', 'dynamic')
ev('M1.2', '按键正面的橙色略微变深', '悬停橙色按键时，正面的橙色变深；变化很小，以前后像素为准，可测的变深即满足。', P, 'hover', 'buttons.play', key='btn_hover')
ev('M1.2', '移开后还原', '指针移开后橙色按键的颜色还原。按字面判：悬停时本就没有变化的，不在本条重复扣分。', P, 'hover', 'buttons.play', key='btn_leave')
ev('M2.1+M3.1', '点击喇叭图标或橙色按键', '点击橙色按键能打开，再点橙色按键能还原，并可反复切换。判法同点击喇叭图标。', P, 'toggle', 'buttons.play', key='click_btn')
ev('M2.3', '变为竖直，盖住仓口并与机身正面基本齐平', '打开后仓门合上：门板竖直，盖住仓口并与机身正面基本齐平；仍前倾、消失、陷到磁带后面或错位不满足。', PJ, 'playing', 'door', key='door_shut',
   note='由程序报告门板与仓口的偏移供 Judge。')
ev('M2.3', '透过透明部分能看到磁带的整个窗口、橙色细带和两个完整的卷轴', '仓门合上后，磁带窗口、橙色细带和两个卷轴都完整可见，没有被边框挡住。', J, 'playing', 'door', members=['磁带窗口', '橙色细带', '两个卷轴'], key='door_view')
ev('M2.4', '向机身内按下', '橙色按键陷入机身，明显低于其他三个按键；没有位移、向外凸出或只变色不满足。', PJ, 'playing', 'buttons.play', key='btn_in')
ev('M2.4', '下端比上端陷得更深，正面倾斜约 10 度', '按下的橙色按键是倾斜的，下端比上端陷得更深；整块平移或上端更深不满足。', J, 'playing', 'buttons.play', key='btn_tilt',
   note='按键很小，角度只看方向和有无倾斜。露出相邻按键侧面和地面阴影是按下的结果，不另设条件。')
ev('M2.4', '橙色变深', '按下后橙色按键的橙色比默认状态深。', P, 'playing', 'buttons.play', key='btn_dark')
ev('M2.4', '其他三个按键不动', '打开后其他三个按键的位置和颜色不变。', P, 'playing', 'buttons.light', members=['三个浅色按键'], key='btn_others')
ev('M3.1', '图标、仓门和按键都恢复默认状态', '再次点击后，仓门和橙色按键的外观都与初始默认状态相同。按字面判：打开时本就没变的，不在本条重复扣分。', PJ, 'back', objs=['door', 'buttons.play'], members=['仓门', '橙色按键'])

# ================================================================ sources in the final input.json
# evidence -> list of (paragraph, literal quote); INFER names the conditions (or the part of them) that are inferred.
AGAIN = ('M2', '再点一次图标或者橙色按键，全部恢复原样')
SRC = {
    'SR-01': [[('F1', '页面是暖黄色的纯色背景')], [('F1', '正中间摆着一台立体的卡带收音机，顶部居中有一个小小的喇叭图标，两者之间留出大片空白')],
              [('F1', '所有内容一屏放下，不出现滚动条')]],
    'SR-02': [[('F1', '顶部居中有一个小小的喇叭图标，两者之间留出大片空白')], [('F1', '顶部居中')], [('F1', '小小的喇叭图标')], [('F1', '图标大小不变')],
              [('F2', '用白色细线画成')], [('F2', '用白色细线画成')], [('F2', '一个小方块接着朝右张开的喇叭口')], [('F2', '右边打着一个小“×”，表示静音')]],
    'SR-03': [[('F4', '收音机在地上拖出一道黄褐色的影子，伸向页面右侧')], [('F4', '收音机在地上拖出一道黄褐色的影子')], [('F4', '越远越窄，最后收成一个尖角')],
              [('F4', '边缘清晰')], [('F4', '露出来的部分比半台收音机还长一点')], [('F4', '一道黄褐色的影子')], [('F4', '机身底边下面还压着一条更深的细影')]],
    'SR-04': [[('F1', '正中间摆着一台立体的卡带收音机')], [('F1', '收音机大约占页面宽度的四分之一')], [('F1', '跟着页面一起缩放')],
              [('F3', '它的正面朝着页面左前方，我们从略高一点的位置看过去'), ('F3', '看到的主要是正面，左侧面较窄，顶面只露出窄窄一条')], [('F3', '棱角分明')],
              [('F3', '宽差不多是高的两倍')], [('F3', '厚度不到高的一半')], [('F3', '看到的主要是正面，左侧面较窄')], [('F3', '顶面只露出窄窄一条')],
              [('F3', '几乎没有近大远小')], [('F3', '立在地上的扁长方体')], [('F3', '我们从略高一点的位置看过去')]],
    'SR-05': [[('F4', '机身是米白色的，正面最亮')], [('F4', '顶面稍暗')], [('F4', '背光的左侧面是中灰色')], [('F4', '每个面都是干净的纯色')],
              [('F7', '黑色小方孔'), ('F5', '黑色小滑块'), ('F10', '一圈深灰近黑的外框'), ('F10', '深灰近黑的圆形卷轴')],
              [('F8', '其余三个和机身同色'), ('F9', '米白色边框'), ('F10', '米白色的横向窗口')], [('F8', '最左边的是橙色'), ('F10', '一条橙色细条')]],
    'SR-06': [[('F5', '机身由前后两半外壳拼成，顶面和左侧面的正中间都能看到一条细细的拼缝')], [('F5', '左侧面靠前的上方有一个竖着的黑色小滑块')], [('F5', '凸出来一点')],
              [('F5', '黑色小滑块')], [('F5', '下面接着一条深灰色的滑槽')], [('F5', '滑槽比滑块细一点')], [('F5', '深灰色的滑槽')], [('F5', '露出的长度大约是滑块的三倍')]],
    'SR-07': [[('F6', '正面左半边是扬声器，右半边上面是磁带仓，下面是一排按键')], [('F6', '右半边上面是磁带仓，下面是一排按键')],
              [('F6', '磁带仓的上方和下方各空出大约半个仓的高度')], [('F6', '磁带仓和按键左右对齐')], [('F6', '离机身右边缘留一条窄边')]],
    'SR-08': [[('F7', '一片整齐的黑色小方孔')], [('F7', '小方孔')], [('F7', '九列八行')], [('F7', '孔和孔之间的空隙跟孔一样宽')], [('F7', '大约有机身的一半高')], [('F7', '在左半边居中')]],
    'SR-09': [[('F8', '按键有四个'), ('F8', '排成一行')], [('F8', '贴着机身底边')], [('F8', '一样大')], [('F8', '都是横着的长方形')], [('F8', '高度大约是机身的八分之一')],
              [('F8', '彼此之间、和上方机身之间都紧挨着，只留细细的灰色缝隙')], [('F8', '平时四个都是齐平的')]],
    'SR-10': [[('F9', '正面上凹进去的一个横向长方形')], [('F9', '宽是高的两倍左右')], [('F9', '大约占正面的五分之一')], [('F9', '正面上凹进去的一个横向长方形')],
              [('F9', '四周是一圈一样宽的米白色边框')], [('F9', '仓口有一扇同样大小的门')], [('F9', '外沿带一道浅灰色细线')], [('F9', '中间是透明的，能看到里面的磁带')],
              [('F9', '下沿不动，上沿向外翻开')], [('F9', '大约倾斜 20 度')]],
    'SR-11': [[('F10', '仓里竖着放了一盒磁带')], [('F10', '几乎把仓填满')], [('M2', '磁带仓的门合上，和机身正面齐平')], [('F9', '上沿向外翻开')], [('F4', '光从页面左侧照过来')],
              [('F10', '磁带正面是一圈深灰近黑的外框，中间是米白色的横向窗口')], [('F10', '卷轴下方居中有一条橙色细条')], [('F10', '两头是圆的')], [('F10', '大约有半个窗口长')],
              [('F10', '窗口里左右各有一个深灰近黑的圆形卷轴')], [('F10', '直径大约是窗口高度的一半')]],
    'DR-01': [[('M3', '除了这些变化，画面一直是静止的')]],
    'DR-02': [[('M1', '鼠标放到喇叭图标上，图标稍微变大一点')], [('M1', '鼠标移开就恢复原样')], [('M2', '点击喇叭图标或者橙色按键，收音机切换到播放的样子'), AGAIN],
              [('M2', '图标上的“×”换成三道由小到大的声波')], [AGAIN]],
    'DR-03': [[('M1', '放到橙色按键上，按键的橙色稍微变深一点')], [('M1', '鼠标移开就恢复原样')], [('M2', '点击喇叭图标或者橙色按键，收音机切换到播放的样子'), AGAIN],
              [('M2', '磁带仓的门合上，和机身正面齐平')], [('M2', '透过门正好能看到磁带的整个窗口')], [('M2', '橙色按键按进机身里')], [('M2', '下沿陷得比上沿更深')],
              [('M2', '颜色也更深')], [('M3', '除了这些变化，画面一直是静止的')], [AGAIN]],
}
INFER = {
    'SR-01.C2': '页面内容已逐一列出，页面级的标题、说明和其他控件不在其中',
    'SR-03.C2': '收音机立在地上，影子从机身底部开始',
    'SR-04.C11': '立着的长方体几乎没有近大远小时，竖棱在画面上竖直',
    'SR-04.C12': '朝向、略高的视线和各面露出多少定下后，边缘的倾斜方向随之确定',
    'SR-06.C1': '部分推断：两半外壳的拼缝贯穿到底；能看见就比面的颜色深',
    'SR-08.C6': '部分推断：孔阵只有半个机身高又居中，四周有边距',
    'SR-10.C4': '从左前方斜看凹槽，看到的是右侧内壁；与左侧面朝向相同，同为灰色',
    'SR-11.C3': '门合上后与机身齐平，磁带在门后，不会凸出',
    'SR-11.C4': '磁带有厚度，门开着时能看到与机身相同的两个面',
    'SR-11.C5': '与机身受同一束光，顶面和左侧面比正面暗',
    'SR-11.C10': '部分推断：两个直径都是窗口高度的一半，左右成对，大小和高度相同',
    'DR-03.C9': '没有列出的部分都不变',
}
for r in R:
    assert len(SRC[r['id']]) == len(r['mandatory_evidence']), r['id']
    r['source_fields'] = []
    for e, cites in zip(r['mandatory_evidence'], SRC[r['id']]):
        eid = f"{r['id']}.{e['id']}"
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['input_full_refs'] = e['source_refs']
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = '推断：由“' + e['source_quote'] + '”推出，' + INFER[eid] if eid in INFER else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]
assert set(INFER) <= {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used]
assert not missing, f'input_full items without a rule: {missing}'

STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'wide', 'downstream': down, 'when': when}


def K(*keys):
    return [KEYS[k] for k in keys]


def rest(rid, key):
    return ids(rid, KEYS[key])


prerequisites = [
    pre(KEYS['icon'], rest('SR-02', 'icon') + ids('DR-02'), '确认没有喇叭图标；只是位置不对时照常判'),
    pre(KEYS['shadow'], K('shadow_touch', 'shadow_shape', 'shadow_edge', 'shadow_len', 'shadow_color'), '确认没有任何投影；只是方向不对时照常判'),
    pre(KEYS['knob'], K('knob_3d', 'knob_h'), '确认没有滑块'),
    pre(KEYS['track'], K('track_w', 'track_c', 'track_l'), '确认没有竖槽'),
    pre(KEYS['speaker'], rest('SR-08', 'speaker'), '确认没有任何孔阵；只是排列不对时照常判'),
    pre(KEYS['buttons'], rest('SR-09', 'buttons') + K('btn_hover', 'btn_leave', 'click_btn', 'btn_in', 'btn_tilt', 'btn_dark', 'btn_others'),
        '确认没有按键；只有橙色按键缺失才阻断橙色按键相关条件'),
    pre(KEYS['bay'], K('bay_ratio', 'bay_area', 'bay_wall', 'tape_recess'), '确认没有磁带仓；只是没有深度时仅阻断内壁和磁带靠里两条'),
    pre(KEYS['door'], K('door_size', 'door_outline', 'door_clear', 'door_open', 'door_angle', 'door_shut', 'door_view'), '确认没有仓门'),
    pre(KEYS['door_open'], K('door_angle'), '确认默认状态仓门没有打开'),
    pre(KEYS['tape'], rest('SR-11', 'tape') + K('door_clear', 'door_view'), '确认没有磁带'),
    pre(KEYS['line'], K('line_round', 'line_len'), '确认没有细条'),
    pre(KEYS['reels'], K('reels_size'), '确认没有卷轴'),
    pre(KEYS['click_icon'], K('icon_on', 'door_shut', 'door_view', 'btn_in', 'btn_tilt', 'btn_dark'),
        '仅当点击喇叭图标与点击橙色按键都确认无法打开；有一个入口可用就经它采证'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面与背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '喇叭图标', 'cap': 0.5, 'requirements': ['SR-02', 'DR-02']},
    {'id': 'M3', 'name': '投影', 'cap': 2, 'requirements': ['SR-03']},
    {'id': 'M4', 'name': '收音机', 'cap': 7, 'requirements': ['SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'DR-03']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-231',
    'tier': 'T3',
    'rule_status': 'USER_CONFIRMED_FROZEN',
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效）。'},
    'freeze': {'date': '2026-12-22', 'by': 'user', 'record': '用户逐条答复第四步一致性检查，并指示“按照我的回复进行修改，然后开始进行完整的自动化流程”。冻结早于任何模型输出生成。',
               'changes': ['SR-01.C2 放宽：只判页面级多余内容', 'SR-03.C5、SR-04.C7、SR-04.C12、SR-06.C4、SR-09.C4、DR-02.C1 去掉最终 input 没有写的数值', '接缝条件和 input 保持不变']},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。',
        'gt': 'ground_truth.html（2026-12-21 已删除音频）是最初提取 input_full.json 的来源；规则冻结后只用于绑定与自测。',
        'model_outputs': 'No model output exists or was read when drafting these rules.',
    },
    'render_baseline': {
        'status': 'FROZEN',
        'viewports': {'wide': {'width': 1440, 'height': 900}, 'narrow': {'width': 720, 'height': 900},
                      'note': '半宽视口只用于等比缩放和一屏显示；其余在宽屏核对。'},
        'resources': 'JS 开启。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '收音机及其部件的左右以收音机自身为准（正面朝前，它的左手边为左）；检查文字同时注明画面上的位置。喇叭图标和投影按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；看得出接近即满足。',
        'program_first': '颜色、几何、像素对比、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'detail_crops': '部件较小，给 Judge 附机身区域的放大裁图（由 1 倍截图放大，GT 在高分辨率下顶面有绘制伪影）。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停/点击采证。'},
    'granularity_policy': {
        'parallel': '同一检查模板作用在并列对象、视口或状态上的条件合为一条，只判一次、定一档；成员见各条 members。部件颜色按近黑、米白、橙色三组合并；缺失的部件由其存在条件判，颜色条只判已出现的部件，某组部件全部缺失时该条判 FAIL。',
        'facts': '能独立失败的事实各写一条：有无与位置、形状、比例、大小、颜色、状态分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件（孔阵整体接近正方形、上边框挡住窗口上部、按下后露出相邻侧面和阴影）。',
        'entries': '两个点击入口各一条；打开和还原的结果经任一可用入口采证，不按入口重复。',
    },
    'score_modules': {
        'status': '用户 2026-12-21 按 input 1.2 的组成部分指定划分与上限；在任何模型输出生成前设定。悬停和点击条件按所属对象归入模块。',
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
            '机身厚度 / 画面上两面宽度比': '机身实际厚度与转角是两件事。',
            '默认打开 / 点击后合上': '仓门的两个状态分别判。',
            '悬停变深 / 按下变深': '两个状态；按下采证时指针已移开。',
            '多余元素': '只由 SR-01.C2 判；缺少部件由该部件的存在条件判。',
            '部件颜色': '只由 SR-05 的三条颜色组判，部件自身条件不看颜色。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'Claude implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'every input_full item is covered by at least one rule', 'module and dependency IDs resolve'],
                     'not_performed': ['independent review', 'pipeline GT self-test']},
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
lines.append('\n## 合并清单\n\n| 条件 | 合并的对象 | 共同检查 |\n|---|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} | {e['check'].replace(MERGE, '')} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
rv.write_text(rv.read_text(encoding='utf-8').split(MARK)[0] + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
by = {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}
print('merged', sum('members' in e for e in EV.values()))
print('requirements', len(R), 'evidence', n_s, '+', n_d, '=', n_s + n_d, by, 'items', len(ITEMS))
for m in MODULES:
    print(m['id'], m['cap'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
