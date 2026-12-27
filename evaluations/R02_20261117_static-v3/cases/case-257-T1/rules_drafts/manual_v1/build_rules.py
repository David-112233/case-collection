"""Build eval_rules.json and the listing part of review.md for case-257 (step 2 of case-construction).
Every condition cites input_full.json: source_refs are its item numbers, source_quote is a literal piece of the first item.
Run from the repo root: python cases/case-257-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
FINAL = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'6.3', '6.4', '6.5', '7.2', '7.3', '7.4', '7.5', '7.6'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.3 下方是大片空白背景': '木屋靠近顶部（SR-01.C5）、高度约为宽度的一半（SR-01.C8），下方自然是空白。',
    '3.3 能看到的面': '由朝向和视线高度（SR-03.C1–C3）决定；屋顶底面由 SR-12 判。',
    '3.4 靠颜色区分朝向': '各个面的颜色已在 SR-04、SR-05、SR-09 分别判。',
    '4.2 台阶面朝向房子右侧': '缩进在房子右边（SR-04.C4），台阶面必然朝右。',
    '6.3.1 八根立柱': '各处的立柱都在就是八根；数量不再另判（SR-06.C4–C7）。左后角看不到，不判。',
    '7.3.5 玻璃半透明': '半透明与直接画成浅棕黄色在画面上分不出来，只判颜色（SR-10.C11）。',
    '7.4.5 门板上下边缘更陡、右下角伸到墙脚线外': '门向外打开约 25 度（SR-11.C13–C15）必然带来的结果。',
}

W = '1280×900'
VP = {
    'wide': (f'{W} 默认状态。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应区域的 3 倍放大截图。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比位置和尺寸。', 'default', ['wide', 'xwide']),
    'narrow': (f'500×800 默认状态，与 {W} 对比。', 'default', ['wide', 'narrow']),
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
         'required_objects': [target], 'sample_viewports': samples, 'input_full_refs': refs}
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


# ================================================================ M1 page and person
req('SR-01', '页面整体：背景、位置、大小与缩放', 'page', 'region')
ev('1.1', '浅米色', '整页背景为浅米色；纯白、深色或其他色系不满足。', PJ)
ev('1.1', '纯色', '背景是均匀的纯色，没有渐变、纹理或图案。', PJ)
ev('1.2', '没有文字、地面、投影', '页面上没有明显多余的标题、说明文字或按钮。只判这类页面级的多余内容，画面里的小装饰不影响本条。', PJ)
ev('1.2', '没有文字、地面、投影', '木屋下方直接是背景，没有画出地面、草地或房子投在地上的影子。', J)
ev('1.3', '木屋靠近页面顶部', '木屋靠近页面顶部，屋顶上方只留一小段空白；整体放在页面中部或下部不满足。', PJ, 'xwide', target='house')
ev('1.3', '水平方向大致居中、略偏左', '木屋在水平方向大致居中，可以略偏左；明显靠右或贴在一侧不满足。', PJ, 'xwide', target='house')
ev('1.4', '木屋连同地台约占页面宽度的六分之五', '1280 宽的页面上，木屋连同地台约占页面宽度的六分之五；不到三分之二，或超出页面被切掉不满足。', PJ, target='house')
ev('1.4', '高度约为宽度的一半多一点', '木屋从屋顶到楼梯脚的总高约为总宽的一半多一点；明显扁长（不到四成）或接近正方形不满足。', PJ, target='house')
ev('1.4', '页面更宽时，木屋大小不变', '页面从 1280 变到 1920 宽时，木屋大小不变；随页面放大不满足。', P, 'xwide', target='house')
ev('1.4', '整幅画面随页面宽度等比缩小', '页面变到 500 宽时，整幅画面随宽度等比缩小，木屋仍然完整、各部分的相对位置和比例不变；被裁掉、大小不变或重新排列不满足。', PJ, 'narrow', target='house')

req('SR-02', '小人', 'person')
ev('1.2+2.1', '一个黑色小人', '页面上有一个小人；没有不满足。', J, key='person')
ev('2.1', '站在楼梯最下面一级的前方，靠楼梯在画面上的左端', '小人站在楼梯最下面一级的前方、靠楼梯在画面上的左端；站在地台上、门口或远离楼梯不满足。', PJ)
ev('2.1+6.5.4', '挡住楼梯和一侧扶手的一部分', '小人画在楼梯和靠墙一侧的扶手前面，挡住它们的一部分；被楼梯或扶手挡住不满足。', J)
ev('2.2', '约为门高的五分之四', '小人在画面上的高度约为门高的五分之四；比门还高或不到门高的一半不满足。', PJ)
ev('2.3', '扁平的剪影', '小人是扁平的剪影，没有明暗、体积感，也没有画出五官和衣服细节。', J)
ev('2.3', '头是竖长的椭圆', '头是竖长的椭圆；方形、横向椭圆不满足。接近正圆时按轻微偏差处理。', J, 'zoom')
ev('2.3', '与身体之间有一条细缝', '头和身体之间有一条细缝，不相连。', J, 'zoom')
ev('2.3', '身体上端是圆弧形的肩', '身体上端是圆弧形的肩；方肩或尖顶不满足。', J, 'zoom')
ev('2.3', '下端平直', '身体下端是平直的；收成圆底或尖底不满足。', J, 'zoom')
ev('2.3', '两条分开的短腿，中间留一条窄缝', '身体下面有两条短腿，中间留一条窄缝；没有腿或两腿连成一块不满足。', J, 'zoom')
ev('2.3', '没有五官、手臂和衣服细节', '小人没有画手臂。', J, 'zoom')
ev('2.4', '全身纯黑', '小人全身纯黑；灰色、棕色或分段配色不满足。', PJ)

# ================================================================ M4 whole house + main building (part 1)
req('SR-03', '木屋整体的朝向、视角、透视与配色', 'house', 'region')
ev('3.1', '正面朝向画面右前方，右侧面朝向画面左前方', '有门的正面朝向画面右前方，在画面的右半边；房子的右侧面在画面的左半边。左右画反（正面在画面左边）不满足。', J)
ev('3.1', '房子斜对着观看者', '房子斜对着观看者，同时看得到相邻的两面墙，墙角在两面墙之间、离观看者最近；只看到一面墙的正视或侧视不满足。', J)
ev('3.1+3.3', '看得到地台的顶面', '视线高于地台，看得到地台的顶面；看不到顶面，或从很高处俯视、看得到两个屋顶斜面的顶面不满足。', J)
ev('3.1', '屋脊在画面上接近水平', '主屋的屋脊在画面上接近水平；明显倾斜（超过约 10 度）不满足。', PJ)
ev('3.2', '离观看者近的墙角最高，墙面向两侧远处逐渐变矮', '有明显的近大远小：离观看者最近的墙角最高，两面墙都向远处逐渐变矮；墙的上下边平行、没有近大远小不满足。', PJ)
ev('3.2', '竖直的棱边在画面上保持竖直', '墙角、柱子等竖直的棱边在画面上保持竖直，不向内或向外倾斜。', PJ)
ev('3.2', '正面的墙脚线向画面右侧上斜约 12 度', '正面的墙脚线向画面右侧上斜，约 12 度；水平、向下斜或陡到超过 25 度不满足。', PJ)
ev('3.2', '右侧面的墙脚线向画面左侧上斜约 15 度', '右侧面的墙脚线向画面左侧上斜，约 15 度；水平、向下斜或陡到超过 30 度不满足。', PJ)
ev('3.4', '墙面最浅，地台和围栏较深', '墙面比地台和围栏浅；墙面更深，或深浅分不出来不满足。', PJ)
ev('3.4', '整体为由浅到深的木色', '木屋整体用由浅到深的木色；大面积用了木色以外的颜色不满足。屋顶条纹里的橄榄绿、白色的门不影响本条。', PJ)

# ================================================================ M2 deck and stairs
req('SR-04', '地台', 'deck')
ev('4.1+1.2', '一块平放的厚板，托住主屋', '主屋下面有一块平放的、有厚度的地台，主屋立在它上面；没有地台、只是一条线，或主屋悬空、陷进地台不满足。', J, key='deck')
ev('4.1', '四周都比主屋的墙宽出一圈', '地台在看得见的各边都比主屋的墙宽出一圈，形成走道；与墙齐平不满足。', PJ)
ev('4.1', '厚度约为墙高的六分之一', '地台厚度约为墙高的六分之一；薄到不足墙高的十二分之一或厚到超过三分之一不满足。', PJ)
ev('4.2', '正面偏右约三分之一的一段向后缩进', '地台正面不是一条直边：靠房子右边（画面左侧）的一段向后缩进，另一段向前突出；正面是一整条直边，或缩进在房子左边不满足。', J, key='notch')
ev('4.2', '偏右约三分之一的一段', '缩进的一段约占正面宽度的三分之一，比突出的一段短；缩进段更长或只有很窄一条不满足。因近大远小，它在画面上会显得更宽一些。', PJ)
ev('4.2', '缩进深度约为地台前后长度的五分之一', '缩进的深度约为地台前后长度的五分之一；只缩进一点点或缩进超过一半不满足。', PJ)
ev('4.3', '顶面为深棕色', '地台顶面为深棕色。', PJ)
ev('4.3', '右侧面为偏橄榄绿的棕色', '地台右侧面（画面左侧的侧面）为偏橄榄绿的棕色；与其他面同色或没有偏绿不满足。', PJ)
ev('4.3', '缩进段的正面和台阶面为中等棕色', '缩进段的正面、两段之间的台阶面都为中等棕色。', PJ, members=['缩进段的正面', '两段之间的台阶面'])
ev('4.3', '突出段的正面为稍浅、偏橙的棕色', '突出段的正面为稍浅、偏橙的棕色，比缩进段的正面浅；与缩进段同色或更深不满足。', PJ)
ev('4.3+5.3', '上边缘有一条细的浅橙棕色亮边', '地台各侧面的上边缘、楼梯各级踏面的边缘都有一条细的浅橙棕色亮边；没有亮边或粗成色带不满足。', J, 'zoom', members=['地台侧面的上边缘', '楼梯踏面的边缘'], target='deck_and_stairs_edges')

req('SR-05', '门前楼梯', 'stairs')
ev('5.1+1.2', '在地台正面的缺角处', '地台正面的缺角处有一段楼梯；没有楼梯，或楼梯不在缺角处不满足。', J, key='stairs')
ev('5.1', '朝房子右侧（画面左下方）逐级下降', '楼梯与正面墙平行，朝房子右侧（画面左下方）逐级下降；正对着门向前下降，或朝相反方向下降不满足。', J)
ev('5.2', '三级', '楼梯有三级；数量不是三级不满足。', J, 'zoom')
ev('5.2', '每级的高度和深度大致相同', '三级的高度和深度大致相同；某一级明显更高或更宽不满足。', PJ, 'zoom')
ev('5.2', '最上面一级略低于地台顶面', '最上面一级略低于地台顶面；高出地台，或比地台低出两级以上的高度不满足。', J, 'zoom')
ev('5.2', '一整块侧板，上边缘呈三级阶梯形', '楼梯朝向正面的一侧是一整块侧板，上边缘是阶梯形；侧面镂空，或上边缘是斜线不满足。', J)
ev('5.3', '踏面（水平面）为中等棕色', '踏面（水平面）为中等棕色。', PJ, 'zoom')
ev('5.3', '踢面（竖直面）比踏面深', '踢面（竖直面）比踏面深；两者同色分不出台阶，或踢面更浅不满足。', PJ, 'zoom')
ev('5.3', '侧板最深，为深褐色', '侧板为深褐色，是楼梯上最深的面。', PJ)

# ================================================================ M3 fence
req('SR-06', '围栏的整体与立柱', 'fence_posts')
ev('6.1+1.2', '沿地台边缘的一圈立柱、连接立柱的水平横木', '地台上有一道沿边缘的围栏，由立柱和横木组成；没有围栏，或只有柱子、只有横木不满足。', J, key='fence', target='fence')
ev('6.2', '约为墙高的五分之一', '围栏比较矮，约为墙高的五分之一；高到墙高的三分之一以上不满足。', PJ, target='fence')
ev('6.2', '在楼梯口断开', '围栏在楼梯口断开，留出上地台的口子；横木挡住楼梯口不满足。', J, target='fence')
ev('6.3.1', '右后角、右前角、缩进段与台阶面相交的内角、楼梯口的两侧（靠墙一侧一根、突出段的右前角一根）、左前角', '地台的右后角（画面最左）、右前角（两面墙交角的前方）、左前角（画面最右）各有一根立柱。', J, members=['右后角', '右前角', '左前角'], key='corner_posts')
ev('6.3.1', '缩进段与台阶面相交的内角', '缩进段与台阶面相交的内角有一根立柱。', J)
ev('6.3.1', '楼梯口的两侧（靠墙一侧一根、突出段的右前角一根）', '楼梯口的两侧各有一根立柱：靠墙一侧一根、突出段的右前角一根。', J, members=['靠墙一侧', '突出段的右前角'], key='mouth_posts')
ev('6.3.1', '楼梯脚下两根，分别在最下面一级的两端', '楼梯最下面一级的两端各有一根立柱。', J, members=['靠墙一侧', '外侧'], key='foot_posts')
ev('6.3.2', '细长的扁方柱', '围栏立柱是细长的扁方柱；圆柱或粗墩不满足。', J, 'zoom')
ev('6.3.2', '顶部为圆头', '立柱顶部是圆头；平顶或尖顶不满足。顶端被挡住的不判。', J, 'zoom')
ev('6.3.2', '略高出横木', '立柱顶端略高出横木；与横木齐平、低于横木，或高出一大截不满足。顶端被挡住的不判。', PJ, 'zoom')
ev('6.3.3', '靠墙一侧斜扶手两端的两根和左前角的一根，上端为棕色，越往下越深，到底端为深褐色', '楼梯靠墙一侧上下两根和左前角（画面最右）那根，从上端的棕色向下渐变到深褐色；没有渐变或越往下越浅不满足。', PJ, 'zoom', members=['楼梯口靠墙一侧', '楼梯脚靠墙一侧', '左前角'])
ev('6.3.3', '其余五根上端为棕色，越往下越浅，到底端为浅橙棕色', '其余五根立柱（右后角、右前角、内角、突出段的右前角、楼梯脚外侧）从上端的棕色向下渐变到浅橙棕色；没有渐变或越往下越深不满足。', PJ, 'zoom', members=['右后角', '右前角', '内角', '突出段的右前角', '楼梯脚外侧'])
ev('6.3.2', '侧边露出一条窄窄的侧面', '立柱侧边露出一条窄窄的侧面，看得出厚度；没有厚度的单片不满足。', J, 'zoom')

req('SR-07', '围栏横木', 'fence_rails')
ev('6.4.1', '地台右侧、缩进段正面、突出段正面、后侧和左侧的边缘各一根长横木', '地台的右侧（画面左侧）、缩进段正面、突出段正面、后侧（画面最左端、主屋后面露出的一截）、左侧（画面右侧、主屋后面露出的一截）的边缘各有一根长横木。后侧和左侧只看露出的部分。', J, members=['右侧', '缩进段正面', '突出段正面', '后侧', '左侧'], key='rails')
ev('6.4.1', '另有一根短横木，从缩进段的内角通到楼梯口靠墙一侧的立柱', '有一根短横木，从缩进段的内角通到楼梯口靠墙一侧的立柱。', J, 'zoom')
ev('6.2', '只有一道横木', '围栏每一边只有一道横木；上下两道或更多，或做成竖条栅栏不满足。', J)
ev('6.2', '横木下方是空的', '横木下方是空的，能透出后面的墙、地台顶面或背景；用实板封住不满足。', J)
ev('6.4.2+6.5.2', '扁平的长条木板', '横木和两根斜扶手都是扁平的长条木板；圆杆或细线不满足。', J, members=['水平横木', '斜扶手'], target='rails_and_handrails')
ev('6.4.2', '固定在立柱上部', '横木固定在立柱的上部；在立柱中间或底部不满足。', J)
ev('6.4.2', '高度约为围栏高度的五分之二', '横木的高度约为围栏高度的五分之二；细到不足五分之一或宽到超过三分之二不满足。', PJ)
ev('6.4.2+6.2', '与地台边缘平行', '各根横木沿着地台的边缘走，与对应的边缘平行；离开边缘或方向明显不一致不满足。', PJ)
ev('6.4.3', '右侧和正面的横木为棕色', '右侧（画面左侧）和正面的横木为棕色。', PJ, members=['右侧', '缩进段正面', '突出段正面'])
ev('6.4.3', '后侧和左侧的横木露出朝内的一面，为接近黑色的深褐色', '后侧和左侧的横木（主屋两边露出的两截）为接近黑色的深褐色，比右侧和正面的横木深得多。', PJ, members=['后侧', '左侧'])
ev('6.4.3+6.5.3', '上边缘都有一条细的浅橙棕色亮边', '横木和斜扶手的上边缘都有一条细的浅橙棕色亮边；没有亮边或粗成色带不满足。', J, 'zoom', members=['水平横木', '斜扶手'], target='rails_and_handrails')
ev('6.4.4', '右侧和正面的横木挡在主屋和地台前面', '右侧和正面的横木挡在主屋和地台前面；被墙或地台盖住不满足。', J)
ev('6.4.4', '后侧和左侧的横木被主屋挡住一部分，只在主屋两边露出来', '后侧和左侧的横木在主屋后面，只在画面上主屋的左右两边露出来；画在墙前面不满足。', J, members=['后侧', '左侧'])

req('SR-08', '楼梯扶手', 'handrails')
ev('6.5.1+6.1', '两根，分别沿楼梯的两边', '楼梯两边各有一根斜扶手。', J, members=['靠墙一侧', '外侧'], key='handrails')
ev('6.5.1', '从楼梯口的立柱上部向下斜到楼梯脚下的立柱上部', '斜扶手的两端分别接在楼梯口和楼梯脚下的立柱上部；悬空或接不到立柱不满足。', J, members=['靠墙一侧', '外侧'])
ev('6.5.1', '与楼梯的坡度一致', '斜扶手的坡度与楼梯一致；水平或明显更陡、更缓不满足。', PJ, members=['靠墙一侧', '外侧'])
ev('6.5.3', '靠墙一侧的一根比另一根略深', '靠墙一侧的扶手比外侧的略深；更浅或看不出差别不满足。', PJ)
ev('6.5.4', '外侧的一根挡住楼梯的一部分', '外侧的扶手在楼梯前面，挡住楼梯的一部分；被楼梯盖住不满足。', J)

# ================================================================ M4 main building (part 2)
req('SR-09', '墙体与山墙', 'walls')
ev('7.2.1+7.1', '长方体，立在地台上', '主屋的墙体是一个长方体；没有墙体，或墙面之间接不上、有明显缺口不满足。', J, key='walls')
ev('7.2.1', '正面墙的上方连着一个三角形山墙', '正面墙的上方有一个三角形山墙，一直到屋脊下面；屋顶下面是空的或透出背景不满足。', J, key='gable')
ev('7.2.1', '与下方的墙是连成一片的同一平面', '山墙和下方的墙在同一平面上，连成一片，看不到分界线或台阶。', J)
ev('7.2.1', '山墙高度约为下方墙高的一半', '山墙高度约为下方墙高的一半；不到四分之一或与墙一样高不满足。', PJ)
ev('7.2.2', '正面墙的宽度约为右侧墙的 1.5 倍', '在画面上，正面墙的宽度约为右侧墙的 1.5 倍；右侧墙更宽，或正面墙超过右侧墙的 2.5 倍不满足。', PJ)
ev('7.2.3', '都是均匀的纯色', '墙面是均匀的纯色，没有木纹、拼板线或渐变。', PJ, members=['正面墙和山墙', '右侧墙'])
ev('7.2.3', '正面墙和山墙为浅黄棕色', '正面墙和山墙为浅黄棕色。', PJ, members=['正面墙', '山墙'])
ev('7.2.3', '右侧墙为同色系、略深的黄棕色', '右侧墙与正面墙同色系，略深一点；更浅、完全同色，或深到像另一种颜色不满足。', PJ)

req('SR-10', '窗', 'windows')
ev('7.3.1+7.1', '右侧墙和正面墙各两扇', '右侧墙和正面墙各有两扇窗。', J, members=['右侧墙', '正面墙'], key='windows')
ev('7.3.1', '都在墙的中上部', '窗都在墙的中上部；低到墙的下半部不满足。', PJ, members=['右侧墙的两扇', '正面墙的两扇'])
ev('7.3.1', '同一面墙上的两扇高度相同', '同一面墙上的两扇窗在墙上的高度相同（随墙的透视一起倾斜）；一高一低不满足。', PJ, members=['右侧墙', '正面墙'])
ev('7.3.1', '分别靠近墙的两端', '同一面墙上的两扇窗分别靠近墙的两端；挤在一起或都在一侧不满足。', PJ, members=['右侧墙', '正面墙'])
ev('7.3.2', '四扇大小相同', '四扇窗大小相同（近大远小造成的差别不算）。', PJ)
ev('7.3.2', '高度约为墙高的五分之二', '窗的高度约为墙高的五分之二；不到四分之一或超过六成不满足。', PJ)
ev('7.3.2', '随墙面的透视在画面上变形', '窗贴在墙面上，随墙面的透视一起变形；仍是正对观看者的矩形不满足。', J, members=['右侧墙的两扇', '正面墙的两扇'])
ev('7.3.3', '正对着看接近正方形', '窗框接近正方形，在画面上略显竖长；明显横长或瘦高（高超过宽的两倍）不满足。', PJ)
ev('7.3.3', '四周为等宽的浅米黄色边框', '窗的四周都有边框，边框宽度大致相等。', J, 'zoom', key='win_frame')
ev('7.3.4', '一条竖条和一条横条在框内正中交叉成十字', '窗框内有一条竖条和一条横条，在正中交叉成十字，分成大小相同的四格；没有十字，或格数不是四格不满足。', J, 'zoom', key='cross')
ev('7.3.5', '浅棕黄色，比窗框深', '玻璃为浅棕黄色，比窗框深；蓝色、白色、黑色，或与窗框分不开不满足。', PJ, 'zoom')
ev('7.3.6', '每扇窗下沿有一条横向窄条', '每扇窗的下沿有一条横向窄条（窗台）。', J, 'zoom', key='sill')
ev('7.3.6', '比窗框略宽', '窗台比窗框略宽，两边稍微伸出；与窗框等宽、更窄或宽出很多不满足。', PJ, 'zoom')
ev('7.3.6', '两端为圆头', '窗台两端是圆头；方头不满足。', J, 'zoom')
ev('7.3.5+7.3.6', '玻璃上沿有一条细的深棕色线', '玻璃的上沿、窗台的上沿各有一条细的深棕色线。', J, 'zoom', members=['玻璃上沿', '窗台上沿'])
ev('7.3.4+7.3.5+7.3.6', '从画面左到右由暗变亮', '十字窗格、玻璃、窗台从画面左到右都由暗变亮；没有明暗变化或方向相反不满足。', PJ, 'zoom', members=['十字窗格', '玻璃', '窗台'])
ev('7.3.3+7.3.4+7.3.6+7.4.4+7.4.6+7.4.7', '浅米黄色边框', '以下部件为浅米黄色：窗框、十字窗格（与窗框接近即可）、窗台、门板边框、门把手、门楣。只判已出现的部件。', PJ, 'zoom', members=['窗框', '十字窗格', '窗台', '门板边框', '门把手', '门楣'], target='cream_trim')

req('SR-11', '门', 'door')
ev('7.4.1+7.1', '一扇，在正面墙的正中、两扇窗之间', '正面墙的正中、两扇窗之间有一扇门；没有门，或门在右侧墙上、偏向一边不满足。', J, key='door')
ev('7.4.1', '下端与地台相接', '门洞的下端与地台相接；离地台有一段距离不满足。', J)
ev('7.4.3', '高度约为墙高的五分之三', '门洞高度约为墙高的五分之三；不到一半或接近墙顶不满足。', PJ)
ev('7.4.3', '宽度约为正面墙宽的五分之一', '门洞宽度约为正面墙宽的五分之一；不到十分之一或超过三分之一不满足。', PJ)
ev('7.4.3+7.4.2', '靠右的一部分没有被门板挡住，能看到里面', '门洞靠房子右边（画面左侧）的一部分没有被门板挡住，能看到里面；看不到门洞不满足。', J, key='doorway')
ev('7.4.3', '上面约六成为黄棕色', '露出的门洞里，上面一段为黄棕色，比外面的墙深。', PJ, 'zoom')
ev('7.4.3', '下面约四成为深棕色', '露出的门洞里，下面一段为深棕色，比上面一段深。', PJ, 'zoom')
ev('7.4.3', '两色之间是一条清晰的分界线', '门洞里两种颜色之间是清晰的分界线；柔和渐变不满足。', J, 'zoom', key='doorway_split')
ev('7.4.3', '下面约四成为深棕色', '分界线在门洞中间略偏下的位置，上段比下段高；下段更高，或下段只剩窄窄一条不满足。', PJ, 'zoom')
ev('7.4.4+7.4.2', '与门洞大小相同的竖长长方形', '有一块竖长长方形的门板，大小与门洞相当；没有门板，或明显比门洞大、小不满足。', PJ, key='leaf')
ev('7.4.4', '左、右、上三边有浅米黄色边框', '门板的左、右、上三边有边框，下边没有。', J, 'zoom')
ev('7.4.4', '中间为纯白色', '门板中间为纯白色，是画面中最亮的部分。', PJ)
ev('7.4.5', '门板右边向门外转出', '门板向门外（朝观看者一侧）打开；关着，或向屋里打开不满足。', J, key='leaf_open')
ev('7.4.5', '门轴在门洞左边', '门轴在门洞的左边（画面右侧），转出来的是右边；门轴在另一边不满足。', J)
ev('7.4.5', '约 25 度', '门板打开约 25 度，只开一点；几乎看不出打开，或开到一半以上（超过约 50 度）不满足。', PJ)
ev('7.4.6', '很小的浅米黄色椭圆形把手', '门板上有一个很小的椭圆形或圆形把手。', J, 'zoom', key='knob')
ev('7.4.6', '门板右边缘内侧、上下大致居中处', '把手在门板右边缘（画面左侧）的内侧、上下大致居中；在门轴一侧，或明显靠上、靠下不满足。', PJ, 'zoom')
ev('7.4.7', '门板上沿有一条横向窄条', '门板的上沿有一条横向窄条（门楣）。', J, 'zoom', key='lintel')
ev('7.4.7', '右端为圆头', '门楣的右端（画面左侧）是圆头。', J, 'zoom')
ev('7.4.7', '下沿有一条细的深棕色线', '门楣的下沿有一条细的深棕色线。', J, 'zoom')
ev('7.4.7', '随门板一起倾斜', '门楣随门板一起倾斜，与门板上沿平行；仍与墙面平行不满足。', J, 'zoom')

req('SR-12', '屋顶', 'roof')
ev('7.5.1+7.1', '左右两个斜面组成的双坡屋顶', '主屋有一个左右两个斜面组成的双坡屋顶；没有屋顶、平顶或四坡顶不满足。', J, key='roof')
ev('7.5.1', '屋脊为前后方向', '屋脊为前后方向，三角形的一头朝向正面；屋脊与正面平行不满足。', J)
ev('7.5.1', '两个斜面的坡度相同', '两个斜面的坡度相同，屋脊在正中；一边陡一边缓，或屋脊偏向一边不满足。', PJ)
ev('7.5.1', '在画面上约 35 度', '屋顶斜边在画面上约 35 度；平缓到不足 20 度或陡到超过 50 度不满足。', PJ)
ev('7.5.2', '前、后和左、右都伸出墙外', '前面、后面（画面最左端）和右边（画面左侧）的屋檐都伸出墙外，盖住墙的上边缘；与墙齐平或露出墙顶不满足。左边由 SR-12.C13 判。', J, members=['前', '后', '右'])
ev('7.5.4', '条纹从屋脊直通屋檐，与斜面的斜边平行', '右侧斜面上有从屋脊直通屋檐的条纹，与斜面的斜边平行；没有条纹，或条纹是横向的不满足。', J, key='stripes')
ev('7.5.4', '约十条', '条纹约十条；少于六条或多于十六条不满足。', PJ)
ev('7.5.4', '等宽', '条纹宽度相同（近大远小造成的差别不算）。', PJ)
ev('7.5.4', '每条由黄棕色渐变到橄榄绿', '每条条纹由黄棕色渐变到橄榄绿；只有单一色系的明暗变化，没有橄榄绿不满足。', PJ)
ev('7.5.4', '由黄棕色渐变到橄榄绿', '条纹里两种颜色之间是柔和的渐变；硬边的双色相间，没有过渡不满足。', PJ, 'zoom')
ev('7.5.4', '前沿和下沿有一条细的棕色边', '右侧斜面的前沿和下沿都有一条细的棕色边。', J, 'zoom', members=['前沿', '下沿'])
ev('7.5.5+3.3', '只能看到伸出墙外部分的底面，是山墙斜边外侧的一条斜带', '左侧斜面只露出伸出墙外部分的底面，是山墙斜边外侧（画面右侧）的一条斜带；看不到这条斜带，或看到左侧斜面的顶面不满足。', J, key='underside')
ev('7.5.5', '下端超出正面墙在画面上的右边缘', '这条斜带的下端超出正面墙在画面上的右边缘。', PJ)
ev('7.5.5', '颜色为深褐色', '这条斜带为深褐色，比右侧斜面深得多。', PJ)
ev('7.5.5', '两侧边缘较浅', '这条斜带的两侧边缘比中间浅。', PJ, 'zoom')
ev('7.5.3', '能看到完整的顶面', '右侧斜面的顶面完整可见，呈平行四边形；缺一块，或画成三角形、梯形不满足。', J)

req('SR-13', '门廊', 'porch')
ev('7.6.2+7.6.1+7.1', '在门的正上方，从正面墙向前伸出', '门的正上方有一个从正面墙向前伸出的小雨棚；没有雨棚、不在门上方，或只是贴在墙上的平面图形不满足。', J, key='canopy')
ev('7.6.1+7.6.3', '一个小的双坡雨棚', '雨棚是双坡的，前端是一个朝向正面的三角形；平板或单坡不满足。', J, key='canopy_front')
ev('7.6.2', '屋脊与正面墙垂直', '雨棚的屋脊与正面墙垂直；与正面墙平行不满足。', J)
ev('7.6.2', '顶端伸到山墙的范围内，低于主屋顶端', '雨棚顶端在山墙的范围内，低于主屋顶端；低到山墙以下，或高过主屋屋脊不满足。', PJ)
ev('7.6.2', '下沿高于门', '雨棚下沿高于门；压住门不满足。', PJ)
ev('7.6.2', '在画面上略小于正面墙宽的一半', '雨棚前端的宽度在画面上略小于正面墙宽的一半；不到四分之一或超过三分之二不满足。', PJ)
ev('7.6.3', '均匀的棕色', '雨棚前端的三角形是均匀的棕色，比后面的山墙深；与山墙同色、分不出来不满足。', PJ)
ev('7.6.3', '右侧斜面能看到顶面', '看得到雨棚右侧斜面（画面左侧）的顶面。', J, key='canopy_slope')
ev('7.6.3', '上端为浅黄棕色，向下逐渐变成深棕色', '雨棚右侧斜面从上端的浅黄棕色向下逐渐变成深棕色；没有渐变或方向相反不满足。', PJ)
ev('7.6.3', '没有条纹', '雨棚上没有主屋屋顶那样的条纹。', J)
ev('7.6.4+7.6.1', '两根，左右各一，从雨棚前端的下沿直立到地台顶面', '雨棚下有两根立柱，左右各一；没有立柱或数量不是两根不满足。', J, key='columns')
ev('7.6.4', '从雨棚前端的下沿直立到地台顶面', '立柱上端接雨棚前端的下沿，下端立在地台顶面；悬空，或立在地台外面不满足。', J, members=['左边的立柱', '右边的立柱'])
ev('7.6.5', '粗细相同的细长柱子', '两根立柱粗细相同（近大远小造成的差别不算）；一粗一细不满足。', PJ)
ev('7.6.5', '下端为小圆角', '立柱的下端是小圆角。', J, 'zoom', members=['左边的立柱', '右边的立柱'])
ev('7.6.5', '从上端的深棕色渐变到下端的浅黄棕色', '立柱从上端的深棕色渐变到下端的浅黄棕色；没有渐变或方向相反不满足。', PJ, members=['左边的立柱', '右边的立柱'])
ev('7.6.6', '右边的立柱挡住门洞的一部分', '右边的立柱（画面左侧的一根）在门洞前面，挡住门洞的一部分。', J)
ev('7.6.6', '左边的立柱挡住正面左边那扇窗的右边缘', '左边的立柱（画面右侧的一根）在正面左边那扇窗的前面，挡住窗的右边缘（画面左侧）；完全不碰窗，或挡住大半扇窗不满足。', J)
ev('7.6.6', '右边立柱的下端被围栏挡住一部分', '右边立柱的下端在围栏后面，被围栏挡住一部分；画在围栏前面不满足。', J)
ev('7.6.5', '细长柱子', '两根立柱都是细长的柱子；粗成墩子不满足。', PJ, members=['左边的立柱', '右边的立柱'])

# ================================================================ assemble
used = {x for r in R for e in r['mandatory_evidence'] for x in e['source_refs']}
missing = sorted(set(ITEMS) - used)
assert not missing, missing
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}

# ================================================================ step 4: sources in the final input.json
# evidence id | paragraph:quote && paragraph:quote | why it can be inferred (empty = stated)
SRC_TABLE = """
SR-01.C1|1:均匀的浅米色背景|
SR-01.C2|1:均匀的浅米色背景|
SR-01.C3|1:靠近顶部画着一座立体的木屋 && 1:站着一个黑色小人|页面上的东西已经列全，明显多余的标题、说明和按钮不在其中
SR-01.C4|1:没有画地面，也没有影子|
SR-01.C5|1:靠近顶部画着一座立体的木屋|
SR-01.C6|1:水平方向大致居中、略偏左|
SR-01.C7|1:大约占页面宽度的六分之五|
SR-01.C8|1:总高是总宽的一半多一点|
SR-01.C9|1:页面再宽，木屋也不跟着放大|
SR-01.C10|1:页面变窄时，整幅画面跟着等比缩小|
SR-02.C1|1:站着一个黑色小人|
SR-02.C2|2:站在楼梯最下面一级的前面，在楼梯靠画面左侧的那一头|
SR-02.C3|2:挡住楼梯和靠墙一侧扶手的一部分|
SR-02.C4|2:大约有门的五分之四高|
SR-02.C5|2:扁平的纯黑剪影|部分推断：剪影里不会有五官和衣服细节
SR-02.C6|2:头是竖长的椭圆|
SR-02.C7|2:和身体之间空一条细缝|
SR-02.C8|2:肩是圆弧形的|
SR-02.C9|2:身体下沿平直|
SR-02.C10|2:两条分开的短腿，中间留一条窄缝|
SR-02.C11|2:没有画手臂|
SR-02.C12|2:纯黑剪影|
SR-03.C1|4:正面朝画面右前方，右侧墙朝画面左前方|
SR-03.C2|4:房子斜对着我们 && 4:两面墙相交的墙角离我们最近|
SR-03.C3|4:能看到地台的顶面|
SR-03.C4|4:屋脊在画面上接近水平|
SR-03.C5|4:最近的墙角最高，两面墙往远处越来越矮|
SR-03.C6|4:墙角和柱子在画面上都是竖直的|
SR-03.C7|4:正面的墙脚往画面右侧上斜大约 12 度|
SR-03.C8|4:右侧墙的墙脚往画面左侧上斜大约 15 度|
SR-03.C9|4:墙面最浅，地台和围栏更深|
SR-03.C10|4:整座房子用由浅到深的木色|
SR-04.C1|5:主屋立在一块厚厚的地台上|
SR-04.C2|5:四边都比主屋宽出一圈|
SR-04.C3|5:厚度大约是墙高的六分之一|
SR-04.C4|5:地台右前方缺了一个角 && 5:正面靠右约三分之一的一段往后缩进|
SR-04.C5|5:正面靠右约三分之一的一段往后缩进|
SR-04.C6|5:缩进的深度大约是地台前后长度的五分之一|
SR-04.C7|5:地台顶面是深棕色|
SR-04.C8|5:右侧面是偏橄榄绿的棕色|
SR-04.C9|5:正面缩进的那段和缺角里朝右的那个面是中等棕色|
SR-04.C10|5:正面突出的那段稍浅、偏橙|
SR-04.C11|5:各个侧面的上边缘有一条细细的浅橙棕色亮边 && 6:每级踏面的边缘也有一条细细的浅橙棕色亮边|
SR-05.C1|5:楼梯就装在这个缺角里|
SR-05.C2|6:贴着缺角里朝右的那个面，朝房子右侧（画面左下方）往下走|
SR-05.C3|6:一共三级|
SR-05.C4|6:每级高度和深度都差不多|
SR-05.C5|6:最上面一级比地台顶面略低|
SR-05.C6|6:朝正面的一侧是一整块侧板，上沿跟着台阶呈阶梯形|
SR-05.C7|6:踏面是中等棕色|
SR-05.C8|6:竖着的踢面更深|
SR-05.C9|6:深褐色，是楼梯上最深的部分|
SR-06.C1|7:地台边缘围着一圈矮围栏 && 7:固定在立柱的上部|
SR-06.C2|7:大约是墙高的五分之一|
SR-06.C3|7:在楼梯口断开|
SR-06.C4|8:地台的右后角、右前角、左前角各一根|
SR-06.C5|8:缩进段的内角一根|
SR-06.C6|8:楼梯口两侧各一根（靠墙一侧，和正面突出段的右前角）|
SR-06.C7|8:楼梯最下面一级的两端各一根|
SR-06.C8|8:细长的扁方柱|
SR-06.C9|8:顶部是圆头|
SR-06.C10|8:比横木略高|
SR-06.C11|8:楼梯靠墙一侧上下两根和左前角那根，从棕色往下变成深褐色|
SR-06.C12|8:其余五根从棕色往下变成浅橙棕色|
SR-06.C13|8:侧边露出窄窄一条侧面|
SR-07.C1|7:地台的右侧、后侧、左侧、正面缩进段、正面突出段各有一根长横木|
SR-07.C2|7:还有一根短的，从缩进段的内角连到楼梯口靠墙一侧的立柱|
SR-07.C3|7:围栏每边只有一根横木|
SR-07.C4|7:横木下面是空的，能看到后面|
SR-07.C5|7:横木是扁平的长木板 && 9:和横木一样是扁平的长木板|
SR-07.C6|7:固定在立柱的上部|
SR-07.C7|7:板高大约是围栏高度的五分之二|
SR-07.C8|7:地台边缘围着一圈矮围栏|沿边缘围一圈，横木必然与边缘平行
SR-07.C9|7:右侧和正面的横木是棕色|
SR-07.C10|7:后侧和左侧的横木，我们看到的是朝里的一面，是接近黑色的深褐色|
SR-07.C11|9:横木和扶手的上边缘都有一条细细的浅橙棕色亮边|
SR-07.C12|7:地台边缘围着一圈矮围栏 && 4:正面朝画面右前方，右侧墙朝画面左前方|右侧和正面朝着我们，这两边的横木在主屋前面
SR-07.C13|7:地台边缘围着一圈矮围栏 && 4:正面朝画面右前方，右侧墙朝画面左前方|后侧和左侧在主屋背后，横木必然被主屋挡住一部分
SR-08.C1|9:楼梯两边各有一根斜扶手|
SR-08.C2|9:从楼梯口的立柱上部斜到楼梯脚下的立柱上部|
SR-08.C3|9:顺着楼梯的坡度|
SR-08.C4|9:靠墙一侧的那根颜色略深|
SR-08.C5|9:楼梯两边各有一根斜扶手 && 4:正面朝画面右前方|外侧那根离我们更近，必然挡住楼梯的一部分
SR-09.C1|10:主屋的墙体是一个长方体|
SR-09.C2|10:正面墙往上直接连着三角形的山墙|
SR-09.C3|10:两者在同一个平面上，连成一片|
SR-09.C4|10:山墙的高度大约是下面墙高的一半|
SR-09.C5|10:正面墙大约有右侧墙的 1.5 倍宽|
SR-09.C6|10:墙面都是干净的纯色|
SR-09.C7|10:正面墙和山墙是浅黄棕色|
SR-09.C8|10:右侧墙是同色系、稍深一点的黄棕色|
SR-10.C1|11:右侧墙和正面墙上各有两扇窗|
SR-10.C2|11:都在墙的中上部|
SR-10.C3|11:同一面墙上的两扇一样高|
SR-10.C4|11:分别靠近墙的两端|
SR-10.C5|11:四扇一样大|
SR-10.C6|11:窗高大约是墙高的五分之二|
SR-10.C7|11:右侧墙和正面墙上各有两扇窗 && 4:近大远小很明显|窗在墙上，和墙是同一个透视
SR-10.C8|11:正对着看接近正方形|部分推断：斜着看时宽度变窄，所以略显竖长
SR-10.C9|11:窗框四边一样宽|
SR-10.C10|11:中间一条竖条和一条横条交叉成十字，把窗平分成四格|
SR-10.C11|11:玻璃是半透明的浅棕黄色，比窗框深|
SR-10.C12|11:窗下沿有一条窗台|
SR-10.C13|11:比窗框略宽|
SR-10.C14|11:两头是圆的|
SR-10.C15|11:玻璃上沿和窗台上沿各有一条细细的深棕色线|
SR-10.C16|11:十字条、玻璃和窗台从画面左到右由暗变亮|
SR-10.C17|11:窗框、十字条和窗台都是浅米黄色 && 13:浅米黄色的边框 && 13:浅米黄色的门楣 && 13:浅米黄色椭圆把手|
SR-11.C1|12:门在正面墙正中、两扇窗之间|
SR-11.C2|12:下端挨着地台|
SR-11.C3|12:门洞大约有墙高的五分之三|
SR-11.C4|12:正面墙宽的五分之一|
SR-11.C5|12:门洞靠右的一部分因此空了出来，能看到里面|
SR-11.C6|12:比墙面深的黄棕色|
SR-11.C7|12:下面四成左右是深棕色|
SR-11.C8|12:分界清楚|
SR-11.C9|12:上面六成左右 && 12:下面四成左右|
SR-11.C10|12:门板和门洞一样大|
SR-11.C11|13:左、右、上三边有浅米黄色的边框|
SR-11.C12|13:门板是纯白色，是整个画面最亮的地方|
SR-11.C13|12:向外打开了大约 25 度|
SR-11.C14|12:门轴在左边|
SR-11.C15|12:向外打开了大约 25 度|
SR-11.C16|13:一个很小的浅米黄色椭圆把手|
SR-11.C17|13:门板右边缘的内侧、上下居中的地方|
SR-11.C18|13:门板上沿还有一条浅米黄色的门楣|
SR-11.C19|13:右端是圆头|
SR-11.C20|13:下沿有一条细细的深棕色线|
SR-11.C21|13:跟着门板一起倾斜|
SR-12.C1|14:屋顶是左右两个斜面|
SR-12.C2|14:屋脊从前往后|
SR-12.C3|14:坡度相同|
SR-12.C4|14:斜边在画面上大约 35 度|
SR-12.C5|14:屋檐在四周都伸出墙外|
SR-12.C6|14:条纹，从屋脊直通屋檐|
SR-12.C7|14:十条左右|
SR-12.C8|14:一样宽的条纹|
SR-12.C9|14:每条都由黄棕色渐变到橄榄绿|
SR-12.C10|14:渐变到橄榄绿|
SR-12.C11|14:这一面的前沿和下沿有一条细细的棕色边|
SR-12.C12|14:左侧斜面只能看到伸出墙外那一截的底面，是山墙斜边外侧的一条深褐色斜带|
SR-12.C13|14:下端超出正面墙在画面上的右边缘|
SR-12.C14|14:深褐色斜带|
SR-12.C15|14:两侧边缘稍浅|
SR-12.C16|14:屋顶是左右两个斜面，坡度相同，屋脊从前往后 && 4:右侧墙朝画面左前方|右侧斜面朝着我们，前面没有东西挡，顶面完整可见，是平行四边形
SR-13.C1|15:门的正上方有一个小雨棚，从正面墙向前伸出|
SR-13.C2|15:也是双坡的 && 15:前端是一个朝向正面的三角形|
SR-13.C3|15:屋脊和正面墙垂直|
SR-13.C4|15:雨棚的顶端在山墙的范围里|
SR-13.C5|15:下沿比门高|
SR-13.C6|15:在画面上略小于正面墙宽的一半|
SR-13.C7|15:前端的三角形是均匀的棕色|
SR-13.C8|15:右侧斜面能看到顶面|
SR-13.C9|15:上端是浅黄棕色，往下慢慢变成深棕色|
SR-13.C10|15:没有条纹|
SR-13.C11|16:左右两边各有一根细长的立柱|
SR-13.C12|16:从雨棚下沿一直立到地台上|
SR-13.C13|16:粗细一样|
SR-13.C14|16:下端是小圆角|
SR-13.C15|16:从上端的深棕色渐变到下端的浅黄棕色|
SR-13.C16|16:右边的立柱挡住门洞的一部分|
SR-13.C17|16:左边的立柱挡住旁边那扇窗的右边缘|
SR-13.C18|16:右边那根的下端还被围栏挡住一点|
SR-13.C19|16:细长的立柱|
"""
PARA = {m[1]: m[2] for line in json.loads(FINAL.read_text(encoding='utf-8'))[FR].splitlines() if (m := re.match(r'(\d+)\. (.+)', line))}
SRC = {}
for line in SRC_TABLE.strip().splitlines():
    eid, cites, infer = line.split('|')
    SRC[eid] = ([tuple(c.split(':', 1)) for c in cites.split(' && ')], infer)
assert set(SRC) == set(EV), (set(EV) - set(SRC), set(SRC) - set(EV))
for eid, e in EV.items():
    cites, infer = SRC[eid]
    for para, quote in cites:
        assert quote in PARA[para], (eid, para, quote)
    e['source_refs'] = list(dict.fromkeys('F' + c[0] for c in cites))
    e['source_quote'] = '；'.join(c[1] for c in cites)
    e['source_fields'] = [FR]
    part = infer.startswith('部分推断：')
    e['source_basis'] = '明确写出' if not infer else f"{'部分推断' if part else '推断'}：由“{e['source_quote']}”推出，{infer.replace('部分推断：', '')}"


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


prerequisites = [
    pre(KEYS['person'], ids('SR-02', KEYS['person']), '确认没有小人'),
    pre(KEYS['deck'], ids('SR-04', KEYS['deck']) + [KEYS['stairs']], '确认没有地台；围栏或楼梯仍画出时，其余条件照常判'),
    pre(KEYS['notch'], ['SR-04.C5', 'SR-04.C6'], '确认地台正面没有缩进；SR-04.C9、C10 按画出的正面照常判'),
    pre(KEYS['stairs'], ids('SR-05', KEYS['stairs']) + [KEYS['foot_posts'], 'SR-08.C3', 'SR-08.C5'], '确认没有楼梯；只是位置不对时照常判'),
    pre(KEYS['fence'], [k for k in ids('SR-06', KEYS['fence'])] + ids('SR-07') + ['SR-13.C18'], '确认完全没有围栏；只有立柱或只有横木时，已有的部分照常判'),
    pre(KEYS['handrails'], ids('SR-08', KEYS['handrails']), '确认没有斜扶手；只缺一根时，只阻断与它有关的成员'),
    pre(KEYS['walls'], ids('SR-09', KEYS['walls']) + ids('SR-10') + ids('SR-11'), '确认没有墙体'),
    pre(KEYS['gable'], ['SR-09.C3', 'SR-09.C4'], '确认没有山墙'),
    pre(KEYS['windows'], ids('SR-10', KEYS['windows'], 'SR-10.C17') + ['SR-13.C17'], '确认完全没有窗；只是数量不对时照常判已有的窗'),
    pre(KEYS['sill'], ['SR-10.C13', 'SR-10.C14'], '确认没有窗台'),
    pre(KEYS['door'], ids('SR-11', KEYS['door']) + ['SR-13.C16'], '确认没有门；只是位置不对时照常判'),
    pre(KEYS['doorway'], [f'SR-11.C{i}' for i in range(6, 10)], '确认看不到门洞'),
    pre(KEYS['doorway_split'], ['SR-11.C9'], '确认门洞里只有一种颜色，没有分界；柔和渐变时 SR-11.C9 照常判'),
    pre(KEYS['leaf'], [f'SR-11.C{i}' for i in range(11, 22)], '确认没有门板'),
    pre(KEYS['leaf_open'], ['SR-11.C14', 'SR-11.C15'], '确认门关着；向屋里打开时照常判'),
    pre(KEYS['knob'], ['SR-11.C17'], '确认没有把手'),
    pre(KEYS['lintel'], ['SR-11.C19', 'SR-11.C20', 'SR-11.C21'], '确认没有门楣'),
    pre(KEYS['roof'], ids('SR-12', KEYS['roof']), '确认没有屋顶'),
    pre(KEYS['stripes'], [f'SR-12.C{i}' for i in range(7, 11)], '确认右侧斜面没有条纹；条纹方向不对时照常判'),
    pre(KEYS['underside'], ['SR-12.C13', 'SR-12.C14', 'SR-12.C15'], '确认看不到左侧屋檐的底面'),
    pre(KEYS['canopy'], [f'SR-13.C{i}' for i in range(2, 11)], '确认没有雨棚；立柱仍在时照常判'),
    pre(KEYS['canopy_slope'], ['SR-13.C9'], '确认看不到雨棚斜面'),
    pre(KEYS['columns'], [f'SR-13.C{i}' for i in range(12, 20)], '确认没有门廊立柱；只缺一根时，只阻断与它有关的成员'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [
    {'id': 'M1', 'name': '页面与小人', 'cap': 1.0, 'requirements': ['SR-01', 'SR-02']},
    {'id': 'M2', 'name': '地台与楼梯', 'cap': 2.0, 'requirements': ['SR-04', 'SR-05']},
    {'id': 'M3', 'name': '围栏', 'cap': 2.5, 'requirements': ['SR-06', 'SR-07', 'SR-08']},
    {'id': 'M4', 'name': '主屋与整体视角', 'cap': 4.5, 'requirements': ['SR-03', 'SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-257',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '仿照case-255继续进行下一步评测。',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户在被问“可以冻结 case-257 的 input、GT 和规则吗”之后要求仿照 case-255（先冻结再评测）继续，按此冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检若发现规则有错，可在生成模型输出之前修改（用户 2026-12-27，AGENTS.md 4.5）。',
               'changes_before_outputs': ['2026-12-27 GT 自检：SR-13.C17 的“窗的右边缘”后补“（画面左侧）”，与其他条目的写法一致，避免按画面方向看反；要求不变。']},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27：“按方案修改”），来源改为最终 input.json 的段落（F1–F16），推断的写明依据（source_basis）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 只用于第四步对照和自测，不作要求来源。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080},
                      'narrow': {'width': 500, 'height': 800},
                      'note': '1920×1080 只用于位置和大小不变；500×800 只用于等比缩小；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '楼梯与小人、门与门廊、窗、围栏立柱的细节较小，给 Judge 附对应区域的 3 倍放大截图。',
        'resources': '允许 JS。环境或采证失败记 UNRESOLVED。',
    },
    'measure_policy': {
        'left_right': '左右以房子自身为准：有门的一面是正面，面朝门外站立时左手边为左。房子的右侧面在画面左侧。写“画面左侧/右侧”时才指画面方向。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判；条件里写的界限只用来排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'mirrored': '房子左右画反只由 SR-03.C1 判；其余条件按画出来的那面侧墙和对应位置照常判，不因为画反重复扣。',
        'members': '同一要求作用在多扇窗、多根立柱、多根横木等成员上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动交互；本案没有动画和交互，motion_constraints 为空，没有动态条件。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“按建议上限，开始第三步”），在任何模型输出生成前设定。按 input_full 1.2 的组成部分划分：地台与楼梯合为一组，页面与小人合为一组；木屋整体的朝向、透视和配色归入主屋。',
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
            '左右画反': '只由 SR-03.C1 判。',
            '小人挡住扶手': '只由 SR-02.C3 判，围栏模块不再设条件。',
            '立柱数量': '只由各处立柱的存在条件（SR-06.C4–C7）判。',
            '窗和门的浅米黄色': '只由 SR-10.C17 判，其他条件只看有无、形状和位置。',
            '亮边': '地台和楼梯的由 SR-04.C11 判，横木和扶手的由 SR-07.C11 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of the final input.json paragraphs', 'step-4 consistency review against GT renders (user: 按方案修改)', 'every input_full item is referenced by at least one condition',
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
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input 段落 | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])}{'（推断）' if e['source_basis'] != '明确写出' else ''} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
