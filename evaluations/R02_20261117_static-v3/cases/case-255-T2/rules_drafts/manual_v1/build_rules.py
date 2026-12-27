"""Build eval_rules.json and the listing part of review.md for case-255 (case-construction, after step 4).
Conditions were derived from input_full.json (ev() refs, kept as input_full_refs); the sources written to eval_rules.json are
the paragraphs of the final input.json from final_sources.py (F1-F14 functional, M1-M3 motion), literal or marked as inferred.
Run from the repo root: python cases/case-255-T2/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from final_sources import FS, paragraphs

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'2.6', '2.7', '3.3', '4.1', '4.5', '4.6', '5.1', '5.2', '5.3', '5.4', '5.5'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应区域的 3 倍放大截图。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 500×800 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'short': (f'矮屏 1280×640 默认状态，与{W}对比。', 'default', ['wide', 'short']),
    'all': (f'{W}、1920×1080、矮屏 1280×640 与窄屏 500×800 四个视口的默认状态，并用真实的鼠标滚轮和键盘 End 键尝试滚动（不用脚本滚动）。', 'default', ['wide', 'xwide', 'short', 'narrow']),
    'hover': (f'{W}；指针移到“Open”按钮上采证，再移到页面空白处采证，与默认状态对比。', 'hover_then_leave', ['wide']),
    'press': (f'{W}；在“Open”按钮上按住鼠标约 0.3 秒时采证，松开并移到空白处后再采证，与默认状态对比。', 'mouse_down_up', ['wide']),
    'click': (f'{W}；点击“Open”按钮，指针移到空白处，等待 1.5 秒后采证，与默认状态对比。', 'click_open', ['wide']),
    'ctrl': (f'{W}；依次把三个滑块各拖动约四分之一滑槽的距离、点击复选框两次，每步之后指针移到空白处采证，与操作前对比。', 'operate_controls', ['wide']),
    'type': (f'{W}；分别点击两个输入框并输入 hello，采证。', 'type_text', ['wide']),
    'more': (f'{W}；点击“See 5 More Posts”，指针移到空白处，等待 1.5 秒后采证，与默认状态对比。', 'click_more', ['wide']),
    'drag': (f'{W}；在信息流右侧的空白处按住鼠标拖动约 300 像素，按住时与松开后各采证，与默认状态对比。', 'drag_page', ['wide']),
    'idle': (f'{W}；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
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


def verbatim(ref, who, what, text, vp='wide', members=None):
    ev(ref, f'{what}“{text}”', f'{who}的{what}逐字为“{text}”；缺失、错字或改写不满足。', P, vp, members)


# ================================================================ M1 page
req('SR-01', '页面整体：背景、分栏、大小与滚动', 'page', 'region')
ev('1.1', '均匀的浅灰色', '整页背景为均匀的浅灰色；白色、深色、其他色系或明显渐变不满足。', PJ)
ev('1.2+2.1', '没有其他内容', '页面上没有明显多出来的内容，如额外的标题、说明、导航或第三栏。控件和卡片上的小装饰不影响本条。', PJ)
ev('1.2', '页面左侧的设置栏和页面右侧的信息流', '设置栏在页面左侧，信息流在页面右侧；左右对调或上下排列不满足。', PJ)
ev('1.2+1.3', '中间用一条竖直的分隔线隔开', '设置栏和信息流之间有一条竖直的分隔线。', PJ, key='divider')
ev('1.3', '从页面顶端贯穿到底端', '分隔线从页面顶端一直到底端；只有一段不满足。', PJ)
ev('1.3', '灰色细线', '分隔线是灰色细线；粗条、黑色或彩色不满足。', PJ, 'zoom')
ev('1.4', '设置栏贴着页面左边缘', '设置栏贴着页面左边缘；作为浮动卡片离开左边缘不满足。', PJ)
ev('1.4', '约占页面宽度的四分之一', '设置栏宽度（页面左边缘到分隔线）约为页面宽度的四分之一。', PJ)
ev('1.4', '约为设置栏的 1.5 倍', '信息流卡片的宽度约为设置栏的 1.5 倍；与设置栏差不多宽或撑满右侧区域不满足。', PJ)
ev('1.4', '在分隔线右侧的区域内水平居中', '信息流在分隔线右侧的区域内水平居中。', PJ)
ev('1.4', '页面更宽时，两者大小不变', '1920×1080 下设置栏和信息流的宽度与 1280×900 下相同，多出的宽度成为信息流两侧的空白。', P, 'xwide', ['设置栏', '信息流'])
ev('1.5', '两者保持左右并排', '窄屏下设置栏和信息流仍然左右并排；改成上下排列、隐藏一栏或互相遮挡不满足。', PJ, 'narrow')
ev('1.5', '一起等比缩小', '窄屏下设置栏和信息流一起等比缩小，内容的比例和换行与宽屏一致；尺寸不变被裁、只压窄宽度不满足。', PJ, 'narrow')
ev('1.6', '不出现滚动条', '四个视口下页面都没有滚动条，也不能滚动。', P, 'all', ['1280×900', '1920×1080', '1280×640', '500×800'])
ev('1.6', '信息流底部超出的部分被切掉', '矮屏下信息流大小和排布不变，超出页面底边的部分被切掉；为塞进一屏而缩小或压缩内容不满足。', PJ, 'short')
ev('1.7', '全部文字为无衬线字体', '设置栏和信息流的文字都是无衬线字体。', P, members=['设置栏文字', '信息流文字'])

req('DR-01', '页面静止', 'page', 'interaction', 'dynamic')
ev('M3.1', '没有自动播放或循环的动画', '页面加载后间隔 2 秒的截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M3.1', '拖动页面不会旋转画面', '拖动页面时和松开后画面都不变，折叠区不旋转、不移动。拖动造成的文字选中高亮不算。', P, 'drag')

# ================================================================ M2 settings panel
req('SR-02', '设置栏的排列与文字', 'settings', 'region')
ev('2.1', '从上到下依次为大标题、“Open”按钮、小标题、三组滑杆、一个复选框、一行提示文字', '设置栏从上到下依次为大标题、“Open”按钮、小标题、三组滑杆、复选框、提示文字；顺序不同不满足。缺少某一项由该项自己的条件判。', PJ)
ev('2.1', '全部左对齐', '设置栏的各部分左边缘大致对齐；居中排列不满足。', PJ, members=['大标题', '按钮', '小标题', '滑杆', '复选框文字', '提示文字'])
ev('2.2', '“Paperfold CSS”', '大标题逐字为“Paperfold CSS”；缺失、错字或改写不满足。', P, key='h1')
ev('2.3', '“Settings”', '小标题逐字为“Settings”；缺失、错字或改写不满足。', P, key='h2')
ev('2.2+2.3', '黑色', '大标题和小标题都是黑色。', P, members=['大标题', '小标题'])
ev('2.2+2.3', '粗体', '大标题和小标题都是粗体。', P, members=['大标题', '小标题'])
ev('2.2', '是全页最大的文字', '大标题的字号是全页最大的。', P)
ev('2.3', '字号约为大标题的一半', '小标题的字号约为大标题的一半；与大标题差不多大不满足。', P)
ev('2.4', '“Hint: drag to see the effect in 3D space”', '提示文字逐字为“Hint: drag to see the effect in 3D space”；缺失、错字或改写不满足。', P, key='hint')
ev('2.4', '浅灰色', '提示文字为浅灰色，比滑杆标签更浅。', P)
ev('2.4', '小字', '提示文字是小字，明显比两个标题小；和标题差不多大不满足。', P)
ev('2.4', '一行', '提示文字排成一行，没有换行。', P)

req('SR-03', '复选框', 'settings.checkbox')
ev('2.5', '“Show Helpers”', '复选框的文字逐字为“Show Helpers”；缺失、错字或改写不满足。', P)
ev('2.5', '右边紧跟一个小的方形复选框', '“Show Helpers”右边紧跟一个小的方形复选框；没有复选框、放在文字左边或做成滑动开关不满足。', PJ, key='checkbox')
ev('2.5', '默认未勾选', '复选框默认未勾选。', P)

req('SR-04', '“Open”按钮', 'settings.open')
ev('2.6.3+2.6.1+2.1', '白色小字“Open”', '大标题下方有一个按钮，文字逐字为“Open”；没有按钮、文字不同不满足。', PJ, key='open')
ev('2.6.1', '宽度略小于设置栏的三分之一', '按钮宽度略小于设置栏的三分之一；撑满设置栏或只比文字宽一点不满足。', PJ)
ev('2.6.1', '高约为宽的五分之二', '按钮高度约为宽度的五分之二；扁长条或接近正方形不满足。', PJ)
ev('2.6.2', '四角为很小的圆角', '按钮四角为很小的圆角；直角、大圆角或胶囊形不满足。', PJ, 'zoom')
ev('2.6.3', '均匀的紫红色', '按钮底色为均匀的紫红色；其他颜色或明显渐变不满足。', PJ)
ev('2.6.3', '四周有细的深紫红色边框', '按钮四周有一圈比底色更深的细边框。', PJ, 'zoom')
ev('2.6.3', '白色小字', '按钮文字为白色。', P)
ev('2.6.3', '在按钮中居中', '按钮文字在按钮中水平、竖直居中。', P)
ev('2.6.4', '柔和的浅灰色阴影', '按钮下方和四周有一圈柔和的浅灰色阴影，像微微凸起；没有阴影或阴影浓黑不满足。', J, 'zoom', key='open_shadow')

SL = ['Time', 'Height Limit', '3D Perspective']
req('SR-05', '三组滑杆', 'settings.sliders')
ev('2.7.1+2.1', '每组上面一行是文字标签，标签右边紧跟当前数值；下面是滑杆', '小标题下方有三组滑杆，每组上面一行是标签和数值，下面是滑杆；数量不对或标签与滑杆同一行不满足。', PJ, key='sliders')
ev('2.7.1', '上下等距排列', '三组滑杆上下排列，间距相同。', P)
ev('2.7.1', '“Time”', '从上往下第一组的标签逐字为“Time”。', P)
ev('2.7.1', '“Height Limit”', '从上往下第二组的标签逐字为“Height Limit”。', P)
ev('2.7.1', '“3D Perspective”', '从上往下第三组的标签逐字为“3D Perspective”。', P)
ev('2.7.1', '“60”', '第一组的数值默认显示为 60。', P)
ev('2.7.1', '“200”', '第二组的数值默认显示为 200。', P)
ev('2.7.1', '“1000”', '第三组的数值默认显示为 1000。', P)
ev('2.7.1', '标签右边紧跟当前数值', '每个数值紧跟在自己标签的右边；放到最右端或滑杆旁边不满足。', PJ, members=SL)
ev('2.7.1+2.5', '标签为灰色', '三个滑杆标签和“Show Helpers”都是灰色；黑色或彩色不满足。', P, members=SL + ['Show Helpers'])
ev('2.7.1', '数值为更小', '数值的字号比标签小。', P, members=SL)
ev('2.7.1', '更浅的灰色', '数值为比标签更浅的灰色。', P, members=SL)
ev('2.7.2', '几乎占满设置栏的宽度', '三条滑槽一样大，长度几乎占满设置栏的宽度；明显更短不满足。', PJ, members=SL)
ev('2.7.2', '高约为宽的八分之一', '滑槽是有明显高度的横条，高约为宽的八分之一；细线状的滑轨不满足。', PJ, members=SL)
ev('2.7.2', '四角为小圆角', '滑槽四角为小圆角；直角或两端半圆的胶囊形不满足。', PJ, 'zoom', SL)
ev('2.7.2', '灰色细边框', '滑槽有灰色细边框。', PJ, 'zoom', SL)
ev('2.7.2', '内部从上到下由略深的浅灰过渡到浅灰', '滑槽内部是灰色渐变，上端比下端略深；反向、纯色或填充彩色进度不满足。', PJ, 'zoom', SL)
ev('2.7.2', '上沿内侧有阴影，像凹进页面的槽', '滑槽上沿内侧有阴影，看起来凹进页面。', J, 'zoom', SL)
ev('2.7.3', '接近正方形，高度比滑槽略矮', '每条滑槽里有一个接近正方形的滑块，高度比滑槽略矮；圆形、细条或高出滑槽不满足。', PJ, 'zoom', SL, key='thumbs')
ev('2.7.3', '浅灰色', '滑块为浅灰色；彩色、深色不满足。', PJ, 'zoom', SL)
ev('2.7.3', '有灰色细边框', '滑块有灰色细边框。', PJ, 'zoom', SL)
ev('2.7.3', '下沿有很细的阴影，像凸起的方块', '滑块下沿有很细的阴影，看起来凸起。', J, 'zoom', SL)
ev('2.7.4', '“Time”在滑槽约五分之三处', '“Time”的滑块中心在滑槽从左起约五分之三处。', P)
ev('2.7.4', '“Height Limit”在正中略偏左', '“Height Limit”的滑块中心在滑槽正中略偏左。', P)
ev('2.7.4', '“3D Perspective”在约五分之一处', '“3D Perspective”的滑块中心在滑槽从左起约五分之一处。', P)

req('DR-02', '设置栏控件的交互', 'settings', 'interaction', 'dynamic')
ev('M1.1', '底色由均匀的紫红色变为上亮下暗的紫红色渐变，上端比默认更亮', '悬停“Open”按钮时，底色变为上亮下暗的紫红色渐变，上端比默认更亮；没有变化或整体变暗不满足。', PJ, 'hover', key='hover')
ev('M1.1', '移开后还原', '指针移开后按钮还原。按字面判：悬停时本就没有变化的，不在本条重复扣分。', P, 'hover')
ev('M1.2', '按钮略微下移', '按住“Open”时按钮略微下移；不动或移动很大不满足。', P, 'press')
ev('M1.2', '底色变为上深下浅的紫红色渐变，上端为深紫色', '按住时底色变为上深下浅的紫红色渐变，上端为深紫色。', PJ, 'press')
ev('M1.2', '四周的阴影消失', '按住时按钮四周的阴影消失。默认状态本就没有阴影的，按依赖处理。', PJ, 'press', key='press_shadow')
ev('M1.2', '松开鼠标并移开后还原', '松开并移开后按钮还原。按字面判：按住时本就没有变化的，不在本条重复扣分。', P, 'press')
ev('M1.3+M3.1', '折叠区不展开也不收起', '点击“Open”后折叠区保持原样，不展开也不收起。', P, 'click')
ev('M1.3', '按钮文字不变', '点击后按钮文字仍为“Open”。', P, 'click')
ev('M2.1', '滑块可以左右拖动，松开后停在新位置', '每个滑块都能沿滑槽左右拖动，松开后停在新位置。', P, 'ctrl', SL, key='drag')
ev('M2.1', '复选框可以勾选和取消', '点击复选框能勾选，再点能取消。', P, 'ctrl', key='toggle')
ev('M2.2', '不改变滑杆标签旁的数值', '拖动滑块后，标签旁的数值仍为原来的 60、200、1000。', P, 'ctrl', SL)
ev('M2.2+M3.1', '也不改变信息流的画面', '拖动滑块、勾选复选框后，信息流的画面不变，折叠区一直停在原来的状态。', P, 'ctrl', ['拖动三个滑块', '勾选复选框'])

# ================================================================ M3 flat part of the feed
FLAT = ['第一条主帖', 'Gero 的评论', 'Betty 的评论', '第二条主帖']
req('SR-06', '信息流标题与卡片', 'feed', 'region')
ev('3.2+3.1', '“Buddycloud”', '卡片上方有标题，逐字为“Buddycloud”；缺失、错字或改写不满足。', P, key='feed_title')
ev('3.2', '在卡片上方水平居中', '标题相对卡片水平居中。', P)
ev('3.2', '灰色', '标题为灰色，明显比大标题浅；黑色或彩色不满足。', P)
ev('3.2', '粗体', '标题为粗体。', P)
ev('3.2', '字号约为大标题的五分之三', '标题字号约为大标题的五分之三；与大标题一样大或和正文一样小不满足。', P)
ev('3.3.2+3.1', '白色', '信息流的内容放在一张竖长的白色卡片上；没有卡片底色、与页面背景混在一起不满足。', PJ, key='card')
ev('3.3.2', '四周有浅灰色细边框', '卡片四周有浅灰色细边框。', PJ, 'zoom')
ev('3.3.2', '四角为小圆角', '卡片四角为小圆角；直角或大圆角不满足。', PJ, 'zoom')
ev('3.3.1+1.4', '上沿约在页面高度的十分之一处', '卡片上沿约在页面高度的十分之一处；紧贴页面顶边或在页面里竖直居中不满足。', PJ)
ev('3.3.1', '高约为宽的 1.25 倍', '卡片高约为宽的 1.25 倍；接近正方形，或明显又细又长不满足。', PJ)
ev('3.3.3', '两条帖子，上下相接，中间用一条贯穿卡片宽度的浅灰色细线隔开', '一张卡片里有上下相接的两条帖子；拆成两张分开的卡片或只有一条不满足。', PJ, key='posts')
ev('3.3.3', '中间用一条贯穿卡片宽度的浅灰色细线隔开', '两条帖子之间有一条贯穿卡片宽度的浅灰色细线；没有线或线只有一段不满足。', PJ, 'zoom')
ev('3.3.4', '从上到下依次为：主帖、折叠区、折叠条、两条评论、评论输入框', '第一条帖子从上到下依次为主帖、折叠区、折叠条、两条评论、输入框；顺序不同不满足。缺少某一项由该项自己的条件判。', PJ)
ev('3.3.5', '从上到下依次为：主帖、评论输入框', '第二条帖子只有主帖和下方的输入框，没有评论和折叠区。', PJ)
ev('4.3', '折叠条下方的两条评论，从上到下', '折叠条下方先是“Gero”的评论，再是“Betty”的评论；对调不满足。', P)

req('SR-07', '主帖与评论的样式', 'feed.entries')
ev('4.1.1', '左边是头像', '每条内容左边是头像，名字、地点和正文在头像右边。', PJ, members=FLAT, key='avatars')
ev('4.1.1', '第一行为黑色粗体的名字', '名字在头像右边的第一行；放到头像下方或正文之后不满足。', PJ, members=FLAT)
ev('4.1.1', '黑色粗体的名字', '名字为黑色。', P, members=FLAT)
ev('4.1.1', '粗体的名字', '名字为粗体。', P, members=FLAT)
ev('4.1.1', '名字后面紧跟浅灰色、更小的地点', '地点与名字同一行，紧跟在名字后面。', PJ, members=FLAT)
ev('4.1.1', '浅灰色、更小的地点', '地点为浅灰色。', P, members=FLAT)
ev('4.1.1', '更小的地点', '地点的字号比名字小。', P, members=FLAT)
ev('4.1.1', '同一行的最右端是浅灰色的时间', '时间与名字同一行，在最右端；放在名字旁边或正文下方不满足。', PJ, members=FLAT)
ev('4.1.1', '浅灰色的时间', '时间为浅灰色。', P, members=FLAT)
ev('4.1.1', '下面是黑色的正文', '正文在名字那一行的下面。', PJ, members=FLAT)
ev('4.1.1', '黑色的正文', '正文为黑色。', P, members=FLAT)
ev('4.1.2', '名字和正文左边缘全部对齐', '主帖和评论的名字、正文左边缘在同一条竖线上；评论的文字整体缩进不满足。', P, members=FLAT)
ev('4.1.2', '时间的右边缘也全部对齐', '各条时间的右边缘在同一条竖线上。', P, members=FLAT)
ev('4.1.3', '正方形，四角为很小的圆角', '头像为正方形；圆形不满足。', PJ, members=FLAT)
ev('4.1.3', '四角为很小的圆角', '头像四角为很小的圆角；直角或大圆角不满足。圆形头像已由上一条判，不在本条重复扣分。', PJ, 'zoom', FLAT)
ev('4.1.3', '主帖的头像边长约为卡片宽度的十分之一', '主帖头像的边长约为卡片宽度的十分之一。', PJ, members=['第一条主帖', '第二条主帖'])
ev('4.1.3', '约为主帖头像的五分之四', '评论头像略小，约为主帖头像的五分之四；一样大，或小很多不满足。', PJ, members=['Gero', 'Betty'])
ev('4.1.3', '左边缘比主帖头像向右缩进一点', '评论头像的左边缘比主帖头像靠右一点。', P, members=['Gero', 'Betty'])
ev('4.1.4', '相邻评论之间没有分隔线', '“Gero”和“Betty”两条评论之间没有分隔线。', J)
ev('4.7+4.1.3', '每人一张人物照片', '头像是真实的人物照片，内容不限；字母、图标、色块、卡通插画或加载不出来的图片不满足。因评测环境网络失败的记 UNRESOLVED。', J, 'zoom', FLAT)
ev('4.7', '用同一张照片', '三处“Vera”（两条主帖和折叠区最下面一条）用同一张照片。', J, 'zoom', target='avatars.vera')

req('SR-08', '主帖与评论的文字', 'feed.texts')
V2 = ['第一条主帖', '第二条主帖']
verbatim('4.2+4.4', '两条主帖', '名字', 'Vera', members=V2)
verbatim('4.3.1', '折叠条下方第一条评论', '名字', 'Gero')
verbatim('4.3.2', '折叠条下方第二条评论', '名字', 'Betty')
verbatim('4.2', '第一条主帖', '地点', 'from Campus Library')
verbatim('4.3.1', '“Gero”评论', '地点', 'from Regensburg')
verbatim('4.3.2', '“Betty”评论', '地点', 'from Deggendorf')
verbatim('4.4', '第二条主帖', '地点', 'from Home')
verbatim('4.2+4.3.1+4.3.2', '第一条主帖和两条评论', '时间', '3 days', members=FLAT[:3])
verbatim('4.4', '第二条主帖', '时间', '5 days')
B = lambda ref: re.search(r'正文“(.+)”$', ITEMS[ref][1])[1]
verbatim('4.2', '第一条主帖', '正文', B('4.2'))
verbatim('4.3.1', '“Gero”评论', '正文', B('4.3.1'))
verbatim('4.3.2', '“Betty”评论', '正文', B('4.3.2'))
verbatim('4.4', '第二条主帖', '正文', B('4.4'))

IN2 = ['第一条帖子的输入框', '第二条帖子的输入框']
req('SR-09', '评论输入框', 'feed.inputs')
ev('4.5.1', '分别在两条帖子的最下方', '两条帖子的最下方各有一个输入框。', PJ, members=IN2, key='inputs')
ev('4.5.1', '左边缘与正文对齐', '输入框左边缘与正文左边缘对齐。', P, members=IN2)
ev('4.5.1', '右边缘与时间对齐', '输入框右边缘与时间的右边缘对齐。', P, members=IN2)
ev('4.5.1', '左侧没有头像', '输入框左侧没有头像。', PJ, members=IN2)
ev('4.5.2', '单行高的横向长方形', '输入框是单行高的横向长方形；多行高的文本区不满足。', PJ, members=IN2)
ev('4.5.2', '直角', '输入框四角为直角；圆角或胶囊形不满足。', PJ, 'zoom', IN2)
ev('4.5.2', '白色底', '输入框为白色底。', P, members=IN2)
ev('4.5.2', '浅灰色细边框', '输入框有浅灰色细边框。', PJ, 'zoom', IN2)
ev('4.5.2', '“post a comment...”', '占位文字逐字为“post a comment...”；缺失、错字或改写不满足。', P, members=IN2)
ev('4.5.2', '框内左侧是灰色占位文字', '占位文字在框内左侧；居中不满足。', P, members=IN2)
ev('4.5.2', '灰色占位文字', '占位文字为灰色。', P, members=IN2)

req('SR-10', '折叠条', 'feed.more')
ev('4.6.1', '在折叠区和“Gero”的评论之间', '折叠区和“Gero”的评论之间有一条横向的折叠条。', PJ, key='more')
ev('4.6.1', '与卡片同宽', '折叠条与卡片同宽。', PJ)
ev('4.6.1', '高度约为卡片宽度的二十分之一', '折叠条是一条窄条，高度约为卡片宽度的二十分之一。', PJ)
ev('4.6.2', '四条等高的横向窄条上下叠成', '折叠条由四条等高的横向窄条上下叠成；没有分层或条数不同不满足。', PJ, 'zoom', key='more_layers')
ev('4.6.2', '窄条之间是灰色细线', '窄条之间用灰色细线分开。', J, 'zoom')
ev('4.6.2', '每条从上到下由白色过渡到很浅的灰色', '每条窄条从上到下由白色过渡到很浅的灰色。', PJ, 'zoom')
ev('4.6.3', '折叠条正中有一块白色小标签', '折叠条正中有一块白色的小标签。', PJ, key='more_label')
ev('4.6.3', '宽约为卡片的五分之一', '标签宽约为卡片的五分之一。', PJ)
ev('4.6.3', '上方两角为很小的圆角', '标签上方两角为很小的圆角。', J, 'zoom')
ev('4.6.3', '下端与折叠条下沿齐平', '标签下端与折叠条下沿齐平；悬在条中间或伸到条外不满足。', PJ, 'zoom')
ev('4.6.3', '“See 5 More Posts”', '标签文字逐字为“See 5 More Posts”；缺失、错字或改写不满足。', P)
ev('4.6.3', '灰色小字', '标签文字为灰色。', P)
ev('4.6.3', '小字', '标签文字的字号比正文小。', P)

req('DR-03', '信息流的交互', 'feed', 'interaction', 'dynamic')
ev('M2.1', '两个输入框可以输入文字', '两个输入框都能输入文字，输入后占位文字消失。', P, 'type', IN2)
ev('M3.1', '点击“See 5 More Posts”没有反应', '点击“See 5 More Posts”后画面不变，折叠区不展开。', P, 'more')

# ================================================================ M4 folded part
F13, F24, VAL = ['第一段', '第三段'], ['第二段', '第四段'], ['上面那条凹进去的折线', '下面那条凹进去的折线']
FIVE = ['Mona', 'Verena', 'Sebastian', 'Tom', 'Vera']
req('SR-11', '折叠区的结构', 'fold', 'region')
ev('5.1.1+3.3.4', '五条评论写在一张与卡片同宽的纸上，这张纸像手风琴一样前后折叠', '主帖和折叠条之间是一张前后折叠的立体纸面，五条评论写在上面；平铺的列表、只加横线或只加渐变而没有折起来的形状不满足。', J, 'zoom', key='fold')
ev('5.1.1', '展开的高度约为完全摊平时的五分之三', '折叠停在半开状态：折叠区的高度约为五条评论摊平时的五分之三；几乎摊平或几乎合拢不满足。', PJ,
   note='摊平高度由程序按同样文字在平铺评论里的行高估算。')
ev('5.1.2', '四个，从上到下依次相连', '折叠区由上下四段横向的长条折面组成；数量不同不满足。', J, 'zoom', key='panels')
ev('5.1.2', '摊平时高度相同', '四段纸摊平后的高度相同；画面上的高矮差别只来自透视。', PJ, 'zoom', ['四段'])
ev('5.1.3', '第一、三折面从上到下向页面里面倾斜', '第一、三段从上到下向页面里面退；方向相反或不倾斜不满足。', J, 'zoom', F13, key='dir13')
ev('5.1.3', '第二、四折面从上到下向外面倾斜', '第二、四段从上到下向外面伸出；方向相反或不倾斜不满足。', J, 'zoom', F24, key='dir24')
ev('5.1.4+5.1.2', '折叠区的上沿与主帖底边相接，下沿与折叠条相接', '折叠区与主帖、折叠条之间以及相邻两段之间都紧密相接；有露出背景的缝隙、互相脱开或盖住别的内容不满足。放大后折线处一个像素宽的浅线是边缘抗锯齿，不算缝隙。', J, 'zoom',
   ['上沿与主帖', '三条折线', '下沿与折叠条'])

req('SR-12', '折叠区的透视', 'fold.perspective')
ev('5.2.1+5.1.4', '折叠区的上沿、脊线和下沿与卡片同宽', '折叠区的上沿、凸在外面的折线和下沿都与卡片同宽；明显宽出或窄于卡片不满足。', PJ, 'zoom', ['上沿', '凸在外面的折线', '下沿'])
ev('5.2.1', '两条谷线离观者更远，所以更短', '两条凹进去的折线都比凸在外面的折线短，左右两侧轮廓在凹进去的折线处向内凹、露出页面背景；四条边等长、两侧是直边不满足。', PJ, 'zoom', VAL, key='persp')
ev('5.2.2', '谷线右端向内收得比左端多，约为左端的 2 倍', '凹进去的折线右端向内收的距离明显大于左端，约为 2 倍；左右对称或左端收得更多不满足。', PJ, 'zoom', VAL)
ev('5.2.2', '右端收进约为卡片宽度的十四分之一', '凹进去的折线右端向内收进约为卡片宽度的十四分之一；几乎看不出或收进很深不满足。', PJ, 'zoom', VAL)
ev('5.2.3', '第一折面约为第二折面的 1.7 倍', '第一段在画面上明显比第二段高，约为 1.7 倍；一样高或更矮不满足。', PJ, 'zoom')
ev('5.2.3', '第三折面约为第四折面的 1.4 倍', '第三段在画面上比第四段高，约为 1.4 倍；一样高或更矮不满足。', PJ, 'zoom')
ev('5.2.4', '左右两侧的斜边沿轮廓有浅灰色细线', '折面左右两侧的斜边沿轮廓有浅灰色细线。', J, 'zoom', ['左侧', '右侧'])

req('SR-13', '折叠区的明暗', 'fold.shading')
ev('5.3.1+5.3.3', '大部分为均匀的浅灰色，明显比白色卡片暗', '第一、三段的大部分是均匀的浅灰色，明显比白色卡片暗；仍是白色、深灰或彩色不满足。', PJ, 'zoom', F13)
ev('5.3.1', '从下部约三分之一处开始变暗，在谷线处最暗，为中灰色', '第一、三段从下部约三分之一处开始变暗，到凹进去的折线处最暗，为中灰色；没有变暗、整面均匀渐变或上端最暗不满足。', PJ, 'zoom', F13)
ev('5.3.2+5.3.3', '在谷线处为中灰色', '第二、四段的上端（凹进去的折线处）为中灰色，与凹进去的折线上方的明暗接得上；上端就是白色或浅色不满足。', PJ, 'zoom', F24)
ev('5.3.2+5.3.3', '向下很快变亮，到下沿接近白色', '第二、四段向下很快变亮，到下沿接近白色；到下沿仍是灰色不满足。', PJ, 'zoom', F24)

req('SR-14', '折叠区的评论内容', 'fold.comments')
ev('5.4.1', '从上到下依次为', '五条评论从上到下依次为 Mona、Verena、Sebastian、Tom、Vera；顺序不同、多出或重复不满足。', PJ, key='five')
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '每条评论的排列与平铺的评论相同：头像在左，名字和地点一行、时间在同一行最右端，正文在下面。', PJ, 'zoom', FIVE)
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '名字与平铺的评论一样是黑色。', PJ, 'zoom', FIVE)
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '名字与平铺的评论一样是粗体。', PJ, 'zoom', FIVE)
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '地点和时间与平铺的评论一样是浅灰色。', PJ, 'zoom', ['五处地点', '五处时间'])
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '地点与平铺的评论一样，字号比名字小（按摊平后的字号判）。', PJ, 'zoom', FIVE)
ev('5.4.1+4.1.1', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '正文与平铺的评论一样是黑色。', PJ, 'zoom', FIVE)
ev('5.4.1+4.7', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '每条评论的头像都是人物照片，内容不限；字母、图标、色块或加载不出来的图片不满足。', J, 'zoom', FIVE)
ev('5.4.1+4.1.3', '五条评论的排列、字体、颜色和头像与 4.1、4.7 相同', '头像与平铺的评论一样是带很小圆角的正方形（按摊平后的形状判）；圆形不满足。', PJ, 'zoom', FIVE)
ev('5.4.1', '没有白色底，直接印在折面上', '评论没有自己的白色底块，纸面的灰色和明暗能从文字之间看到。', PJ, 'zoom', FIVE)
for ref, n in zip(('5.4.2', '5.4.3', '5.4.4', '5.4.5', '5.4.6'), '一二三四五'):
    verbatim(ref, f'折叠区第{n}条评论', '名字', FIVE['一二三四五'.index(n)])
for ref, who in zip(('5.4.2', '5.4.3', '5.4.4', '5.4.5', '5.4.6'), FIVE):
    verbatim(ref, f'折叠区“{who}”评论', '地点', re.search(r'地点“(.+?)”', ITEMS[ref][1])[1])
verbatim('5.4.2+5.4.3+5.4.4+5.4.5+5.4.6', '折叠区五条评论', '时间', '3 days', members=FIVE)
assert B('5.4.2') == B('5.4.5') and B('5.4.3') == B('5.4.6')
verbatim('5.4.2+5.4.5', '折叠区“Mona”和“Tom”评论', '正文', B('5.4.2'), members=['Mona', 'Tom'])
verbatim('5.4.3+5.4.6', '折叠区“Verena”和“Vera”评论', '正文', B('5.4.3'), members=['Verena', 'Vera'])
verbatim('5.4.4', '折叠区“Sebastian”评论', '正文', B('5.4.4'))

req('SR-15', '评论内容随纸变形', 'fold.content_warp', 'relation')
ev('5.5.1', '随折面一起被上下压扁', '文字和头像贴在折面上，随折面一起被上下压扁；保持正面平放、浮在纸面前面不满足。', J, 'zoom', ['四段上的文字和头像'], key='warp')
ev('5.5.1', '在第一、三折面上越往下越向中间收', '第一、三段上的文字和头像随透视倾斜，越往下越向中间收。', J, 'zoom', F13)
ev('5.5.1', '在第二、四折面上越往下越向两边展开', '第二、四段上的文字和头像随透视倾斜，越往下越向两边展开。', J, 'zoom', F24)
ev('5.5.2', '第一折面上是“Mona”的整条评论和“Verena”的名字一行', '评论内容从上到下依次分布在四段上，每一段上都有内容，并不是一段正好装一条评论；全部挤在一两段上不满足。', J, 'zoom',
   note='哪一行落在哪一段取决于字体的行高，差一行不判不满足。')
ev('5.5.3', '有的头像和文字正好跨在折线上', '落在折线上的头像和文字在折线处跟着转折，上下两部分分属两段；跨过折线却不转折不满足。没有头像落在折线上时只看文字。', J, 'zoom')
ev('5.5.3', '合起来仍是完整的内容，没有被切掉的部分，也没有重复的部分', '跨过折线的文字和头像上下接得上，没有被切掉的部分，也没有重复露出的部分。', J, 'zoom', ['三条折线处的内容'], key='continuous')

NOT_SEPARATE.update({
    '2.1 “提示文字以下为空白”': '多出内容由 SR-01.C2 判',
    '3.3.1 “高度约为页面高度的十分之七”': '由卡片宽度（SR-01.C9）和高宽比（SR-06.C10）带来',
    '3.3.4 “折叠区约占卡片高度的十分之三”': '由折叠区的展开程度（SR-11.C2）带来',
    '5.1.3 “约 53 度”': '折到摊平高度的五分之三时，角度就是约 53 度（SR-11.C2）',
    '5.1.4 “脊线与卡片在同一平面上”': '在同一平面上，画面里就与卡片同宽（SR-12.C1）',
    '5.2.3 “页面高度变化时，这个比例随之变化”': '真实透视的自然结果，不另取视口判',
    '5.3.3 三处交界的明暗': '谷线连续、脊线突变、主帖与第一折面突变，都由 SR-13 的四条明暗条件带来',
    '5.5.1 “第二、四折面上的内容压得更扁”': '由折面高度比（SR-12.C5、C6）带来',
    '5.5.2 每个折面上具体是哪几行': '取决于字体行高，只判内容依次分布（SR-15.C4）',
    '1.3 白色细线、2.6.3 按钮亮线与文字阴影、2.7.3 滑块圆角、3.2 标题亮边、3.3.2 底边多出的白边和灰线、4.6.3 标签阴影': '只有一两个像素，不放大看不出来；用户 2026-12-27 同意从 input 和规则一起删（“通过，删掉 7 条，开始第四步”）',
})

# ================================================================ assemble
used = {x for r in R for e in r['mandatory_evidence'] for x in e['source_refs']}
missing = sorted(set(ITEMS) - used)
assert not missing, missing
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


# sources in the final input.json
PARA = paragraphs(CASE)
assert set(FS) == set(EV), set(FS) ^ set(EV)
for r in R:
    r['source_fields'] = []
for k, e in EV.items():
    para, quote, basis = FS[k]
    refs, parts = para.split('+'), quote.split('；；')
    assert all(any(x in PARA[y] for y in refs) for x in parts), (k, quote)
    fields = sorted({FR if x[0] == 'F' else MC for x in refs})
    e['input_full_refs'] = e['source_refs']
    e.update(source_refs=refs, source_quote='；'.join(parts), source_fields=fields, source_basis=('推断：' + basis) if basis else '明确写出')
    r = next(r for r in R if r['id'] == k.split('.')[0])
    r['source_fields'] += [x for x in fields if x not in r['source_fields']]


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


prerequisites = [
    pre(KEYS['divider'], ['SR-01.C5', 'SR-01.C6'], '确认两栏之间没有任何分隔线'),
    pre(KEYS['open'], ids('SR-04', KEYS['open']) + [f'DR-02.C{i}' for i in range(1, 9)], '确认没有“Open”按钮；只是文字不同时照常判'),
    pre(KEYS['open_shadow'], [KEYS['press_shadow']], '确认默认状态按钮四周没有阴影'),
    pre(KEYS['sliders'], ids('SR-05', KEYS['sliders']) + [KEYS['drag'], 'DR-02.C11'], '确认缺少某组滑杆时，只阻断与该组有关的成员'),
    pre(KEYS['checkbox'], ['SR-03.C3', KEYS['toggle']], '确认没有复选框'),
    pre(KEYS['feed_title'], [f'SR-06.C{i}' for i in range(2, 6)], '确认没有信息流标题；只是文字不同时照常判'),
    pre(KEYS['inputs'], ids('SR-09', KEYS['inputs']) + ['DR-03.C1'], '确认缺少某个输入框时，只阻断与该输入框有关的成员'),
    pre(KEYS['more'], ids('SR-10', KEYS['more']) + ['DR-03.C2'], '确认没有折叠条'),
    pre(KEYS['more_label'], ['SR-10.C8', 'SR-10.C9', 'SR-10.C10', 'SR-10.C11', 'SR-10.C12', 'SR-10.C13'], '确认折叠条上没有标签；标签文字出现在别处时 C11–C13 照常判'),
    pre(KEYS['fold'], ids('SR-11', KEYS['fold']) + ids('SR-12') + ids('SR-13') + ids('SR-15'), '确认没有折起来的立体纸面；评论文字仍在时 SR-14 照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面整体与背景', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '设置栏', 'cap': 1.5, 'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'DR-02']},
    {'id': 'M3', 'name': '信息流的平铺部分', 'cap': 2.0, 'requirements': ['SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'DR-03']},
    {'id': 'M4', 'name': '折叠区', 'cap': 5.5, 'requirements': ['SR-11', 'SR-12', 'SR-13', 'SR-14', 'SR-15']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-255',
    'tier': 'T2',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '可以冻结，然后按照自动化评测流程，下一步的流程复述一下',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出，之后不再改。生成和评测待用户另行指示开始。'},
    'input_sha256': hashlib.sha256((CASE / 'input.json').read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-27：“可以，全部按清单改”）后，来源改为最终 input.json 的段落，source_basis 写明明确写出或推断依据。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input_full.json 的全部需求，每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 只用于一致性检查和自测，不作要求来源。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080},
                      'short': {'width': 1280, 'height': 640}, 'narrow': {'width': 500, 'height': 800},
                      'note': '1920×1080 只用于大小不变和不滚动；1280×640 只用于底部切掉和不滚动；500×800 只用于并排、等比缩小和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '折叠区、折叠条、按钮和滑杆的细节较小，给 Judge 附对应区域的 3 倍放大截图。',
        'resources': '头像可以外链；加载失败先区分是地址无效（模型问题）还是评测环境网络问题（UNRESOLVED）。',
    },
    'measure_policy': {
        'left_right': '左右一律按页面方向。折叠区的四段纸从上到下编号为第一到第四；凹进去的折线在第一、二段之间和第三、四段之间，凸在外面的折线在第二、三段之间。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '文字、尺寸、位置、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'text': '文字逐字核对，忽略多余空白；同一段文字被拆成多份放在不同段上时，按画面上看到的内容判，不按 DOM 里的份数判。',
        'members': '同一要求作用在多个滑杆、评论、输入框、纸段或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停、点击、拖动、输入或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态、文字分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“通过，上限按建议，开始第三步”），在任何模型输出生成前设定。设置栏与信息流按 input_full 1.2 的组成部分划分，页面整体与背景单列；信息流又按 input_full 第 4、5 节分为平铺部分和折叠区。',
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
            '多余元素': '页面级由 SR-01.C2 判；折叠区多出或重复的评论由 SR-14.C1 判；第二条帖子多出的内容由 SR-06.C14 判。',
            '顺序与缺失': '顺序条件（SR-02.C1、SR-06.C13、SR-14.C1）只比较已出现的部分；缺少的部分由其存在条件或文字条件判。',
            '文字缺失与文字样式': '整条文字缺失只由逐字条件判，颜色、字号等样式条件只判已出现的文字。',
            '折线处内容被切或重复': '只由 SR-15.C6 判，不在 SR-14 的逐字条件里重复扣。',
            '点击后折叠区是否变化': '点“Open”由 DR-02.C7 判，点“See 5 More Posts”由 DR-03.C2 判，操作滑杆和复选框由 DR-02.C12 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'every input_full item is referenced by at least one condition',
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
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
