"""Build eval_rules.json and the listing part of review.md for case-261 (step 2 of case-construction).
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-261-T3/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'3.1', '3.2', '3.3', '3.4', '3.5', 'M3.3', 'M3.4'}  # section titles without a fact of their own
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and tag + m[1] not in HEADERS:
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.4 “楼梯左侧部分比右侧部分长，所以整体略偏左”': '由最前竖棱在页面正中（SR-08.C1）和左前侧六级、右前侧三级（SR-04.C2、C3）带来',
    '1.5 “高约为页面高度的三分之一”': '由楼梯占页面的宽度（SR-08.C3）和宽高接近（SR-04.C6）带来',
    '1.3 “俯角约 30 度”、3.3.1 “宽约为高的 2 倍”': '与水平棱边的倾斜程度是同一件事，由 SR-02.C2 合判一次；角度的数值第四步已放宽',
    '3.1.1 “十四根”': '四侧的级数定下后总数随之确定（SR-04.C2、C3），不再单数一遍',
    '3.1.2 俯视形状和四个角的朝向、3.1.4 “最前面的竖棱位于从左数约三分之二处”': '由四侧的级数（SR-04.C2、C3）和视角（SR-02）带来',
    '3.4.2 “上边缘随台阶逐级升高，呈阶梯形”、下边缘的倾斜方向，3.5.2 “上边缘呈阶梯形”': '由台阶逐级升高（SR-05.C1）和视角（SR-02.C2）带来',
    '3.4.3 “最前面的竖棱约为右角竖棱的九成”': '左右两角的高度比（SR-05.C6）和每级高差相同（SR-05.C2）定下后随之确定',
    '3.5.1 空洞在画面上的位置和“左端收窄成尖角”': '由四侧台阶的围法和遮挡带来',
    'M2.5 “移开后同样消失”': '与默认视角下移开后消失是同一要求，由 DR-01.C3 合判一次',
    'M3.2 “左右两边等宽，整体水平居中，宽度约为默认状态的 1.3 倍”': '方柱大小不变、转了 90 度、两侧各六级之后随之确定（DR-04.C2、DR-02.C2、DR-05.C1）',
    'M3.3.2 左角、前角与右角竖棱的高度比': '同一座楼梯换个方向看，由默认视角的高度比例（SR-05.C2、C6）带来',
    'M3.3.3 哪一侧能看到台阶之间的竖直面、M3.3.4 “右边还能看到一小段内壁”': '由旋转后的视角带来；颜色在 DR-05.C10 里一起判',
    'M3.4.2 传送带的倾斜方向和“两条长边互相平行”': '由两端相接的位置（DR-06.C2）和与台阶面同宽（DR-06.C5）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态，指针停在页面空白处；给 Judge 附楼梯的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'xwide': (f'{W} 与 1920×1080 两个视口的默认状态，对比尺寸。', 'default', ['wide', 'xwide']),
    'narrow': (f'窄屏 375×667 默认状态，与{W}对比。', 'default', ['wide', 'narrow']),
    'three': (f'{W}、1920×1080 与窄屏 375×667 三个视口的默认状态，并用真实的鼠标滚轮和键盘（End、方向键）试着滚动，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'hover': (f'{W} 默认视角；指针先停在页面空白处采证，再移到楼梯外墙中部采证，移回空白处，再移到红球上采证。', 'hover', ['wide']),
    'hover_zoom': (f'{W} 默认视角，指针停在楼梯外墙中部；给 Judge 附箭头的 3 倍放大截图。', 'hover', ['wide']),
    'hover_seq': (f'{W} 默认视角；指针移到楼梯上和移开时，动作后约 0.1 秒与 1 秒各采证一次。', 'hover_sequence', ['wide']),
    'leave': (f'{W}；默认视角与另一侧视角下，指针先停在楼梯上，再移到页面空白处，各采证一次。', 'hover_then_leave', ['wide']),
    'click': (f'{W}；从默认视角点击楼梯外墙中部一次，指针移到空白处采证；重新加载后改为点击红球，再采证一次。', 'click', ['wide']),
    'click_seq': (f'{W}；点击楼梯后，以及再次点击后，动作后约 0.1 秒与 1.5 秒各采证一次。', 'click_sequence', ['wide']),
    'keep': (f'{W}；点击楼梯一次，指针移到空白处，等待 2 秒后采证。', 'clicked', ['wide']),
    'back': (f'{W}；点击楼梯一次，指针移到空白处采证，再点击楼梯一次，指针移到空白处采证，与最初的默认画面对比。', 'click_twice', ['wide']),
    'click_stay': (f'{W}；点击楼梯一次后指针仍停在楼梯上采证，与默认视角悬停时对比。', 'clicked_hover', ['wide']),
    'idle': (f'{W}；默认视角和另一侧视角下，指针停在空白处，各间隔 2 秒连续截图。', 'idle', ['wide']),
    'b': (f'{W}；点击楼梯一次、切到另一侧视角后，指针移到空白处采证。', 'clicked', ['wide']),
    'bz': (f'{W}；点击楼梯一次、切到另一侧视角后，指针移到空白处采证；给 Judge 附楼梯的 3 倍放大截图。', 'clicked', ['wide']),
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


# ================================================================ static
HAIR = '相邻面之间一两像素以内的极细拼接线不影响本条。'
V3 = ['1280×900', '1920×1080', '375×667']
LF, RF = '左前侧', '右前侧'

req('SR-01', '背景与页面', 'page', 'region')
ev('1.1', '整页为纯黑色', '整页背景是均匀的纯黑色；其他颜色、渐变或纹理不满足。', PJ)
ev('1.2', '没有文字、按钮、地面、投影和其他元素', '页面上没有明显多余的内容，如标题、说明文字、按钮、地面或另外的物体。楼梯自身的小装饰不影响本条；默认状态下多出的箭头由 DR-01 判。', PJ)
ev('1.6', '页面固定为一屏，不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=V3)

req('SR-02', '视角', 'scene.view', 'relation')
ev('1.3', '从斜上方俯视', '视线从斜上方俯视楼梯：台阶面和外墙都能看到；正俯视（看不到外墙）或平视（看不到台阶面）不满足。', J)
ev('1.3+3.3.1', '水平的棱边在画面上都倾斜约 27 度', '水平的棱边在画面上朝左上和朝右上斜得差不多，台阶面是宽约为高 2 倍的扁菱形；菱形接近正方形、扁成一条线，或一侧棱边接近水平不满足。', PJ)
ev('1.3', '没有近大远小', '没有近大远小：平行的棱边在画面上保持平行，远处的方柱不变小；有明显透视收缩不满足。', PJ)
ev('1.3', '竖直的棱边在画面上保持竖直', '方柱的竖棱在画面上都是竖直的；歪斜或向一点汇聚不满足。', PJ)

req('SR-03', '红球', 'ball', 'element')
ev('2.1+1.2', '一个', '楼梯上有一个红球；没有球或不止一个不满足。', PJ, key='ball')
ev('2.1', '停在楼梯左前侧的一级台阶上，从左角数起是第四级', '红球停在左前侧，从左角那一级数起的第四级；停在别的一侧或别的一级不满足。', PJ, 'zoom')
ev('2.1', '底部落在台阶面的中央', '红球稳稳落在台阶面上，底部在台阶面的中央附近；悬空、陷进台阶或压在台阶面边缘不满足。', J, 'zoom')
ev('2.2', '约为台阶面左右两个尖角之间宽度的七成', '红球直径约为台阶面在画面上宽度的七成；超过台阶面的宽度或不到四成不满足。', PJ)
ev('2.3', '正圆形', '红球的轮廓是正圆；椭圆或明显的多边形不满足。边缘轻微的锯齿不影响本条。', PJ, 'zoom')
ev('2.3', '红色', '球是红色；橙色、粉色或接近黑色的暗红不满足。', PJ)
ev('2.3', '没有高光、明暗变化', '球面是均匀的一种红色；有高光、渐变或明暗面不满足。', PJ, 'zoom')
ev('2.3', '投影', '红球在台阶上没有投影；台阶面上有看得见的阴影不满足。', PJ, 'zoom')
ev('2.4', '球挡住所在台阶面的后半部分，以及它后面的一段楼梯内壁', '红球画在它身后的东西前面，挡住所在台阶面的后半部分和后面的一段内壁；被台阶或内壁盖住一部分不满足。', J, 'zoom')

req('SR-04', '楼梯的组成与外形', 'stairs', 'element')
ev('3.1.1+1.2', '方柱紧挨着围成一圈，每根方柱的顶面就是一级台阶', '页面上有一座由方柱紧挨着围成一圈的立体楼梯，每根方柱的顶面是一级台阶；没有楼梯、只是一段直楼梯，或方柱之间留有空隙不满足。', J, 'zoom', key='stairs')
ev('3.1.3+3.1.2', '左前侧六级，左后侧六级', '左前侧和左后侧各有六级台阶，角上的方柱两侧都计入；级数不同不满足。', PJ, 'zoom', members=[LF, '左后侧'])
ev('3.1.3', '右前侧三级，右后侧三级', '右前侧和右后侧各有三级台阶，角上的方柱两侧都计入；级数不同不满足。', PJ, 'zoom', members=[RF, '右后侧'])
ev('3.3.1+3.1.1', '每级都是大小相同的扁菱形', '各级台阶面的大小和形状相同；有的明显更大、更长或形状不同不满足。被别的台阶或红球挡住的按露出部分推断。', PJ, 'zoom')
ev('3.4.2+3.1.1', '下边缘是一条直线', '每面外墙的下边缘是一条直线，看得出方柱底部在同一水平面上；下边缘呈阶梯状或高低不齐不满足。', PJ, members=[LF, RF])
ev('3.1.4', '整座楼梯在画面上的高度与宽度接近', '整座楼梯在画面上的高度与宽度接近；高度不到宽度的六成，或超过宽度的 1.4 倍不满足。', P)
ev('3.4.1', '左前侧和右前侧两面外墙', '方柱是实心的，两面外墙从台阶面一直向下延伸到底，在最前面的竖棱处相接；只有悬空的台阶板、没有外墙不满足。', PJ, members=[LF, RF], key='walls')
ev('3.4.2', '两面墙都是平整的', '每面外墙的方柱表面都在同一平面上，拼成平整的墙；有方柱凸出或凹进不满足。' + HAIR, J, 'zoom', members=[LF, RF])

req('SR-05', '台阶的高低与首尾相接', 'stairs.climb', 'relation')
ev('3.2.1', '每一级都比前一级高一点', '从画面最上方的后角开始，沿左后侧到左角、沿左前侧到前角、沿右前侧到右角，再沿右后侧往回走，台阶一级比一级高；各级等高、有升有降或方向相反不满足。按立体的高度判，不按画面上的上下位置判。', PJ, 'zoom', key='climb')
ev('3.2.2', '相邻两级的高差都相同', '相邻两级的高差都相同；忽大忽小不满足。右后侧末级与后角之间由 C5 判。', PJ, 'zoom')
ev('3.2.2', '约为台阶面边长的六分之一', '相邻两级的高差很小，约为台阶面边长的六分之一；超过三分之一，或小到看不出来不满足。', PJ, 'zoom')
ev('3.2.3', '右后侧的最后一级与后角的台阶在画面上正好相接', '右后侧的最后一级与后角的台阶在画面上紧挨着，整圈看不到缺口；两者之间露出背景、空隙或别的连接物不满足。', J, 'zoom', key='closed')
ev('3.2.3', '看上去后角的台阶又比它高一级，高差与其他相邻台阶一样', '在相接处，后角的台阶看上去只比右后侧最后一级高一小级，与其他相邻台阶一样，整圈像是可以一直往上走；相接处出现一大截落差，或后角的台阶看上去更低不满足。', J, 'zoom')
ev('3.4.3', '左角的竖棱约为右角竖棱的七成', '外墙左角的竖棱约为右角竖棱的七成；两边差不多高，或左角不到右角的一半不满足。', P)

req('SR-06', '台阶面与墙面的颜色', 'stairs.faces', 'element')
ev('3.3.1', '均匀的白色', '所有台阶面都是均匀的白色；灰色、其他颜色或带渐变不满足。', PJ)
ev('3.3.1', '没有描边', '台阶面没有描边；边缘有看得见的线框不满足。' + HAIR, J, 'zoom')
ev('3.3.2', '相邻的白色台阶面直接相连，连成一条边缘呈锯齿状的白色带', '左后侧和左前侧相邻的白色台阶面直接相连，之间看不到竖直面；台阶之间夹着灰色的竖直面不满足。因为台阶升高的方向相反造成的，由 SR-05.C1 判，不在本条重复扣分。' + HAIR, J, 'zoom', members=['左后侧', LF])
ev('3.3.3', '台阶之间能看到一条窄的竖直面', '右前侧和右后侧的台阶之间各能看到一条窄的竖直面；白色台阶面直接连成一片不满足。因为台阶升高的方向相反造成的，由 SR-05.C1 判，不在本条重复扣分。', J, 'zoom', members=[RF, '右后侧'])
ev('3.4.4+3.3.3+3.5.2', '左前侧为中灰色', '朝左前方的面都是中灰色；接近白色、深灰、接近黑色或有别的色彩不满足。只判这个朝向的面，不和朝右前方的面比。', PJ, 'zoom', members=['左前侧外墙', '右前侧台阶之间的窄面', '空洞里右后侧方柱的一面'])
ev('3.4.4+3.3.3+3.5.2', '右前侧为深灰色', '朝右前方的面都是深灰色；浅灰、中灰、与黑色背景分不清或有别的色彩不满足。只判这个朝向的面，不和朝左前方的面比。', PJ, 'zoom', members=['右前侧外墙', '右后侧台阶之间的窄面', '空洞里左后侧的内壁'])
ev('3.4.4+3.5.2', '每面墙都是均匀的纯色，没有渐变', '外墙和内壁每一面都是均匀的纯色；有渐变、阴影或纹理不满足。' + HAIR, PJ, 'zoom', members=['左前侧外墙', '右前侧外墙', '左后侧内壁', '右后侧内壁'])

req('SR-07', '楼梯中间的空洞', 'stairs.hollow', 'region')
ev('3.5.1+3.1.1', '被四侧台阶围住', '四侧台阶中间是一个向下凹的空洞；中间是实心的、被封成平面不满足。', J, 'zoom', key='hollow')
ev('3.5.2', '能看到左后侧的内壁', '往空洞里看，能看到左后侧的内壁，以及右后侧方柱朝左前方的一面；缺少内壁、台阶像薄片一样悬着不满足。被红球挡住的部分不计。', J, 'zoom', members=['左后侧的内壁', '右后侧方柱朝左前方的一面'])
ev('3.5.3', '看不到底，也看不到黑色背景', '默认视角下，空洞里只有灰色的内壁，看不到底面，也没有露出黑色背景；露出背景或底面不满足。', J, 'zoom')

req('SR-08', '楼梯在页面中的位置与大小', 'stairs.placement', 'relation')
ev('1.4', '最靠近观看者的那条竖棱正好在页面的水平正中', '楼梯最靠近观看者的竖棱（两面外墙相接处）在页面的水平正中附近；明显偏左或偏右不满足。', PJ, 'three', members=V3)
ev('1.4', '上下位置比正中略高一点', '楼梯在竖直方向上大致位于页面中部，正中或略偏上都可以；贴近页面顶部或底部不满足。', PJ)
ev('1.5', '楼梯宽约为页面宽度的四分之一', '1280×900 下，楼梯的宽度约为页面宽度的四分之一；超过五分之二或不到七分之一不满足。', P)
ev('1.5', '页面更宽时，楼梯大小不变', '页面从 1280×900 变到 1920×1080 时，楼梯大小不变；跟着放大不满足。', P, 'xwide')
ev('1.5', '整个画面随页面宽度等比缩小，不变形', '页面变窄到 375×667 时，整座楼梯等比缩小并完整显示；大小不变而被裁掉，或只压缩一个方向而变形不满足。', PJ, 'narrow')

# ================================================================ dynamic
req('DR-01', '转向箭头', 'arrow', 'interaction', 'dynamic')
ev('M1.1', '默认状态下看不到箭头', '指针不在楼梯上时，页面上没有箭头。', PJ, 'hover')
ev('M1.1+M1.2', '鼠标移到楼梯或红球上时，楼梯下方立即出现一个箭头', '指针移到楼梯或红球上时，页面上出现一个箭头；不出现，或同时出现两个不满足。', PJ, 'hover', members=['指针在楼梯上', '指针在红球上'], key='arrow')
ev('M1.1+M2.5', '移开后立即消失', '指针移开后箭头消失；一直留着不满足。箭头从来没有出现过的，不在本条重复扣分。', PJ, 'leave', members=['默认视角', '另一侧视角'])
ev('M1.1', '楼梯下方立即出现一个箭头；移开后立即消失', '箭头的出现和消失都是立即的，没有渐显渐隐或移动的过程。箭头从来没有出现过的，不在本条重复扣分。', P, 'hover_seq', members=['出现', '消失'])
ev('M1.2', '在最前面的竖棱正下方，页面的水平正中', '箭头在楼梯最前面的竖棱正下方，位于页面的水平正中；在楼梯的侧面、上方或明显偏向一边不满足。', PJ, 'hover')
ev('M1.2', '与楼梯之间留一条窄缝', '箭头紧靠在楼梯下方，中间留一条窄缝；与楼梯重叠，或离得很远（超过箭头自身的高度）不满足。', PJ, 'hover')
ev('M1.3', '宽度约为默认状态下楼梯宽度的三分之一多一点', '箭头宽度约为楼梯宽度的三分之一多一点；不到五分之一或超过六成不满足。', P, 'hover')
ev('M1.3', '高约为宽的三分之一', '箭头是扁长的，高约为宽的三分之一；高和宽差不多，或扁成一条线不满足。', P, 'hover')
ev('M1.3', '线条粗细约为箭头宽度的十二分之一', '箭头由较粗的线条画成，粗细约为箭头宽度的十二分之一；细如发丝，或粗到五分之一以上不满足。', PJ, 'hover_zoom')
ev('M1.4', '一条向下弯的弧线，两端翘起', '箭头的主体是一条向下弯的弧线，两端向上翘；是直线、向上拱或接近整圈的圆弧不满足。', J, 'hover_zoom')
ev('M1.4', '箭头尖在左端，指向左上方', '默认视角下，箭头尖在左端，指向左上方；在右端或两端都有不满足。', J, 'hover_zoom')
ev('M1.4', '箭头尖由两条短直线组成，不填充', '箭头尖由两条短直线组成，是开口的；是实心三角形不满足。', J, 'hover_zoom')
ev('M1.5', '均匀的灰色', '箭头是均匀的灰色；纯白、近黑、有色彩或带渐变不满足。', PJ, 'hover_zoom')
ev('M2.5', '箭头变成左右相反的样子，箭头尖在右端，指向右上方', '切换后指针仍在楼梯上时，箭头左右翻转，箭头尖在右端、指向右上方；方向没有变不满足。', PJ, 'click_stay', key='mirror')
ev('M2.5', '位置、大小和颜色不变', '翻转后的箭头与默认视角的箭头相比，位置、大小和颜色都不变。只比较两者是否一致，箭头本身的错误由前面各条判。', P, 'click_stay', members=['位置', '大小', '颜色'])

req('DR-02', '切换视角', 'view_switch', 'interaction', 'dynamic')
ev('M2.1+M2.2', '点击楼梯或红球', '点击楼梯或红球后，楼梯换成从另一侧看的样子；点击后没有变化不满足。转的方向由 C2 判。', PJ, 'click', members=['点击楼梯', '点击红球'], key='switch')
ev('M2.2', '相当于从上往下看时整座楼梯逆时针转了 90 度', '切换后，原来在左角的台阶到了最前面，原来在前角的台阶到了右边，相当于从上往下看逆时针转了 90 度；转的方向相反或角度明显不同不满足。', J, 'bz')
ev('M2.2+M2.4', '没有旋转过程', '切换和恢复都是立即的，看不到旋转的过程。点击后本就没有变化的，不在本条重复扣分。', P, 'click_seq', members=['切换', '恢复'])
ev('M2.3', '画面停在另一侧视角', '点击后把指针移开，画面仍停在另一侧视角；自动转回来不满足。', P, 'keep')
ev('M2.4', '再次点击楼梯或红球，立即回到默认视角，与最初的画面完全相同', '再次点击后回到默认视角，画面与最初相同；继续转到别的角度，或留下差别不满足。', P, 'back')

req('DR-03', '页面静止', 'page', 'interaction', 'dynamic')
ev('M4.1', '没有自动播放或循环的动画', '指针不动时，间隔 2 秒的截图相同：红球不滚动，传送带不移动，没有自动播放或循环的动画。', P, 'idle', members=['默认视角', '另一侧视角'])

req('DR-04', '切换前后保持不变的内容', 'view_b', 'relation', 'dynamic')
ev('M3.1', '俯视角度', '切换后俯视角度不变，台阶面的扁菱形与默认视角一样扁；变得更俯或更平不满足。只比较切换前后是否改变，默认视角里已有的错误不在本条重复扣分。', PJ, 'bz')
ev('M3.1', '每根方柱的大小和高低顺序', '切换后方柱和红球的大小都不变；跟着放大或缩小不满足。只比较切换前后是否改变，默认视角里已有的错误不在本条重复扣分。', PJ, 'b', members=['方柱', '红球'])
ev('M3.1', '台阶面的颜色、红球的大小和颜色都不变', '切换后背景、台阶面和红球的颜色都不变；有一处变了不满足。只比较切换前后是否改变，默认视角里已有的错误不在本条重复扣分。', PJ, 'b', members=['背景', '台阶面', '红球'])
ev('M3.2', '最前面的竖棱仍在页面的水平正中，底端位置不变', '切换后，楼梯最前面的竖棱及其底端与切换前在同一位置；整座楼梯跳到别处不满足。', P, 'b')

req('DR-05', '另一侧视角：楼梯、缺口与红球', 'view_b.stairs', 'element', 'dynamic')
ev('M3.3.1+M3.1', '左前侧六级，右前侧六级', '切换后仍是同一座楼梯：左前侧、右前侧的级数，与默认视角里左后侧、左前侧的级数分别一致；级数变了，或换成另一座楼梯不满足。默认视角级数本身的错误由 SR-04 判。', PJ, 'bz', members=[LF, RF])
ev('M3.3.2', '最低的一级在左角', '最低的一级在左角，沿左前侧、右前侧、右后侧逐级升高到最后一级；各级等高、有升有降或方向相反不满足。按立体的高度判，不按画面上的上下位置判。默认视角里已经判过的高低错误，不在本条重复扣分。', PJ, 'bz')
ev('M3.3.1', '最后一级从右后侧的末端向左前方拐出，紧挨着它前面的一级', '最高的一级从右后侧的末端向左前方拐出，紧挨着它前面的一级；没有拐出、接着往后直走，或与前一级脱开不满足。', J, 'bz')
ev('M3.3.5', '左后侧没有方柱，最低一级和最高一级并不相连', '左后侧没有方柱，能看到最低一级和最高一级之间的缺口，楼梯没有闭合；左后侧也围着台阶、看不到缺口不满足。', J, 'bz', key='gap')
ev('M3.3.4', '都从台阶面向下延伸', '最高的一级是实心的方柱，能看到朝左前方和朝右前方的两面，都从台阶面向下延伸；只是一块悬空的薄板不满足。', J, 'bz', members=['朝左前方的面', '朝右前方的面'])
ev('M3.3.4', '下部被右前侧的台阶挡住', '右前侧的台阶在前，挡住最高一级的下部；最高一级盖在前面的台阶上不满足。', J, 'bz')
ev('M3.5', '能看到黑色背景', '传送带下方、各级台阶之间是空的，能看到黑色背景；被底板、墙面或别的颜色填满不满足。', PJ, 'bz')
ev('M3.6', '仍停在同一级台阶上', '红球还在原来那一级台阶的中央（右前侧，从前角数起第四级）；留在屏幕原处、换到别的一级、悬空或陷进台阶不满足。默认视角就停错台阶的，只看它是否仍在同一级。', J, 'bz')
ev('M3.6', '挡住所在台阶面的后半部分，后面主要是最高一级的深灰色面', '红球画在它身后的东西前面，挡住所在台阶面的后半部分和最高一级深灰色面的一部分；被它们盖住不满足。', J, 'bz')
ev('M3.1+M3.3.3+M3.3.4', '朝左前方的面仍为中灰色，朝右前方的面仍为深灰色', '切换后，两种灰不跟着楼梯转：朝左前方的面仍是两种灰里较亮的，朝右前方的面仍是较暗的；两种灰对调了不满足。灰色本身准不准由 SR-06 判，不在本条重复扣分。', PJ, 'bz', members=['朝左前方的面', '朝右前方的面'])

req('DR-06', '另一侧视角：传送带', 'belt', 'element', 'dynamic')
ev('M3.4.1', '一条，架在缺口上，连接最高一级和最低一级', '缺口上架着一条带子，连接最高一级和最低一级；没有、不止一条，或用台阶代替不满足。', PJ, 'bz', key='belt')
ev('M3.4.1', '上端接在最高一级台阶面的左下边，下端接在最低一级台阶面的右上边', '传送带的上端紧接最高一级台阶面的左下边，下端紧接最低一级台阶面的右上边；与台阶脱开、伸过台阶面，或接在别的地方不满足。下端被前面的台阶挡住一角不影响本条。', J, 'bz', members=['上端', '下端'])
ev('M3.4.1', '默认视角下看不到它', '默认视角下看不到传送带。确认根本没有传送带的，或已因默认视角露出缺口判 SR-05.C4 不满足的，不在本条重复扣分。', J, 'zoom')
ev('M3.4.2', '平直的长条', '传送带是平直的长条；弯曲、下垂或呈阶梯状不满足。', J, 'bz')
ev('M3.4.2', '与台阶面同宽', '传送带与台阶面同宽，两端的边与所接的台阶面边一样长；明显更窄或更宽不满足。', PJ, 'bz')
ev('M3.4.2', '没有厚度', '传送带没有厚度，看不到侧边；是一块厚板或长方体不满足。', J, 'bz')
ev('M3.4.3', '深灰色，亮度介于中灰色墙面和深灰色墙面之间', '传送带是深灰色，比中灰色墙面暗、比深灰色墙面略亮；有别的色彩、接近白色或接近黑色不满足。只是与其中一面墙颜色相近的不因此判不满足。', PJ, 'bz')
ev('M3.4.4', '三条中灰色细横线', '传送带上有三条横贯的细横线；没有横线或数量不同不满足。', PJ, 'bz', key='lines')
ev('M3.4.4', '等距排列', '横线沿传送带等距排列；挤在一端或疏密不均不满足。', PJ, 'bz')
ev('M3.4.4', '比传送带亮', '横线是中灰色；接近白色、接近黑色或有别的色彩不满足。只判横线自己的颜色，不和传送带比。横线两侧的暗影由 C12 判。', PJ, 'bz')
ev('M3.4.4', '与传送带两端的边平行', '横线与传送带两端的边平行，在画面上从左上斜向右下；与传送带的长边垂直成直角，或沿长边方向不满足。', J, 'bz')
ev('M3.4.4', '每条横线两侧各有一道很窄的暗影，由黑灰色渐变到传送带的颜色', '每条横线两侧各有一道窄的暗影，由深到浅过渡到传送带的颜色；没有暗影，或是硬边的黑线不满足。', J, 'bz', members=['三条横线的两侧', '传送带下端与最低一级相接处'])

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
for r in R:
    for e in r['mandatory_evidence']:
        paras, quote, basis = FS[f"{r['id']}.{e['id']}"]
        paras, parts = paras.split('+'), quote.split('；；')
        assert all(any(q in PARA[x] for x in paras) for q in parts), (r['id'], e['id'])
        e['source_refs'] = paras
        e['source_quote'] = '；'.join(parts)
        e['source_fields'] = sorted({MC if x.startswith('M') else FR for x in paras})
        e['source_basis'] = '推断：' + basis if basis else '明确写出'
    r['source_fields'] = sorted({f for e in r['mandatory_evidence'] for f in e['source_fields']})


def ids(rid, *skip):
    return [k for k in EV if k.startswith(rid + '.') and k not in skip]


def pre(k, blocked, when):
    return {'prerequisite': k, 'blocked': blocked, 'when': when}


def after(*keys):
    return [KEYS[k] for k in keys]


BVIEW = ids('DR-04') + ids('DR-05') + ids('DR-06', 'DR-06.C3')
prerequisites = [
    pre(KEYS['stairs'], ids('SR-08') + ids('SR-02') + ['SR-03.C2', 'SR-03.C3', 'SR-03.C4', 'SR-03.C9']
        + ids('SR-04', KEYS['stairs']) + ids('SR-05') + ids('SR-06') + ids('SR-07') + ids('DR-01') + ids('DR-02') + BVIEW, '确认没有立体的环形楼梯；只阻断确实无法观察的条件，形状不对但仍能看的照常判'),
    pre(KEYS['ball'], ids('SR-03', KEYS['ball']) + ['DR-05.C8', 'DR-05.C9'], '确认没有红球'),
    pre(KEYS['walls'], ['SR-04.C5', 'SR-04.C8', 'SR-05.C6'], '确认没有外墙；颜色条件只阻断外墙这一个成员'),
    pre(KEYS['hollow'], ['SR-07.C2', 'SR-07.C3'], '确认中间是实心的'),
    pre(KEYS['arrow'], [f'DR-01.C{i}' for i in range(5, 16)], '确认悬停时不出现箭头；切换后才有箭头的，DR-01.C14 照常判'),
    pre(KEYS['switch'], ['DR-02.C2', 'DR-02.C4', 'DR-02.C5', 'DR-01.C14', 'DR-01.C15'] + BVIEW, '确认点击后楼梯没有换视角'),
    pre(KEYS['belt'], ids('DR-06', KEYS['belt'], 'DR-06.C3'), '确认没有传送带'),
    pre(KEYS['lines'], ['DR-06.C9', 'DR-06.C10', 'DR-06.C11', 'DR-06.C12'], '确认传送带上没有横线；只是数量不同时照常判'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user, 2026-12-27
    {'id': 'M1', 'name': '背景', 'cap': 0.5, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '视角与切换（两种视角）', 'cap': 2.0, 'requirements': ['SR-02', 'DR-02', 'DR-03', 'DR-04']},
    {'id': 'M3', 'name': '楼梯（两种视角）、箭头和红球', 'cap': 7.5,
     'requirements': ['SR-08', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'DR-05', 'DR-06', 'DR-01', 'SR-03']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-261',
    'tier': 'T3',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '冻结，并开始评测，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时没有任何模型输出。GT 自检发现规则有错时可以改并记录（用户 2026-12-27），生成模型输出之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input_after_consistency_review',
                     'note': '用户 2026-12-27 通过第一步（“通过，开始第二步”）。条件最初由 input_full.json 推出（各条 input_full_refs）；第四步一致性检查（用户 2026-12-27：“按清单改”）后，来源改为最终 input.json 的段落（F=功能，M=动效），推断的写明依据（source_basis）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': '每条条件来自最终 input.json：明确写出，或由保留的句子推断（source_basis 写明依据）；没有另加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 只用于第四步核对和评测前的自检，不作要求来源。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 900}, 'xwide': {'width': 1920, 'height': 1080}, 'narrow': {'width': 375, 'height': 667},
                      'note': '1920×1080 只用于大小不变、居中和不滚动；375×667 只用于等比缩小、居中和不滚动（input 说不足 480 才缩小，所以不用 500×800）；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '楼梯约占页面宽度的四分之一，台阶、红球、传送带横纹和箭头给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '相邻方柱的共面外墙之间可能有极细的拼接线，球的边缘可能有轻微锯齿（都是浏览器渲染立体面造成的），不作要求，也不因此判不满足；相关条件的正文里已写明。',
    },
    'measure_policy': {
        'left_right': '楼梯没有正反面，左右、前后一律按画面方向：离观看者近的为前，远的为后。切换视角后重新按画面方向说。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'three_d': '用立体变换、画布或图形绘制都可以，只看画面；两个视角分别画成两张图也可以。',
        'pointer': '悬停和点击只在楼梯外墙和红球上操作，不在楼梯周围的黑色空白处操作；空白处是否响应不作要求。',
        'members': '同一要求作用在楼梯的多侧、多个面、两个视角或多个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-27 定：“模块改成：背景0.5分，视角与切换（两种视角）2分，楼梯（2种）、箭头和红球7.5分”。',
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
            '默认视角的错误带到另一侧': '级数、方柱大小、颜色等在默认视角里已经错的，只在默认视角的条件里扣；另一侧的条件只看切换前后是否一致。',
            '面的颜色': '默认视角由 SR-06.C5、C6 按朝向合判外墙、窄面和内壁；另一侧由 DR-05.C10 判两种灰有没有跟着楼梯转。',
            '楼梯闭合与缺口': '默认视角看上去闭合由 SR-05.C4、C5 判；另一侧露出缺口由 DR-05.C4 判。两者是不同状态下的不同要求。',
            '传送带缺失': '只由 DR-06.C1 和依赖规则处理；DR-06.C3（默认视角看不到）不再重复扣分。',
            '箭头不出现': '由 DR-01.C2 和依赖规则处理；移开后消失、立即出现不再重复扣分。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of the final input.json paragraphs', 'step-4 consistency review against GT renders (user: 按清单改)', 'every input_full item is referenced by at least one condition',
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
    for r in sorted((r for r in R if r['id'] in m['requirements']), key=lambda r: m['requirements'].index(r['id'])):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input 段落 | 来源 | 判定内容 | 方式 |\n|---|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['source_refs'])} | {('推断：' if e['source_basis'] != '明确写出' else '') + e['source_quote'] + ('（' + e['source_basis'][3:] + '）' if e['source_basis'] != '明确写出' else '')} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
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
