"""Build eval_rules.json and the listing part of review.md for case-248 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-248-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4', '3.5', '3.6', '3.7', '3.8'}  # section titles without a fact of their own
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m and m[1] not in HEADERS:
        ITEMS[m[1]] = (FR, m[2])
ITEMS['M'] = (MC, inp[MC])

POSTERS = ['第一张', '第二张', '第三张']
VP = {
    'wide': ('宽屏 1280×800 默认状态，指针停在页面空白处；需要时滚动页面分段采证。', 'default', ['wide']),
    'both': ('宽屏 1280×800 与窄屏 375×812 两个视口的默认状态，对比同一元素的尺寸。', 'default', ['wide', 'narrow']),
    'narrow': ('窄屏 375×812 默认状态，滚动条位于最左、最上。', 'default', ['narrow']),
    'scroll': ('宽屏 1280×800 默认状态，从顶部滚动到底部。', 'default', ['wide']),
    'zoom': ('宽屏 1280×800 默认状态；给 Judge 附每张折叠海报的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'idle': ('宽屏 1280×800；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×800；指针依次悬停在每张原图和折叠海报上、再点击一次，每次采证后移回空白处。', 'hover_click', ['wide']),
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
req('SR-01', '页面背景、排版与滚动', 'page', 'region')
ev('1.1', '整页为纯色的浅鲑鱼橙', '整页背景为单一的浅鲑鱼橙色（偏粉的浅橙色）；渐变、花纹、白色或其他色系不满足。', PJ)
ev('1.2', '没有文字和其他元素', '页面上除三张原图和三张折叠海报外没有明显多出来的内容：标题、说明文字、按钮或第七张图片。海报自身的投影、阴影带不算多出的内容；原图或海报本身多出的小装饰（如图钉、胶带、纸纹）不由本条判。', PJ)
ev('1.3', '排成三行两列', '六个元素排成三行两列的网格，每行两个；排成一行、一列或其他行列数不满足。', PJ)
ev('1.3', '每行左边是原图，右边是同一张图的折叠海报', '每一行左边是原图、右边是折叠海报；左右对调或两列混排不满足。', PJ, members=['第一行', '第二行', '第三行'])
ev('1.3', '整体水平居中', '两列内容整体在页面中水平居中，左右留白大致相等。', PJ)
ev('1.3', '每个元素在自己那一列里水平居中', '两列等宽，每个元素在自己那一列里水平居中：原图中心与折叠海报中心到页面竖直中线的距离大致相等。', PJ)
ev('1.3', '同一行的两个元素上下居中对齐', '同一行的原图与折叠海报上下居中对齐：两者的竖直中心大致在同一高度（较矮的原图上下各空出一点）；顶端对齐或底端对齐不满足。', PJ, members=['第一行', '第二行', '第三行'])
ev('1.3', '原图与折叠海报之间的空隙约为原图宽度的四分之一', '同一行原图右边缘到折叠海报左边缘的空隙约为原图宽度的四分之一；紧挨着，或宽得明显不止四分之一不满足。', PJ)
ev('1.3', '上下相邻两行之间、第一行与页面顶边之间、最后一行与页面底边之间的留白也都约为原图宽度的四分之一',
   '上下相邻两行之间（按较高的折叠海报算）、第一行与页面顶边、最后一行与页面底边的留白都约为原图宽度的四分之一；贴边，或明显宽得多不满足。', PJ, 'scroll',
   members=['行与行之间', '顶部', '底部'])
ev('1.4', '所有元素大小固定，不随页面宽度缩放', '窄屏和宽屏下，原图与折叠海报的宽度相同，没有随页面变窄而缩小。', P, 'both')
ev('1.4', '内容总高度超过一屏，页面上下滚动', '宽屏下页面可以上下滚动，滚到底能看到第三行完整的原图、折叠海报和阴影带；内容被截断或不能滚动不满足。', P, 'scroll')
ev('1.4', '右列被截在视口外', '窄屏下仍是两列：左列原图完整可见，右列折叠海报超出视口右边；改成单列或缩小内容不满足。', PJ, 'narrow')
ev('1.4', '出现横向滚动条', '窄屏下出现横向滚动条，横向滚动后能看到右列折叠海报；超出部分被隐藏、无法滚到不满足。', P, 'narrow')

req('SR-02', '原图', 'plain_images')
ev('2.1+2.1.1+2.1.2+2.1.3+1.2', '3 张图片', '左列有三张图片，分别使用给定的三个图片地址；缺少、用错地址或用别的图片代替不满足。', PJ, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'], key='plain')
ev('2.1+2.1.1+2.1.2+2.1.3', '从上到下依次为', '从上到下依次是《Schitt’s Creek》剧照海报、New Found Glory 巡演海报、《Paper Heart》电影海报（依次对应三个给定地址）。', PJ)
ev('2.1.1+2.1.2+2.1.3', '替代文字为', '三张原图的替代文字依次逐字为“the cast of Schitt’s Creek”“New Found Glory tour poster: 20 years of pop punk”“movie poster for Charlyne Yi’s Paper Heart”；缺失或改写不满足。', P,
   members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'])
ev('2.2', '三张宽度相同', '三张原图宽度相同。', P)
ev('2.2', '高度按各自原有的比例，不裁剪、不变形', '每张原图按图片文件原有的宽高比显示，没有裁掉内容，也没有被拉伸或压扁。', P, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'],
   note='“第二张最矮，第三张最高”由宽度相同加原有比例必然带来，不另设条件。')
ev('1.4', '原图宽度约为 1280 宽页面的五分之一', '宽屏下原图宽度约为 1280 宽屏幕的五分之一；明显大得多或小得多不满足。', PJ)
ev('2.3', '没有圆角', '原图是直角矩形，没有圆角。', PJ, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'])
ev('2.3', '边框、白边', '原图没有边框或白边，图片边缘直接贴着背景。', PJ, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'])
ev('2.3', '投影', '原图没有投影。', PJ, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'])
ev('2.4', '保持图片原有的颜色', '原图保持图片原有的颜色，没有变淡、变灰或加滤镜。', PJ, members=['Schitt’s Creek', 'New Found Glory', 'Paper Heart'])

req('SR-03', '折叠海报的纸张与图片', 'posters')
ev('3.1.1+3.1.2+1.2', '3 张', '右列有三张折叠海报，每张都是一张纸，纸上印着一张图片；缺少或只放图片没有纸不满足。', PJ, members=POSTERS, key='posters')
ev('3.1.1', '每张印的是同一行左边那张原图', '每张折叠海报上印的图片与同一行左边的原图是同一张；印错图片不满足。', PJ, members=POSTERS)
ev('3.2.1', '三张纸宽度相同', '三张纸宽度相同。', P)
ev('3.2.1+1.4', '约为原图宽度的 1.2 倍', '纸比原图宽出五分之一左右；与原图一样宽，或宽出明显不止五分之一不满足。', PJ)
ev('3.2.2', '平整地正对页面，没有倾斜', '纸张是竖向长方形，平整地正对页面，没有旋转、倾斜或透视变形。', J, members=POSTERS)
ev('3.2.2', '直角，没有圆角', '纸张四角是直角，没有圆角。', PJ, members=POSTERS)
ev('3.2.3', '图片四周留出等宽的白边', '图片四周都留有白边，上下左右四边宽度大致相等；只有左右或上下有白边、或一边明显更宽不满足。', PJ, members=POSTERS)
ev('3.2.3', '宽度约为纸宽的十四分之一', '白边是窄边，宽度约为纸宽的十四分之一；明显宽得多或细得几乎看不见不满足。', PJ, members=POSTERS)
ev('3.3.1', '按原有比例，不裁剪、不变形', '纸上的图片按原有比例显示，没有裁掉内容，也没有被拉伸或压扁。', P, members=POSTERS,
   note='“高度随图片比例变化、比同一行原图略高”“图片宽度比原图略大一点”由纸宽、白边和原有比例必然带来，不另设条件。')

req('SR-04', '折叠海报的褪色', 'posters.color')
ev('3.4.1', '颜色的饱和度降低约三成', '折叠海报上的图片比左边原图明显更淡、更灰，饱和度降低约三成；颜色与原图相同不满足，完全变成黑白也不满足。', PJ, members=POSTERS)
ev('3.4.1', '最白处变成很浅的灰白色', '褪色也作用在白边上：白边是很浅的灰白色，不是纯白；仍是纯白或明显发灰发暗不满足。', PJ, members=POSTERS)
ev('3.4.1', '最暗处也不再是纯黑', '图片的对比度降低：最暗处比原图浅，不是纯黑；暗部仍是纯黑不满足。', PJ, members=POSTERS)

req('SR-05', '折痕', 'posters.creases')
ev('3.5.1', '每张 3 条：1 条竖折痕、2 条横折痕', '每张折叠海报上有 1 条竖折痕和 2 条横折痕；没有折痕或数量不对不满足。', PJ, 'zoom', members=POSTERS, key='creases')
ev('3.5.2', '竖折痕在纸的左右正中，贯穿上下', '竖折痕在纸的左右正中，从纸的顶边贯穿到底边。', PJ, 'zoom', members=POSTERS)
ev('3.5.2', '两条横折痕分别在纸高的三分之一和三分之二处，贯穿左右', '两条横折痕分别在纸高的三分之一和三分之二处，从纸的左边贯穿到右边；位置明显偏离或只画了一半不满足。', PJ, 'zoom', members=POSTERS,
   note='“六块大小相同的折面”由折痕位置必然带来，不另设条件。')
ev('3.5.2', '折痕都穿过白边一直到纸的边缘', '折痕穿过白边，一直延伸到纸的边缘；只画在图片范围内不满足。', J, 'zoom', members=POSTERS)
ev('3.5.3', '每条折痕是一条很细的灰色暗线', '折痕是很细的灰色暗线；粗线、虚线、白线或明显的黑线不满足。', PJ, 'zoom', members=POSTERS)
ev('3.5.3', '竖折痕的左侧、横折痕的上侧紧贴一丝比周围略亮的细边',
   '暗线一侧紧贴一丝略亮的细边：竖折痕是左亮右暗，横折痕是上亮下暗，暗线在竖折痕的右边缘、横折痕的下边缘最暗。亮边只在图片和暗带上看得出；在能看清的地方方向相反或没有亮边不满足；亮边落在深色图片上看不清时按能看清的位置判，都看不清记 UNRESOLVED，不判 FAIL。', J, 'zoom', members=POSTERS)

req('SR-06', '折面暗带', 'posters.panel_bands')
ev('3.6.1', '六块折面中五块带有暗带', '折面上有贴着折痕或纸边的暗带，折面不是均匀的一片平色；完全没有暗带不满足。', J, 'zoom', members=POSTERS, key='bands')
ev('3.6.1', '从这条边向折面内部渐渐变淡', '暗带从所贴的边向折面内部渐渐变淡，边缘柔和；边界清楚的实色条不满足。', J, 'zoom', members=POSTERS)
ev('3.6.2+3.6.3+3.6.4+3.6.5+3.6.6+3.6.7+3.6.1', '右边缘（贴竖折痕）一条较深的暗带',
   '暗带所在的边：左上折面的右边缘和下边缘、右上折面的下边缘、左中折面的下边缘、右中折面的左边缘和下边缘、左下折面的右边缘；右下折面没有暗带。少了、多了或贴错边按出错的暗带计。以白边和图片浅色区域为准；落在深色或花哨图案上看不清的部分不判。', J, 'zoom',
   members=['左上右边缘', '左上下边缘', '右上下边缘', '左中下边缘', '右中左边缘', '右中下边缘', '左下右边缘', '右下无暗带'])
ev('3.6.2+3.6.3+3.6.4+3.6.5+3.6.6+3.6.1', '上宽下窄',
   '暗带沿所贴的边一头宽、一头窄，方向为：贴竖折痕的三条（左上右边缘、右中左边缘、左下右边缘）上宽下窄；左上、左中的下边缘左宽右窄；右上、右中的下边缘右宽左窄。只判已出现的暗带；以白边和图片浅色区域为准；落在深色或花哨图案上看不清的部分不判。', J, 'zoom',
   members=['左上右边缘', '左上下边缘', '右上下边缘', '左中下边缘', '右中左边缘', '右中下边缘', '左下右边缘'])
ev('3.6.2+3.6.3+3.6.4+3.6.5+3.6.6+3.6.1', '较深的暗带',
   '暗带分深浅两级：左上的两条、右中的两条和左下的一条较深，明显可见；右上、左中下边缘的两条较淡，要仔细看才看得出。只判已出现的暗带；以白边和图片浅色区域为准；落在深色或花哨图案上看不清的部分不判。', J, 'zoom',
   members=['左上右边缘', '左上下边缘', '右上下边缘', '左中下边缘', '右中左边缘', '右中下边缘', '左下右边缘'])
ev('3.6.2', '最宽处约为折面宽度的十分之一', '左上折面右边缘（贴竖折痕）的暗带最宽处约为这块宽度的十分之一；明显宽得多不满足。', PJ, 'zoom', members=POSTERS)
ev('3.6.2', '最宽处约为折面高度的七分之一', '左上折面下边缘（贴第一条横折痕）的暗带最宽处约为这块高度的七分之一；明显宽得多不满足。', PJ, 'zoom', members=POSTERS)

req('SR-07', '纸张四周的投影', 'posters.shadow')
ev('3.7.1', '纸张四周有一圈', '纸张四周有一圈投影；没有投影不满足。', PJ, 'zoom', members=POSTERS, key='shadow')
ev('3.7.1', '柔和', '投影柔和，边缘模糊；边缘清晰的实色描边不满足。', J, 'zoom', members=POSTERS)
ev('3.7.1', '浅灰投影', '投影是很淡的浅灰色；浓黑或彩色投影不满足。', PJ, 'zoom', members=POSTERS)
ev('3.7.1', '略向下偏，下方比上方明显', '投影略向下偏，纸张下方的投影比上方明显；只在一侧或明显偏向左右不满足。', J, 'zoom', members=POSTERS)

req('SR-08', '纸张下沿的阴影带', 'posters.bottom_band')
ev('3.8.1', '纸张下边缘的下方', '每张纸的下边缘下方有一条横向的阴影带（四周投影之外单独的一条）；没有不满足。', J, 'zoom', members=POSTERS, key='band')
ev('3.8.1', '紧贴纸张下边缘', '阴影带上沿紧贴纸张下边缘，与纸之间没有空隙。', J, 'zoom', members=POSTERS)
ev('3.8.1', '左右两端各比纸边略向内收一点', '阴影带左右两头各比纸边往里收一点；比纸还宽或与纸一样宽，或明显收得很多不满足。', J, 'zoom', members=POSTERS)
ev('3.8.2', '两端约为纸高的四十分之一', '阴影带很窄，最宽处（两头）约为纸高的四十分之一；明显宽得多不满足。', PJ, 'zoom', members=POSTERS)
ev('3.8.2', '越往中间越窄，中间约为两端的六成', '阴影带越往中间越窄，中间约为两端高度的六成；处处等高不满足。', J, 'zoom', members=POSTERS)
ev('3.8.3', '比背景深的暗橙色', '阴影带是比背景深的暗橙色；灰色、黑色或冷色不满足。', PJ, 'zoom', members=POSTERS)
ev('3.8.3', '紧贴纸边处最深，向下渐渐融入背景', '阴影带紧贴纸边处最深，向下渐渐变淡融入背景；上下一样深或边界清楚不满足。', J, 'zoom', members=POSTERS)
ev('3.8.3', '两端比中间更深', '阴影带两端比中间更深；处处一样深或中间更深不满足。', J, 'zoom', members=POSTERS)

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M', '画面一直静止', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M', '没有交互', '指针悬停在原图或折叠海报上、点击它们之后，画面没有变化（不放大、不翻开、不改颜色、不弹出内容）。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- sources: final input.json (step 4)
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {}
for block in final[FR].split('\n\n'):
    n, body = block.split('. ', 1)
    PARA['F' + n] = (FR, body)
PARA['M'] = (MC, final[MC])
ORIG = '图片地址和替代文字依次为'
SRC = {
    'SR-01': [[('F1', '浅鲑鱼橙（偏粉的浅橙色）的纯色背景')],
              [('F1', '每组左边是原图，右边是把同一张图印在白纸上、折过又摊开的折叠海报'), ('F1', '三组从上到下排成三行两列')],
              [('F1', '三组从上到下排成三行两列')],
              [('F1', '每组左边是原图，右边是把同一张图印在白纸上、折过又摊开的折叠海报')],
              [('F1', '整体在页面里水平居中')],
              [('F1', '两列一样宽'), ('F1', '每张图在自己那一列里居中')],
              [('F1', '同一行的两张上下居中对齐')],
              [('F1', '原图和海报之间'), ('F1', '都留出大约原图四分之一宽的空隙')],
              [('F1', '行与行之间、第一行上方和最后一行下方，都留出大约原图四分之一宽的空隙')],
              [('F2', '所有图片大小固定，不随页面宽度缩放')],
              [('F2', '内容比一屏高，页面上下滚动')],
              [('F2', '在手机这样的窄屏上也不缩小，仍是两列，右边一列跑到屏幕外')],
              [('F2', '出现横向滚动条')]],
    'SR-02': [[('F3', ORIG)],
              [('F3', '左列三张原图从上到下依次是《Schitt’s Creek》剧照海报、New Found Glory 巡演海报、《Paper Heart》电影海报')],
              [('F3', ORIG)],
              [('F3', '三张一样宽')],
              [('F3', '按图片原来的比例显示，不裁剪、不变形')],
              [('F2', '原图宽度大约是 1280 宽屏幕的五分之一')],
              [('F3', '没有圆角、边框、白边或投影')],
              [('F3', '没有圆角、边框、白边或投影')],
              [('F3', '没有圆角、边框、白边或投影')],
              [('F3', '颜色保持原样')]],
    'SR-03': [[('F1', '把同一张图印在白纸上')],
              [('F4', '右列每张折叠海报印的是同一行左边那张图')],
              [('F3', '三张一样宽'), ('F2', '折叠海报的纸比原图宽出五分之一左右')],
              [('F2', '折叠海报的纸比原图宽出五分之一左右')],
              [('F4', '纸平平整整地正对着我们，没有倾斜'), ('F4', '四周留一圈等宽的窄白边')],
              [('F4', '四个角是直角')],
              [('F4', '四周留一圈等宽的窄白边')],
              [('F4', '大约是纸宽的十四分之一')],
              [('F4', '图片按原比例完整地印在纸中间')]],
    'SR-04': [[('F4', '颜色比原图淡、发灰，饱和度降了大约三成')],
              [('F4', '白边成了很浅的灰白色')],
              [('F4', '对比度也降低了'), ('F4', '图片最暗的地方也不再是纯黑')]],
    'SR-05': [[('F5', '一条竖折痕在纸的正中，两条横折痕分别在纸高的三分之一和三分之二处')],
              [('F5', '一条竖折痕在纸的正中'), ('F5', '都从纸的一边贯穿到另一边')],
              [('F5', '两条横折痕分别在纸高的三分之一和三分之二处'), ('F5', '都从纸的一边贯穿到另一边')],
              [('F5', '连白边一起穿过')],
              [('F5', '每条折痕是一道很细的灰色暗线')],
              [('F5', '竖折痕左亮右暗、横折痕上亮下暗')]],
    'SR-06': [[('F6', '六块折面里有五块带着暗带')],
              [('F6', '往折面里面渐渐变淡')],
              [('F6', '左上那块：右边（贴竖折痕）一条较深的暗带'), ('F6', '右下那块没有暗带')],
              [('F6', '沿着这条边一头宽一头窄'), ('F6', '上宽下窄')],
              [('F6', '较深的一眼能看到，较淡的要仔细看')],
              [('F6', '最宽处约为这块宽度的十分之一')],
              [('F6', '最宽处约为这块高度的七分之一')]],
    'SR-07': [[('F7', '纸的四周有一圈很淡的浅灰色投影')],
              [('F7', '边缘柔和')],
              [('F7', '很淡的浅灰色投影')],
              [('F7', '稍微偏下，下方比上方明显')]],
    'SR-08': [[('F7', '纸的下边紧贴着一条窄窄的暗橙色阴影带')],
              [('F7', '纸的下边紧贴着')],
              [('F7', '两头各比纸边往里收一点')],
              [('F7', '最宽处约为纸高的四十分之一')],
              [('F7', '越往中间越窄越浅，中间只有两头的六成左右')],
              [('F7', '暗橙色阴影带')],
              [('F7', '它贴着纸的地方最深，往下渐渐融进背景')],
              [('F7', '两头更宽也更深')]],
    'DR-01': [[('M', '画面一直是静止的')], [('M', '没有交互')]],
}
INFER = {
    'SR-01.C2': '页面内容已逐一列出，页面级的标题、说明和其他控件不在其中',
    'SR-03.C3': '原图三张一样宽，纸都比原图宽出同样的比例',
    'SR-03.C5': '部分推断：“竖向长方形”由三张竖版海报加四周等宽白边推出，其余明确写出',
}
for r in R:
    assert len(SRC[r['id']]) == len(r['mandatory_evidence']), r['id']
    r['source_fields'] = []
    for e, cites in zip(r['mandatory_evidence'], SRC[r['id']]):
        eid = f"{r['id']}.{e['id']}"
        for para, quote in cites:
            assert quote in PARA[para][1], (eid, para, quote)
        e['source_refs'] = [c[0] for c in cites]
        e['source_quote'] = '；'.join(c[1] for c in cites)
        e['source_fields'] = sorted({PARA[c[0]][0] for c in cites})
        e['source_basis'] = ('推断：由“' + e['source_quote'] + '”推出，' + INFER[eid]) if eid in INFER else '明确写出'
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


def pre(up, down, when, vp='wide'):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': vp, 'downstream': down, 'when': when}


prerequisites = [
    pre(KEYS['plain'], ids('SR-02', KEYS['plain']) + ['SR-03.C2', 'SR-04.C1'], '确认缺少某张原图时，只阻断与该张有关的成员'),
    pre(KEYS['posters'], ids('SR-03', KEYS['posters']) + ids('SR-04') + ids('SR-05') + ids('SR-06') + ids('SR-07') + ids('SR-08'),
        '确认缺少某张折叠海报时，只阻断与该张有关的成员'),
    pre(KEYS['creases'], ids('SR-05', KEYS['creases']), '确认某张海报上没有任何折痕；只是数量不对时照常判已有折痕'),
    pre(KEYS['bands'], ids('SR-06', KEYS['bands']), '确认某张海报上没有任何暗带'),
    pre(KEYS['shadow'], ids('SR-07', KEYS['shadow']), '确认某张海报没有四周投影'),
    pre(KEYS['band'], ids('SR-08', KEYS['band']), '确认某张海报下方没有阴影带'),
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面背景、排版、滚动与静止', 'cap': 1.0, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '原图', 'cap': 1.0, 'requirements': ['SR-02']},
    {'id': 'M3', 'name': '折叠海报', 'cap': 8.0, 'requirements': ['SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-248',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '好，开始进行完整的自动化评测流程。注意：1. GT自测环节花费不超过1元。如果超过，你就亲自担任Judge，完成剩余条件和判档。被测模型输出还是要由API来评测。2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 08:49Z 在第四步改完后要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，之后不改规则、input、GT 和模块上限。预算（用户 08:55Z）：不设总额，GT 自测 Judge 接口最多 1 元，超出的条件由 Claude 判；每份模型输出的 Judge 接口评测最多 3 元。'},
    'revision': 'manual_v1',
    'revision_history': [{'revision': 'manual_v1', 'date': '2026-12-22', 'note': '第二步依据 input_full.json 写成；用户指出合并了两个事实的条件后拆开 5 处（62 条）；用户定上限 1/1/8。第四步（用户 08:41Z“按方案改”）：来源改到最终 input.json，去掉 9 处 input 没有的界限数值，3 处补从宽说明，SR-02.C2 用词与 input 一致；条件数不变。'}],
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'input_approved',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 重置样式表已内联）只用于第四步自测，不作要求来源。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 800}, 'narrow': {'width': 375, 'height': 812},
                      'note': '窄屏只用于大小固定和横向滚动三条；其余在宽屏核对，需要时滚动分段采证。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '折痕、暗带、投影和阴影带很细，给 Judge 附每张折叠海报的 3 倍放大截图。',
        'resources': '三张图片外链 assets.codepen.io；图片加载失败属于环境问题，记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '海报是平面的，本案左右上下都按页面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色、滚动、替代文字和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '三张折叠海报相同的要求合为一条，任一张不满足即不满足，按出错的张数在档内取值。',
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
        'parallel': '同一要求作用在三张折叠海报（或三张原图、三行、几个视口）上时合为一条，只判一次、定一档；成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。',
        'panel_bands': '折面暗带按事实合并：暗带在哪些边、宽窄方向、深浅各一条，成员是七条暗带（位置一条另含“右下没有”）；没有按六块折面逐块拆条。',
        'consequences': '由另一条件必然带来的结果不重复设条件：第二张原图最矮、第三张最高；纸高随图片比例、比原图略高；纸上图片比原图略宽；六块折面大小相同。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（“可以，模块上限没问题。开始第三步”），在任何模型输出生成前设定。模块按 input_full 1.2 的组成部分划分，页面整体与背景单列。',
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
            '图片比例': '原图由 SR-02.C5 判，纸上图片由 SR-03.C9 判，是两个对象。',
            '褪色': '只由 SR-04 判；原图没有褪色由 SR-02.C10 判。',
            '大小固定 / 窄屏两列': 'SR-01.C10 比较尺寸，SR-01.C12 看窄屏的排列与截断，SR-01.C13 看能否横向滚动。',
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
                                 'consistency review against GT rendering (step 4)', 'module and dependency IDs resolve', 'check_rules.py structural check'],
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
            src = e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']
            lines.append(f"| {e['id']} | {'、'.join(dict.fromkeys(e['source_refs']))} | {src} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
