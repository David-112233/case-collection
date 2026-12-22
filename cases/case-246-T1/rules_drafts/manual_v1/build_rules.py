"""Build eval_rules.json and the listing part of review.md for case-246 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-246-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.3', '3.6'}  # section titles without a fact of their own
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m and m[1] not in HEADERS:
        ITEMS[m[1]] = (FR, m[2])
ITEMS['M'] = (MC, inp[MC])

COMPS = ['最下格', '第二格', '第三格', '第四格', '最上格']
LEGS = ['右前腿', '右后腿', '左前腿']
VP = {
    'wide': ('宽屏 1280×900 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'fill': ('1280×900 与 1920×1080 两个视口的默认状态。', 'default', ['wide', 'xwide']),
    'three': ('500×800、1280×900、1920×1080 三个视口的默认状态，对比同一对象的尺寸。', 'default', ['narrow', 'wide', 'xwide']),
    'zoom': ('宽屏 1280×900 默认状态；给 Judge 附书架整体和每个格子的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'idle': ('宽屏 1280×900；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×900；指针依次悬停在书架、书和墙面上、再点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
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


FINAL = [
 ('F1+F2', '页面就是房间的一个墙角', '由“页面就是房间的一个墙角”和第 3–9 段推出：页面内容已逐一列出，页面级的标题、说明文字和按钮不在其中；input 按 skill 不写排除句，本条从宽判'),
 ('F2', '摆在页面正中', None),
 ('F2', '摆在页面正中', None),
 ('F2', '整个场景的尺寸是固定的，不跟着页面缩放', None),
 ('F2', '书架差不多占页面一半宽', None),
 ('F2', '三分之二到四分之三高', None),
 ('F1+F2', '铺满整个画面', None),
 ('F2', '任何时候都不出现滚动条', None),
 ('F5', '画面里没有任何影子', None),
 ('F5', '墙、地板、书架和书的每个面都是干净的纯色，没有渐变和纹理', None),
 ('F1+F3', '一面灰褐色的后墙', '由“一面灰褐色的后墙”“背面朝着后墙”推出：墙是竖直的，书架背面朝着它'),
 ('F1', '左边和上方的大部分是一面灰褐色的后墙', None),
 ('F1', '一面灰褐色的后墙', None),
 ('F1', '右边大约三分之一宽是另一面墙', '“另一面墙”明确写出；与后墙垂直由“房间的一个墙角”推出（房间墙角的两面墙互相垂直）'),
 ('F1', '右边大约三分之一宽是另一面墙', None),
 ('F1', '颜色也是灰褐色', None),
 ('F1', '但更暗一些', None),
 ('F1', '大约在页面十分之七宽的位置', None),
 ('F1+F3', '下方是浅粉褐色的地板', None),
 ('F1', '从书架底下一直铺到页面左下、正下和右下的边缘', None),
 ('F1', '浅粉褐色的地板', None),
 ('F1', '比两面墙都亮', None),
 ('F1', '后墙和地板的交线', '由“后墙和地板的交线”“右墙和地板的交线”推出：墙面和地板都是平面，两个平面相交必然是直线'),
 ('F1', '后墙和地板的交线从页面左边缘靠下的地方斜着往右上方延伸，钻到书架后面', None),
 ('F1', '右墙和地板的交线从书架靠页面右侧那一头的腿旁边斜着往右下方去，一直到页面右边缘的下部', None),
 ('F3', '书架立在地板上', None),
 ('F3', '书架立在地板上', None),
 ('F3+F4', '背面朝着后墙', '由“背面朝着后墙”“我们从书架右前方的斜上方看过去”推出：背面朝后墙、从右前方看，正面朝页面右前方、右侧面朝页面左前方'),
 ('F3', '和后墙之间空出将近一个书架厚的距离', None),
 ('F3', '页面右侧那一头离右墙更近，只空出大约半个书架厚', None),
 ('F4+F6', '这是一个没有门的开放式书架', None),
 ('F4', '棱角分明的长方体', None),
 ('F4', '宽大约是高的 1.4 倍', None),
 ('F4', '进深只有宽的七分之一左右', None),
 ('F4', '我们从书架右前方的斜上方看过去', None),
 ('F4', '右侧面只是窄窄的一条', None),
 ('F4', '顶面也只露出一窄条', None),
 ('F4', '几乎看不出近大远小', '由“整体是个棱角分明的长方体”“几乎看不出近大远小”推出：立着的长方体在几乎没有近大远小时，竖棱在画面上是竖直的'),
 ('F4', '正面的上下边沿从页面左往右微微向上斜，大约 15 度', None),
 ('F4', '右侧面的上下边沿往右下斜得陡一些，大约 40 度', None),
 ('F4', '几乎看不出近大远小', None),
 ('F5', '书架整体是暖棕色', None),
 ('F5', '书架和书都是朝前的面最亮，侧面稍暗，顶面最暗', None),
 ('F5', '正面露出的板边是偏红的棕色', None),
 ('F6', '分成上下五个一样高的格子', None),
 ('F6', '分成上下五个一样高的格子', None),
 ('F6', '各块板露在正面的边一样宽', None),
 ('F6', '大约是格子高度的六分之一', None),
 ('F6', '书顶上方能看到近黑的背板', None),
 ('F6', '页面右侧那一头露出一条近黑的侧板内壁', None),
 ('F6', '书的前面露出一窄条深棕色的板面', None),
 ('F6', '左右两块侧板', '由“书架正面由顶板、底板、左右两块侧板和四块隔板分成上下五个一样高的格子”推出：侧板围住五个格子，必然从顶到底'),
 ('F7', '从这个角度能看到其中三条：页面左侧前后各一条，页面右侧一条', None),
 ('F7', '四条腿分别在书架底部四个角的正下方，外侧和书架外沿齐平', None),
 ('F7', '小方柱', None),
 ('F7', '露出地面的部分高和粗差不多', None),
 ('F7', '比隔板略粗一点', None),
 ('F7', '腿是近黑色的', None),
 ('F7', '朝前那一面稍亮一些，是深棕色', None),
 ('F8', '每排 24 本', None),
 ('F8', '从格子这头排到那头', None),
 ('F8', '书都是竖着放的薄长方块，棱角分明', None),
 ('F8', '每本一样宽', None),
 ('F8', '书脊宽大约是书高的五分之二', None),
 ('F8', '书有高有低', None),
 ('F8', '大约是格子高度的八九成，书顶和上面的板之间都留着一点空', None),
 ('F8', '书都是竖着放的薄长方块，棱角分明，书脊朝外', None),
 ('F8', '一本紧挨一本没有缝', None),
 ('F8', '一排书脊前后错落', None),
 ('F8', '最多缩进书架进深的六分之一左右', None),
 ('F9', '每本书都是一种颜色', None),
 ('F5+F8', '书架和书都是朝前的面最亮，侧面稍暗，顶面最暗', None),
 ('F9', '颜色偏暗但很饱和，像深色的彩虹', None),
 ('F9', '书上没有字和花纹', None),
 ('F9', '一本接一本慢慢过渡', None),
 ('F9', '最下格从暗红、橙过渡到暗黄（橄榄色）', None),
 ('M', '画面一直是静止的', None),
 ('M', '没有交互', None),
]

# ================================================================ static
req('SR-01', '页面整体：组成、位置、大小、视口与光照', 'page', 'region')
ev('1.2', '没有文字、按钮和其他元素', '页面上没有明显多出来的页面级内容：标题、说明文字、按钮或其他控件。书架、墙面和书上的小装饰不在本条判。', PJ)
ev('1.3', '左右、上下都基本居中', '书架在页面中左右基本居中：书架左右两端到页面左右边缘的距离大致相等；明显偏到页面一侧不满足。', PJ)
ev('1.3', '左右、上下都基本居中', '书架在页面中上下基本居中：书架顶端到页面上边、腿底到页面下边的距离大致相等；明显偏上或偏下不满足。', PJ)
ev('1.4', '场景尺寸固定，不随页面宽高缩放', '三个视口下书架在画面上的宽度相同，没有随页面变窄而缩小、随页面变宽而放大。', P, 'three',
   members=['500 宽', '1280 宽', '1920 宽'],
   note='“页面变窄时书架两端被裁掉”由尺寸固定加窄屏比书架窄必然带来，不另设条件。')
ev('1.4', '书架宽约为页面宽度的一半', '1280 宽下书架（含右侧面）宽约为页面宽度的一半；不到三分之一或超过四分之三不满足。', PJ)
ev('1.4', '高约占页面高度的三分之二到四分之三', '1280×900 下书架从顶面到腿底的高度约占页面高度的三分之二到四分之三；不到一半或超出页面不满足。', PJ)
ev('1.1+1.4', '铺满整个页面', '房间铺满整个页面：两个视口下墙和地板盖住整个视口，画面边缘没有露出别的底色、空白或房间外的东西。', PJ, 'fill',
   members=['1280 宽', '1920 宽'])
ev('1.4', '不出现滚动条', '三个视口下页面都没有横向或竖向滚动条，也不能滚动。', P, 'three', members=['500 宽', '1280 宽', '1920 宽'])
ev('1.6', '没有投影', '画面中没有投影：书架、腿和书都不在地板、墙面或其他物体上投出影子。', J)
ev('1.6', '每个面都是均匀的纯色，没有渐变和纹理', '墙面、地板、书架的每个面和每本书的每个面都是均匀的纯色，没有渐变、木纹、花纹或其他纹理；出现明显渐变或纹理按出错的对象计。', J, 'zoom',
   members=['墙面', '地板', '书架', '书'])

req('SR-02', '房间：后墙、右墙、墙角、地板和交线', 'room', 'region')
ev('2.1+1.1', '竖直的平面，与书架背面平行', '书架后面有一面竖直的墙（后墙），与书架背面平行。', J, key='backwall')
ev('1.1+2.1', '页面左侧和上方的大部分是一面灰褐色的后墙', '后墙占页面左侧和上方的大部分，从书架后面一直延伸到页面左边缘和上边缘。', PJ)
ev('1.1+2.1', '灰褐色', '后墙是灰褐色（偏灰的暗褐色）；明显的冷色、亮色、白色或黑色不满足。', PJ)
ev('2.2+1.1', '竖直的平面，与后墙垂直', '页面右侧有另一面竖直的墙（右墙），与后墙垂直相交。', J, key='rightwall')
ev('2.2', '占页面右侧约三分之一宽', '右墙在 1280 宽下占页面右侧约三分之一宽；窄到不到六分之一或宽到超过一半不满足。', PJ)
ev('2.2+1.1', '比后墙暗的灰褐色', '右墙也是灰褐色，与后墙同一色系；换成别的色系不满足。', PJ)
ev('2.2+2.1+1.1', '比后墙暗的灰褐色', '右墙明显比后墙暗；比后墙亮或一样亮不满足。', PJ)
ev('2.3', '位于页面约十分之七宽处', '两面墙相交成一条竖直的墙角线，位于页面约十分之七宽处，从书架顶面右端（页面右侧那端）附近向上到页面上边缘；墙角明显偏到页面中线以左、或在书架右端以外很远不满足。', PJ)
ev('2.4+1.1', '水平铺开', '下方有一块水平铺开的地板，书架立在上面。', J, key='floor')
ev('2.4', '从书架下方向页面左下、正下和右下延伸到页面边缘', '地板从书架下方向页面左下、正下和右下延伸到页面边缘，占满页面下部。', PJ)
ev('2.4+1.1', '浅粉褐色', '地板是浅粉褐色；冷色、纯白、灰色或明显的黄木色不满足。', PJ)
ev('2.4', '比两面墙都亮', '地板比两面墙都亮；比任一面墙暗或一样亮不满足。', PJ)
ev('2.5', '都是直线', '墙与地板的两条交线都是直线，没有弯折或断开。', J, members=['后墙与地板', '右墙与地板'])
ev('2.5', '后墙与地板的交线从页面左边缘靠下处向页面右上方斜着延伸，进入书架后面', '后墙与地板的交线从页面左边缘靠下处向页面右上方斜着延伸，进入书架后面；水平、向右下斜或在页面上半部不满足。', PJ)
ev('2.5', '右墙与地板的交线从书架左端的腿旁向页面右下方斜着延伸到页面右边缘的下部', '右墙与地板的交线从书架左端（页面右侧那端）的腿旁向页面右下方斜着延伸，到达页面右边缘的下部；向右上斜或离书架很远不满足。', PJ)

req('SR-03', '书架：整体、在房间里的位置、视角、颜色与分格', 'bookshelf')
ev('1.2', '一个立在地板上、摆满书的书架', '画面中有一个书架。', J, key='shelf')
ev('1.2', '立在地板上', '书架立在地板上：腿底落在地板上，没有悬空。', J)
ev('1.3+2.1+3.1.2', '背面朝着后墙', '书架背面朝着后墙并与它平行，正面朝向页面右前方、右侧面朝向页面左前方；正面正对观者、侧对后墙或背面朝外不满足。', J,
   note='朝向只判一次：1.3 的“背面朝着后墙”、2.1 的“与书架背面平行”和 3.1.2 的朝向是同一事实。')
ev('1.3', '与后墙之间隔着一段距离，约为书架厚度的八成', '书架背面与后墙之间空出将近一个书架厚的距离；紧贴后墙或远离超过两个书架厚度不满足。', J)
ev('1.3', '离右墙更近，约为书架厚度的一半', '书架左端（页面右侧那端）离右墙约为书架厚度的一半，比背面离后墙更近；贴住右墙、比离后墙还远或远离墙角不满足。', J)
ev('3.1.1+3.3.2', '开放式的长方体书架，没有门', '书架是开放式的长方体，正面没有门或挡板，格子前面敞开。', J)
ev('3.1.1', '棱角分明，没有圆角', '书架的棱角分明，没有圆角。', J)
ev('3.1.1', '宽约为高的 1.4 倍', '不算腿时书架宽约为高的 1.4 倍，是横向偏宽的长方体；比高还窄或宽超过高的 2 倍不满足。', PJ)
ev('3.1.1', '厚度（前后深）约为宽度的七分之一', '书架厚度（前后深）约为宽度的七分之一，是比较浅的书架；厚度超过宽度的三分之一或薄得像一块板不满足。', J)
ev('1.5+3.1.3', '能看到书架的顶面、正面和右侧面', '视线从斜上方俯视，能看到书架的顶面；平视或仰视、看不到顶面不满足。', J,
   note='能看到正面和右侧面、看不到左侧面由 C3 的朝向必然带来，不另设条件。')
ev('3.1.3', '右侧面很窄，宽度约为正面宽度的十二分之一', '右侧面在画面上只是窄窄的一条，比正面窄得多；宽到超过正面宽度的四分之一不满足。', PJ)
ev('3.1.3', '顶面露出窄窄一条，约为正面高度的十分之一', '顶面在画面上只露出窄窄一条；看不到或宽到超过正面高度的四分之一不满足。', PJ)
ev('3.1.4', '竖直的棱边在画面上保持竖直', '书架竖直的棱边在画面上保持竖直；明显向一侧倾倒或上下收拢不满足。', PJ)
ev('3.1.4', '正面的上下边沿向上斜约 15 度', '沿页面从左到右，正面的上下边沿向上斜约 15 度；水平、向下斜或超过 30 度不满足。', PJ)
ev('3.1.4', '右侧面的上下边沿向下斜约 40 度', '沿页面从左到右，右侧面的上下边沿向下斜约 40 度；水平、向上斜或接近竖直不满足。', PJ)
ev('1.5', '几乎看不出近大远小', '几乎看不出近大远小：书架页面左右两端的正面高度大致相同；一端明显比另一端高不满足。', PJ)
ev('3.2', '整个书架都是深浅不同的暖棕色', '整个书架（顶面、侧面、板材边缘、背板）都是深浅不同的暖棕色；出现明显的灰色、冷色、白色或浅木色不满足。', PJ)
ev('3.2+1.6', '顶面为深棕色，最暗', '书架三个可见面的明暗：正面露出的板材边缘最亮，右侧面稍暗，顶面最暗；顺序不对或三个面一样深不满足。', PJ,
   note='1.6“书架和书都是正面最亮、侧面稍暗、顶面最暗”在书架上由本条判，在书上由 SR-06.C2 判。')
ev('3.2', '正面露出的板材边缘为偏红的棕色', '正面露出的板材边缘是偏红的棕色。', PJ)
ev('3.3.2+3.3.1', '分成五个等高的格子', '书架正面从上到下被顶板、四块隔板和底板分成五个格子；格子数不对不满足。', PJ, key='comps')
ev('3.3.2', '五个等高的格子', '五个格子等高；某一格明显高于或矮于其他格不满足。', PJ, members=COMPS)
ev('3.3.3', '顶板、隔板、底板和两块侧板在正面露出的边缘宽度相同', '顶板、隔板、底板和两块侧板在正面露出的边缘宽度相同；某块明显更宽或更窄不满足。', PJ,
   members=['顶板', '隔板', '底板', '两块侧板'],
   note='“连成一个围住每个格子的偏红棕色框”由各板都有边缘、宽度相同、颜色由 C19 判必然带来，不另设条件。')
ev('3.3.3', '约为格子高度的六分之一', '板材边缘宽度约为格子高度的六分之一；细到几乎看不见或宽到超过格子高度的三分之一不满足。', PJ)
ev('3.3.4+3.2', '书顶上方露出近黑的背板', '每个格子里书顶上方露出近黑的深棕色背板；背板看不见（格子后面透出墙）、或是浅色不满足。', J, 'zoom', members=COMPS)
ev('3.3.4', '每个格子靠页面右侧的一端露出近黑的左侧板内壁', '每个格子靠页面右侧的一端露出一条近黑的左侧板内壁。', J, 'zoom', members=COMPS)
ev('3.3.4', '书前面露出一窄条深棕色的板面', '每个格子里书的前面露出一窄条深棕色的板面（下层板的上表面）。', J, 'zoom', members=COMPS)
ev('3.5', '从顶面一直到底板', '右侧面是一整块，从顶面一直延伸到底板；只到某一格、或中间断开不满足。', J)

req('SR-04', '书架的腿', 'bookshelf.legs')
ev('3.6.1+3.1.1', '画面上能看到三条', '画面上能看到书架底部的三条腿：页面左侧前后各一条，页面右侧一条；缺少的按缺的条数计。', J, 'zoom', members=LEGS, key='legs')
ev('3.6.1', '分别在书架底部四角的正下方，外侧与书架的外沿齐平', '每条腿在书架底部一角的正下方，外侧与书架外沿齐平；缩进到书架中部或伸出书架外不满足。', J, 'zoom', members=LEGS,
   note='“右后腿在画面上偏上、偏左”和“左后腿被挡住”由腿在四角加视角必然带来，不另设条件。')
ev('3.6.2', '短小的方柱', '腿是方柱，横截面为方形；圆柱、锥形或带装饰的腿不满足。', J, 'zoom', members=LEGS)
ev('3.6.2', '露出地面的高度与粗细相同', '腿露出地面的高度与粗细相同，是短小的一截；细长的柱子（高度超过粗细的 2 倍）或扁得几乎看不见不满足。', J, 'zoom', members=LEGS)
ev('3.6.2', '粗细略大于隔板厚度', '腿的粗细略大于隔板（正面露出的板材边缘）的厚度；不到板厚的一半或超过板厚的 3 倍不满足。', J, 'zoom')
ev('3.6.3+3.2', '近黑色', '腿是近黑色。', PJ, 'zoom', members=LEGS)
ev('3.6.3', '朝前的一面略亮，为深棕色', '腿朝前的一面比其他面略亮，为深棕色。', J, 'zoom', members=LEGS)

req('SR-05', '书：数量、形状、大小与排列', 'books')
ev('4.1', '每个格子一排 24 本', '每个格子里有一排 24 本书；某格数量不对按出错的格数计。', PJ, 'zoom', members=COMPS, key='books',
   note='“五格共 120 本”由每格 24 本必然带来，不另设条件。')
ev('4.1', '每格都摆满，一排书从格子的一端排到另一端', '每格都摆满：一排书从格子的一端排到另一端，两端没有明显空出一段。', J, 'zoom', members=COMPS)
ev('4.2', '竖立的薄长方体，棱角分明，没有圆角', '每本书是薄长方体，棱角分明，没有圆角。', J, 'zoom')
ev('4.2', '所有书宽度相同', '所有书的书脊宽度相同。', J, 'zoom')
ev('4.2', '书脊宽约为书高的五分之二', '书脊宽约为书高的五分之二；宽到接近书高或细到像一条线不满足。', J, 'zoom')
ev('4.2', '书高略有参差', '书高略有参差，不是一样高；参差大到有的书比别的矮一半以上不满足。', J, 'zoom')
ev('4.2', '在格子内高的八成多到九成多之间，书顶和上方的板之间都留有空隙', '书高大约是格子高度的八九成，每本书的书顶和上方的板之间都留有空隙；顶到上方的板或矮到不到格子高度的三分之二不满足。', J, 'zoom', members=COMPS)
ev('4.3', '全部竖直站立，书脊朝前，没有倾斜或平放的书', '书全部竖直站立，书脊朝前；出现倾斜、平放或书脊朝侧面的书不满足。', J, 'zoom')
ev('4.3', '左右紧挨着，中间没有空隙', '同一排的书左右紧挨着，中间没有空隙。', J, 'zoom', members=COMPS)
ev('4.3', '一排书脊前后错落，不在一条线上', '书的前后位置不一：有的书脊几乎与板材前沿齐平，有的往里缩，一排书脊前后错落；全部齐平在一条线上不满足。', J, 'zoom', members=COMPS)
ev('4.3', '最多约为书架厚度的六分之一', '书往里缩进最多约为书架厚度的六分之一，没有书伸出板材前沿；缩进到书架一半以上或伸出前沿不满足。', J, 'zoom', members=COMPS)

req('SR-06', '书的颜色', 'books.color')
ev('4.5', '每本书是一种颜色', '每本书是一种颜色（书脊上没有两种以上的颜色或色块）。', J, 'zoom')
ev('4.5+1.6+4.4', '书脊最亮，侧面稍暗，书顶最暗', '每本书书脊最亮，露出的侧面稍暗，书顶最暗；三个面一样深或顺序不对不满足。', J, 'zoom',
   note='4.4 的“可见面”由书架视角和前后错落必然带来，不另设条件；露出的侧面在这里判明暗。')
ev('4.5', '所有颜色都偏暗，饱和度较高', '所有书的颜色都偏暗、饱和度较高，看上去像深色的彩色；鲜亮的高亮色、粉彩色或灰暗得看不出色相不满足。', PJ, 'zoom')
ev('4.5', '书上没有文字、书名或花纹', '书上没有文字、书名、标签或花纹。', J, 'zoom')
ev('4.6', '相邻两本只差一点', '书的颜色逐本渐变：相邻两本只差一点，没有明显跳色或几本同色成块。', PJ, 'zoom')
ev('4.6.1+4.6.2+4.6.3+4.6.4+4.6.5+4.6', '暗红 → 橙 → 暗黄（橄榄色）',
   '各格的色段，每格都从页面左侧排到页面右侧：最下格暗红→橙→暗黄（橄榄色），第二格黄绿→绿，第三格绿→青→偏青的蓝，第四格蓝→蓝紫→紫，最上格紫→品红→暗红，最后一本回到接近最下格第一本的暗红。某格色段不对或方向反了按出错的格数计。', PJ, 'zoom', members=COMPS,
   note='4.6 的“正好一整圈”和“从最下格开始、逐格向上、每格从页面左侧到右侧”的走向由五格色段必然带来，不另设条件，避免同一错误扣两次。')

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M', '整个画面始终静止，没有动画', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M', '鼠标悬停或点击都不会引起任何变化', '指针悬停在书架、书或墙面上、点击它们之后，画面没有变化（书不抽出、不高亮、不弹出内容）。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
DROPPED = {'3.4': '第四步按用户确认删除 SR-03.C27（排除项从宽，不判书架上的小装饰）'}
missing = [k for k in ITEMS if k not in used and k not in DROPPED]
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
    pre(KEYS['shelf'], ids('SR-03', KEYS['shelf']) + ids('SR-04') + ids('SR-05') + ids('SR-06') + ['SR-01.C2', 'SR-01.C3', 'SR-01.C4', 'SR-01.C5', 'SR-01.C6'],
        '确认画面中没有书架'),
    pre(KEYS['comps'], ['SR-03.C21', 'SR-03.C24', 'SR-03.C25', 'SR-03.C26'], '确认书架没有分格；格子数不对时照常判已有的格子'),
    pre(KEYS['legs'], ids('SR-04', KEYS['legs']), '确认缺少某条腿时，只阻断与该条腿有关的成员'),
    pre(KEYS['books'], ids('SR-05', KEYS['books']) + ids('SR-06'), '确认书架上没有书；某格数量不对时照常判已有的书'),
    pre(KEYS['backwall'], ['SR-02.C2', 'SR-02.C3', 'SR-02.C7', 'SR-02.C8', 'SR-02.C12', 'SR-02.C13', 'SR-02.C14', 'SR-03.C3', 'SR-03.C4'], '确认没有后墙'),
    pre(KEYS['rightwall'], ['SR-02.C5', 'SR-02.C6', 'SR-02.C7', 'SR-02.C8', 'SR-02.C12', 'SR-02.C13', 'SR-02.C15', 'SR-03.C5'], '确认没有右墙'),
    pre(KEYS['floor'], ['SR-02.C10', 'SR-02.C11', 'SR-02.C12', 'SR-02.C13', 'SR-02.C14', 'SR-02.C15', 'SR-03.C2'], '确认没有地板'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面整体与静止', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '房间', 'cap': 1.0, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '书架', 'cap': 3.5, 'requirements': ['SR-03', 'SR-04']},
    {'id': 'M4', 'name': '书', 'cap': 4.5, 'requirements': ['SR-05', 'SR-06']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

FINAL_INPUT = CASE / 'input.json'
fin = json.loads(FINAL_INPUT.read_text(encoding='utf-8'))
PARA = {f"F{i}": t.split('. ', 1)[1] for i, t in enumerate(fin['functional_requirements'].split('\n\n'), 1)}
PARA['M'] = fin['motion_constraints']
allev = [e for r in R for e in r['mandatory_evidence']]
assert len(allev) == len(FINAL), (len(allev), len(FINAL))
for e, (refs, quote, basis) in zip(allev, FINAL):
    refs = refs.split('+')
    assert quote in PARA[refs[0]], (e['target'], refs, quote)
    e['source_refs'] = refs
    e['source_quote'] = quote
    e['source_fields'] = sorted({'motion_constraints' if x == 'M' else 'functional_requirements' for x in refs})
    e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
used_f = {x for e in allev for x in e['source_refs']}
assert set(PARA) <= used_f, set(PARA) - used_f

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-246',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 08:56Z 确认第四步修改后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三个被测模型的输出走 Judge API，每份上限 3 元（用户原话）。'},
    'input_sha256': hashlib.sha256(FINAL_INPUT.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'input_approved',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-22 原话：“按方案改”），来源改为最终 input.json 的段落（F=功能，M=动效），推断的条件写明由哪句推出。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '最终 input.json 的全部需求（最初依据 input_full.json），每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 删外链 normalize.css、加长墙和地板）只用于第四步自测，不作要求来源。',
        'model_outputs': '冻结时尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 500, 'height': 800},
                      'note': '默认在 1280×900（评测策略视口）核对；1920 与 500 只用于尺寸固定、铺满页面和滚动条三条。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'browser_args_note': '必须用软件渲染参数：不加时无头 Chromium 会丢掉一块后墙，画面不对。',
        'detail_crops': '书、板材边缘、背板和腿较小，给 Judge 附书架整体和每个格子的 3 倍放大截图。',
        'resources': '无外部资源。',
    },
    'measure_policy': {
        'left_right': '书架和书的左右以书架自身为准：书架的右侧面在页面左侧、左端在页面右侧；条件里写“页面左侧/右侧”时指画面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，条件里写的界限只用来排除明显不符；第三步换成大致说法的数值，规则已在第四步放宽到同样的说法。',
        'exclusions': 'input 没有明说的排除项从宽判：只判明显多出的页面级标题、文字和控件，不判书架、墙面和书上的小装饰。',
        'program_first': '尺寸、位置、角度、颜色、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '同一要求作用在五个格子、三条可见的腿、几个视口或几类对象上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'parallel': '同一要求作用在五个格子、三条腿、几个视口或几类对象上时合为一条，只判一次、定一档；成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。',
        'book_colors': '书的颜色按事实分三条：相邻只差一点（SR-06.C5）、各格色段与走向（C6，成员为五个格子）、偏暗高饱和（C3）；一整圈和逐格走向由 C6 带来，不另设；120 本书不逐本设条件。',
        'consequences': '由另一条件必然带来的结果不重复设条件：窄屏裁掉书架两端（尺寸固定）；五格共 120 本（每格 24 本）；每格是横向长条、边缘连成框（比例、分格与边缘宽度）；右后腿偏上偏左、左后腿被挡（腿在四角加视角）；书的可见面（视角加前后错落）；书架能看到正面和右侧面（朝向）；书的颜色一整圈与走向（五格色段）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（对“模块上限按 1/1/3.5/4.5 定可以吗？”答“可以”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分（房间、书架、书）划分，页面整体单列。',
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
            '多余元素': '只由 SR-01.C1 判；缺少的对象由各自的存在条件判。',
            '书架朝向': '只由 SR-03.C3 判（1.3、2.1、3.1.2 是同一事实）。',
            '明暗顺序': '书架由 SR-03.C18 判，书由 SR-06.C2 判，是两个对象。',
            '纯色无纹理': '只由 SR-01.C10 判，各对象颜色条件不再判渐变。',
            '尺寸固定 / 铺满 / 滚动条': 'SR-01.C4 比较三个视口的书架宽度，SR-01.C7 看 1280 与 1920 下墙和地板是否铺满，SR-01.C8 看滚动条。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of input.json paragraphs (step 4)', 'input_full refs kept for traceability', 'consistency review against GT render (step 4)', 'every input_full item is covered by at least one rule',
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
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input_full | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
