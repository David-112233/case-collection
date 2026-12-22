"""Build eval_rules.json and the listing part of review.md for case-251.
Conditions were derived from input_full.json in step 2 (input_full_refs, checked literally below). After step 4 every
condition cites the final input.json (final_sources.py): source_refs are paragraphs F1-F11 / M1, source_quote is literal,
source_basis says whether the fact is written out or inferred. Run from the repo root: python cases/case-251-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4', '3.5', '3.6', '4.1', '4.3'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])

CARDS = ['第1张', '第2张', '第3张', '第4张']
BOTH = ['宽屏四张', '窄屏四张']
VP = {
    'wide': ('宽屏 1280×900 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': ('宽屏 1280×900 默认状态；给 Judge 附每张卡片的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'wide2': ('宽屏 1280×900 与 1920×1080 两个视口的默认状态，对比卡片尺寸。', 'default', ['wide', 'xwide']),
    'narrow': ('窄屏 500×800 默认状态。', 'default', ['narrow']),
    'nzoom': ('窄屏 500×800 默认状态；给 Judge 附每张卡片的 3 倍放大截图。', 'default', ['narrow']),
    'both': ('宽屏 1280×900 与窄屏 500×800 两个视口的默认状态；需要细节时附 3 倍放大截图。', 'default', ['wide', 'narrow']),
    'wrap': ('窄屏 500×800 与 375×667 两个视口的默认状态。', 'default', ['narrow', 'phone']),
    'bp': ('页面宽度 700 与 600（高 900）两个视口的默认状态，判断各用哪套版式。', 'default', ['bp_wide', 'bp_narrow']),
    'hscroll': ('1280×900、500×800、375×667 三个视口的默认状态。', 'default', ['wide', 'narrow', 'phone']),
    'short': ('1280×640 与 375×667 两个视口，滚动到页面最底部后采证（整页截图）。', 'scrolled_bottom', ['wide_short', 'phone']),
    'idle': ('宽屏 1280×900；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': ('宽屏 1280×900；指针依次悬停在每张卡片的色块、标题和图标上，再点击每张卡片一次，每次采证后移回空白处。', 'hover_click', ['wide']),
    'resize': ('视口宽度在 700 与 600 之间来回切换，切换后 50 毫秒和 1 秒各截一张图对比。', 'resize', ['bp_wide', 'bp_narrow']),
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


# ================================================================ static: page
req('SR-01', '页面背景、字体与组成', 'page', 'region')
ev('1.1', '整页铺一张演唱会现场的人群照片', '页面背景是题目给出地址的那张演唱会人群照片；纯色、渐变或别的图片不满足。', P, key='photo')
ev('1.1', '等比缩放铺满页面', '照片等比缩放铺满整个视口：不变形、不重复平铺，四周不露出没有照片的空白。', PJ, 'hscroll', members=['1280×900', '500×800', '375×667'])
ev('1.1', '居中', '照片居中铺放：裁掉的部分上下、左右大致对称，不是从左上角开始铺。', PJ)
ev('1.1', '照片上盖一层约八成不透明的白色，照片只隐约可见，整页呈浅灰白色', '照片上盖有一层半透明白色，照片只隐约可见，整页看上去是浅灰白色；照片原样清晰可见或白到完全看不出照片不满足。', PJ)
ev('1.2', '页面上的文字都用 Google Fonts 的 KoHo 字体', '页面文字使用 KoHo 字体，并且字体实际加载生效（字形与系统默认无衬线体明显不同）；字体加载失败属于环境问题，记 UNRESOLVED。', P)
ev('1.3', '四张卡片', '页面上有四张卡片；多于或少于四张不满足。', P, key='cards')
ev('1.3', '从上到下依次排列', '四张卡片上下排成一列；并排或排成网格不满足（编号由 SR-03 判）。', P, 'both', members=['宽屏', '窄屏'])
ev('1.3', '没有页面标题、页眉页脚和其他元素', '页面上没有明显多出来的页面级内容：页面标题、说明文字、导航或按钮。卡片上多出的小装饰不判。', PJ)

req('SR-02', '两套版式的切换、卡片排布与滚动', 'page.layout', 'relation')
ev('1.4', '页面宽度大于卡片的最大宽度（约为正文字号的 39 倍）时用宽屏版式', '断点约在卡片的最大宽度处：页面宽 700 时用宽屏版式（胶囊卡片、色块在一端），宽 600 时已换成窄屏版式（顶部横条、直角卡片）；两种宽度用同一套版式，或宽屏卡片被挤窄、被裁切都不满足。', PJ, 'bp')
ev('1.5', '卡片宽度固定为约正文字号的 39 倍', '宽屏卡片宽度约为正文字号的 39 倍（正文 16 像素时约 620 像素）；明显超过页面一半或不到正文字号的 30 倍不满足。', P)
ev('1.5', '不随页面变宽', '宽屏卡片宽度固定：1280 宽与 1920 宽下卡片宽度相同；随页面变宽不满足。', P, 'wide2')
ev('1.5', '水平居中', '宽屏卡片在页面中水平居中，左右留白大致相等。', P, members=CARDS)
ev('1.5', '高度约为宽度的四分之一', '宽屏卡片高度约为宽度的四分之一；接近正方形或细到不到宽度的八分之一不满足。', P, members=CARDS)
ev('1.5', '窄屏版式下，卡片占满页面宽度，左右不留边', '窄屏卡片占满页面宽度，左右两边不留空。', P, 'narrow', members=CARDS)
ev('1.5', '两种版式都从页面顶部开始排，第一张卡片上方和卡片之间的间距相同', '卡片从页面顶部开始排，第一张卡片上方的留白与卡片之间的间距大致相同；四张卡片在页面中竖直居中或第一张紧贴顶边不满足。', P, 'both', members=['宽屏', '窄屏'])
ev('1.5', '约为宽屏卡片高度的十分之一', '相邻卡片之间的间距约为宽屏卡片高度的十分之一；卡片挨在一起或间距超过宽屏卡片高度的一半不满足。', P, 'both', members=['宽屏', '窄屏'])
ev('1.6', '不出现横向滚动', '页面不能横向滚动，也没有横向滚动条。', P, 'hscroll', members=['1280×900', '500×800', '375×667'])
ev('1.6', '内容高于一屏时可以上下滚动', '内容高于视口时可以上下滚动看到全部卡片；内容被截断或滚动被禁止不满足。', P, 'short', members=['1280×640', '375×667'])
ev('1.6', '滚到底时最后一张卡片下方也留出同样的间距，卡片的投影完整露出', '滚到底时，最后一张卡片下方留有与卡片间距相近的空白，它的右下投影完整可见；卡片贴着页面底边、投影被切掉不满足。', PJ, 'short', members=['1280×640', '375×667'])
ev('1.6', '背景照片铺到页面最底', '滚到底时背景照片和白色罩层一直铺到页面最底部，下方不露出没有照片的空白或断开的接缝。', PJ, 'short', members=['1280×640', '375×667'])

# ================================================================ static: cards
req('SR-03', '四张卡片的内容', 'cards.content')
SPEC = [('2.2', '01', '橙色', '金黄色', 'GINGERBREAD', '橘子', '🍊'), ('2.3', '02', '绿色', '黄绿色', 'BROWNIE', '梨', '🍐'),
        ('2.4', '03', '深青蓝色', '青绿色', 'ICE CREAM', '葡萄', '🍇'), ('2.5', '04', '玫红色', '粉红色', 'LAVA CAKE', '草莓', '🍓')]
VW = ['宽屏', '窄屏']
for i, (ref, num, *_rest) in enumerate(SPEC, 1):
    ev(ref, f'编号 {num}', f'从上往下第 {i} 张卡片的编号为 {num}（两位数，个位前补 0）。', P, 'both', target=f'card{i}.number', members=VW)
for i, (ref, num, deep, *_rest) in enumerate(SPEC, 1):
    ev(ref, f'深色为{deep}', f'第 {i} 张卡片的深色（宽屏色块外端、窄屏横条深色端）为{deep}。', PJ, 'both', target=f'card{i}.deep', members=VW)
for i, (ref, num, deep, light, *_rest) in enumerate(SPEC, 1):
    ev(ref, f'浅色为{light}', f'第 {i} 张卡片的浅色（宽屏色块靠斜边处、窄屏横条浅色端）为{light}。', PJ, 'both', target=f'card{i}.light', members=VW)
for i, (ref, num, deep, light, name, *_rest) in enumerate(SPEC, 1):
    ev(ref, f'甜点名 {name}', f'第 {i} 张卡片标题第二行的甜点名为 {name}（逐字核对，不区分大小写；全大写由本 Requirement 的全大写条件判）。', P, target=f'card{i}.name')
ev('2.2+2.4', '说明文字“Cake muffin donut chocolate cake jelly sesame wafer tart pie muffin.”',
   '第 1、3 张卡片的说明文字逐字为 “Cake muffin donut chocolate cake jelly sesame wafer tart pie muffin.”。', P, target='card13.desc', members=['第1张', '第3张'])
ev('2.3+2.5', '说明文字“Cake cookie lemon muffin plum. Orange topping macaroon chocolate.”',
   '第 2、4 张卡片的说明文字逐字为 “Cake cookie lemon muffin plum. Orange topping macaroon chocolate.”。', P, target='card24.desc', members=['第2张', '第4张'])
for i, (ref, num, deep, light, name, fruit, emo) in enumerate(SPEC, 1):
    ev(ref, f'图标为{fruit}（{emo}）', f'第 {i} 张卡片的水果图标是{fruit}（{emo}），用同样字符或画得出是{fruit}的图标都满足。', PJ, target=f'card{i}.icon', key=f'icon{i}')
ev('3.4.3+2.6', 'OPTION', '每张卡片的编号旁都有文字 OPTION（逐字核对，不区分大小写）。', P, members=CARDS, key='option')
ev('3.5.3+2.6', '第一行为 DELICIOUS', '每张卡片标题第一行都是 DELICIOUS（逐字核对，不区分大小写）。', P, members=CARDS, key='delicious')
ev('2.6', '都显示为全大写', 'OPTION、DELICIOUS 和甜点名在页面上显示为全大写。只判已出现的文字。', P, members=['OPTION', 'DELICIOUS', '甜点名'], key='upper')

req('SR-04', '卡片的外形、投影、底色与组成', 'card')
ev('3.1.1', '胶囊形，左右两端是完整的半圆，上下边平直', '宽屏卡片是胶囊形：左右两端是完整的半圆，上下边平直；圆角很小的圆角矩形或椭圆不满足。', PJ, members=CARDS)
ev('4.1.1', '长方形，没有圆角', '窄屏卡片是直角长方形，没有圆角和半圆形圆头。', P, 'narrow', members=CARDS)
ev('3.1.2+4.1.2', '向页面右下方投出', '卡片有投影，并且偏向页面右下方；没有投影或投向其他方向不满足。', PJ, 'both', members=BOTH, key='shadow')
ev('3.1.2+4.1.2', '柔和', '卡片投影边缘柔和、逐渐淡出；边缘生硬的实色块不满足。', J, 'both', members=BOTH)
ev('3.1.2+4.1.2', '灰色投影', '卡片投影是半透明的灰色；纯黑、彩色投影不满足。', PJ, 'both', members=BOTH)
ev('3.1.3', '分界在卡片正中', '宽屏卡片底色分上下两半，分界在卡片高度的正中附近。', PJ, 'zoom', members=CARDS)
ev('4.1.3', '分界线在标题下沿', '窄屏卡片横条下方的底色分上下两半，分界在标题下沿（标题与圆点之间）。', PJ, 'nzoom', members=CARDS)
ev('3.1.3+4.1.3', '是一条清晰的横线，不是渐变过渡', '上下两半的分界是一条清晰的横线，不是渐变过渡。', PJ, 'both', members=BOTH)
ev('3.1.3+4.1.3', '上半为接近白色的极浅灰', '上半为接近白色的极浅灰，下半为浅灰，下半比上半暗；两半一样或上半更暗不满足。', PJ, 'both', members=BOTH)
ev('3.2.1+2.1', '一端是带编号的彩色色块，另一端是水果图标，中间是文字区', '宽屏每张卡片一端是带编号的彩色色块，另一端是水果图标，文字区在两者之间；四张卡片结构相同。', PJ, members=CARDS)
ev('3.2.2', '第 1、3 张的色块在页面左端', '第 1、3 张卡片的色块在页面左端（图标在右端）。', PJ, members=['第1张', '第3张'], key='side13')
ev('3.2.2', '第 2、4 张相反，色块在页面右端', '第 2、4 张卡片的色块在页面右端（图标在左端）。', PJ, members=['第2张', '第4张'], key='side24')
ev('4.2', '从上到下依次为彩色横条', '窄屏每张卡片最上方是彩色横条，标题、圆点和说明文字都在横条下方。', PJ, 'narrow', members=CARDS, key='bar')

req('SR-05', '宽屏色块与窄屏横条', 'block')
ev('3.3.1', '占卡片的一端', '宽屏每张卡片的一端有一块彩色色块，从卡片顶边一直到底边。', PJ, members=CARDS, key='block')
ev('3.3.1', '外端随卡片的半圆形圆头', '色块外端就是卡片的半圆形圆头，色块填满这一端的圆头；圆头内另起直边或留出底色不满足。', J, 'zoom', members=CARDS)
ev('3.3.1', '顶边宽约为卡片宽度的三分之一', '色块顶边（含圆头）宽约为卡片宽度的三分之一；不到五分之一或超过一半不满足。', PJ, members=CARDS,
   note='底边宽约五分之一由顶边宽度和斜边角度带出，不另设条件（见 granularity_policy.consequences）。')
ev('3.3.2', '靠卡片中部一侧的边是一条斜边', '色块靠卡片中部一侧的边是一条笔直的斜边；竖直边、弧线或锯齿不满足。', J, 'zoom', members=CARDS)
ev('3.3.2', '上端伸向卡片中部，往下逐渐退向卡片外端', '斜边上端离卡片中部更近、往下退向卡片外端，色块上宽下窄；方向相反不满足。', J, 'zoom', members=CARDS)
ev('3.3.2', '与竖直方向约成 27 度', '斜边与竖直方向约成 27 度；接近竖直（小于 10 度）或接近水平（大于 50 度）不满足。', PJ, 'zoom', members=CARDS)
ev('3.3.3+4.3.2', '横向渐变', '色块（窄屏为横条）是横向的颜色渐变；纯色或上下方向的渐变不满足。', PJ, 'both', members=BOTH)
ev('3.3.3', '卡片外端为深色，靠斜边处为浅色', '宽屏色块在卡片外端为深色，靠斜边处为浅色；方向相反不满足。', PJ, members=CARDS)
ev('3.3.4', '斜边下半段靠卡片中部的一侧有一块三角形', '色块斜边下半段靠卡片中部的一侧有一块三角形折角。', J, 'zoom', members=CARDS, key='fold')
ev('3.3.4', '三角形的三个顶点是斜边的中点、斜边的下端', '三角形的上顶点在斜边中点附近，只占斜边的下半段；从斜边上端就开始或只在底边附近一小块不满足。', J, 'zoom', members=CARDS)
ev('3.3.4', '底边上正对斜边上端的点', '三角形沿卡片底边伸到斜边上端的正下方，使色块轮廓的上下两端在竖直方向上大致对齐；明显短于或长于这个位置不满足。', PJ, 'zoom', members=CARDS)
ev('3.3.4', '颜色为深色，比旁边的浅色明显更深', '三角形是该卡片的深色，明显比紧挨着的色块浅色部分更深；与旁边颜色相同或更浅不满足。', PJ, 'zoom', members=CARDS)
ev('3.3.5+4.3.3', '色块的斜边带一圈柔和的深色阴影', '以下边缘都带柔和的深色阴影，落在旁边的卡片底色上：宽屏色块的斜边、宽屏三角形的斜边、窄屏横条的下边。只判已出现的边缘。', J, 'both',
   members=['宽屏色块斜边', '宽屏三角形斜边', '窄屏横条下边'])
ev('4.3.1', '占满卡片宽度', '窄屏横条占满卡片宽度。', P, 'narrow', members=CARDS)
ev('4.3.1', '高度约为标题区高度的一半', '窄屏横条高度约为下方标题两行所占高度的一半；高到与标题区相当或细成一条线不满足。', PJ, 'narrow', members=CARDS)
ev('4.3.2', '第 1、3 张深色在页面左侧', '窄屏第 1、3 张卡片横条的深色端在页面左侧。', PJ, 'narrow', members=['第1张', '第3张'], key='bar13')
ev('4.3.2', '第 2、4 张深色在页面右侧', '窄屏第 2、4 张卡片横条的深色端在页面右侧。', PJ, 'narrow', members=['第2张', '第4张'], key='bar24')
ev('4.1.1', '没有斜边、折角', '窄屏卡片上没有斜边和三角形折角，横条是规整的长方形。', J, 'narrow', members=CARDS)

req('SR-06', '编号与 OPTION', 'number')
ev('3.4.1', '在色块内避开斜边的部分左右居中', '宽屏编号与 OPTION 在色块内、避开斜边的部分左右居中，不压到斜边和三角形上。', PJ, 'zoom', members=CARDS)
ev('3.4.1', '上下大致居中', '宽屏编号与 OPTION 合起来在卡片中上下大致居中；贴着卡片顶边或底边不满足。', PJ, members=CARDS)
ev('3.4.1', '两行上下叠放', '宽屏编号在上、OPTION 在下，上下叠放；排成一行或上下颠倒不满足。', PJ, members=CARDS)
ev('3.4.1', '中线对齐', '宽屏编号与 OPTION 的竖直中线对齐（两行左右居中对齐）；左右明显错开不满足。', PJ, members=CARDS)
ev('3.4.2+3.4.3+4.3.4', '白色', '编号和 OPTION 都是白色。', P, 'both', members=['宽屏编号', '宽屏 OPTION', '窄屏编号', '窄屏 OPTION'])
ev('3.4.2', '中等字重', '宽屏编号为中等字重：不是粗体，也不是很细的字。', PJ, members=CARDS)
ev('3.4.2', '字号很大，约为卡片高度的三分之一多', '宽屏编号字号很大，约为卡片高度的三分之一多；不到卡片高度的五分之一或超过一半不满足。', P, members=CARDS)
ev('3.4.3', '细字重', '宽屏 OPTION 为细字重，比编号细。', PJ, members=CARDS)
ev('3.4.3', '字号约为编号的三分之一', '宽屏 OPTION 字号约为编号的三分之一；与编号一样大或不到编号的五分之一不满足。', P, members=CARDS)
ev('4.3.4', '编号和 OPTION 在横条中排成一行', '窄屏编号和 OPTION 在横条中排成一行；上下叠放不满足。', PJ, 'narrow', members=CARDS)
ev('4.3.4', '编号在左', '窄屏编号在左、OPTION 在右；顺序相反不满足。', PJ, 'narrow', members=CARDS)
ev('4.3.4', '两者之间空开约两个字宽', '窄屏编号与 OPTION 之间空开约两个字宽；紧挨着或分在横条两端不满足。', PJ, 'narrow', members=CARDS)
ev('4.3.4', '整体在横条内左右居中、上下居中', '窄屏编号与 OPTION 合起来在横条内左右居中、上下居中。', PJ, 'narrow', members=CARDS)
ev('4.3.4', '字号相同', '窄屏编号与 OPTION 字号相同。', P, 'narrow', members=CARDS)
ev('4.3.4', '比标题小一些', '窄屏编号与 OPTION 的字号比标题小一些；比标题大不满足。', P, 'narrow', members=CARDS)
ev('4.3.4', '编号字重略粗', '窄屏编号的字重比 OPTION 略粗。', PJ, 'narrow', members=CARDS)

req('SR-07', '标题、圆点与说明文字', 'text')
ev('3.5.1+4.6', '左对齐', '标题、圆点和说明文字的左边缘对齐（文字区在色块和图标之间由 SR-04 的组成条件判）。', P, 'both', members=BOTH)
ev('3.5.1', '第 1、3 张从色块斜边上端旁边稍空开一点开始', '宽屏第 1、3 张卡片的文字区从色块斜边上端旁边稍空开一点开始；压到色块上或离色块很远不满足。', PJ, members=['第1张', '第3张'])
ev('3.5.1', '第 2、4 张从图标右侧稍空开一点开始', '宽屏第 2、4 张卡片的文字区从图标右侧稍空开一点开始；压到图标上或离图标很远不满足。', PJ, members=['第2张', '第4张'])
ev('3.5.2', '从上到下依次为标题两行、一排圆点、说明文字', '标题两行、一排圆点、说明文字从上到下依次排列。', PJ, 'both', members=BOTH)
ev('3.5.3', '位于卡片上半部分，下沿贴近卡片中线', '宽屏标题两行在卡片上半部分，下沿贴近卡片中线。', PJ, members=CARDS)
ev('4.4', '在横条下方，靠卡片左边缘，左边距很窄', '窄屏标题在横条下方靠卡片左边缘，左边距很窄；居中或明显留出宽边不满足。', P, 'narrow', members=CARDS)
ev('3.5.3+4.4', '第一行为 DELICIOUS，较细；第二行为甜点名，粗体', '标题第一行比第二行明显细，第二行为粗体。', PJ, 'both', members=BOTH)
ev('3.5.3+4.4', '两行字号相同', '标题两行字号相同。', P, 'both', members=BOTH)
ev('3.5.3+4.4', '约为说明文字的 1.75 倍', '标题字号约为说明文字的 1.75 倍；与说明文字差不多大或超过 3 倍不满足。', P, 'both', members=BOTH)
ev('3.5.3+4.4', '颜色都为该卡片的深色', '标题两行都是该卡片的深色（与色块外端或横条深色端同色相）；黑色、灰色、浅色或别的卡片的颜色不满足。', PJ, 'both', members=BOTH)
ev('3.5.4+4.6', '一排 5 个', '标题下方有一排横向排列的圆点，共 5 个。', PJ, 'both', members=BOTH, key='dots')
ev('3.5.4+4.6', '等距的实心圆点', '圆点是等距排列的实心小圆；空心圆、方块或间距不等不满足。', PJ, 'both', members=BOTH)
ev('3.5.4+4.6', '直径约为说明文字字号的四分之三', '圆点直径约为说明文字字号的四分之三；大于说明文字字号的 1.5 倍或小到不足四分之一不满足。', P, 'both', members=BOTH)
ev('3.5.4+4.6', '相邻圆点中心的距离约为直径的 2 倍', '相邻圆点中心的距离约为直径的 2 倍；圆点挨在一起或中心距超过直径的 4 倍不满足。', P, 'both', members=BOTH)
ev('3.5.4+4.6', '最左边一个为深色，向右逐个变淡，最右边一个很淡', '最左边的圆点是该卡片的深色，向右逐个变淡，最右边一个很淡；五个一样深或方向相反不满足。', PJ, 'both', members=BOTH)
ev('3.5.5', '黑色', '说明文字为黑色（或接近黑色的深灰）。', P, 'both', members=BOTH)
ev('3.5.5', '常规字重', '说明文字为常规字重，不是粗体。', P, 'both', members=BOTH)
ev('3.5.5', '折成两行', '宽屏说明文字折成两行；一行或三行以上不满足。', P, members=CARDS)
ev('4.6', '说明文字横跨整张卡片，页面较宽时一行显示，较窄时自动换行', '窄屏说明文字的宽度横跨整张卡片（不只占一窄栏），放不下时自动换行；文字溢出卡片或被截断不满足。', PJ, 'wrap', members=['500 宽', '375 宽'])

req('SR-08', '水果图标', 'icon')
ev('3.6.1', '卡片上半部分内，上下居中', '宽屏图标在卡片上半部分内、上下居中。', PJ, members=CARDS)
ev('3.6.1', '靠近圆头内侧', '宽屏图标靠近没有色块那一端的圆头内侧，在文字区外侧。', PJ, members=CARDS)
ev('3.6.2', '约为说明文字字号的 1.5 倍', '宽屏图标大小约为说明文字字号的 1.5 倍；与说明文字一样大或超过 3 倍不满足。', PJ, members=CARDS)
ev('3.6.2+4.5', '彩色', '图标是彩色的；黑白或单色剪影不满足。', PJ, 'both', members=BOTH)
ev('4.5', '在标题所在高度的卡片右端，上下居中', '窄屏图标在标题两行所在高度的卡片右端，上下居中。', PJ, 'narrow', members=CARDS)
ev('4.5', '比宽屏略大，约为说明文字字号的 1.75 倍', '窄屏图标约为说明文字字号的 1.75 倍，比宽屏图标略大；比宽屏小不满足。', PJ, 'both', members=CARDS)

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.1', '所有内容始终静止', '页面加载后间隔 2 秒的两张截图相同，没有自动播放或循环的动画。', P, 'idle')
ev('M1.1', '鼠标悬停、点击都没有变化', '指针悬停在卡片各部分上、点击卡片之后，画面没有变化（不放大、不翻转、不变色、不弹出内容）。', P, 'poke', members=['悬停', '点击'])
ev('M1.2', '版式在宽屏和窄屏之间直接切换，没有过渡动画', '页面宽度跨过断点后 50 毫秒的截图已与 1 秒后的截图相同，没有过渡动画。', P, 'resize', members=['变窄', '变宽'])

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['input_full_refs']}
missing = [k for k in ITEMS if k not in used]
assert not missing, f'input_full items without a rule: {missing}'
import sys
sys.path.insert(0, str(OUTDIR))
from final_sources import FS
FINAL = CASE / 'input.json'
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {f'F{i}': t for i, t in enumerate(final[FR].split('\n\n'), 1)}
PARA['M1'] = final[MC]
FIELD = {'F': FR, 'M': MC}
for r in R:
    r['source_fields'] = []
    for e in r['mandatory_evidence']:
        k = f"{r['id']}.{e['id']}"
        paras, quote, basis = FS[k]
        paras = paras.split('+')
        assert all(x in ''.join(PARA[p] for p in paras) for x in quote.split('；')), (k, quote)
        e['source_refs'] = paras
        e['source_quote'] = quote
        e['source_fields'] = sorted({FIELD[p[0]] for p in paras})
        e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
        r['source_fields'] += [x for x in e['source_fields'] if x not in r['source_fields']]
assert set(FS) == {f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']}
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(up, down, when, vp='wide'):
    assert up in EV and all(d in EV for d in down), (up, down)
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': vp, 'downstream': down, 'when': when}


prerequisites = [
    pre(KEYS['cards'], [k for k in EV if k.split('.')[0] in ('SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08')],
        '确认缺少卡片时，只阻断与缺少的那几张有关的成员'),
    pre(KEYS['block'], [k for k in ids('SR-05', KEYS['block']) if 'narrow' not in EV[k]['sample_viewports'] or 'wide' in EV[k]['sample_viewports']]
        + ['SR-06.C1', KEYS['side13'], KEYS['side24']], '确认宽屏某张卡片没有色块；只阻断该张的宽屏色块成员'),
    pre(KEYS['fold'], ['SR-05.C10', 'SR-05.C11', 'SR-05.C12'], '确认某张卡片没有三角形折角'),
    pre(KEYS['bar'], ['SR-05.C14', 'SR-05.C15', KEYS['bar13'], KEYS['bar24'], 'SR-06.C10', 'SR-06.C13'], '确认窄屏某张卡片没有横条', 'narrow'),
    pre(KEYS['dots'], ids('SR-07')[ids('SR-07').index(KEYS['dots']) + 1:][:4], '确认某张卡片没有圆点；只是数量不对时照常判'),
    *[pre(KEYS[f'icon{i}'], ids('SR-08'), f'确认第 {i} 张卡片没有水果图标；只阻断该张的成员') for i in range(1, 5)],
]
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面整体：背景、字体、版式切换、排布、滚动与静止', 'cap': 1.5, 'requirements': ['SR-01', 'SR-02', 'DR-01']},
    {'id': 'M2', 'name': '卡片', 'cap': 8.5, 'requirements': ['SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-251',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-22', 'by': 'user',
               'user_words': '可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题',
               'before_outputs': True,
               'note': '用户 09:14Z 确认第四步修改结果并要求开始完整评测，按原话冻结；冻结在生成和读取任何模型输出之前，看到输出后不改规则、input、GT 和模块上限。GT 自测 Judge API 花费上限 1 元，超出部分由 Claude 逐条判定；三份输出走 Judge API，每份评测上限 3 元（用户 09:14Z：“每份输出评测额度3元，不是生成额度”）。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs；M 开头为 motion_constraints 的条目）；第四步一致性检查后，来源改为最终 input.json 的段落（F=功能，M=动效），能逐字找到的写原文，找不到的标“推断”并写依据。'},
    'consistency_review': {'date': '2026-12-22', 'by_user': '可以，按照这个方案改',
                           'changes': ['input 删去底色两半各自的细微渐变，规则删去对应两条', '取值不同的 9 处拆开（编号、深色、浅色、甜点名、图标按卡片各一条，说明文字、色块一端、窄屏深色端、宽屏文字起点按 01/03 与 02/04 两组）',
                                       'SR-07.C6 窄屏左边距、SR-07.C19 窄屏说明文字换行放宽到最终 input 的说法', 'SR-01.C8 多余元素只判明显多出的页面级内容', '来源改到最终 input.json']},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input_full.json 的全部需求，每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html（2026-12-22 按用户“两处都改”修改）是最初提取 input_full.json 的来源；规则冻结后只用于绑定与自测。',
        'model_outputs': '草稿阶段，尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080},
                      'narrow': {'width': 500, 'height': 800}, 'phone': {'width': 375, 'height': 667},
                      'wide_short': {'width': 1280, 'height': 640},
                      'bp_wide': {'width': 700, 'height': 900}, 'bp_narrow': {'width': 600, 'height': 900},
                      'note': '宽屏、窄屏各取一个主视口；其余视口只用于条件里写明的尺寸、断点、换行和滚动检查。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '折角、斜边阴影和底色分界较细，给 Judge 附每张卡片的 3 倍放大截图。',
        'resources': 'KoHo 字体（Google Fonts）和背景照片外链；加载失败属于环境问题，记 UNRESOLVED。水果 emoji 的字形随系统字体不同，不按字形细节判。',
    },
    'measure_policy': {
        'left_right': '卡片是平面的，本案左右上下都按页面方向。',
        'approximate': 'input 中的“约”“大约”和比例按清楚可辨的差别判，条件里写的界限只用来排除明显不符。',
        'program_first': '尺寸、位置、颜色、字体、文字、滚动和动画由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '四张卡片相同的要求合为一条，任一张不满足即不满足，按出错的张数在档内取值；宽屏、窄屏要求相同的也合为一条。',
        'text_case': f"文字逐字核对时不区分大小写，全大写只由 {KEYS['upper']} 判。",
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停/点击、改变视口或连续采证。'},
    'granularity_policy': {
        'parallel': '同一个事实、同一个取值作用在四张卡片、宽屏与窄屏两种版式、几个视口或几条边缘上时合为一条，只判一次、定一档；成员见各条 members。取值不同的不算并列，分开写（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）：编号、深色、浅色、甜点名、图标按卡片各一条，说明文字、色块在哪一端、窄屏深色端、宽屏文字起点按 01/03 与 02/04 两组各一条。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开；一条条件里只判一个事实，并列合一只合并同一事实的多个成员。',
        'different_requirements': '宽屏与窄屏写法不同的要求（底色分界位置、深色端方向、编号排法、图标大小与位置）分开写，不合并。',
        'consequences': '由另一条件必然带来的结果不重复设条件：色块底边约五分之一宽（顶边宽度加斜边角度）；折角轮廓呈“<”“>”（三角形两个顶点加色块左右交替）；宽屏图标在没有色块的一端（组成顺序）；圆点在卡片下半部分开头（标题下沿贴中线加上下顺序）。',
    },
    'score_modules': {
        'status': '用户 2026-12-22 定（“按 1.5 和 8.5”），在任何模型输出生成前设定。模块按 input_full 1.3 的组成（四张卡片）划分，页面整体与背景单列。',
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
            '多余元素': '只由 SR-01.C8 判；缺少的元素由其存在条件判。',
            '主题色': '色相只由 SR-03 的深色、浅色条件（每张卡片各一条）判；标题、圆点、三角形用的是不是本卡片的深色，由各自条件按“同卡片色块的深色”比较，不再判色相。',
            '文字内容与大小写': '逐字内容由 SR-03 的文字条件判（不区分大小写），全大写只由 ' + KEYS['upper'] + ' 判。',
            '卡片宽度': '宽度数值由 SR-02.C2 判，固定不变由 SR-02.C3 判。',
            '断点': '用哪套版式只由 SR-02.C1 判；各版式自己的外观由 SR-04 至 SR-08 在主视口判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-22',
                     'checked': ['input_full quotes are literal substrings of input_full.json items', 'final source quotes are literal substrings of the final input.json paragraphs', 'every input_full item is covered by at least one rule',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['GT self-test', 'Judge run', 'API calls', 'model generation or scoring']},
    'evidence_count': {'static': n_s, 'dynamic': n_d, 'total': n_s + n_d},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | 最终 input | 来源 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            src = e['source_quote'] if e['source_basis'] == '明确写出' else e['source_basis']
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {src} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
for r in R:
    print(r['id'], len(r['mandatory_evidence']))
