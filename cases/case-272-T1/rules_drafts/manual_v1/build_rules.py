"""Build eval_rules.json and the listing part of review.md for case-272.
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-272-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'1.7'}  # 1.7 is a note on wording (left/right = page direction)
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.1 页面的组成': '由各部分自己的条件带来，在来源里一并注明；其中“没有文字、没有按钮”由 SR-01 判',
    '1.2 “只有月亮、亮着的窗和门、几个角色的五官带有明显的颜色”': '由各部分自己的颜色条件带来',
    '1.7 “左右都指页面方向”': '写法说明，不是画面要求',
    '9.5 “前屋的墙挡住右塔左下角的一部分”': '两面墙都是黑色，重叠处看不出谁在前',
    '10.6 “底边接近墙脚”': '墙脚与山丘都是黑色，看不出界线',
    '10.6 “是房屋上最大的发光面”': '由大门的高度（SR-11）和右塔窗的高度（SR-13）带来',
    '10.9 “脚被门的底边切掉”、11.5 “腿被窗底切掉”': '说明画到哪里为止，露出脚也不算错，不设条件',
    '10.10 “右边部分与黑墙融在一起，看不清”': '看不清的部分不作要求',
    '12.1 高塔最高、屋顶尖接近页面顶部': '由三部分的高矮关系（SR-09）和房屋总高（SR-09）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应部位的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'three': (f'{W}、1920×1080 与窄屏 500×800 的默认状态，对比位置和比例；滚动用真实的鼠标滚轮和键盘（End、方向键）试，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'idle': (f'{W}；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': (f'{W}；指针依次悬停在大门、三扇窗、阳台、墓碑、南瓜灯、小怪物和左右围栏上，再各点击一次，每次采证后移回空白处，与默认状态对比。', 'hover_click', ['wide']),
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



# ================================================================ M1 page background
req('SR-01', '夜空背景：底色、星星、云、多余内容、滚动', 'page', 'region')
ev('2.1', '柔和的渐变，铺满整页', '夜空是柔和的渐变，铺满山丘以外的整个页面；整片同一种颜色，或有明显的分界线、色带不满足。', PJ, key='sky')
ev('2.1', '上部接近黑色', '夜空上部接近黑色；上部明亮，或是蓝色、紫色等鲜明的颜色不满足。云和月亮光晕盖住的地方不算。', PJ)
ev('2.1', '中部为暗紫红色', '夜空中部（左右两侧看得最清楚）为暗紫红色；没有紫红色不满足。', PJ)
ev('2.1', '底部中间、房屋背后为深蓝色', '页面底部中间、房屋背后的夜空为深蓝色；没有蓝色，或蓝色只在别处不满足。', PJ)
ev('2.1', '右上角最暗，为黑色', '页面右上角是整片夜空最暗的地方，为黑色。', PJ)
ev('2.2', '很多细小的圆点', '夜空里散布着很多细小的星星，左右两边和上下各处都有；没有星星、只有几颗，或只集中在一角不满足。', PJ, 'zoom', key='stars')
ev('2.2', '不显眼', '星星又小又暗，不抢眼；星星很大、很亮，或画成五角星不满足。', PJ, 'zoom', key='stars_dim')
ev('2.3+1.1', '横在页面最上方', '页面最上方有几团云；没有云，或云在页面中部、下部不满足。', PJ, key='clouds')
ev('2.3', '边缘非常模糊，没有清晰的轮廓', '云的边缘非常模糊，像雾一样散开；有清晰轮廓的卡通云朵不满足。', J, key='cloud_blur')
ev('2.3', '灰白色的半透明云', '云为灰白色，半透明；纯白不透明、黑色或彩色不满足。', PJ, key='cloud_c')
ev('2.3', '一团在左上角，被页面边缘切去一部分', '左上角有一团云，被页面边缘切去一部分。', PJ, key='cloud_l')
ev('2.3', '其余连成一长片，从房屋尖顶的左侧一直伸到尖顶右侧很远处', '另有一长片云，从房屋尖顶的左侧一直伸到尖顶右侧很远处；只是尖顶旁边的一小团，或只在尖顶一侧不满足。', PJ, key='cloud_r')
ev('2.3', '最右侧约五分之一没有云', '页面最右侧的一段没有云；云一直铺到右边缘不满足。', PJ, key='cloud_gap')
ev('1.1', '除墓碑上的字外没有文字，没有按钮', '画面上没有明显多余的内容，如标题、说明文字、按钮。多出的小装饰不影响本条。', PJ)
ev('1.6', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=['1280×900', '1920×1080', '500×800'])

# ================================================================ M2 moon, hill, props outside the house
req('SR-02', '月亮', 'moon', 'element')
ev('3.2+1.1', '完整的正圆形满月', '有一轮完整的正圆满月；没有月亮、画成月牙，或压扁不满足。', PJ, key='moon')
ev('3.1', '在页面左上部、房屋的左边', '月亮在页面的左上部、房屋的左边；在右侧，或在房屋背后不满足。', PJ, key='moon_p')
ev('3.1', '直径约为页面高度的五分之一', '月亮的直径约为页面高度的五分之一；不到八分之一或超过三分之一不满足。', P, key='moon_s')
ev('3.2', '亮白色', '月亮为亮白色；黄色、橙色或灰暗的颜色不满足。', PJ, key='moon_c')
ev('3.3', '左侧边缘有一道月牙形的浅灰色阴影', '月亮的左侧边缘有一道浅灰色的月牙形阴影，向右逐渐变白；没有阴影，或阴影在右侧、下侧不满足。', PJ, 'zoom', key='moon_sh')
ev('3.3', '左上部有一个浅灰色的小圆斑', '月亮的左上部有一个浅灰色的小圆斑；没有圆斑，或圆斑在别处不满足。', PJ, 'zoom', key='moon_sp')
ev('3.3', '直径约为月亮的四分之一', '小圆斑的直径约为月亮的四分之一；小得像一个点，或大到月亮的一半不满足。', P, 'zoom', key='moon_sp_s')
ev('3.4', '月亮四周有一圈灰蓝色的柔和光晕', '月亮四周有一圈柔和的光晕，紧贴月亮处最亮，向外逐渐消失；没有光晕，或只是一圈边缘清晰的圆环不满足。', PJ, key='glow')
ev('3.4', '灰蓝色', '光晕为灰蓝色；黄色、白色、紫色不满足。', PJ, key='glow_c')
ev('3.4', '向外伸出的宽度略小于月亮的直径', '光晕明显向外铺开；只是贴着月亮的一道窄边，或铺满整个夜空不满足。', PJ, key='glow_w')

req('SR-03', '山丘，以及屋外各布景共同的黑色', 'hill', 'region')
ev('4.1+1.1', '上沿是中间高、两边低的平缓弧线', '页面底部有一座山丘，上沿是中间高、两边低的平缓弧线；没有山丘、是一条水平的地面，或是尖山不满足。', PJ, key='hill')
ev('4.1', '最高处约为页面高度的十分之一', '山丘低矮，最高处约为页面高度的十分之一；高到页面的四分之一，或薄得只剩一条线不满足。', PJ, key='hill_h')
ev('4.2+4.1', '左右两端各露出一小段夜空', '山丘的左右两端降到页面底边，两侧各露出一小段夜空；黑色地面一直铺到页面左右边缘不满足。', PJ, key='hill_e')
ev('4.1', '左右两处围栏的脚下各有一个小土包，略高出这条弧线', '左右两段围栏的脚下，地面各略微鼓起一个小土包。', J, 'zoom', members=['左侧围栏下', '右侧围栏下'], key='mound')
ev('1.2+4.1+5.2+6.2+6.3+6.8+7.2+7.4+8.2+8.4', '山丘、房屋、围栏、电线杆都是纯黑的剪影', '山丘和屋外的各个布景都是黑色的剪影；画成棕色木头、绿色草地、橙色南瓜、白色骨头等不满足。', PJ, members=['山丘', '墓碑', '电线杆和横担', '倒挂的蝙蝠', '左右两段围栏', '南瓜灯', '骷髅'], key='black_out')

req('SR-04', '墓碑', 'tomb', 'element')
ev('5.1+1.1', '在页面右侧、右边围栏的右侧，立在山丘的右坡上', '右边围栏的右侧有一块墓碑，立在山丘的右坡上；没有墓碑，或在别的位置不满足。', PJ, key='tomb')
ev('5.1', '高度约为页面高度的十分之一', '墓碑很小，高度约为页面高度的十分之一；超过五分之一，或小得看不清不满足。', PJ, key='tomb_h')
ev('5.2', '顶部为圆弧形', '墓碑顶部为圆弧形；平顶、尖顶或十字架形不满足。', J, 'zoom', key='tomb_top')
ev('5.2', '整体略微歪斜', '墓碑略微歪斜；完全端正不满足。', J, 'zoom', key='tomb_tilt')
ev('5.2', '右后方还有一条黑色的窄边，表示石碑的厚度', '碑面的右后方有一条黑色窄边，看得出石碑的厚度；只有一块平面，或厚度在左边不满足。', J, 'zoom', key='tomb_edge')
ev('5.2', '窄边与碑面之间隔着一道细缝', '厚度窄边与碑面之间隔着一道细缝，透出后面的夜空，能把两者分开；连成一片不满足。', J, 'zoom', key='tomb_gap')
ev('5.3', '碑面上部有大写字母“RIP”', '碑面上部有大写字母“RIP”；没有文字、文字不同，或是小写不满足。', PJ, 'zoom', key='rip')
ev('5.3', '衬线字体', '“RIP”为衬线字体。', J, 'zoom', key='rip_f')
ev('5.3', '粗体', '“RIP”为粗体。', J, 'zoom', key='rip_b')
ev('5.3', '深紫色', '“RIP”为深紫色，在黑色碑面上较暗但能看清；白色、灰色、红色不满足。', PJ, 'zoom', key='rip_c')
ev('5.3', '文字随碑面向右下方倾斜', '“RIP”与碑面一样斜着，向右下方倾斜；水平放置不满足。', PJ, 'zoom', key='rip_t')

req('SR-05', '电线杆、电线和倒挂的蝙蝠', 'pole', 'element')
ev('6.1+1.1', '在房屋左边、左侧围栏的左侧，立在山丘的左坡上', '左侧围栏的左侧有一根电线杆，立在山丘的左坡上；没有电线杆，或在房屋右边不满足。', PJ, key='pole')
ev('6.1', '高度约为页面高度的六成', '电线杆的高度约为页面高度的六成；不到四成或超过八成不满足。', P, key='pole_h')
ev('6.2', '略微向右倾斜', '杆身略微向右倾斜；竖直，或向左倾斜不满足。', PJ, key='pole_t')
ev('6.2', '顶端是左高右低的斜面', '杆的顶端是左高右低的斜面；平顶、圆顶，或方向相反不满足。', J, 'zoom', key='pole_top')
ev('6.3', '两根黑色的细横条，上下平行，靠近杆顶，横穿杆身', '靠近杆顶有两根平行的细横担，上下排列，横穿杆身；没有横担、数量不是两根，或只在一侧伸出不满足。', PJ, 'zoom', key='arm')
ev('6.3', '左高右低地倾斜', '横担左高右低地倾斜；水平，或左低右高不满足。', PJ, 'zoom', members=['上面一根', '下面一根'], key='arm_t')
ev('6.4', '每根横担上立着四个黑色的小圆疙瘩', '每根横担上都立着四个小圆疙瘩（瓷瓶）；没有，或数量不对不满足。', PJ, 'zoom', members=['上面一根', '下面一根'], key='ins')
ev('6.4', '杆身左侧两个，右侧两个', '每根横担上的瓷瓶在杆身左右两侧各两个。', PJ, 'zoom', members=['上面一根', '下面一根'], key='ins_d')
ev('6.5', '从横担向右连到高塔左墙上', '有黑色细线从横担向右连到高塔的左墙上；没有电线，或没有连到高塔不满足。', PJ, 'zoom', key='wr')
ev('6.5', '五根黑色细线', '右侧电线为五根；电线交叠难以数清时，看得出是好几根就不因此判不满足。', PJ, 'zoom', key='wr_n')
ev('6.5', '中间自然下垂成弧线', '右侧电线中间自然下垂成弧线；绷成直线，或向上拱不满足。', PJ, 'zoom', key='wr_s')
ev('6.6', '贴在高塔的左墙外侧，电线的右端都接到它上面', '高塔的左墙外侧贴着一个黑色小方盒，右侧电线都接到它上面；没有方盒，或电线直接插进墙里不满足。', J, 'zoom', key='wbox')
ev('6.7', '从横担向左下方斜着拉出去', '另有黑色细线从横担向左下方斜着拉出去；没有，或拉向别的方向不满足。', PJ, key='wl')
ev('6.7', '五根黑色细线', '左侧电线约为五根；少于四根或多于六根不满足。电线交叠难以数清时，看得出是好几根就不因此判不满足。', PJ, 'zoom', key='wl_n')
ev('6.7', '越往下越靠拢', '左侧电线越往下越靠拢；始终平行，或越往下越散开不满足。', PJ, key='wl_c')
ev('6.7', '一直伸出页面边缘', '左侧电线一直伸出页面边缘；在半空中断开不满足。', PJ, key='wl_e')
ev('6.8', '倒挂在右侧电线上', '右侧电线上挂着蝙蝠，头朝下；没有蝙蝠，或是展翅飞着的、头朝上的不满足。', PJ, 'zoom', key='bats')
ev('6.8', '三只', '倒挂的蝙蝠为三只，并排。', PJ, 'zoom', key='bats_n')
ev('6.8', '靠近电线杆', '蝙蝠挂在右侧电线上靠近电线杆的一段；挂在靠近高塔的一段不满足。', PJ, key='bats_p')
ev('6.8', '双翅收拢裹住身体', '蝙蝠的双翅收拢，裹住身体。', J, 'zoom', members=['左', '中', '右'], key='bats_w')
ev('6.8', '能看到两只小尖耳', '每只蝙蝠朝下的头上能看到两只小尖耳。', J, 'zoom', members=['左', '中', '右'], key='bats_e')
ev('6.8', '中间一只最大', '中间一只蝙蝠最大。', P, 'zoom', key='bats_m')
ev('6.8', '右边一只最小、位置略高', '右边一只蝙蝠最小。', P, 'zoom', key='bats_r')
ev('6.8', '位置略高', '右边一只蝙蝠的位置比另外两只略高。', P, 'zoom', key='bats_rh')

req('SR-06', '左右两段木围栏', 'fences', 'element')
ev('8.1+1.1', '在电线杆和房屋之间', '电线杆和房屋之间有一段木围栏；没有，或位置不对不满足。', PJ, key='fl')
ev('7.1+1.1', '紧靠右塔的右墙脚', '右塔的右墙脚旁有一段木围栏；没有，或离房屋很远不满足。', PJ, key='fr')
ev('8.1', '比右侧围栏宽一些', '左侧围栏比右侧围栏宽一些；比右侧窄，或宽出很多不满足。', P, key='fl_w')
ev('8.1', '高度约为页面高度的七分之一', '左侧围栏的高度约为页面高度的七分之一；不到十二分之一或超过四分之一不满足。', P, key='fl_h')
ev('7.1', '高度约为页面高度的八分之一', '右侧围栏的高度约为页面高度的八分之一；不到十二分之一或超过五分之一不满足。', P, key='fr_h')
ev('8.2+7.2', '四块竖板', '每段围栏有四块竖板。右侧插着南瓜灯的那块也算竖板。', PJ, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_v')
ev('8.2+7.2', '两道横板', '每段围栏有上下两道横板。', PJ, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_b')
ev('8.2+7.2', '竖板长短不一', '同一段围栏的竖板长短不一；顶端齐平不满足。', PJ, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_u')
ev('8.2+7.2', '顶端斜切', '竖板的顶端是斜切的；平顶，或左右对称的尖顶不满足。右侧插着南瓜灯的那块看不到顶端，不判。', J, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_c')
ev('8.2+7.2', '横板两端伸出', '横板的两端伸出最外面的竖板之外。被房屋挡住的一端不判。', PJ, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_o')
ev('7.2', '各自歪向不同方向', '右侧围栏的竖板歪歪扭扭，倾斜程度不一；全都竖直、整齐平行不满足。', J, 'zoom', key='f_t')
ev('7.2', '木板之间能看到后面的夜空', '木板之间是空的，能看到后面的夜空；糊成一整块不满足。', J, 'zoom', members=['左侧围栏', '右侧围栏'], key='f_sky')

req('SR-07', '南瓜灯', 'pumpkin', 'element')
ev('7.3+1.1', '插在左起第三块竖板的顶端', '右侧围栏的一块竖板顶端插着一个南瓜灯；没有南瓜灯，或南瓜放在地上、挂在别处不满足。', PJ, 'zoom', key='pk')
ev('7.3', '左起第三块竖板', '南瓜灯在右侧围栏的左起第三块竖板上。', PJ, 'zoom', key='pk_3')
ev('7.3', '宽度约为围栏宽度的三分之二', '南瓜灯的宽度约为右侧围栏宽度的三分之二；不到三分之一，或比围栏还宽不满足。', P, 'zoom', key='pk_w')
ev('7.4', '扁圆形，由几瓣鼓起的瓜瓣组成', '南瓜灯为扁圆形，边缘能看出几瓣鼓起的瓜瓣；是光滑的圆或方块不满足。', J, 'zoom', key='pk_s')
ev('7.4', '顶上有一根向右弯的短瓜蒂', '南瓜顶上有一根向右弯的短瓜蒂；没有瓜蒂，或竖直、向左弯不满足。', J, 'zoom', key='pk_st')
ev('7.5', '两只三角形的眼睛', '南瓜灯有两只三角形的眼睛；没有眼睛，或是圆眼不满足。', J, 'zoom', key='pk_e')
ev('7.5', '一个小三角形的鼻子', '两眼下方有一个小三角形的鼻子。', J, 'zoom', key='pk_n')
ev('7.5', '一张咧开上翘的嘴', '南瓜灯有一张咧开的嘴，两端上翘；没有嘴，或嘴角向下不满足。', J, 'zoom', key='pk_m')
ev('7.5', '嘴里有几颗方形的牙', '嘴里有几颗方形的牙；没有牙，或是尖牙不满足。', J, 'zoom', key='pk_t')
ev('7.5', '五官为暗深蓝色，没有发光', '南瓜灯的五官为暗深蓝色，没有点亮；发出黄色、橙色的光不满足。', PJ, 'zoom', key='pk_c')

req('SR-08', '围栏后面的骷髅', 'skeleton', 'element')
ev('8.3+1.1', '站在左侧围栏的后面', '左侧围栏的后面站着一具骷髅；没有骷髅，或在别处不满足。', PJ, 'zoom', key='sk')
ev('8.3', '身体在左起第一、第二块竖板之间', '骷髅的身体在左起第一、第二块竖板之间；明显在别的竖板之间不满足。', PJ, 'zoom', key='sk_p')
ev('8.3', '头顶高出围栏', '骷髅的头顶高出围栏；整个低于围栏不满足。', PJ, 'zoom', key='sk_h')
ev('8.5', '围栏的木板挡在骷髅前面', '围栏的木板挡在骷髅前面，盖住它的一部分；骷髅画在围栏前面不满足。', J, 'zoom', key='sk_o')
ev('8.4', '圆形的头骨', '骷髅有圆形的头骨。', J, 'zoom', key='sk_s')
ev('8.4', '两个镂空的大圆眼眶', '头骨上有两个镂空的大圆眼眶，能透出后面的夜空；右边一个被竖板挡住一部分，不因此判不满足。', J, 'zoom', key='sk_e')
ev('8.4', '下面有一排牙齿', '眼眶下面有一排牙齿。', J, 'zoom', key='sk_t')
ev('8.4', '一根脊柱、几对横向的肋骨', '头骨下面能看到一根脊柱和几对横向的肋骨；画成一整块身体不满足。', J, 'zoom', key='sk_r')
ev('8.4', '手臂和手的细骨头', '能看到手臂或手的细骨头。', J, 'zoom', key='sk_a')
ev('8.5', '右手从第二块竖板的右边露出来', '骷髅的一只手从左起第二块竖板的右边露出来。', J, 'zoom', key='sk_rh')

# ================================================================ M3 the house
req('SR-09', '房屋整体：画法、组成、位置、大小、缩放和共同的边缘样式', 'house', 'region')
ev('1.2', '卡通剪影风格的正面平视插画', '整幅画是正面平视的卡通剪影插画；画成写实照片、立体透视或斜着俯视不满足。', J)
ev('1.3', '略微歪斜，没有完全横平竖直的规整样子', '房屋的墙、屋顶和窗框画得略微歪斜，带一点歪歪扭扭的感觉；整栋房屋横平竖直、左右规整不满足。', J)
ev('9.1+1.1+12.1', '中间靠前的是前屋，前屋后面立着最高的高塔，前屋右边是较矮的右塔', '房屋由三部分组成：靠前的前屋、它后面最高的高塔、右边较矮的右塔；少一部分，或左右、高矮关系不对不满足。', PJ, key='house')
ev('9.5', '前屋的屋顶挡住高塔的下部', '前屋的屋顶在高塔前面，挡住高塔的下部；两者并排，或高塔在前不满足。', J, key='occ')
ev('1.4', '左右大致居中', '房屋在页面中左右大致居中；明显偏向一侧不满足。', P, 'three', members=['1280×900', '1920×1080', '500×800'], key='h_c')
ev('1.4', '立在山丘顶上', '房屋立在山丘顶上；悬空，或与山丘之间露出夜空不满足。', PJ, key='h_g')
ev('1.4', '约占页面高度的九成多', '1280×900 下，从页面底边到最高的屋顶尖约占页面高度的九成多；不到四分之三，或屋顶尖伸出页面不满足。', P, key='h_h')
ev('1.4', '左右总宽约为页面宽度的四成', '1280×900 下，房屋（不含阳台和弯管）左右总宽约为页面宽度的四成；不到四分之一或超过六成不满足。', P, key='h_w')
ev('1.5', '房屋、屋外布景和月亮随页面宽、高中较短的一边等比缩放', '页面变大到 1920×1080、变窄到 500×800 时，房屋、电线杆、围栏、墓碑和月亮跟着等比放大、缩小；大小固定不变，或只在一个方向上拉伸不满足。', PJ, 'three', members=['1920×1080', '500×800'], key='scale')
ev('1.5', '房屋、电线杆、围栏和墓碑始终左右居中、贴着页面底部', '不同大小的页面上，房屋与电线杆、围栏、墓碑的相对位置保持不变，整体贴着页面底部；互相错位，或离开底部悬在半空不满足。500×800 下电线杆左侧的横担和电线被页面边缘切掉，不因此判不满足。', PJ, 'three', members=['1920×1080', '500×800'], key='scale_p')
ev('1.5', '月亮和云始终在页面上部', '500×800 下，月亮和云仍在页面上部，与底部的房屋之间空出一大片夜空；跟着房屋挤到页面下部不满足。', PJ, 'three', members=['月亮', '云'], key='scale_m')
ev('9.2+12.3+12.8+12.9+13.1+13.3', '墙和屋顶都是纯黑色', '房屋的各个部分，以及猫和小怪物的身体都是黑色；画成棕色、灰色、紫色等不满足。', PJ, members=['三面墙', '三个屋顶', '阳台', '烟囱和弯管', '猫的身体', '小怪物的身体'], key='black_h')
ev('9.1', '都由一面上窄下宽的梯形墙和一个屋顶组成', '每面墙都是上窄下宽的梯形；竖直的长方形，或上宽下窄不满足。', PJ, members=['前屋', '右塔', '高塔'], key='wall')
ev('9.4', '三个屋顶与各自下面的墙之间都隔着一道细缝', '每个屋顶与下面的墙之间隔着一道细缝，露出夜空的颜色；屋顶与墙连成一片，或离得很远不满足。', PJ, 'zoom', members=['前屋', '右塔', '高塔'], key='gap')
ev('9.4', '沿屋顶的两条斜边也各有一道同样的细缝', '前屋屋顶的两条斜边与后面的高塔之间也各有一道细缝，露出夜空的颜色，把前后两部分分开；黑色连成一片不满足。', PJ, 'zoom', members=['左斜边', '右斜边'], key='gap2')
ev('9.3', '左侧边缘有一条很窄的灰色微光', '屋顶和墙面的左侧边缘有一条很窄的灰色微光，向右很快隐入黑色；没有微光，或是一条边缘清晰的描边不满足。', J, 'zoom', members=['前屋屋顶', '右塔屋顶', '高塔屋顶', '高塔的墙'], key='rim')
ev('9.3', '右侧边缘没有', '屋顶和墙面的右侧边缘没有灰色微光；左右两侧都有，或整圈描边不满足。', J, 'zoom', key='rim_r')

req('SR-10', '前屋的三角形屋顶、圆窗和幽灵', 'front.roof', 'element')
ev('10.1', '连屋顶的高度约为页面高度的一半', '前屋连屋顶的高度约为页面高度的一半；不到三分之一或超过三分之二不满足。', P, key='fh_h')
ev('10.2', '大三角形，两条斜边是直的', '前屋的屋顶是一个大三角形，两条斜边是直的；弯成弧线，或是平顶、梯形不满足。', PJ, key='fr_roof')
ev('10.2', '左右两端都伸出墙外，宽度约为墙顶宽度的 1.4 倍', '前屋屋顶的左右两端都明显伸出墙外；与墙同宽，或宽到墙顶的两倍不满足。', PJ, key='fr_w')
ev('10.3', '在三角形屋顶的中间', '前屋屋顶的中间有一扇圆窗；没有，或位置明显偏到角上不满足。', PJ, 'zoom', key='rw')
ev('10.3', '直径约为屋顶高度的三分之一', '圆窗的直径约为屋顶高度的三分之一；不到五分之一或超过一半不满足。', P, 'zoom', key='rw_s')
ev('10.4', '被一竖一横两根黑色窗棂分成四格', '圆窗被一竖一横两根黑色窗棂分成四格。', J, 'zoom', key='rw_g')
ev('10.4', '没有亮灯', '圆窗没有亮灯，是暗的；发出黄色、橙色的光不满足。', PJ, 'zoom', key='rw_d')
ev('10.4', '玻璃上部为灰黑色，向下逐渐变成暗青蓝色', '圆窗的玻璃上部灰黑，向下逐渐变成暗青蓝色；整片同色，或没有青蓝色不满足。玻璃画成亮灯的黄色、橙色时，已由“没有亮灯”一条判，本条不因此判不满足。', PJ, 'zoom', key='rw_c')
ev('10.5', '左右紧挨着、互相重叠', '圆窗里有两只幽灵，左右紧挨着、互相重叠；没有幽灵、数量不对，或分得很开不满足。', J, 'zoom', key='gh')
ev('10.5', '半透明的灰白色，很淡', '幽灵为半透明的灰白色，很淡；不透明的纯白或其他颜色不满足。', PJ, 'zoom', members=['左', '右'], key='gh_c')
ev('10.5', '圆头，身体像一块罩下来的布', '幽灵为圆头，身体像一块罩下来的布；画成人形或圆球不满足。', J, 'zoom', members=['左', '右'], key='gh_s')
ev('10.5', '下摆是波浪形', '幽灵的下摆是波浪形；平直不满足。', J, 'zoom', members=['左', '右'], key='gh_h')
ev('10.5', '每只有两个深色的圆点眼睛', '每只幽灵有两个深色的圆点眼睛。', J, 'zoom', members=['左', '右'], key='gh_e')

req('SR-11', '大门、门里的怪人和敞开的门扇', 'door', 'element')
ev('10.6', '在前屋墙面的正中', '前屋墙面的正中有一扇发光的大门；没有大门，或明显偏向一侧不满足。', PJ, key='door')
ev('10.6', '高度约为页面高度的五分之一', '大门的高度约为页面高度的五分之一；不到八分之一或超过三分之一不满足。', P, key='door_h')
ev('10.7', '上半部分为半圆形的拱', '大门的上部为半圆形的拱；平顶或尖顶不满足。', J, 'zoom', key='door_a')
ev('10.7', '下半部分为比拱略宽、上窄下宽的四边形', '大门的下部比上面的拱略宽，并且上窄下宽；与拱同宽、两侧竖直不满足。', J, 'zoom', key='door_l')
ev('10.7', '右端比左端高', '大门的底边略微倾斜，右端比左端高；水平，或左端更高不满足。', PJ, 'zoom', key='door_s')
ev('10.8', '一根横条把上面的拱和下面的门分开', '一根黑色横条把上面的拱和下面的门分开。', J, 'zoom', key='door_x')
ev('10.8', '四根细条从底边中点向外呈扇形散开，把拱分成五格', '拱里有四根黑色细条，从底边中点向外呈扇形散开，把拱分成五格；没有扇形细条，或数量不对不满足。', J, 'zoom', key='door_f')
ev('10.8', '下半部分有三根竖条，把门分成四格', '大门的下部有三根黑色竖条，分成四格；没有竖条，或数量不对不满足。', J, 'zoom', key='door_v')
ev('10.9', '站在门的中间', '门的中间有一个怪人的剪影；没有，或明显贴在一侧不满足。', J, 'zoom', key='nos')
ev('10.9', '弓着背、低着头', '门里的怪人弓着背、低着头；站得笔直不满足。', J, 'zoom', key='nos_b')
ev('10.9', '面朝右', '门里的怪人面朝右；面朝左或正对着我们不满足。', J, 'zoom', key='nos_f')
ev('10.9', '一只手在身前向右抬起', '门里的怪人一只手在身前向右抬起。', J, 'zoom', key='nos_r')
ev('10.9', '另一只手垂在身后左侧', '门里的怪人另一只手垂在身后左侧。', J, 'zoom', key='nos_l')
ev('10.9', '两只手都有细长的尖指甲', '门里怪人的手上有细长的尖指甲。', J, 'zoom', members=['右侧抬起的手', '左侧垂下的手'], key='nos_n')
ev('10.10', '从大门的左侧向外打开，挡在前屋左墙脚的前面', '大门的左侧有一扇向外打开的黑色木板门，挡在前屋左墙脚的前面；没有门扇，或在大门右侧不满足。', J, 'zoom', key='leaf')
ev('10.10', '左边一截伸到墙外', '敞开的门扇左边一截伸到墙外，衬着夜空能看出来；整个在墙的范围内看不出来不满足。', PJ, 'zoom', key='leaf_o')
ev('10.10', '参差的竖板顶端和竖板之间的细缝', '伸到墙外的一截能看出是木板钉成的：竖板顶端参差，竖板之间有细缝；是一整块平板不满足。', J, 'zoom', key='leaf_b')

req('SR-12', '亮着的门窗、窗里人影和两座塔楼共同的样式', 'house.shared', 'element')
ev('11.4+10.7+12.6', '透出均匀的橙黄色灯光', '大门和两座塔楼的窗都亮着，透出均匀的橙黄色灯光；没有亮灯、白色或其他颜色，或明显一块亮一块暗不满足。人影和框格盖住的地方不算。', PJ, members=['大门', '右塔的窗', '高塔的窗'], key='lit')
ev('10.9+11.5+12.7', '一个深棕色的全身剪影', '门窗里的人影都是深棕色的剪影，没有画出五官和衣服的颜色；纯黑、彩色不满足。', PJ, 'zoom', members=['门里的怪人', '右塔的怪人', '高塔的女巫'], key='sil_c')
ev('10.9+10.5+11.5+12.7', '在黑色框格的后面', '人影和幽灵都在黑色框格的后面，框格完整地压在它们上面；人影盖住框格不满足。幽灵很淡，与窗棂重叠处略微发灰、仍看得出完整的窗棂，不因此判不满足。', J, 'zoom', members=['门里的怪人', '圆窗的幽灵', '右塔的怪人', '高塔的女巫'], key='sil_o')
ev('11.2+12.2', '像一顶尖帽子，顶端细尖，两条边向内弯成弧线，越往下越向外撇开', '两座塔楼的屋顶都像一顶尖帽子：顶端细尖，两条边向内弯成弧线，越往下越向外撇开；两边是直线的三角形，或向外鼓不满足。', PJ, members=['右塔', '高塔'], key='hat')
ev('11.4+12.6', '顶部为圆拱', '两座塔楼的窗顶部为圆拱；平顶或尖顶不满足。', J, 'zoom', members=['右塔', '高塔'], key='tw_a')
ev('11.4+12.6', '下部为上窄下宽的四边形', '两座塔楼的窗上窄下宽；两侧竖直不满足。', J, 'zoom', members=['右塔', '高塔'], key='tw_s')
ev('11.4+12.6', '一根竖窗棂、两根横窗棂', '两座塔楼的窗各有一根竖窗棂、两根横窗棂，分成两列三行共六格；没有窗棂，或格数不对不满足。', J, 'zoom', members=['右塔', '高塔'], key='tw_g')
ev('12.3+13.1', '管口上方有一个小尖帽', '烟囱和弯管的管口外各有一个小尖帽；没有不满足。', J, 'zoom', members=['高塔的烟囱', '前屋左侧的弯管'], key='cap')
ev('12.3+13.1', '与管口之间隔着一道细缝', '小尖帽与管口之间隔着一道细缝；连在一起不满足。', J, 'zoom', members=['高塔的烟囱', '前屋左侧的弯管'], key='cap_g')

req('SR-13', '右塔和窗里的怪人', 'right_tower', 'element')
ev('11.1', '高度约为高塔的六成', '右塔的高度约为高塔的六成；不到四成或超过八成不满足。', P, key='rt_h')
ev('11.1', '屋顶尖略高于前屋的屋顶尖', '右塔的屋顶尖略高于前屋的屋顶尖；比前屋低，或高出很多不满足。', P, key='rt_t')
ev('11.2', '宽度约为墙顶宽度的 1.7 倍', '右塔屋顶的两端明显伸出墙外，宽度约为墙顶宽度的 1.7 倍；与墙同宽，或宽到两倍半不满足。', P, key='rt_w')
ev('11.2', '左右基本对称', '右塔的屋顶左右基本对称。', PJ, key='rt_s')
ev('11.3', '在墙面中间', '右塔的墙面中间有一扇窗；没有窗，或明显偏到边上不满足。', PJ, key='rtw')
ev('11.3', '高度约为墙面高度的一半', '右塔的窗高约为墙面高度的一半；不到三分之一或超过四分之三不满足。', P, key='rtw_h')
ev('11.5', '位于窗的中间偏右', '右塔的窗里有一个怪人的剪影，在窗的中间偏右；没有，或贴在左侧不满足。', J, 'zoom', key='fk')
ev('11.5', '几乎占满窗的高度', '右塔的怪人很高大，几乎占满窗的高度；只有窗的一半高不满足。', PJ, 'zoom', key='fk_h')
ev('11.5', '面朝左', '右塔的怪人面朝左；面朝右或正对着我们不满足。', J, 'zoom', key='fk_f')
ev('11.5', '头顶扁平', '右塔的怪人头顶扁平；圆头不满足。', J, 'zoom', key='fk_t')
ev('11.5', '头发参差', '右塔的怪人头发边缘参差。', J, 'zoom', key='fk_hair')
ev('11.5', '身体宽厚', '右塔的怪人身体宽厚；细瘦不满足。', J, 'zoom', key='fk_b')
ev('11.5', '双臂向左平伸', '右塔的怪人手臂向左平伸；手臂垂下或举过头顶不满足。', J, 'zoom', key='fk_a')
ev('11.5', '手掌下垂', '右塔的怪人伸出的手掌下垂。', J, 'zoom', key='fk_p')

req('SR-14', '高塔的屋顶、烟囱、窗和女巫', 'high_tower', 'element')
ev('12.2', '宽度约为墙顶宽度的两倍', '高塔屋顶的两端大幅伸出墙外，宽度约为墙顶宽度的两倍；与墙同宽，或超过三倍不满足。', P, key='ht_w')
ev('12.2', '右边比左边撇得更远、更平', '高塔屋顶的右边比左边撇得更远、更平；左右对称，或左边更远不满足。', PJ, key='ht_f')
ev('12.3', '从屋顶的右侧斜面伸出来', '高塔屋顶的右侧斜面上伸出一根烟囱；没有烟囱，或在左侧不满足。', PJ, 'zoom', key='ch')
ev('12.3', '先向右再向上弯', '烟囱是弯的，先向右再向上；笔直不满足。', J, 'zoom', key='ch_b')
ev('12.4', '烟囱的右上方飘着一小团灰白色的烟', '烟囱的右上方飘着一小团烟；没有烟，或是一长串浓烟不满足。', PJ, 'zoom', key='smoke')
ev('12.4', '半透明，边缘模糊', '烟为灰白色，半透明，边缘模糊；边缘清晰的实心色块不满足。', J, 'zoom', key='smoke_s')
ev('12.5', '在墙面的上部、左右大致居中', '高塔墙面的上部有一扇窗，左右大致居中；没有窗，或位置明显不对不满足。', PJ, key='htw')
ev('12.5', '高度约为右塔窗的四分之三', '高塔的窗比右塔的窗小，高度约为它的四分之三；比右塔的窗大，或不到一半不满足。', P, key='htw_h')
ev('12.7', '位于窗的中间', '高塔的窗里有一个女巫的剪影，在窗的中间；没有，或只在窗边露出一角不满足。', J, 'zoom', key='wi')
ev('12.7', '面朝右', '女巫面朝右；面朝左或正对着我们不满足。', J, 'zoom', key='wi_f')
ev('12.7', '头戴宽帽檐的尖帽', '女巫戴着宽帽檐的尖帽；没有帽子不满足。', J, 'zoom', key='wi_h')
ev('12.7', '鼻子尖尖地突出', '女巫的鼻子尖尖地突出。', J, 'zoom', key='wi_n')
ev('12.7', '穿长裙', '女巫穿着长裙；看不出裙子不满足。', J, 'zoom', key='wi_d')
ev('12.7', '一只手向右平伸，握着一根横着的细棍', '女巫一只手向右平伸，握着一根横着的细棍。', J, 'zoom', key='wi_a')
ev('12.7', '两只穿尖头鞋的脚', '裙子下面露出两只穿尖头鞋的脚。', J, 'zoom', key='wi_s')
ev('12.7', '悬空，没有踩到窗底', '女巫的脚悬空，没有踩到窗底。', PJ, 'zoom', key='wi_fl')

req('SR-15', '高塔的阳台和猫', 'balcony', 'element')
ev('12.8', '在高塔的右墙外侧', '高塔的右墙外侧有一个阳台；没有阳台，或在左侧不满足。', PJ, 'zoom', key='bal')
ev('12.8', '上沿大约与塔窗的中间齐平', '阳台的上沿大约与塔窗的中间齐平；高过塔窗，或低到前屋的屋顶以下不满足。', PJ, key='bal_y')
ev('12.8', '由上下两道横条和五根竖条组成', '阳台有上下两道横条，中间由竖条连接；是一块实心板不满足。', J, 'zoom', key='bal_h')
ev('12.8', '五根竖条', '阳台有五根竖条（含最右边的外端）；少于四根或多于六根不满足。', PJ, 'zoom', key='bal_v')
ev('12.8', '下面的横条更粗', '阳台下面的横条比上面的粗。', PJ, 'zoom', key='bal_b')
ev('12.8', '横条从左向右略微下降', '阳台的横条从左向右略微下降；水平，或向右升高不满足。', PJ, 'zoom', key='bal_t')
ev('12.8', '竖条向右上方倾斜', '阳台的竖条向右上方倾斜；竖直，或向左倾斜不满足。', PJ, 'zoom', key='bal_vt')
ev('12.8', '栏杆之间露出夜空', '栏杆之间是空的，露出夜空。', J, 'zoom', key='bal_s')
ev('12.9', '坐在阳台栏杆的右端上', '阳台栏杆的右端上坐着一只猫；没有猫，或在别处不满足。', PJ, 'zoom', key='cat')
ev('12.9', '高度约为塔窗高度的三分之二', '猫的高度约为塔窗高度的三分之二；不到三分之一，或比塔窗还高不满足。', P, 'zoom', key='cat_h')
ev('12.9', '正面朝向我们', '猫正面朝向我们；侧面或背面不满足。', J, 'zoom', key='cat_f')
ev('12.9', '两只尖耳朵竖起', '猫有两只竖起的尖耳朵。', J, 'zoom', key='cat_e')
ev('12.9', '两只圆眼睛为白色，中间是黑色圆瞳孔', '猫有两只白色的圆眼睛，中间是黑色圆瞳孔；没有眼睛，或是黄色、绿色、竖瞳不满足。', PJ, 'zoom', key='cat_i')
ev('12.9', '细尾巴在身体左侧向上弯起', '猫的细尾巴在身体左侧向上弯起；没有尾巴，或在右侧不满足。', J, 'zoom', key='cat_t')
ev('12.9', '身体左侧边缘有很细的深灰色轮廓光', '猫的左侧边缘有很细的深灰色轮廓光；没有，或整圈都有不满足。', J, 'zoom', key='cat_r')

req('SR-16', '前屋左侧的弯管和小怪物', 'pipe_monster', 'element')
ev('13.1', '从前屋屋顶的左侧斜边伸出来', '前屋屋顶的左侧斜边上伸出一根粗管；没有，或在右侧不满足。', PJ, 'zoom', key='pipe')
ev('13.1', '先向左再向左上方弯起，像一个钩子', '粗管先向左再向左上方弯起，像一个钩子；笔直，或向下弯不满足。', J, 'zoom', key='pipe_b')
ev('13.1', '尖帽朝左上方歪倒', '弯管的小尖帽朝左上方歪倒；竖直朝上不满足。', J, 'zoom', key='pipe_c')
ev('13.2', '坐在弯管的弯曲处', '弯管的弯曲处坐着一只小怪物；没有，或在别处不满足。', PJ, 'zoom', key='mo')
ev('13.2', '高度约为页面高度的十分之一', '小怪物的高度约为页面高度的十分之一；不到二十分之一或超过六分之一不满足。', P, key='mo_h')
ev('13.3', '椭圆形的圆胖身体，头和身体连成一体', '小怪物的身体为圆胖的椭圆形，头和身体连成一体，没有脖子；细长，或头和身体分开不满足。', J, 'zoom', key='mo_b')
ev('13.3', '头顶两侧各有一只尖耳朵', '小怪物的头顶两侧各有一只尖耳朵。', J, 'zoom', key='mo_e')
ev('13.3', '两耳之间是凹下去的弧线', '小怪物的两耳之间是凹下去的弧线；鼓起的圆头顶不满足。', J, 'zoom', key='mo_d')
ev('13.3', '身体两侧贴着收拢的翅膀', '小怪物的身体两侧贴着收拢的翅膀，轮廓上看得出来；翅膀张开不满足。', J, 'zoom', key='mo_w')
ev('13.3', '两只带爪子的小脚，抓着弯管', '小怪物有两只带爪子的小脚，搭在弯管上；没有脚，或悬在空中不满足。', J, 'zoom', key='mo_f')
ev('13.4', '橙色的椭圆形', '小怪物有两只橙色的椭圆形眼睛；没有眼睛，或是其他颜色不满足。', PJ, 'zoom', key='mo_i')
ev('13.4', '右眼比左眼大', '小怪物的右眼比左眼大（按页面方向）；一样大，或左眼更大不满足。', PJ, 'zoom', key='mo_i2')
ev('13.4', '瞳孔为黑色', '小怪物的眼睛里有黑色瞳孔。', J, 'zoom', members=['左眼', '右眼'], key='mo_p')
ev('13.4', '瞳孔上有白色高光', '瞳孔上有白色高光。', J, 'zoom', members=['左眼', '右眼'], key='mo_pl')
ev('13.5', '张得很大，占身体宽度的大部分', '小怪物的嘴张得很大，占身体宽度的大部分；没有嘴、闭着，或很小不满足。', PJ, 'zoom', key='mo_m')
ev('13.5', '口腔为深红色', '小怪物的口腔为深红色；黑色或其他颜色不满足。', PJ, 'zoom', key='mo_mc')
ev('13.5', '上方有两颗白色的尖牙', '嘴的上方有两颗白色的尖牙；没有牙、数量不对，或是平牙不满足。', J, 'zoom', key='mo_t')
ev('13.5', '下方有一条鲜红色的舌头', '嘴的下方有一条鲜红色的舌头，比口腔亮；没有舌头不满足。', PJ, 'zoom', key='mo_to')
ev('13.5', '舌头上有一个粉色的小亮点', '舌头上有一个粉色的小亮点。', PJ, 'zoom', key='mo_tl')

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '整个画面始终静止', '页面加载后间隔 2 秒的截图相同：云、烟和星星不动，窗里的人影不移动，角色不眨眼，没有其他动画。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在门、窗、阳台、墓碑、南瓜灯、小怪物和围栏上，以及点击它们之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

# ---------------------------------------------------------------- checks
used = {x for r in R for e in r['mandatory_evidence'] for x in e['source_refs']}
missing = sorted(set(ITEMS) - used)
assert not missing, missing
STAT = [r for r in R if r['dimension'] == 'static']
DYN = [r for r in R if r['dimension'] == 'dynamic']
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}

# ---------------------------------------------------------------- sources in the final input.json (step 4)
FINAL = CASE / 'input.json'
sys.path.insert(0, str(OUTDIR))
sys.dont_write_bytecode = True
from final_sources import FS, paragraphs  # noqa: E402
PARA = paragraphs(CASE)
assert set(FS) == set(EV), set(FS) ^ set(EV)
for k, e in EV.items():
    paras, quote, basis = FS[k]
    paras, parts = paras.split('+'), quote.split('；；')
    assert all(any(q in PARA[x] for x in paras) for q in parts), k
    e['source_refs'], e['source_quote'] = paras, '；'.join(parts)
    e['source_fields'] = sorted({MC if x.startswith('M') else FR for x in paras})
    e['source_basis'] = '推断：' + basis if basis else '明确写出'
for r in R:
    r['source_fields'] = sorted({f for e in r['mandatory_evidence'] for f in e['source_fields']})


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


def after(*keys):
    return [KEYS[k] for k in keys]


BATS = ['bats', 'bats_n', 'bats_p', 'bats_w', 'bats_e', 'bats_m', 'bats_r', 'bats_rh']
FK = ['fk_h', 'fk_f', 'fk_t', 'fk_hair', 'fk_b', 'fk_a', 'fk_p']
WI = ['wi_f', 'wi_h', 'wi_n', 'wi_d', 'wi_a', 'wi_s', 'wi_fl']
MO = ['mo_h', 'mo_b', 'mo_e', 'mo_d', 'mo_w', 'mo_f', 'mo_i', 'mo_i2', 'mo_p', 'mo_pl', 'mo_m', 'mo_mc', 'mo_t', 'mo_to', 'mo_tl']
prerequisites = [
    pre(KEYS['stars'], after('stars_dim'), '确认没有星星'),
    pre(KEYS['clouds'], after('cloud_blur', 'cloud_c', 'cloud_l', 'cloud_r', 'cloud_gap'), '确认没有云'),
    pre(KEYS['moon'], ids('SR-02', KEYS['moon']), '确认没有月亮；只是形状不对时照常判'),
    pre(KEYS['moon_sp'], after('moon_sp_s'), '确认月亮上没有圆斑'),
    pre(KEYS['glow'], after('glow_c', 'glow_w'), '确认没有光晕'),
    pre(KEYS['hill'], after('hill_h', 'hill_e', 'mound'), '确认没有山丘；只是形状不对时照常判'),
    pre(KEYS['tomb'], ids('SR-04', KEYS['tomb']), '确认没有墓碑；只是位置不对时照常判'),
    pre(KEYS['tomb_edge'], after('tomb_gap'), '确认墓碑没有厚度窄边'),
    pre(KEYS['rip'], after('rip_f', 'rip_b', 'rip_c', 'rip_t'), '确认碑面没有文字；只是文字不同时照常判'),
    pre(KEYS['pole'], ids('SR-05', KEYS['pole']), '确认没有电线杆；电线或蝙蝠仍在时照常判'),
    pre(KEYS['arm'], after('arm_t', 'ins', 'ins_d'), '确认没有横担；只是数量不对时，已有的照常判'),
    pre(KEYS['ins'], after('ins_d'), '确认没有瓷瓶'),
    pre(KEYS['wr'], after('wr_n', 'wr_s', 'wbox', *BATS), '确认没有右侧电线；蝙蝠或方盒仍在时照常判'),
    pre(KEYS['wl'], after('wl_n', 'wl_c', 'wl_e'), '确认没有左侧电线'),
    pre(KEYS['bats'], after(*BATS[1:]), '确认没有倒挂的蝙蝠；只是数量不对时，已有的照常判'),
    pre(KEYS['fl'], after('fl_w', 'fl_h', 'f_v', 'f_b', 'f_u', 'f_c', 'f_o', 'f_sky'), '确认没有左侧围栏时，只阻断左侧围栏的成员和宽度对比'),
    pre(KEYS['fl'], after('sk_p', 'sk_h', 'sk_o', 'sk_rh'), '确认没有左侧围栏；骷髅仍在时，它自己的样子照常判'),
    pre(KEYS['fr'], after('pk_3', 'pk_w'), '确认没有右侧围栏；南瓜灯仍在时，它自己的样子照常判'),
    pre(KEYS['occ'], after('gap2'), '确认前屋的屋顶没有挡在高塔前面'),
    pre(KEYS['fr'], after('fl_w', 'fr_h', 'f_v', 'f_b', 'f_u', 'f_c', 'f_o', 'f_t', 'f_sky'), '确认没有右侧围栏时，只阻断右侧围栏的成员和条件'),
    pre(KEYS['pk'], ids('SR-07', KEYS['pk']), '确认没有南瓜灯；只是位置不对时照常判'),
    pre(KEYS['pk_m'], after('pk_t'), '确认南瓜灯没有嘴'),
    pre(KEYS['sk'], ids('SR-08', KEYS['sk']), '确认没有骷髅；只是位置不对时照常判'),
    pre(KEYS['fr_roof'], after('fr_w', 'rw'), '确认前屋没有屋顶；只是形状不对时照常判'),
    pre(KEYS['rw'], after('rw_s', 'rw_g', 'rw_d', 'rw_c', 'gh', 'gh_c', 'gh_s', 'gh_h', 'gh_e'), '确认没有圆窗'),
    pre(KEYS['gh'], after('gh_c', 'gh_s', 'gh_h', 'gh_e'), '确认没有幽灵；只是数量不对时，已有的照常判'),
    pre(KEYS['door'], after('door_h', 'door_a', 'door_l', 'door_s', 'door_x', 'door_f', 'door_v', 'nos', 'nos_b', 'nos_f', 'nos_r', 'nos_l', 'nos_n'), '确认没有大门；敞开的门扇仍在时照常判'),
    pre(KEYS['nos'], after('nos_b', 'nos_f', 'nos_r', 'nos_l', 'nos_n'), '确认门里没有怪人；只是位置不对时照常判'),
    pre(KEYS['leaf'], after('leaf_o', 'leaf_b'), '确认没有敞开的门扇'),
    pre(KEYS['rtw'], after('rtw_h', 'fk', *FK), '确认右塔没有窗'),
    pre(KEYS['fk'], after(*FK), '确认右塔的窗里没有人影；只是位置不对时照常判'),
    pre(KEYS['ch'], after('ch_b', 'smoke', 'smoke_s'), '确认没有烟囱；烟仍在时照常判'),
    pre(KEYS['smoke'], after('smoke_s'), '确认没有烟'),
    pre(KEYS['cap'], after('cap_g', 'pipe_c'), '确认管口外没有小尖帽时，只阻断缺少的那一个'),
    pre(KEYS['htw'], after('htw_h', 'wi', *WI), '确认高塔没有窗'),
    pre(KEYS['wi'], after(*WI), '确认高塔的窗里没有人影；只露出一部分时，看得到的照常判'),
    pre(KEYS['bal'], after('bal_y', 'bal_h', 'bal_v', 'bal_b', 'bal_t', 'bal_vt', 'bal_s'), '确认没有阳台；只是位置不对时照常判；猫仍在时照常判'),
    pre(KEYS['cat'], after('cat_h', 'cat_f', 'cat_e', 'cat_i', 'cat_t', 'cat_r'), '确认没有猫；只是位置不对时照常判'),
    pre(KEYS['pipe'], after('pipe_b', 'pipe_c'), '确认没有弯管'),
    pre(KEYS['mo'], after(*MO), '确认没有小怪物；只是位置不对时照常判'),
    pre(KEYS['mo_i'], after('mo_i2', 'mo_p', 'mo_pl'), '确认小怪物没有眼睛；只是颜色不对时照常判'),
    pre(KEYS['mo_m'], after('mo_mc', 'mo_t', 'mo_to', 'mo_tl'), '确认小怪物没有张开的嘴'),
    pre(KEYS['mo_to'], after('mo_tl'), '确认没有舌头'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps approved by the user, 2026-12-28
    {'id': 'M1', 'name': '夜空背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '月亮、山丘和屋外布景', 'cap': 3.0,
     'requirements': ['SR-02', 'SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08']},
    {'id': 'M3', 'name': '鬼屋和屋上的角色', 'cap': 6.5,
     'requirements': ['SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13', 'SR-14', 'SR-15', 'SR-16']},
]
# input_full sections each module may draw from; section 1 holds both the page background and the house as a whole
SECTION = {'M1': {'1', '2', 'M1'}, 'M2': {'1', '3', '4', '5', '6', '7', '8'}, 'M3': {'1', '9', '10', '11', '12', '13'}}
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-272',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-28', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'changes_before_outputs': [
                   {'date': '2026-12-28', 'evidence_id': 'SR-05.C14', 'why': 'GT 自检：GT 左侧实际有六根电线（五根弧线加一根直线），写规则时数成了五根；input 写的五根不变，条件改为约五根，四到六根都算。'},
                   {'date': '2026-12-28', 'evidence_id': 'SR-12.C3', 'why': 'GT 自检：GT 的幽灵是半透明的，画在窗棂上面，重叠处窗棂由纯黑变成很暗的灰，窗棂仍然完整可见；补一句不因此判不满足。'}],
               'user_words_on_changes': '如果在自检时发现规则有问题，也可以修改，修改后继续评测即可（2026-12-27）',
               'note': '用户 2026-12-28 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-28“都按清单改”），来源改为最终 input.json 的段落（F1–F16、M1）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input.json 的全部需求（逐条由 input_full.json 展开），每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 不作要求来源；第四步已用于核对。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 500, 'height': 800},
                      'note': '1920×1080 和 500×800 只用于居中、缩放和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '窗里的人影、小怪物、猫、南瓜灯、骷髅、蝙蝠、墓碑等只有几十个像素，给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '斜放部件边缘的轻微锯齿、门左下边缘约两像素的小黑点（敞开的门扇的一角），不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按页面方向；竖板从左数起。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用元素、内嵌 SVG 或画布绘制都可以，只看画面。',
        'members': '同一要求作用在两段围栏、两座塔楼、三面墙、几个人影或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。dimension: dynamic 只表示这些条件要驱动悬停、点击或连续采证。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个成员上时合为一条，只判一次、定一档；取值不同的拆开（用户 2026-12-22：“如果取值不同，那就不是并列，要拆开”）。成员见各条 members。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、状态分开。',
        'consequences': NOT_SEPARATE,
    },
    'score_modules': {
        'status': '用户 2026-12-28 定：“通过，按建议分值”。',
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
            '缩放': '不同视口下的大小和位置只由 SR-09 的三条缩放条件判，其余条件只看 1280×900。',
            '黑色': '屋外各布景的黑色由 SR-03 判一次；房屋各部分、猫和小怪物身体的黑色由 SR-09 判一次。',
            '灯光与人影': '大门和两座塔楼的窗的灯光颜色、人影颜色、框格在人影前面，由 SR-12 各判一次；各人影自己的姿势由 SR-11、SR-13、SR-14 判。',
            '两座塔楼': '尖帽形屋顶、窗的拱顶、上窄下宽和六格由 SR-12 判一次；宽度、大小、对称等取值不同的分别判。',
            '缺失': '某个部件确认缺失时，下游条件按依赖规则处理。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is referenced by at least one condition',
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
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input_full 条目 | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
