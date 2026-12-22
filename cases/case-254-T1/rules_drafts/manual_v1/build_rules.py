"""Build eval_rules.json and the listing part of review.md for case-254 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-254-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m and '：' in m[2]:  # subsection titles such as "7.4 帆" carry no fact of their own
        ITEMS[m[1]] = (FR, m[2])
for line in inp[MC].splitlines():
    m = re.match(r'(\d+)\. (.+)', line)
    if m:
        ITEMS['M' + m[1]] = (MC, m[2])

VP = {
    'wide': ('1280×900 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'two': ('1280×900 与 1600×900 两个视口的默认状态，对比同一对象的大小和位置。', 'default', ['wide', 'wide2']),
    'zoom': ('1280×900 默认状态；给 Judge 附灯塔顶部、塔底与礁石、帆船三处的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'idle': ('1280×900；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('1280×900；指针依次悬停在灯塔、光束、月亮、帆船上，再在页面中央点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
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
req('SR-01', '页面、天空背景、前后层次与滚动', 'page', 'region')
ev('1.1', '天空从页面顶部的深藏青色，向下逐渐过渡', '天空是从上到下平滑过渡的竖直渐变，上深下浅；纯色、横向渐变或上浅下深不满足。', PJ)
ev('1.1', '没有纹理', '天空上没有纹理、噪点或图案。', J)
ev('1.1', '页面顶部的深藏青色', '天空最上端是深藏青色（很深的蓝紫）；纯黑、灰色或明显偏亮不满足。', PJ)
ev('1.1', '中部的蓝紫色', '天空中部是蓝紫色（偏紫的蓝）；灰色、纯蓝绿或暖色不满足。', PJ)
ev('1.1', '接近海平线处变成浅天蓝色', '天空靠近海平线的部分是浅天蓝色，比上方明显浅；仍是深色或变成暖色（如晚霞的橙红）不满足。', PJ)
ev('1.2', '没有文字、按钮或其他元素', '页面上没有文字、按钮，也没有明显多出来的物体（云、飞鸟、第二座灯塔、第二艘船等）。各对象自身多出的小细节不影响本条。', PJ)
ev('1.3', '礁石和灯塔在最前面', '礁石和灯塔画在天空和海面前面：海平线不从塔身上穿过，塔身和礁石不透出后面的天空和海面。水波纹、星星与灯塔的前后由各自的条件判。', PJ)
ev('1.6', '都按固定大小绘制，不随页面宽度缩放', '页面从 1280 宽变到 1600 宽时，以下对象的大小不变：灯塔、礁石、远山、海面高度、帆船、月亮、水波纹。随宽度等比放大或缩小不满足。', P, 'two',
   members=['灯塔', '礁石', '远山', '海面高度', '帆船', '月亮', '水波纹'])
ev('1.7', '不出现滚动条', '两个视口下画面都正好铺满一屏，没有滚动条，也不能滚动。', P, 'two', members=['1280×900', '1600×900'])

req('SR-02', '星星', 'stars', 'element')
ev('2.1+1.2', '数十颗', '天空中有数十颗星星；没有星星、只有几颗或密到上百颗以上不满足。', PJ, key='stars')
ev('2.1+1.4', '不规则地散布在整片天空中，疏密不一', '星星不规则地散布在整片天空，疏密不一；排成整齐格子，或只挤在一小块区域不满足。', J)
ev('1.6', '星星和水波纹的横向位置按页面宽度的比例分布', '页面从 1280 宽变到 1600 宽后，星星仍铺满整个宽度，右侧新增的区域也有星星；只留在原来的 1280 宽范围内不满足。', PJ, 'two')
ev('2.1+1.3', '落在海面、远山、灯塔位置的被挡住', '星星在最后面：海面、远山、灯塔、月亮的范围内看不到星星压在它们上面。', PJ)
ev('2.2', '都很小', '星星都很小，最大的直径也只有月亮直径的约二十分之一；有星星大到超过月亮直径的十分之一不满足。', PJ)
ev('2.2', '大小不一', '星星大小不一，有大有小；全部一样大不满足。', PJ)
ev('2.3', '圆点', '星星是圆点；五角星、十字形或方块图案不满足。', J)
ev('2.3', '浅紫色', '星星是浅紫色（偏紫的浅色）；纯白、黄色或其他色系不满足。', PJ)

req('SR-03', '月亮', 'moon', 'element')
ev('3.1+1.4', '页面右上方', '页面右上方有一个月亮；没有月亮或在页面左侧、下半部不满足。', PJ, key='moon')
ev('1.6', '月亮上沿约在页面高度的四分之一处', '月亮上沿约在页面高度的四分之一处；贴近页面顶边或低于页面高度一半不满足。', PJ)
ev('1.6', '右侧与页面右边缘的距离约为页面宽度的十分之一', '两个视口下，月亮右侧与页面右边缘的距离都约为页面宽度的十分之一，随页面变宽而变大；贴着右边缘或固定不变不满足。', PJ, 'two')
ev('3.2', '直径比塔身的宽度略小', '月亮直径比塔身的宽度略小；比塔身宽，或小到不到塔身宽度的一半不满足。', PJ)
ev('3.3', '正圆', '月亮是正圆；月牙、椭圆或多边形不满足。', PJ)
ev('3.3', '均匀的浅紫白色', '月亮本身是浅紫白色；黄色、橙色或明显的灰色不满足。', PJ)
ev('3.3', '均匀的', '月亮圆面颜色均匀，没有环形山、斑纹或明显的渐变。', J)
ev('3.3', '边缘清晰', '月亮圆面的边缘清晰，能看出圆的轮廓；整个月亮糊成一团光不满足。', J)
ev('3.4', '月亮四周有一圈柔和的白色光晕', '月亮四周有一圈柔和的光晕，向外逐渐消散；没有光晕或是一圈清晰的实线圆环不满足。', J, key='glow')
ev('3.4', '白色光晕，外圈略带一点青色', '光晕是白色的，外圈略带一点青色；黄色、橙色或其他色系的光晕不满足。', PJ)
ev('3.4', '光晕向外延伸的宽度约为月亮的半径', '光晕向外延伸的宽度约为月亮的半径；只有细细一圈，或扩散到超过月亮直径的两倍不满足。', J)

req('SR-04', '远山', 'mountains', 'element')
ev('4.1+1.2', '四座', '海平线上方有一组远山，共四座；没有远山或数量不是四座不满足。', PJ, key='mountains')
ev('4.2+1.4+1.6', '右端接近页面右边缘，只留一小段空隙', '两个视口下，整组远山都在页面右侧，右端接近页面右边缘，只留一小段空隙；在页面中间或左侧，或离右边缘很远不满足。', PJ, 'two')
ev('4.1+1.3', '底部都被海面挡住', '四座山的底部都被海面挡住，看不到山脚；山脚露在海面上或山浮在天空中不满足。', PJ)
ev('4.1', '前后交叠成一组', '四座山前后交叠成一组，相邻的山互相遮挡一部分；彼此分开、互不重叠不满足。', J)
ev('4.2', '最高的一座、较矮的一座、第二高的一座', '从页面左侧到右侧的三座大山，高低依次为最高、较矮、第二高；顺序不同不满足。', PJ)
ev('4.3', '中间一座和右边一座略矮', '中间一座和右边一座只比最高的一座略矮，三座大山高度相差不大；矮到不足最高那座的三分之二不满足。', PJ)
ev('4.2', '最矮最小的第四座在第二、三座之间偏右', '最小的第四座在第二、三座之间偏右的位置。', PJ)
ev('4.2', '位于最前面', '最小的第四座在最前面，盖住身后的山坡；被其他山挡住不满足。', J)
ev('4.2', '中间较矮的那座在左右两座的前面', '中间较矮的那座在左右两座大山的前面，盖住它们相邻的山坡。', J)
ev('4.3', '最高的一座露出海平线的高度约为灯塔塔身高度的三分之一多一点', '最高的一座露出海平线的高度约为塔身高度的三分之一多一点；不到四分之一或超过塔身高度的一半不满足。', PJ)
ev('4.3', '最前面的小山高度不到最高那座的一半', '最前面的小山露出的高度不到最高那座的一半。', PJ)
ev('4.3', '整组宽度约为塔身高度的 1.4 倍', '整组远山的宽度约为塔身高度的 1.4 倍；比塔身高度还窄或超过两倍不满足。', PJ)
ev('4.4', '都是等腰三角形', '每座山都是左右对称的等腰三角形；圆丘、不规则山脊或明显歪斜不满足。', J, members=['四座山'])
ev('4.4', '山顶尖角约 90 度', '每座山的山顶尖角约为直角；尖锐细高（明显小于直角）或扁平（明显大于直角）不满足。', PJ, members=['四座山'])
ev('4.4', '山坡是笔直的斜线', '山坡是笔直的斜线，没有起伏和锯齿。', J, members=['四座山'])
ev('4.4', '没有起伏和纹理', '山体上没有纹理、积雪、树木等图案。', J)
ev('4.5', '上部是较深的蓝紫色', '山的上部是较深的蓝紫色。', PJ, members=['四座山'])
ev('4.5', '到底部变成与海平线附近天空相近的浅天蓝色', '山向下逐渐变浅，到底部变成与海平线附近天空相近的浅天蓝色，像被雾气淡化；上下一样深或底部变深不满足。', PJ, members=['四座山'])
ev('4.5', '没有描边', '山与山交叠处只靠颜色深浅区分，没有描边线。', J)

req('SR-05', '海面', 'sea', 'region')
ev('5.1+1.2+1.4', '占满页面底部，宽度与页面相同', '页面底部有一片海面，宽度与页面相同；没有海面或只占一部分宽度不满足。', PJ, key='sea')
ev('1.5', '海面约占页面下部五分之一', '1280×900 下海面高度约为页面高度的五分之一；不到十分之一或超过三分之一不满足。', P)
ev('5.2', '海平线处是明亮的青色', '海面最上端（海平线处）是明亮的青色。', PJ)
ev('5.2', '比上方的天空更亮，形成清楚的海平线', '海平线处的海面比紧挨着的天空更亮，形成一条清楚的横向分界；海天颜色连成一片看不出海平线不满足。', PJ)
ev('5.2', '向下依次过渡到蓝紫色、深紫蓝色', '海面从海平线向下逐渐过渡，中间经过蓝紫色、深紫蓝色；纯色海面或上深下浅不满足。', PJ)
ev('5.2', '到页面底部为深藏青色', '海面在页面底部是深藏青色。', PJ)

req('SR-06', '水波纹', 'waves', 'element')
ev('5.3.1', '约三十条', '海面上有约三十条水波纹；没有，或少于十条、多于六十条不满足。', PJ, key='waves')
ev('5.3.1', '散布在整片海面上，高低错落', '水波纹散布在整片海面上，高低错落；排成整齐的行列或只在一小块区域不满足。', J)
ev('5.3.1', '有几条紧贴海平线', '有几条水波纹紧贴海平线。', J)
ev('5.3.1+1.3', '少数被灯塔、礁石或帆船挡住', '水波纹在灯塔、礁石和帆船后面，不画在它们上面。', PJ)
ev('1.6', '星星和水波纹的横向位置按页面宽度的比例分布', '页面从 1280 宽变到 1600 宽后，水波纹仍分布在整个海面宽度上，右侧新增的海面也有水波纹；只留在原来的 1280 宽范围内不满足。', PJ, 'two')
ev('5.3.2', '长短不一', '水波纹长短不一；全部一样长不满足。', PJ)
ev('5.3.2', '长度约为塔身宽度的 0.6 到 1.5 倍', '水波纹的长度约为塔身宽度的 0.6 到 1.5 倍；有很多条长到超过塔身宽度的三倍或短成小点不满足。', PJ)
ev('5.3.2', '都非常细', '水波纹都非常细，像细线；粗条带不满足。', PJ)
ev('5.3.3', '水平的细长条', '水波纹是水平的；斜线、竖线或弯曲的波浪线不满足。', PJ)
ev('5.3.3', '两端圆滑收尖', '水波纹两端圆滑收尖；两端平切的矩形条不满足。', J, note='很细，看 3 倍放大截图。')
ev('5.3.4', '浅紫白色', '水波纹是浅紫白色。', PJ)
ev('5.3.4', '半透明', '水波纹半透明，能看出与下面海面颜色的融合；全部不透明的实色线条不满足。', PJ)
ev('5.3.4', '深浅不一', '水波纹深浅不一，有的很淡、有的比较明显；全部一样深浅不满足。', PJ)

req('SR-07', '礁石', 'rock', 'element')
ev('6.1+1.4+1.6', '贴在页面左下角，左端伸出页面左边缘，底边与页面底边重合', '两个视口下，页面左下角都有一块礁石平台，左端伸出页面左边缘、底边与页面底边重合；没有礁石或离开左下角不满足。', PJ, 'two', key='rock')
ev('1.5', '礁石高约为页面高度的十五分之一', '1280×900 下礁石高约为页面高度的十五分之一；高过页面高度的八分之一或薄成一条线不满足。', PJ)
ev('1.5', '从页面左边缘向右伸到约页面宽度的 30% 处', '1280×900 下礁石从页面左边缘向右伸到约页面宽度的 30% 处；不到五分之一或超过一半不满足。', PJ)
ev('6.2', '扁长的平台，顶面平直', '礁石是扁长的平台，顶面平直；起伏的石块或圆丘不满足。', J)
ev('6.2', '右端的上角是小圆角', '礁石右端的上角是小圆角。', J, 'zoom', note='看塔底与礁石的放大截图。')
ev('6.2', '右侧边从上向右下方斜切', '礁石右侧边从上向右下方斜切，底边比顶面长；右侧边竖直或向左下斜不满足。', PJ)
ev('6.3', '深藏青色', '礁石是深藏青色。', PJ)
ev('6.3', '顶面边缘有一条细细的较浅的蓝紫色亮边', '礁石顶面边缘有一条细细的、较浅的蓝紫色亮边。', J, 'zoom')
ev('6.4', '亮边被一块深藏青色挡住，宽度与塔底相当', '塔底所在的那一段顶面，亮边被一块深藏青色挡住（灯塔的投影），宽度与塔底相当。', J, 'zoom', key='lh_shadow')
ev('6.4', '左端斜切', '这块深色投影的左端是斜切的。', J, 'zoom', key='lh_shadow_end')

req('SR-08', '帆船整体、帆与船身', 'boat', 'element')
ev('7.1+1.4+7.3', '在海面中部', '海面中部有一艘浮在水面上的帆船；没有帆船或船在天空、礁石上不满足。', PJ, key='boat')
ev('1.6', '帆船左端约在页面宽度的 48% 处', '两个视口下，帆船左端都约在页面宽度的一半略左处，随页面变宽而右移；固定在原处或贴边不满足。', PJ, 'two')
ev('7.1', '船底大约在海面高度的一半处', '船底大约在海面高度的一半处；贴着海平线或贴着页面底边不满足。', PJ)
ev('7.2', '整只船（含帆）宽约与塔身宽度相当', '整只船（含帆）的宽度约与塔身宽度相当，看上去比灯塔小得多；比塔身宽一倍以上或小到不到塔身宽度的一半不满足。', PJ)
ev('7.2', '高约等于宽', '整只船（含帆）的高度约等于宽度；明显扁长或细高不满足。', PJ)
ev('7.4.1+7.3', '两面，并排立在船身上方', '船身上方有两面帆并排立着；没有帆或数量不是两面不满足。', J, 'zoom', key='sails')
ev('7.4.1', '底边与船身顶边之间隔着一条很细的缝', '帆的底边与船身顶边之间隔着一条很细的缝。', J, 'zoom', members=['左帆', '右帆'], key='sail_gap')
ev('7.4.1', '两面帆之间也隔着一条很窄的缝', '两面帆之间隔着一条很窄的缝，不相连。', J, 'zoom')
ev('7.4.1', '没有画桅杆', '帆之间和船上没有画出桅杆。', J, 'zoom')
ev('7.4.2', '左边一面较大、较高；右边一面略小、略矮', '左边一面帆较大、较高，右边一面略小、略矮；两面一样大或右边更大不满足。', PJ, 'zoom')
ev('7.4.2', '两面帆的高度都约为船身高度的 3 倍', '每面帆的高度约为船身高度的 3 倍；与船身差不多高或超过 5 倍不满足。', PJ, 'zoom', members=['左帆', '右帆'])
ev('7.4.3', '都是直角三角形', '两面帆都是直角三角形。', J, 'zoom', members=['左帆', '右帆'])
ev('7.4.3', '竖直的直角边彼此相对、贴着中间的窄缝，斜边分别朝页面左侧和右侧', '两面帆竖直的直角边彼此相对、靠着中间的窄缝，斜边分别朝页面左侧和右侧；两面朝同一方向或背对背不满足。', J, 'zoom', key='sail_orient')
ev('7.4.4', '上端浅淡紫色', '帆的上端是浅淡紫色。', PJ, 'zoom', members=['左帆', '右帆'])
ev('7.4.4', '下半部基本是深紫蓝色', '帆向下逐渐变深，下半部基本是深紫蓝色；整面一样颜色或下浅上深不满足。', PJ, 'zoom', members=['左帆', '右帆'])
ev('7.5.1+7.3', '在帆的下方', '帆的下方有船身。', J, 'zoom', key='hull')
ev('7.5.1', '左端与左帆的左端大致对齐', '船身左端与左帆的左端大致对齐。', PJ, 'zoom')
ev('7.5.1', '右端比右帆伸出更多', '船身右端比右帆伸出更多。', PJ, 'zoom')
ev('7.5.2+7.1', '左端（船头）从上向右下方斜切', '船身左端（船头）从上向右下方斜切，所以顶边比底边长；船头在页面右侧或左端竖直不满足。', J, 'zoom')
ev('7.5.2', '右端竖直', '船身右端竖直。', J, 'zoom')
ev('7.5.3', '深紫蓝色', '船身是深紫蓝色。', PJ, 'zoom')
ev('7.5.3', '均匀的', '船身颜色均匀，没有渐变或图案。', J, 'zoom')

req('SR-09', '帆船的水痕与倒影', 'boat.wake_reflection', 'element')
ev('7.6.1+7.3', '从船底向页面右侧拖出，起点在船身底边上', '船底有一道水痕向页面右侧拖出，起点在船身底边上；没有水痕或拖向左侧不满足。', J, 'zoom', key='wake')
ev('7.6.2', '长度约为船身的两倍', '水痕长度约为船身的两倍；比船身短或超过四倍不满足。', PJ, 'zoom')
ev('7.6.2', '很细', '水痕很细，是一条细条；粗带状不满足。', J, 'zoom')
ev('7.6.3', '水平的细条', '水痕是水平的；斜向或弯曲不满足。', J, 'zoom')
ev('7.6.3', '浅紫白色', '水痕是浅紫白色。', PJ, 'zoom')
ev('7.6.3', '半透明', '水痕半透明；不透明的实色条不满足。', PJ, 'zoom')
ev('7.6.3', '越往右越淡，直到消失', '水痕越往右越淡，直到消失；两端一样深或末端突然截断不满足。', J, 'zoom')
ev('7.7.1+7.3', '紧贴船身底边，向下方偏页面左侧伸出', '船身底边下方紧贴着一块倒影，向下方偏页面左侧伸出；没有倒影或与船身脱开不满足。', J, 'zoom', key='reflection')
ev('7.7.2', '宽度与船身相当', '倒影宽度与船身相当。', PJ, 'zoom')
ev('7.7.2', '高度约为整只船高度的一半', '倒影高度约为整只船高度的一半；只有细细一条或比整只船还高不满足。', PJ, 'zoom')
ev('7.7.3', '平行四边形', '倒影是平行四边形，左右两边是斜的；矩形、三角形或船形倒影不满足。', J, 'zoom')
ev('7.7.3', '左右两条边向页面左下方倾斜', '倒影的左右两条边向页面左下方倾斜；向右下倾斜不满足。', J, 'zoom')
ev('7.7.4', '深藏青色', '倒影是深藏青色。', PJ, 'zoom')
ev('7.7.4', '上端最深，向下逐渐变淡直到透明', '倒影上端最深，向下逐渐变淡直到透明；整块一样深或边缘截断不满足。', J, 'zoom')

req('SR-10', '灯塔的位置、整体与塔身', 'lighthouse', 'element')
ev('8.1.1+1.4+1.6', '立在礁石顶面上', '两个视口下，页面左下角的礁石上都立着一座灯塔；没有灯塔或不在礁石上不满足。', PJ, 'two', key='lighthouse')
ev('8.1.1', '右侧只留出约半个塔身宽的礁石', '灯塔立在礁石顶面靠右的位置，右侧只留出约半个塔身宽的礁石；立在礁石中间或左端不满足。', PJ, key='lh_on_rock')
ev('1.5', '灯塔连同屋顶高约为页面高度的五分之三', '1280×900 下灯塔连同屋顶高约为页面高度的五分之三；不到一半或高出页面上沿不满足。', P)
ev('1.5', '塔身中线约在页面宽度的 18% 处', '1280×900 下塔身中线约在页面宽度的 18% 处；在页面中线右侧或贴着左边缘不满足。', P)
ev('8.1.2', '从上到下依次为屋顶、灯室、栏杆、塔身', '灯塔从上到下依次为屋顶、灯室、栏杆、塔身。', J, 'zoom')
ev('8.1.3+8.2.1', '塔身上窄下宽，两条侧边向上微微向内收拢', '塔身上窄下宽，两条侧边向上微微向内收拢；上下一样宽或上宽下窄不满足。', PJ)
ev('8.2.1', '底部宽约为顶部宽的 1.25 倍', '塔身底部宽约为顶部宽的 1.25 倍，收窄看得出但不夸张；底部宽超过顶部的两倍不满足。', PJ)
ev('8.1.3', '没有左右倾斜', '灯塔竖直站立，没有向左右倾斜。', PJ)
ev('8.2.1', '高约为底部宽度的 4 倍', '塔身高约为底部宽度的 4 倍；矮胖到不足 2.5 倍或细到超过 6 倍不满足。', PJ)
ev('8.2.2', '浅紫白色与深紫蓝色的斜条纹相间', '塔身上是深浅两色相间的条纹；没有条纹不满足（条纹的方向和角度由后面两条判）。', J, key='stripes')
ev('8.2.2', '浅紫白色', '浅色条纹是浅紫白色。', PJ)
ev('8.2.2', '深紫蓝色的斜条纹', '深色条纹是深紫蓝色。', PJ)
ev('8.2.2', '两种颜色的条纹宽度相同', '深浅两种条纹宽度大致相同。', PJ)
ev('8.2.2', '从页面左下方斜向右上方', '条纹从页面左下方斜向右上方；斜向右下不满足。', J)
ev('8.2.2', '倾角约 40 度', '条纹的倾角约 40 度；接近水平（不到 20 度）或接近竖直（超过 60 度）不满足。', PJ)
ev('8.2.2', '整个塔身上约有四道深色条纹', '整个塔身上约有四道深色条纹；只有一两道或多于七道不满足。', PJ)
ev('8.2.3', '最靠页面左侧的边缘有一条很细的浅色亮边', '塔身最靠页面左侧的边缘有一条很细的浅色亮边。', J, 'zoom', key='shade')
ev('8.2.3', '紧挨亮边是一段最暗的深色，向页面右侧逐渐变亮', '塔身靠页面左侧最暗，向页面右侧逐渐变亮，看得出圆柱的立体感；左右一样亮或左亮右暗不满足。', PJ)
ev('8.2.3', '靠页面右侧边缘的一窄条又略微', '塔身靠页面右侧边缘的一窄条又略微发亮。', J, 'zoom')

req('SR-11', '灯塔的窗户、门与台阶', 'lighthouse.openings', 'element')
ev('8.3.1', '四扇', '塔身上有四扇窗户；没有窗户或数量不是四扇不满足。', PJ, key='windows')
ev('8.3.1', '排在塔身的竖直中线上', '四扇窗户都排在塔身的竖直中线上。', PJ)
ev('8.3.1', '等距排列', '四扇窗户上下等距排列。', PJ)
ev('8.3.1', '最下面一扇约在塔身高度的四分之一处', '最下面一扇窗户约在塔身高度的四分之一处；紧挨门或高过塔身一半不满足。', PJ)
ev('8.3.1', '最上面一扇接近塔身顶端', '最上面一扇窗户接近塔身顶端；离顶端还有塔身高度的四分之一以上不满足。', PJ)
ev('8.3.2', '宽约为塔身宽度的七分之一', '窗户很小，宽约为塔身宽度的七分之一；超过塔身宽度的三分之一不满足。', PJ, members=['四扇窗户'])
ev('8.3.2', '高约为宽的 1.7 倍', '窗户高约为宽的 1.7 倍，是竖长的；横长或接近方形不满足。', PJ, members=['四扇窗户'])
ev('8.3.3', '上端为半圆的拱形，下端平直', '窗户上端是半圆的拱形，下端平直；矩形或圆形窗户不满足。', J, 'zoom', members=['四扇窗户'])
ev('8.3.4', '下沿有一条很细的浅紫色窗台线', '窗户下沿有一条很细的浅色窗台线。', J, 'zoom', members=['四扇窗户'])
ev('8.4.1', '塔身底部正中', '塔身底部正中有一扇门；没有门或偏向一侧不满足。', PJ, key='door')
ev('8.4.1', '下沿与塔底齐平', '门（连同下方台阶）的下沿与塔底齐平；门悬在塔身半空不满足。', PJ)
ev('8.4.2', '宽约为塔身宽度的四分之一', '门宽约为塔身宽度的四分之一；超过塔身宽度的一半不满足。', PJ)
ev('8.4.2', '连同下方的台阶，高约为塔身高度的八分之一', '门连同下方台阶高约为塔身高度的八分之一；超过塔身高度的四分之一不满足。', PJ)
ev('8.4.3', '竖长方形', '门是竖长方形。', J, 'zoom')
ev('8.4.3', '上方两角是很小的圆角', '门上方两角是很小的圆角，不是半圆拱形。', J, 'zoom')
ev('8.5.1', '紧接在门的下方，一直到塔底', '门的下方紧接着台阶，一直到塔底。', J, 'zoom', key='stairs')
ev('8.5.1', '约占门连同台阶总高的三分之一', '台阶约占门连同台阶总高的三分之一。', PJ, 'zoom')
ev('8.5.2', '约五级', '台阶约有五级；只有一两级或多于十级不满足。', J, 'zoom')
ev('8.5.2', '每级是一条细细的浅紫色横线，横线之间是深藏青色', '每级台阶是一条细细的浅色横线，横线之间是深色。', J, 'zoom')
ev('8.5.2', '宽度与门相同', '台阶宽度与门相同。', PJ, 'zoom')

req('SR-12', '灯塔顶部：栏杆、灯室、光晕与屋顶', 'lighthouse.top', 'element')
ev('8.6.1', '环绕在塔身顶端、灯室下方', '塔身顶端、灯室下方有一圈栏杆。', J, 'zoom', key='rail')
ev('8.6.1', '宽度与塔身顶部相当', '栏杆宽度与塔身顶部相当。', PJ, 'zoom')
ev('8.6.1+8.7.1', '比灯室略宽', '栏杆比灯室略宽；比灯室窄或宽出很多不满足。', PJ, 'zoom', key='rail_vs_lantern')
ev('8.6.1', '约为灯室高度的五分之二', '栏杆很矮，高度约为灯室高度的五分之二；与灯室一样高或更高不满足。', PJ, 'zoom')
ev('8.6.2', '框内一排约九个小方格', '栏杆框内一排约九个小方格，格与格之间由竖条隔开；没有分格或少于五格、多于十五格不满足。', J, 'zoom')
ev('8.7.1', '高约为宽的五分之二', '灯室高约为宽的五分之二，是横向扁长的；接近方形或竖长不满足。', PJ, 'zoom', key='lantern_ratio')
ev('8.7.2', '一排四块竖长的玻璃', '灯室是一排四块玻璃；数量不是四块不满足。', J, 'zoom', key='lantern')
ev('8.7.2', '两端各有一根', '玻璃之间由竖柱隔开，两端也各有一根竖柱，共五根。', J, 'zoom', key='posts')
ev('8.7.3', '每块玻璃内带一点浅黄到灰紫的过渡', '每块玻璃内带一点浅黄到灰紫的过渡，不是完全均匀的一块颜色。', J, 'zoom', members=['四块玻璃'], key='glass_grad')
ev('8.6.2+8.7.2+8.8.3+8.3.4+8.4.4', '四周是深藏青色的边框', '以下部件为深藏青色：栏杆边框和格间竖条、灯室竖柱、屋顶、窗户、门。只判已出现的部件。', PJ, 'zoom',
   members=['栏杆边框', '灯室竖柱', '屋顶', '窗户', '门'])
ev('8.6.3+8.7.3', '小方格是浅黄色', '以下部件为浅黄色：栏杆里的小方格、灯室玻璃（发亮的浅黄色）。只判已出现的部件。', PJ, 'zoom', members=['栏杆小方格', '灯室玻璃'])
ev('8.3.4+8.5.2', '浅紫色窗台线', '以下细线为浅紫色：窗户的窗台线、台阶的横线。只判已出现的部件。', PJ, 'zoom', members=['窗台线', '台阶横线'])
ev('8.7.4', '灯室四周有一圈柔和的浅黄色光晕，向外逐渐消散', '灯室四周有一圈柔和的光晕，向外逐渐消散；没有光晕或是清晰的实线外框不满足。', J, 'zoom', key='lamp_glow')
ev('8.7.4', '浅黄色光晕', '灯室的光晕是浅黄色。', PJ, 'zoom')
ev('8.7.4', '向外延伸的宽度约与灯室高度相当', '光晕向外延伸的宽度约与灯室高度相当；只有贴边一线或扩散到超过灯室高度的三倍不满足。', J, 'zoom')
ev('8.8.1', '底边比灯室和栏杆都略宽，两端稍微挑出', '屋顶底边比灯室和栏杆都略宽，两端稍微挑出。', PJ, 'zoom', key='roof')
ev('8.8.1', '高度约为灯室高度的 1.2 倍', '屋顶高度约为灯室高度的 1.2 倍；只有灯室高度的一半以下或超过两倍不满足。', PJ, 'zoom')
ev('8.8.2', '等腰三角形', '屋顶是等腰三角形；圆顶、平顶或梯形不满足。', J, 'zoom')
ev('8.8.2', '顶尖上有一个深色小圆球', '屋顶顶尖上有一个深色小圆球。', J, 'zoom')
ev('8.8.2', '球上竖着一根细短的尖杆', '小圆球上竖着一根细短的尖杆。', J, 'zoom')
ev('8.8.3', '靠页面右下方的部分略带一点浅灰黄的过渡', '屋顶靠页面右下方的部分略带一点浅灰黄的过渡，不是一整块均匀的颜色。', J, 'zoom')

req('SR-13', '光束', 'beam', 'element')
ev('9.1+1.2+8.1.2', '从灯室和栏杆朝页面右侧的一边射出', '从灯室和栏杆朝页面右侧的一边射出一道光束；没有光束或从其他位置、朝其他方向射出不满足。', PJ, key='beam')
ev('9.1+1.6', '一直伸到页面右边缘之外，见不到末端', '两个视口下，光束都一直伸到页面右边缘之外，看不到末端；在画面中间就结束不满足。', PJ, 'two')
ev('1.3+3.5', '光束画在月亮前面', '光束画在月亮前面，经过月亮处盖在月亮上；月亮压在光束上面不满足。', J, key='beam_moon_front')
ev('3.5', '光束上沿从月亮下半部穿过', '1280×900 下光束上沿从月亮下半部穿过；光束完全在月亮上方或下方、碰不到月亮不满足。', PJ, key='beam_moon_pos')
ev('9.2', '起点的高度与灯室连同栏杆的高度相近', '光束起点的高度与灯室连同栏杆的高度相近；起点细成一条线或比屋顶到塔身还高不满足。', PJ, 'zoom', key='beam_start')
ev('9.2', '到页面右边缘处宽约为起点的四倍', '1280×900 下光束到页面右边缘处宽约为起点的四倍；与起点差不多宽或张开到超过起点的八倍不满足。', PJ)
ev('9.3', '上沿向右上方斜升，约 5 度', '光束上沿向右上方斜升，约 5 度；水平、向右下或斜升超过 15 度不满足。', PJ)
ev('9.3', '下沿向右下方微斜，约 1 到 2 度', '光束下沿向右下方微斜，约 1 到 2 度；向右上斜或向右下斜超过 8 度不满足。', PJ)
ev('9.3', '两条边都是直线', '光束上下两条边都是直线，不是弧线或波浪线。', J)
ev('9.3', '边缘清晰', '光束的上下边缘清晰，没有大片的模糊或发散。', J)
ev('9.4', '靠近灯室的前一段是不透明的亮浅黄色', '光束靠近灯室的前一段是亮浅黄色；白色、橙色或其他色系不满足。', PJ, key='beam_near')
ev('9.4', '不透明', '光束靠近灯室的前一段不透明，挡住后面的天空；一开始就半透明不满足。', PJ)
ev('9.4', '往右逐渐变淡、变透明，远端呈带灰的浅黄色', '光束往右逐渐变淡，远端呈带灰的浅黄色；从头到尾一样亮不满足。', PJ)
ev('9.4+3.5', '能透出后面的天空、星星和月亮', '光束远段是半透明的，能透出后面的天空、星星和月亮；整道光束不透明、完全挡住月亮不满足。', PJ)

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M2', '画面始终静止', '页面加载后间隔 2 秒的两张截图相同：光束不扫动，灯光和光晕不明灭，帆船不移动，星星不闪烁，水波纹不晃动。', P, 'idle')
ev('M1', '没有交互', '指针悬停在灯塔、光束、月亮、帆船上，以及点击页面后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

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


def K(*keys):
    return [KEYS[k] for k in keys]


def own(key):
    up = KEYS[key]
    return ids(up.split('.')[0], up)


def after(key, *keys):
    """conditions of the same requirement that follow `key`, up to (not including) the next listed key."""
    up = KEYS[key]
    rid = up.split('.')[0]
    seq = ids(rid)
    stops = {KEYS[k] for k in keys}
    out = []
    for k in seq[seq.index(up) + 1:]:
        if k in stops:
            break
        out.append(k)
    return out


prerequisites = [
    pre(KEYS['stars'], own('stars'), '确认没有星星'),
    pre(KEYS['moon'], own('moon') + K('beam_moon_front', 'beam_moon_pos'), '确认没有月亮；只是位置不对时照常判'),
    pre(KEYS['glow'], after('glow'), '确认月亮没有光晕'),
    pre(KEYS['mountains'], own('mountains'), '确认没有远山；只是数量不对时照常判已有的山'),
    pre(KEYS['sea'], own('sea') + ids('SR-06'), '确认没有海面'),
    pre(KEYS['waves'], own('waves'), '确认没有水波纹'),
    pre(KEYS['rock'], own('rock') + K('lh_on_rock'), '确认没有礁石'),
    pre(KEYS['lh_shadow'], after('lh_shadow'), '确认塔底没有投影'),
    pre(KEYS['boat'], own('boat') + ids('SR-09'), '确认没有帆船'),
    pre(KEYS['sails'], after('sails', 'hull'), '确认没有帆'),
    pre(KEYS['hull'], after('hull') + K('sail_gap') + ids('SR-09'), '确认没有船身'),
    pre(KEYS['wake'], after('wake', 'reflection'), '确认没有水痕'),
    pre(KEYS['reflection'], after('reflection'), '确认没有倒影'),
    pre(KEYS['lighthouse'], own('lighthouse') + ids('SR-11') + ids('SR-12') + ids('SR-13') + K('lh_shadow', 'lh_shadow_end'),
        '确认没有灯塔；只是位置不对时照常判'),
    pre(KEYS['stripes'], after('stripes', 'shade'), '确认塔身没有条纹'),
    pre(KEYS['windows'], after('windows', 'door'), '确认没有窗户；只是数量不对时照常判已有的窗'),
    pre(KEYS['door'], after('door', 'stairs'), '确认没有门'),
    pre(KEYS['stairs'], after('stairs'), '确认没有台阶'),
    pre(KEYS['rail'], after('rail', 'lantern_ratio'), '确认没有栏杆'),
    pre(KEYS['lantern'], K('posts', 'glass_grad', 'rail_vs_lantern', 'lantern_ratio', 'lamp_glow', 'beam_start'), '确认没有灯室'),
    pre(KEYS['lamp_glow'], after('lamp_glow', 'roof'), '确认灯室没有光晕'),
    pre(KEYS['roof'], after('roof'), '确认没有屋顶'),
    pre(KEYS['beam'], own('beam'), '确认没有光束'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面、背景与静止', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '星星', 'cap': 0.5, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '月亮', 'cap': 0.5, 'requirements': ['SR-03']},
    {'id': 'M4', 'name': '远山', 'cap': 1.0, 'requirements': ['SR-04']},
    {'id': 'M5', 'name': '海面与水波纹', 'cap': 1.0, 'requirements': ['SR-05', 'SR-06']},
    {'id': 'M6', 'name': '礁石', 'cap': 0.5, 'requirements': ['SR-07']},
    {'id': 'M7', 'name': '帆船', 'cap': 1.5, 'requirements': ['SR-08', 'SR-09']},
    {'id': 'M8', 'name': '灯塔', 'cap': 3.0, 'requirements': ['SR-10', 'SR-11', 'SR-12']},
    {'id': 'M9', 'name': '光束', 'cap': 1.0, 'requirements': ['SR-13']},
]
assert abs(sum(m['cap'] for m in MODULES) - 10) < 1e-9
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-254',
    'tier': 'T1',
    'rule_status': 'DRAFT_PENDING_USER_REVIEW',
    'input_sha256': hashlib.sha256(INPUT.read_bytes()).hexdigest(),
    'input_source': {'path': 'input_full.json', 'status': 'input_full_draft',
                     'note': '依据第一步的完整版 input_full.json（各条 input_full_refs）；第四步一致性检查后来源改为最终 input.json。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input_full.json 的全部需求，每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 核对，未改；窄屏用户定为保留现状）只用于第四步自测，不作要求来源。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'wide2': {'width': 1600, 'height': 900},
                      'note': '1600×900 只用于固定大小、位置随宽度变化、光束伸出右边缘和不滚动几条；其余在 1280×900 核对。窄屏不判（用户：窄屏保留现状）。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '灯塔顶部、塔底与礁石、帆船的部件很小，给 Judge 附这三处的 3 倍放大截图。',
        'resources': 'JS 开启。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '本案左右一律按页面方向（页面左侧/右侧）；灯塔开门的一面朝向观者，帆船船头朝页面左侧。',
        'approximate': 'input_full 中的“约”和比例按清楚可辨的差别判，条件里写的界限只用来排除明显不符；第四步再按最终 input 的说法放宽。',
        'reference_unit': '远山、水波纹、月亮、帆船的大小以塔身宽度或高度为参照，在同一视口内比较。',
        'program_first': '尺寸、位置、颜色、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '并列对象（四座山、两面帆、四扇窗户等）的同一要求合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'parallel': '同一要求作用在并列对象、视口或状态上时合为一条，只判一次、定一档；成员见各条 members。不同数值、不同模块的要求不合并。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。',
        'colors': '灯塔上同为深藏青色、同为浅黄色、同为浅紫色的部件各合为一条颜色条件（只判已出现的部件），部件自身条件不再看颜色。',
        'consequences': '由另一条件必然带来的结果不重复设条件：帆船比灯塔小得多（宽约等于塔身宽、高约等于宽）；光束是向右张开的梯形（越来越宽、两边是直线）；船身顶长底短（左端斜切、右端竖直）；灯室在栏杆上方屋顶下方（从上到下的顺序）。',
    },
    'score_modules': {
        'status': '模块按 input_full 1.2 的组成部分划分，页面整体与背景单列；上限是 duet 的建议，待用户定。',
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
            '多余元素': '只由 SR-01.C6 判；缺少的对象由其存在条件判。',
            '固定大小': '七个对象大小不随宽度变化只由 SR-01.C8 判；各对象随宽度的位置变化由各自模块判。',
            '前后层次': '灯塔礁石在最前由 SR-01.C7 判；星星在最后由 SR-02.C4 判；远山底部被海面挡住由 SR-04.C3 判；水波纹在灯塔礁石帆船后由 SR-06.C4 判；光束在月亮前由 SR-13.C3 判。',
            '光束透明 / 月亮透出': '只由 SR-13.C14 判，月亮模块不再设条件。',
            '灯塔部件颜色': '只由 SR-12 的三条颜色组判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['source quotes are literal substrings of input_full.json items', 'every input_full item is covered by at least one rule',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['consistency review (step 4)', 'GT self-test', 'Judge run', 'freeze', 'API calls']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：建议上限 {m['cap']}，{n} 条")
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
