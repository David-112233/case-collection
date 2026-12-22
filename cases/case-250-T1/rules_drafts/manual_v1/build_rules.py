"""Build eval_rules.json and the listing part of review.md for case-250 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers ('S' = the opening note on the four layouts),
source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-250-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4', '4.1', '4.2', '4.3', '4.4'}  # section titles without a fact of their own
ITEMS = {}
for line in inp[FR].splitlines():
    if line.startswith('说明：'):
        ITEMS['S'] = (FR, line)
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m and m[1] not in HEADERS:
        ITEMS[m[1]] = (FR, m[2])
for line in inp[MC].splitlines():
    m = re.match(r'(\d+\.\d+) (.+)', line)
    if m:
        ITEMS['M' + m[1]] = (MC, m[2])

B4 = ['01', '02', '03', '04']
ODD, EVEN = ['01', '03'], ['02', '04']
C3 = ['01 的圆片', '02 的圆片', '03 的圆片']
VP = {
    'wide': ('宽屏 1280×900 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'fixed': ('宽屏 1280×900 与 1920×1080 两个视口的默认状态，对比同一横幅的尺寸。', 'default', ['wide', 'wide_xl']),
    'wide_low': ('页面宽度约为横幅宽度的 1.5 倍（GT 为 720×900）的默认状态。', 'default', ['wide_low']),
    'short': ('宽屏 1280×640 默认状态，从顶部滚动到底部。', 'default', ['wide_short']),
    'all': ('1920×1080、1280×900、720×900、560×900、400×900、200×600 六个视口的默认状态。', 'default',
            ['wide_xl', 'wide', 'wide_low', 'mid', 'narrow', 'tiny']),
    'mid': ('中等宽度：页面宽度约为横幅宽度的 1.15 倍（GT 为 560×900）的默认状态。', 'default', ['mid']),
    'mid_wide': ('中等宽度 560×900 与宽屏 1280×900 两个视口的默认状态对比。', 'default', ['mid', 'wide']),
    'narrow': ('窄屏：页面宽度约为横幅宽度的 0.85 倍（GT 为 400×900）的默认状态。', 'default', ['narrow']),
    'narrow_wide': ('窄屏 400×900 与宽屏 1280×900 两个视口的默认状态对比。', 'default', ['narrow', 'wide']),
    'tiny': ('极窄：页面宽度约为横幅宽度的 0.4 倍（GT 为 200×600）与窄屏 400×900 两个视口的默认状态对比。', 'default', ['tiny', 'narrow']),
    'wide_mid': ('宽屏 1280×900 与中等宽度 560×900 两个视口的默认状态。', 'default', ['wide', 'mid']),
    'wide_narrow': ('宽屏 1280×900 与窄屏 400×900 两个视口的默认状态。', 'default', ['wide', 'narrow']),
    'mid_narrow': ('中等宽度 560×900 与窄屏 400×900 两个视口的默认状态。', 'default', ['mid', 'narrow']),
    'mid_narrow_wide': ('中等宽度 560×900、窄屏 400×900 分别与宽屏 1280×900 对比。', 'default', ['mid', 'narrow', 'wide']),
    'idle': ('宽屏 1280×900；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×900；指针依次悬停在每条横幅、圆片和文字上，再各点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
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


# ================================================================ M1 页面整体
req('SR-01', '页面背景、多余内容与滚动', 'page', 'region')
ev('1.1', '整页纯白', '整页背景为纯白；渐变、纹理、图片或其他颜色不满足。', PJ)
ev('1.2', '没有页面标题、导航、按钮、链接、图片或其他元素', '页面上除四条横幅及其投影外没有明显多出来的内容：页面标题、导航、按钮、链接、图片或第五条横幅。横幅内部多出的小装饰不在本条判。', PJ)
ev('1.5', '页面任何宽度下都不左右滚动，不出现横向滚动条', '各采样视口下页面都不能左右滚动，没有横向滚动条。', P, 'all',
   members=['1920', '1280', '720', '560', '400', '200'])
ev('1.5', '页面高度足够时（如 1280×900）整组在一屏内完整显示，不出现滚动条', '1280×900 下四条横幅连同圆片和投影都在一屏内完整显示，没有滚动条。', P)
ev('1.5', '页面较矮时整组放不下，页面可以上下滚动', '1280×640 下整组内容都能看到：一屏放不下时页面可以上下滚动，滚到底能看到最下面的横幅；内容被截断又滚不到不满足。', P, 'short')

req('SR-02', '宽屏下四条横幅的排列', 'banners.layout', 'relation')
ev('1.2+1.3', '四条横幅', '页面上有四条横幅；少于或多于四条不满足。', PJ, key='banners')
ev('1.3', '四条横幅竖着叠成一列', '四条横幅上下叠成一列；排成一行、两列或网格不满足。', PJ)
ev('1.3+6.1', '从下到上依次是 01、02、03、04', '从下到上依次是编号 01、02、03、04 的横幅（01 在最下面，04 在最上面）；顺序颠倒或打乱不满足。', PJ, 'wide_narrow',
   members=['宽屏', '窄屏'], note='按横幅上的编号判；编号缺失时按标题文案对应（gingerbread、ice cream、lava cake、macaroon）。')
ev('1.3', '相邻两条之间只有很窄的缝隙，约为横幅高度的二十分之一', '相邻横幅之间只有很窄的缝隙，约为横幅高度的二十分之一；紧贴无缝或缝隙超过横幅高度的五分之一不满足。', PJ,
   members=['01 与 02 之间', '02 与 03 之间', '03 与 04 之间'])
ev('1.3+4.1.1+4.3.1', '01、03 向页面左侧错开', '01、03 两条横幅向页面左侧错开（比 02、04 偏左）；不错开或偏向右侧不满足。', PJ, members=ODD)
ev('1.3+4.2.1+4.4.1', '02、04 向页面右侧错开', '02、04 两条横幅向页面右侧错开（比 01、03 偏右）；不错开或偏向左侧不满足。', PJ, members=EVEN)
ev('1.3', '两组左右相差约为横幅宽度的十分之三', '偏左的一组与偏右的一组左右相差约为横幅宽度的十分之三；只差一点点或相差超过横幅宽度的一半不满足。', PJ)
ev('1.3', '整组（连同圆片）在页面中水平居中', '整组（连同圆片）在页面中水平居中，左右留白大致相等。', PJ)
ev('1.3+6.1', '上下也大致居中', '页面高度足够时，整组在页面中上下大致居中，上下留白大致相等；贴顶或贴底不满足。', PJ, 'wide_narrow', members=['宽屏', '窄屏'])
ev('S', '页面宽度约大于横幅宽度的 1.3 倍时为宽屏版式', '页面宽度约为横幅宽度的 1.5 倍时仍是宽屏版式，四条横幅左右交错；在这个宽度已不再交错不满足。', PJ, 'wide_low',
   note='另外三种版式各在其宽度区间中部采样，切换点只按“约”判，不在边界附近采样。')

req('SR-03', '较窄页面下横幅的排列', 'banners.layout_narrow', 'relation')
ev('5.1+6.1', '四条不再左右交错，左右两端对齐', '中等宽度和窄屏下，四条横幅不再左右交错，左右两端对齐；仍然交错不满足。', PJ, 'mid_narrow', members=['中等宽度', '窄屏'])
ev('5.1', '整组水平居中', '中等宽度下整组在页面中水平居中。', PJ, 'mid')
ev('5.2', '相邻横幅之间的缝隙变大，约为横幅高度的十分之三', '中等宽度下相邻横幅之间的缝隙比宽屏明显变大，约为横幅高度的十分之三；仍和宽屏一样窄或超过横幅高度的一半不满足。', PJ, 'mid_wide',
   members=['01 与 02 之间', '02 与 03 之间', '03 与 04 之间'])
ev('6.1', '相邻之间是很窄的缝隙', '窄屏下相邻横幅之间是很窄的缝隙；紧贴无缝或宽到接近横幅高度的一半不满足。', PJ, 'narrow',
   members=['01 与 02 之间', '02 与 03 之间', '03 与 04 之间'])
ev('6.1', '页面顶部留出一段空白', '窄屏下最上面的横幅上方留出一段空白，不贴着页面顶边。', PJ, 'narrow')

req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在横幅、圆片、文字上或点击它们之后，画面没有变化（不放大、不移动、不变色、不弹出内容）。', P, 'poke', members=['悬停', '点击'])
ev('M1.2', '整个画面始终静止，没有动画', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')

# ================================================================ M2 投影
req('SR-04', '横幅的投影', 'shadows')
ev('2.1+1.2', '每条横幅下方各一片，共四片', '每条横幅下方都有一片投影；没有投影不满足，缺少的按条计。', PJ, members=B4, key='shadow')
ev('2.2', '在横幅后面', '投影在横幅后面：被横幅自身和下方的横幅挡住，不盖在任何横幅上面。', J, members=B4)
ev('2.2', '从横幅下沿向下露出', '投影从横幅下沿向下露出；只露在横幅上方或左右两侧不满足。', J, members=B4)
ev('2.2', '01、03 的投影偏向页面左侧', '01、03 的投影偏向页面左侧；居中或偏向右侧不满足。', J, members=ODD)
ev('2.2', '02、04 的投影偏向页面右侧', '02、04 的投影偏向页面右侧；居中或偏向左侧不满足。', J, members=EVEN)
ev('2.2', '基本不越过横幅的左右两端', '投影基本不越过横幅的左右两端；明显伸出横幅端部之外不满足。', J, members=B4)
ev('2.3', '比横幅窄', '投影比横幅窄；与横幅一样宽或更宽不满足。', PJ, members=B4)
ev('2.3', '边缘非常模糊，看不出清晰的轮廓', '投影边缘非常模糊，看不出清晰轮廓；边界清楚的实色块不满足。', J, members=B4,
   note='“靠近横幅处最深、向外逐渐淡到白色”是边缘模糊的结果，不另设条件。')
ev('2.3', '从横幅下沿向下露出的高度约为横幅高度的四分之一', '投影从横幅下沿向下露出的高度约为横幅高度的四分之一；只露一条细线或露出超过横幅高度的一半不满足。', PJ, members=B4)
ev('2.4', '半透明的浅灰黑色', '投影是很淡的灰黑色；浓黑、彩色或与横幅同色不满足。', PJ, members=B4)
ev('5.5+6.5', '投影', '中等宽度和窄屏下每条横幅下方仍能看到偏向外侧的模糊投影；投影消失不满足。', J, 'mid_narrow', members=['中等宽度', '窄屏'], key='shadow_other')

# ================================================================ M3 横幅
req('SR-05', '横幅的整体形状、颜色与大小', 'banners')
ev('3.1.1', '圆片在横幅的一端，标题和说明文字在另一端', '每条横幅上圆片在一端，标题和说明文字在另一端，两者左右分开；圆片在中间或压在文字上不满足。', PJ, members=B4)
ev('3.1.2+4.1.1+4.3.1', '向页面左侧错开的 01、03，圆片在横幅右端，文字在左边', '01、03 的圆片在横幅右端、文字在左边；左右对调不满足。', PJ, members=ODD)
ev('3.1.2+4.2.1+4.4.1', '向页面右侧错开的 02、04，圆片在横幅左端，文字在右边', '02、04 的圆片在横幅左端、文字在右边；左右对调不满足。', PJ, members=EVEN)
ev('3.1.3', '横向的圆角长方形', '横幅是横向的长方形；竖长、圆形、梯形或其他形状不满足。', PJ, members=B4)
ev('3.1.3', '四个圆角的半径约为横幅高度的十分之一', '横幅四角是不大的圆角；直角或圆到两端成半圆不满足。', PJ, members=B4)
ev('3.1.3', '没有边框', '横幅没有边框。', PJ, members=B4)
ev('3.1.4', '左右两端颜色较深，中间较浅', '每条横幅是横向渐变，左右两端较深、中间较浅；纯色、单向渐变或竖向渐变不满足。', PJ, members=B4,
   note='input_full 4.1.2 写明红色横幅的渐变很不明显：01 只要不是中间更深、不是其他方向的明显渐变即满足。')
ev('4.1.2+3.1.4', '红色，两端深红、中间稍亮的正红', '01 横幅是红色（两端深红、中间稍亮的正红）；其他颜色不满足。', PJ, target='banner.01', key='color01')
ev('4.2.2+3.1.4', '金黄色，两端深金黄、中间明亮的柠檬黄', '02 横幅是金黄色（两端深金黄、中间明亮的柠檬黄）；其他颜色不满足。', PJ, target='banner.02')
ev('4.3.2+3.1.4', '青绿色，两端青绿、中间浅青绿', '03 横幅是青绿色（两端青绿、中间浅青绿）；其他颜色不满足。', PJ, target='banner.03')
ev('4.4.2+3.1.4', '灰褐色，两端灰褐、中间浅米灰', '04 横幅是灰褐色（两端灰褐、中间浅米灰）；其他颜色不满足。', PJ, target='banner.04')
ev('1.4', '四条横幅大小相同', '四条横幅大小相同。', P, members=B4)
ev('1.4', '宽约为高的 3 倍', '横幅宽约为高的 3 倍；接近正方形或细长到超过 5 倍不满足。', PJ, members=B4)
ev('1.4', '宽度约为 1280 宽页面的八分之三', '1280 宽页面中横幅宽度约为页面宽度的八分之三；超过页面宽度的一半或不到四分之一不满足。', PJ)
ev('1.4', '不随页面宽度缩放', '1280 与 1920 两个宽度下横幅宽高相同，没有随页面变宽而放大。', P, 'fixed')

req('SR-06', '标题', 'titles')
ev('3.2.1+1.2', '一个英文单词或词组的标题文字', '每条横幅有一行标题文字；没有标题不满足，缺少的按条计。', PJ, members=B4, key='title')
ev('3.2.1', '一个图标', '每条横幅的标题行里有一个图标；没有图标不满足，缺少的按条计。', PJ, members=B4, key='icon')
ev('3.2.1+6.3', '图标紧挨在标题文字前面，中间没有空格', '图标紧挨在标题文字前面，同在一行，中间没有明显空隙；图标在标题后面、另起一行或离得很远不满足。', PJ, 'wide_narrow',
   members=['宽屏', '窄屏'], key='icon_pos')
ev('3.2.2', '标题行顶端离横幅上沿很近，底端约在横幅高度的五分之二处', '标题行在文字一端的上部：顶端离横幅上沿很近，底端约在横幅高度的五分之二处；在横幅中部或下部不满足。', PJ, members=B4)
ev('3.2.2', '01、03 是离横幅左端', '01、03 的标题左边离横幅左端约为横幅宽度的十五分之一；贴边或空出超过横幅宽度的五分之一不满足。', PJ, members=ODD, key='title_margin')
ev('3.2.2', '02、04 是离圆片右缘', '02、04 的标题左边离圆片右缘约为横幅宽度的十五分之一；压到圆片下或空出超过横幅宽度的五分之一不满足。', PJ, members=EVEN)
ev('3.2.3', '标题文字约为说明文字的 1.75 倍大', '宽屏下标题文字约为说明文字的 1.75 倍大；与说明文字一样大或超过 3 倍不满足。', PJ)
ev('3.2.3', '图标与标题文字差不多高', '图标与标题文字差不多高；明显小一半或大一倍不满足。', PJ, members=B4, key='icon_h')
ev('3.2.4', '图标为灰色', '图标是灰色的，不带彩色；保留表情符号原有彩色不满足。', PJ, members=B4, key='icon_gray')
ev('4.1.3', '灰色的电脑鼠标', '01 的图标是电脑鼠标；换成别的图案不满足。', J, target='icon.01', note='字形随系统表情字体不同，只看图案是什么。', key='icon_kind')
ev('4.2.3', '灰色的对勾', '02 的图标是对勾；换成别的图案不满足。', J, target='icon.02', note='字形随系统表情字体不同，只看图案是什么。', key='icon_kind2')
ev('4.3.3', '灰色的粗加号', '03 的图标是粗加号；换成别的图案不满足。', J, target='icon.03', note='字形随系统表情字体不同，只看图案是什么。', key='icon_kind3')
ev('4.4.3', '灰色的五角星', '04 的图标是五角星；换成别的图案不满足。', J, target='icon.04', note='字形随系统表情字体不同，只看图案是什么。', key='icon_kind4')
ev('4.1.4', 'gingerbread', '01 的标题逐字为 gingerbread（小写）；错字、改写、改大小写不满足。', P, target='title.01', key='t01')
ev('4.2.4', 'ice cream', '02 的标题逐字为 ice cream（小写）；错字、改写、改大小写不满足。', P, target='title.02', key='t02')
ev('4.3.4', 'lava cake', '03 的标题逐字为 lava cake（小写）；错字、改写、改大小写不满足。', P, target='title.03', key='t03')
ev('4.4.4', 'macaroon', '04 的标题逐字为 macaroon（小写）；错字、改写、改大小写不满足。', P, target='title.04', key='t04')

req('SR-07', '说明文字', 'paragraphs')
ev('1.2', '一段说明文字', '每条横幅有一段说明文字；没有说明文字不满足，缺少的按条计。', PJ, members=B4, key='para')
ev('3.3.1+6.4', '紧接在标题下方', '说明文字紧接在标题下方；放在标题上方、旁边或离标题很远不满足。', PJ, 'wide_narrow', members=['宽屏', '窄屏'], key='para_pos')
ev('3.3.1', '与标题左对齐', '说明文字与标题左边对齐。', PJ, members=B4)
ev('3.3.2', '普通正文字号', '说明文字是普通正文大小，与浏览器默认正文字号相近；明显过大或小到难以阅读不满足。', PJ)
ev('3.3.2', '文字区宽约为横幅宽度的五分之三', '宽屏下文字区宽约为横幅宽度的五分之三；占满整条横幅或不到三分之一不满足。', PJ, members=B4,
   note='“在横幅下面五分之三的部分内”由标题位置和“紧接在标题下方”带来，“每段折成 3 行”由文字区宽度和普通字号带来，都不另设条件。')
ev('4.1.5+4.3.5', 'Cake cookie lemon drops muffin sugar plum. Liquorice pudding sugar plum topping macaroon pie chocolate.',
   '01、03 的说明文字逐字为“Cake cookie lemon drops muffin sugar plum. Liquorice pudding sugar plum topping macaroon pie chocolate.”；错字、漏字、改写或用了另一段不满足。', P, members=ODD)
ev('4.2.5+4.4.5', 'Cake muffin donut chocolate cake jelly sesame snaps wafer tart pie sweet roll muffin chupa chups.',
   '02、04 的说明文字逐字为“Cake muffin donut chocolate cake jelly sesame snaps wafer tart pie sweet roll muffin chupa chups.”；错字、漏字、改写或用了另一段不满足。', P, members=EVEN)

req('SR-08', '横幅上的文字样式', 'banner_text')
ev('3.2.4+3.3.3+3.1.4', '标题文字白色', '标题和说明文字都是白色；黑色、灰色或其他颜色不满足。', PJ, members=['标题', '说明文字'])
ev('3.2.5+3.3.3+3.4.6', '无衬线字体', '标题、说明文字和编号都是无衬线字体；衬线体、手写体或等宽字体不满足。', PJ, members=['标题', '说明文字', '编号'])
ev('3.2.5+3.3.3', '常规粗细', '标题和说明文字都是常规粗细，不加粗。', PJ, members=['标题', '说明文字'])
ev('3.3.3', '左对齐', '说明文字左对齐：多行的左边齐，右边参差；居中或两端对齐不满足。', PJ,
   note='标题只有一行，左对齐由 §title_margin§ 等左边留白条件判，不另设条件。')

req('SR-09', '圆片与编号', 'badges')
ev('1.2', '每条横幅带一个圆片编号', '每条横幅都有一个圆片；没有圆片不满足，缺少的按条计。', PJ, members=B4, key='badge')
ev('3.4.1+5.3', '上缘高出横幅上沿约为圆片直径的五分之一', '圆片上缘高出横幅上沿约为圆片直径的五分之一；与横幅上沿齐平、整体在横幅内或高出超过直径的一半不满足。', PJ, 'wide_mid',
   members=['宽屏', '中等宽度'])
ev('3.4.1', '下缘与横幅下沿大致齐平', '宽屏下圆片下缘与横幅下沿大致齐平；明显低出横幅下沿或高出横幅高度的四分之一以上不满足。', PJ, members=B4)
ev('3.4.1', '横向约有五分之二的直径伸出横幅端部之外', '宽屏下圆片约有五分之二的直径伸出横幅端部之外，其余压在横幅上；完全在横幅内或大半在横幅外不满足。', PJ, members=B4)
ev('3.4.2', '圆片不会被别的横幅挡住', '圆片与上方相邻横幅重叠的地方，圆片在上，盖住那条横幅的下沿；圆片也不被自己或其他横幅挡住。圆片被横幅盖住不满足。', J, members=C3,
   note='重叠本身由 C2 的高出量和窄缝隙带来；04 上方没有横幅，不在成员中。压住上方横幅的哪一段由交错方向和圆片所在的端带来，不另设条件。', key='badge_front')
ev('1.4', '圆片直径约为横幅高度的 1.25 倍', '圆片直径约为横幅高度的 1.25 倍；比横幅高度小或超过 2 倍不满足。', PJ, members=B4)
ev('3.4.3', '正圆', '圆片是正圆；椭圆或多边形不满足。', PJ, members=B4)
ev('3.4.3', '外围有一圈很细的浅米色描边', '圆片外围有一圈描边；没有描边不满足。', PJ, members=B4, key='ring')
ev('3.4.3', '宽度约为直径的百分之一', '描边很细；像一圈宽边框那样粗不满足。只判已有描边的圆片。', PJ, members=B4)
ev('3.4.3', '浅米色描边', '描边是浅米色，与圆片底色接近；黑色、深色或彩色描边不满足。只判已有描边的圆片。', PJ, members=B4)
ev('3.4.4', '米白色', '圆片底色是米白色；纯白、灰色或与横幅同色不满足。', PJ, members=B4)
ev('3.4.4', '从上到下略微变暗成浅灰米色', '圆片底色从上到下略微变暗；均匀纯色或下浅上深不满足。', PJ, members=B4)
ev('3.4.5', '投出一片柔和的浅灰阴影', '圆片投出一片阴影，落在旁边的横幅上；没有阴影不满足。', J, members=B4, key='bshadow')
ev('3.4.5', '柔和', '圆片的阴影柔和，边缘模糊；边界清楚的实色阴影不满足。只判已有阴影的圆片。', J, members=B4)
ev('3.4.5', '浅灰阴影', '圆片的阴影是浅灰色，很淡，只让横幅颜色略深；浓黑或彩色阴影不满足。只判已有阴影的圆片。', PJ, members=B4)
ev('3.4.5', '向文字一侧（横幅内侧）偏下', '01、03 的圆片阴影偏向文字一侧，即页面左侧，略向下；偏向页面右侧或正上方不满足。只判已有阴影的圆片。', J, members=ODD)
ev('3.4.5', '向文字一侧（横幅内侧）偏下', '02、04 的圆片阴影偏向文字一侧，即页面右侧，略向下；偏向页面左侧或正上方不满足。只判已有阴影的圆片。', J, members=EVEN)
ev('3.4.6', '圆片正中是两位数字编号', '每个圆片上有一个数字编号；没有编号不满足，缺少的按条计。', PJ, members=B4, key='number')
ev('3.4.6', '两位数字编号（01、02、03、04）', '编号写成两位数（01、02、03、04，带前导零）；写成 1、2、3、4 不满足。', P, members=B4, key='number_fmt')
ev('3.4.6', '圆片正中', '编号在圆片正中；明显偏向一边不满足。', PJ, members=B4, key='num_center')
ev('3.4.6', '数字高度约为圆片直径的五分之二', '编号数字的高度约为圆片直径的五分之二；小于直径的五分之一或超过直径的三分之二不满足。', PJ, members=B4, key='num_h')
ev('3.4.6', '笔画较细', '编号的笔画较细，不加粗。', PJ, members=B4, key='num_thin')
ev('4.1.2+3.4.6', '编号为深红色', '01 的编号是深红色，与本条横幅两端的颜色相同；其他颜色不满足。', PJ, target='number.01', key='num_color')
ev('4.2.2+3.4.6', '编号为深金黄色', '02 的编号是深金黄色，与本条横幅两端的颜色相同；其他颜色不满足。', PJ, target='number.02', key='num_color2')
ev('4.3.2+3.4.6', '编号为青绿色', '03 的编号是青绿色，与本条横幅两端的颜色相同；其他颜色不满足。', PJ, target='number.03', key='num_color3')
ev('4.4.2+3.4.6', '编号为灰褐色', '04 的编号是灰褐色，与本条横幅两端的颜色相同；其他颜色不满足。', PJ, target='number.04', key='num_color4')
ev('3.4.7', '圆片上除编号外没有图标、文字或其他装饰', '圆片上除编号外没有明显多出的文字或图标；细小的装饰不影响本条。', J, members=B4)

req('SR-10', '中等宽度下的横幅与圆片', 'banners.mid')
ev('5.1', '大小不变', '中等宽度下横幅宽高与宽屏相同，没有缩小。', P, 'mid_wide')
ev('5.3', '01、03 的圆片右缘与横幅右端对齐', '中等宽度下 01、03 的圆片收进横幅以内，右缘与横幅右端对齐；仍伸出端部或离端部很远不满足。', PJ, 'mid', members=ODD, key='mid_badge')
ev('5.3', '02、04 的圆片左缘与横幅左端对齐', '中等宽度下 02、04 的圆片收进横幅以内，左缘与横幅左端对齐；仍伸出端部或离端部很远不满足。', PJ, 'mid',
   members=EVEN, key='mid_badge2', note='“够不到上方的横幅，不再压住别的横幅”由缝隙变大和圆片高出量带来，不另设条件。')
ev('5.4', '文字区变窄，约为横幅宽度的十分之四多', '中等宽度下文字区约为横幅宽度的十分之四多，比宽屏窄；文字伸到圆片下面不满足。', PJ, 'mid', members=B4,
   note='“说明文字折成 4 行”由文字区宽度带来，不另设条件。')
ev('5.4+6.4', '标题和说明文字都完整显示，不被切掉', '中等宽度和窄屏下，四条横幅的图标、标题和说明文字都完整显示，没有被裁切、遮挡或溢出横幅。', PJ, 'mid_narrow', members=['中等宽度', '窄屏'], key='complete')
ev('5.5', '横幅和圆片的颜色、样式、编号、投影和文字内容与宽屏相同', '中等宽度下横幅颜色与渐变、圆片的底色、描边、阴影和编号样式、文字内容都与宽屏相同。', PJ, 'mid_wide', key='mid_same',
   note='投影由 §shadow_other§ 判，不在本条。')

req('SR-11', '窄屏与极窄下的横幅', 'banners.narrow')
ev('6.1', '占满页面宽度', '窄屏下横幅占满页面宽度，左右不留白。', P, 'narrow', members=B4)
ev('6.1', '四角为直角', '窄屏下横幅四角为直角，没有圆角。', PJ, 'narrow', members=B4)
ev('6.1', '高度随内容变化', '窄屏下横幅高度刚好容纳编号、标题和说明文字，没有截断内容或留出大片空白。', PJ, 'narrow', members=B4)
ev('6.2', '圆片的底色、描边和阴影都不显示，只剩编号', '窄屏下不再显示圆片：没有米白圆底、描边和阴影，只剩编号；仍显示圆片不满足。', PJ, 'narrow', members=B4)
ev('6.2', '位于横幅左上角', '窄屏下编号在横幅左上角。', PJ, 'narrow', members=B4, key='n_num_pos')
ev('6.2', '白色', '窄屏下编号是白色。', PJ, 'narrow', members=B4, key='n_num_white')
ev('6.2', '约为说明文字的 2.5 倍大', '窄屏下编号约为说明文字的 2.5 倍大；与说明文字一样大或超过 5 倍不满足。', PJ, 'narrow', key='n_num_size')
ev('6.3', '在编号下方', '窄屏下标题在编号下方；与编号在同一行或在编号上方不满足。', PJ, 'narrow', members=B4, key='n_title_pos')
ev('6.3', '标题文字约为说明文字的 1.5 倍大', '窄屏下标题文字约为说明文字的 1.5 倍大；与说明文字一样大或超过 3 倍不满足。', PJ, 'narrow', key='n_title_size')
ev('6.4', '左右只留很窄的边距（约为页面宽度的五十分之一）', '窄屏下标题和说明文字左右只留很窄的边距，约为页面宽度的五十分之一；贴边或留出超过页面宽度的十分之一不满足。', PJ, 'narrow',
   members=['标题', '说明文字'], note='“说明文字按页面宽度折行”由占满宽度和窄边距带来，不另设条件。')
ev('6.5', '横幅颜色、渐变、投影和文字内容与宽屏相同', '窄屏下横幅颜色与渐变、文字内容与宽屏相同。', PJ, 'narrow_wide', note='投影由 §shadow_other§ 判，不在本条。', key='narrow_same')
ev('7.1', '版式与窄屏相同', '极窄页面的版式与窄屏相同（占满宽度、直角、编号在左上、标题和说明文字依次在下）。', PJ, 'tiny')
ev('7.1', '编号、标题和说明文字整体缩小到约四分之三', '极窄页面下编号、标题和说明文字都缩小到窄屏时的约四分之三；不缩小或缩到一半以下不满足。', PJ, 'tiny',
   members=['编号', '标题', '说明文字'])

for r in R:
    for e in r['mandatory_evidence']:
        if 'note' in e:
            e['note'] = re.sub(r'§(\w+)§', lambda m: KEYS[m[1]], e['note'])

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
    pre(KEYS['banners'], [k for k in EV if k != KEYS['banners'] and not k.startswith(('SR-01', 'DR-01'))],
        '确认缺少某条横幅时，只阻断与该条有关的成员；四条都没有时阻断全部横幅、投影和排列条件'),
    pre(KEYS['shadow'], ids('SR-04', KEYS['shadow']), '确认某条横幅没有投影'),
    pre(KEYS['title'], [x for x in ids('SR-06', KEYS['title'], KEYS['icon'], KEYS['icon_gray'], KEYS['icon_kind'], KEYS['icon_kind2'], KEYS['icon_kind3'], KEYS['icon_kind4'], KEYS['icon_h'])]
        + ['SR-08.C1', 'SR-08.C2', 'SR-08.C3', KEYS['n_title_pos'], KEYS['n_title_size']], '确认某条横幅没有标题文字'),
    pre(KEYS['icon'], [KEYS['icon_pos'], KEYS['icon_h'], KEYS['icon_gray'], KEYS['icon_kind'], KEYS['icon_kind2'], KEYS['icon_kind3'], KEYS['icon_kind4']], '确认某条横幅的标题行里没有图标'),
    pre(KEYS['para'], ids('SR-07', KEYS['para']) + ['SR-08.C4'], '确认某条横幅没有说明文字'),
    pre(KEYS['badge'], ids('SR-09', KEYS['badge'], *[KEYS[k] for k in ('number', 'number_fmt', 'num_center', 'num_h', 'num_thin', 'num_color', 'num_color2', 'num_color3', 'num_color4')])
        + ['SR-05.C1', 'SR-05.C2', 'SR-05.C3', KEYS['mid_badge'], KEYS['mid_badge2']], '确认某条横幅没有圆片；编号本身另由编号的存在条件判'),
    pre(KEYS['number'], [KEYS[k] for k in ('number_fmt', 'num_center', 'num_h', 'num_thin', 'num_color', 'num_color2', 'num_color3', 'num_color4', 'n_num_pos', 'n_num_white', 'n_num_size')],
        '确认某条横幅没有编号'),
]
# ---------------------------------------------------------------- sources in the final input.json (step 4)
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for f, tag in ((FR, 'F'), (MC, 'M')):
    for block in final[f].split('\n\n'):
        n, body = block.split('. ', 1)
        PARA[tag + n] = (f, body)
SRC = {
    'SR-01.C1': [('F1', '白底页面')],
    'SR-01.C2': [('F1', '白底页面上只有四条一样大的横幅')],
    'SR-01.C3': [('F2', '页面任何宽度下都不会左右滚动')],
    'SR-01.C4': [('F2', '1280×900 这样的窗口里整摞完整显示，不出现滚动条')],
    'SR-01.C5': [('F2', '窗口矮了放不下时可以上下滚动')],
    'SR-02.C1': [('F1', '只有四条一样大的横幅')],
    'SR-02.C2': [('F1', '竖着叠成一摞')],
    'SR-02.C3': [('F1', '从下到上依次是 01、02、03、04'), ('F11', '顺序不变')],
    'SR-02.C4': [('F1', '相邻两条之间只留一道很窄的缝，大约是横幅高度的二十分之一')],
    'SR-02.C5': [('F1', '01 和 03 偏向页面左边')],
    'SR-02.C6': [('F1', '02 和 04 偏向页面右边')],
    'SR-02.C7': [('F1', '两边错开的距离大约是横幅宽度的三成')],
    'SR-02.C8': [('F1', '整摞连同圆片在页面里左右居中')],
    'SR-02.C9': [('F1', '上下也大致居中'), ('F11', '页面够高时整摞上下居中')],
    'SR-02.C10': [('F1', '页面足够宽时（大约比横幅宽 1.3 倍以上，常见的桌面窗口都是）')],
    'SR-03.C1': [('F10', '不再错开，左右对齐'), ('F11', '横幅铺满页面宽度')],
    'SR-03.C2': [('F10', '左右对齐后整摞居中')],
    'SR-03.C3': [('F10', '缝隙拉大到横幅高度的三成左右')],
    'SR-03.C4': [('F11', '相邻之间还是一道窄缝')],
    'SR-03.C5': [('F11', '最上面留一段空白')],
    'SR-04.C1': [('F4', '每条横幅背后都有一片很淡的灰黑色投影')],
    'SR-04.C2': [('F4', '每条横幅背后都有一片')],
    'SR-04.C3': [('F4', '从横幅下沿往下露出一小截')],
    'SR-04.C4': [('F4', '01、03 的偏左')],
    'SR-04.C5': [('F4', '02、04 的偏右')],
    'SR-04.C6': [('F4', '但基本不越过横幅两端')],
    'SR-04.C7': [('F4', '投影比横幅窄')],
    'SR-04.C8': [('F4', '边缘糊开看不出轮廓')],
    'SR-04.C9': [('F4', '大约是横幅高度的四分之一')],
    'SR-04.C10': [('F4', '很淡的灰黑色投影')],
    'SR-04.C11': [('F10', '其余的颜色、圆片样子、编号、投影和文字内容都和宽屏一样'), ('F11', '横幅的颜色、渐变、投影和文字内容都不变')],
    'SR-05.C1': [('F5', '另一头放标题和说明文字')],
    'SR-05.C2': [('F5', '01、03 在右端')],
    'SR-05.C3': [('F5', '02、04 在左端')],
    'SR-05.C4': [('F2', '宽差不多是高的 3 倍')],
    'SR-05.C5': [('F3', '圆角不大的长方形')],
    'SR-05.C6': [('F3', '没有边框')],
    'SR-05.C7': [('F3', '颜色是横向渐变，两头深、中间浅'), ('F3', '渐变几乎看不出来')],
    'SR-05.C8': [('F3', '01 是红色')],
    'SR-05.C9': [('F3', '02 是金黄色，中间是明亮的柠檬黄')],
    'SR-05.C10': [('F3', '03 是青绿色，中间是浅青绿')],
    'SR-05.C11': [('F3', '04 是灰褐色，中间是浅米灰')],
    'SR-05.C12': [('F1', '四条一样大的横幅')],
    'SR-05.C13': [('F2', '宽差不多是高的 3 倍')],
    'SR-05.C14': [('F2', '在 1280 宽的页面上大约占八分之三的宽度')],
    'SR-05.C15': [('F2', '横幅大小固定，不随页面缩放')],
    'SR-06.C1': [('F8', '文字那一头的上部是标题')],
    'SR-06.C2': [('F8', '一个去掉了颜色的灰色表情图标')],
    'SR-06.C3': [('F8', '标题前面紧挨着一个'), ('F11', '图标仍在标题前面')],
    'SR-06.C4': [('F8', '文字那一头的上部是标题，大约占横幅上面五分之二的高度')],
    'SR-06.C5': [('F8', '大约是横幅宽度的十五分之一：01、03 从横幅左端算')],
    'SR-06.C6': [('F8', '大约是横幅宽度的十五分之一'), ('F8', '02、04 从圆片右缘算')],
    'SR-06.C7': [('F8', '标题字大约是说明文字的 1.75 倍')],
    'SR-06.C8': [('F8', '和标题字差不多高')],
    'SR-06.C9': [('F8', '去掉了颜色的灰色表情图标')],
    'SR-06.C10': [('F8', '01 电脑鼠标图标')],
    'SR-06.C11': [('F8', '02 对勾')],
    'SR-06.C12': [('F8', '03 粗加号')],
    'SR-06.C13': [('F8', '04 五角星')],
    'SR-06.C14': [('F8', 'gingerbread'), ('F8', '标题都是小写')],
    'SR-06.C15': [('F8', 'ice cream'), ('F8', '标题都是小写')],
    'SR-06.C16': [('F8', 'lava cake'), ('F8', '标题都是小写')],
    'SR-06.C17': [('F8', 'macaroon'), ('F8', '标题都是小写')],
    'SR-07.C1': [('F9', '标题下面紧接着一段说明文字')],
    'SR-07.C2': [('F9', '标题下面紧接着一段说明文字'), ('F11', '编号下面依次是标题和说明文字')],
    'SR-07.C3': [('F9', '和标题左边对齐')],
    'SR-07.C4': [('F9', '普通正文大小')],
    'SR-07.C5': [('F9', '文字区大约是横幅宽度的五分之三')],
    'SR-07.C6': [('F9', '01 和 03 写的是“Cake cookie lemon drops muffin sugar plum. Liquorice pudding sugar plum topping macaroon pie chocolate.”')],
    'SR-07.C7': [('F9', '02 和 04 写的是“Cake muffin donut chocolate cake jelly sesame snaps wafer tart pie sweet roll muffin chupa chups.”')],
    'SR-08.C1': [('F9', '标题和说明文字都是白色')],
    'SR-08.C2': [('F9', '常规粗细的无衬线字'), ('F7', '无衬线数字')],
    'SR-08.C3': [('F9', '常规粗细')],
    'SR-08.C4': [('F9', '左对齐')],
    'SR-09.C1': [('F6', '圆片是米白色的正圆')],
    'SR-09.C2': [('F6', '上沿高出横幅大约五分之一个圆'), ('F10', '上沿照样高出横幅一截')],
    'SR-09.C3': [('F6', '它的下沿和横幅下沿齐平')],
    'SR-09.C4': [('F6', '横向大约有四成伸出横幅端头')],
    'SR-09.C5': [('F6', '圆片总在最上层，不被任何横幅挡住')],
    'SR-09.C6': [('F6', '大约是横幅高度的 1.25 倍')],
    'SR-09.C7': [('F6', '正圆')],
    'SR-09.C8': [('F6', '外圈有一道很细的浅米色描边')],
    'SR-09.C9': [('F6', '很细的浅米色描边')],
    'SR-09.C10': [('F6', '浅米色描边')],
    'SR-09.C11': [('F6', '圆片是米白色的')],
    'SR-09.C12': [('F6', '从上往下略微变暗')],
    'SR-09.C13': [('F6', '投出一片柔和的浅灰阴影')],
    'SR-09.C14': [('F6', '柔和的浅灰阴影')],
    'SR-09.C15': [('F6', '浅灰阴影，让紧挨着它的那一小段横幅略深一点')],
    'SR-09.C16': [('F6', '圆片往文字那一侧偏下'), ('F5', '01、03 在右端')],
    'SR-09.C17': [('F6', '圆片往文字那一侧偏下'), ('F5', '02、04 在左端')],
    'SR-09.C18': [('F7', '圆片正中是两位数编号 01 到 04')],
    'SR-09.C19': [('F7', '两位数编号 01 到 04')],
    'SR-09.C20': [('F7', '圆片正中')],
    'SR-09.C21': [('F7', '数字高度大约占圆片直径的五分之二')],
    'SR-09.C22': [('F7', '笔画细的无衬线数字')],
    'SR-09.C23': [('F7', '颜色和本条横幅两头的深色一样'), ('F7', '01 深红')],
    'SR-09.C24': [('F7', '颜色和本条横幅两头的深色一样'), ('F7', '02 深金黄')],
    'SR-09.C25': [('F7', '颜色和本条横幅两头的深色一样'), ('F7', '03 青绿')],
    'SR-09.C26': [('F7', '颜色和本条横幅两头的深色一样'), ('F7', '04 灰褐')],
    'SR-09.C27': [('F7', '圆片正中是两位数编号')],
    'SR-10.C1': [('F10', '横幅大小不变')],
    'SR-10.C2': [('F10', '01、03 的圆片右缘对齐横幅右端')],
    'SR-10.C3': [('F10', '02、04 的圆片左缘对齐横幅左端')],
    'SR-10.C4': [('F10', '文字区随之变窄，大约是横幅宽度的四成多')],
    'SR-10.C5': [('F10', '标题和说明文字都完整显示，不能被切掉'), ('F11', '文字完整显示')],
    'SR-10.C6': [('F10', '其余的颜色、圆片样子、编号、投影和文字内容都和宽屏一样')],
    'SR-11.C1': [('F11', '横幅铺满页面宽度')],
    'SR-11.C2': [('F11', '四角变成直角')],
    'SR-11.C3': [('F11', '高度随内容变化')],
    'SR-11.C4': [('F11', '圆片不再显示，只留编号')],
    'SR-11.C5': [('F11', '放在横幅左上角')],
    'SR-11.C6': [('F11', '只留编号：白色')],
    'SR-11.C7': [('F11', '大约是说明文字的 2.5 倍大')],
    'SR-11.C8': [('F11', '编号下面依次是标题和说明文字')],
    'SR-11.C9': [('F11', '标题大约是说明文字的 1.5 倍')],
    'SR-11.C10': [('F11', '两侧只留很窄的边，大约是页面宽度的五十分之一')],
    'SR-11.C11': [('F11', '横幅的颜色、渐变、投影和文字内容都不变')],
    'SR-11.C12': [('F12', '版式和上一段一样')],
    'SR-11.C13': [('F12', '编号、标题和说明文字再整体缩小到大约四分之三')],
    'DR-01.C1': [('M1', '鼠标悬停或点击都不会有变化')],
    'DR-01.C2': [('M1', '画面一直是静止的')],
}
INFER = {
    'SR-01.C2': '页面内容已用“只有”说全，只判页面级明显多出的内容',
    'SR-02.C10': '“大约比横幅宽 1.3 倍以上”时为错开的版式，1.5 倍宽仍在这个区间内',
    'SR-03.C1': '部分推断：窄屏横幅都铺满页面宽度，必然左右对齐、不错开',
    'SR-04.C2': '投影在横幅“背后”，所以被横幅挡住、不盖在横幅上',
    'SR-05.C4': '宽是高的 3 倍，必然是横向长方形',
    'SR-09.C16': '圆片往文字那一侧投阴影，01、03 的圆片在右端、文字在左边，所以阴影偏向页面左侧',
    'SR-09.C17': '圆片往文字那一侧投阴影，02、04 的圆片在左端、文字在右边，所以阴影偏向页面右侧',
    'SR-09.C27': '只写了圆片正中是编号；按用户选择（方案 2）放宽为只判明显多出的文字和图标',
}
for r in R:
    r['source_fields'] = []
    for e in r['mandatory_evidence']:
        eid = f"{r['id']}.{e['id']}"
        cites = SRC[eid]
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = '推断：由“' + e['source_quote'] + '”推出，' + INFER[eid] if eid in INFER else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]
assert set(SRC) == {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}, set(SRC) ^ {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}
assert set(INFER) <= set(SRC)

n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面背景、排列、滚动与静止', 'cap': 2, 'requirements': ['SR-01', 'SR-02', 'SR-03', 'DR-01']},
    {'id': 'M2', 'name': '投影', 'cap': 1, 'requirements': ['SR-04']},
    {'id': 'M3', 'name': '横幅（形状颜色、标题、说明文字、圆片与编号、各宽度下的变化）', 'cap': 7,
     'requirements': ['SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-250',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_draft',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs；S 指开头说明四种版式的一段）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效），推断出的条件在 source_basis 写明依据。'},
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出评测额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 09:13Z 看过第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；每份模型输出 Judge API 上限 3 元（用户原话）。'},
    'consistency_review': {'date': '2026-12-22', 'approved_by_user': '可以，按照这个方案改',
                           'changes': ['input 第 4 段去掉投影“略微歪着”和“大约四分之三宽”，改为“比横幅窄”；删去投影倾斜条件，投影宽度只判比横幅窄',
                                       'SR-05.C5 去掉圆角半径约为高度十分之一', 'SR-09.C9 去掉描边约为直径的百分之一',
                                       'SR-09.C27 放宽为只判明显多出的文字和图标（用户选方案 2）', 'SR-04.C10 去掉 input 没有的“半透明”',
                                       '全部条件的来源改到最终 input.json']},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 修复中等宽度文字被切）只用于第四步自测，不作要求来源。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'wide_xl': {'width': 1920, 'height': 1080},
                      'wide_short': {'width': 1280, 'height': 640}, 'wide_low': {'width': 720, 'height': 900},
                      'mid': {'width': 560, 'height': 900}, 'narrow': {'width': 400, 'height': 900}, 'tiny': {'width': 200, 'height': 600},
                      'note': 'input_full 用横幅宽度（约为 1280 宽页面的八分之三，GT 为 480）的倍数划分版式；720、560、400、200 分别约为 1.5、1.15、0.85、0.4 倍，都在各区间中部，不在切换点附近采样。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'resources': '没有外部资源；标题图标是表情符号，字形随系统字体不同。',
    },
    'measure_policy': {
        'left_right': '本案没有立体物体，左右上下都按页面方向。',
        'approximate': 'input_full 中的“约”和比例按清楚可辨的差别判，条件里写的界限只用来排除明显不符；第四步再按最终 input 的说法放宽。',
        'program_first': '尺寸、位置、颜色、文案、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '四条横幅（或几个视口、几类文字）相同的要求合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停/点击或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求作用在四条横幅（或三处缝隙、几个视口、几类文字）上时合为一条，只判一次、定一档；成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。数值不同的两个事实（如宽屏缝隙约二十分之一、中等宽度缝隙约十分之三）分开写。',
        'consequences': '由另一条件必然带来的结果不重复设条件：投影向外渐淡（边缘模糊）、说明文字在横幅下五分之三内（标题位置）、宽屏 3 行与中等宽度 4 行（文字区宽度）、04 圆片露在背景上与压住上方横幅的哪一段（交错与圆片所在端）、中等宽度圆片不再压住别的横幅（缝隙与高出量）、窄屏按页面宽度折行（占满宽度与窄边距）、标题左对齐（左边留白）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定上限（原话：“页面2 投影1 横幅7”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分（横幅、投影）划分，页面整体单列；各宽度下横幅之间的排列归 M1，横幅自身的变化归 M3。',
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
            '多余元素': '只由 SR-01.C2 判；缺少的元素由其存在条件判。',
            '横幅颜色 / 编号颜色': '横幅颜色由 SR-05 中四条按横幅分开的颜色条件判，编号颜色由 SR-09 中四条按横幅分开的编号颜色条件判。',
            '文字完整': '中等宽度和窄屏的裁切只由 ' + KEYS['complete'] + ' 判；宽屏文字位置和宽度由 SR-06、SR-07 判。',
            '各宽度与宽屏相同': KEYS['mid_same'] + '、' + KEYS['narrow_same'] + ' 只判没有被另外改动的外观；投影只由 ' + KEYS['shadow_other'] + ' 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of input_full.json items and of the final input.json paragraphs', 'every input_full item is covered by at least one rule', 'consistency review against GT renders (step 4)',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['GT self-test', 'Judge run', 'freeze', 'API calls']},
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
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {e['source_basis'] if e['source_basis'] != '明确写出' else e['source_quote']} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
    print(m['id'], sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements']))
