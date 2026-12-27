"""Build eval_rules.json and the listing part of review.md for case-263.
Conditions were derived from input_full.json (input_full_refs); since step 4 source_refs and source_quote point to the final
input.json, taken from final_sources.py.
Run from the repo root: python cases/case-263-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re, sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, MC = 'functional_requirements', 'motion_constraints'
HEADERS = {'1.9'}  # section titles without a fact of their own (none here: titles carry no item number with two levels)
ITEMS = {}
for f, tag in ((FR, ''), (MC, 'M')):
    for line in inp[f].splitlines():
        m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
        if m and not (f == FR and m[1] in HEADERS):
            ITEMS[tag + m[1]] = (f, m[2])
# items that carry no condition of their own, with the reason (listed in review.md)
NOT_SEPARATE = {
    '1.1 页面的组成、1.6 大楼的组成与左右对称': '由各部分自己的条件带来，在来源里一并注明',
    '1.9 “左右都指页面方向”': '写法说明，不是画面要求',
    '1.5 “不到页面高度的一半”': '由大楼宽度（SR-14）和高宽比（SR-14）带来',
    '3.7 树具体挡住哪几根柱子和窗户': '由树的位置（SR-03）、高度（SR-03）和“树在前面”（SR-03）带来',
    '4.1 “左右两个下角被塔楼挡住”': '由“塔楼在主楼前面”（SR-07）带来',
    '4.6 “挡住一段白色檐口”': '与“上半截伸到屋顶里”是同一件事，合在 SR-05 一条里',
    '7.2 “盖住主楼屋顶的中段”': '由门廊在主楼前面（SR-10）和山墙的位置（SR-10）带来',
    '8.2 “左起第一、第二根柱子之间的墙面几乎全部在这片阴影里”、8.4 亮着的部分': '由两片阴影的边缘位置（SR-13）带来',
}

W = '宽屏 1280×900'
VP = {
    'wide': (f'{W} 默认状态，指针停在页面空白处。', 'default', ['wide']),
    'zoom': (f'{W} 默认状态；给 Judge 附对应部位的 3 倍放大截图（device_scale_factor 3）。', 'default', ['wide']),
    'three': (f'{W}、1920×1080 与窄屏 500×800 的默认状态，对比位置和比例；滚动用真实的鼠标滚轮和键盘（End、方向键）试，不用脚本滚动。', 'default', ['wide', 'xwide', 'narrow']),
    'idle': (f'{W}；页面加载后指针停在空白处，间隔 2 秒连续截图。', 'idle', ['wide']),
    'poke': (f'{W}；指针依次悬停在大楼、大门、窗、时钟和两棵树上，再各点击一次，每次采证后移回空白处，与默认状态对比。', 'hover_click', ['wide']),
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



# ================================================================ page background, ground, trees
req('SR-01', '页面背景：天空、多余内容、滚动', 'page', 'region')
ev('1.3', '天空为均匀的浅蓝绿色，铺满整页', '天空为浅蓝绿色，铺满地面以上的整个页面；深蓝、白色、灰色或其他色系不满足。', PJ)
ev('1.3', '没有渐变', '天空是均匀的一种颜色，没有渐变、纹理。', PJ)
ev('1.1', '没有文字、按钮、云朵和人物', '画面上没有明显多余的内容，如标题、说明文字、按钮、云朵、太阳、人物或车辆。楼身上多出的小装饰不影响本条。', PJ)
ev('1.8', '不出现滚动条', '三个视口下都没有滚动条，也不能滚动。', P, 'three', members=['1280×900', '1920×1080', '500×800'])

req('SR-02', '地面：草地、马路和小路', 'ground', 'region')
ev('2.1+1.1', '一条很窄的横条，横贯整个页面宽度', '页面下方有一条很窄的草地，横贯整个页面宽度；没有草地、只在楼前一小段，或明显是一大片草地不满足。', PJ, key='grass')
ev('2.1', '黄绿色', '草地为黄绿色；深绿、棕色或其他色系不满足。', PJ)
ev('2.2+1.1', '紧接在草地下面，横贯整个页面宽度，一直到页面底边', '草地下面紧接着一条马路，横贯整个页面宽度，一直铺到页面底边；没有马路、两者之间有空隙，或底边露出别的颜色不满足。', PJ, key='road')
ev('2.2', '深灰色', '马路为深灰色；纯黑、浅灰或其他色系不满足。', PJ)
ev('2.2', '高度约为草地的一倍半', '马路比草地高，约为草地的一倍半；比草地还窄，或超过草地的三倍不满足。', P)
ev('2.2', '没有车道线', '马路上没有画车道线、斑马线这类路面标线。', J)
ev('2.3', '在大门正下方竖着穿过草地，把大门和马路连起来', '大门正下方有一条小路竖着穿过草地，把大门和马路连起来；没有小路、位置不在门下，或没有接到马路不满足。', PJ, 'zoom', key='path')
ev('2.3', '宽度与大门差不多', '小路的宽度与大门差不多；明显比大门窄得多或宽得多不满足。', P, 'zoom')
ev('2.3', '颜色与马路相同，和马路连成一片', '小路与马路颜色相同，连成一片，中间看不到分界。', PJ, 'zoom')

req('SR-03', '楼前的两棵树', 'trees', 'element')
ev('3.1+1.1', '两棵', '楼前有两棵树；没有树或数量不是两棵不满足。', PJ, key='trees')
ev('3.1', '左边一棵在左起第一、第二根柱子之间', '左边的树在大门左侧，位于左起第一、第二根柱子之间；离开门廊或挡在大门前不满足。', PJ)
ev('3.1', '右边一棵在最右边那根柱子前面略偏右', '右边的树在大门右侧，位于最右边那根柱子前面略偏右，离大门比左边那棵远；与左边那棵左右对称，或离开柱子很远不满足。', PJ)
ev('3.1', '大小相同', '两棵树大小相同；明显一大一小不满足。', P)
ev('3.2', '高度接近主楼墙面高度的一半', '树高接近主楼墙面高度的一半，树顶大约与一、二层之间的楼层线齐平；明显矮得多或高得多不满足。', PJ, members=['左边的树', '右边的树'])
ev('3.3', '深棕色的细短竖条，位于树冠正下方', '树冠正下方有一根细短的树干；没有树干，或粗得像柱子不满足。', PJ, 'zoom', members=['左边的树', '右边的树'], key='trunk')
ev('3.3', '深棕色', '树干为深棕色；绿色、黑色、浅黄色不满足。', PJ, 'zoom', members=['左边的树', '右边的树'], key='trunk_c')
ev('3.3', '底端落在草地中间', '树干的底端落在草地上；悬空、只到墙脚，或伸到马路里不满足。', PJ, 'zoom', members=['左边的树', '右边的树'], key='trunk_b')
ev('3.4', '由三个一样大的圆互相叠压成“品”字形，上面一个，下面左右各一个', '树冠由三个圆叠成“品”字形，上面一个，下面左右各一个；是单个圆、三角形，或圆的数量、位置不同不满足。', J, 'zoom', members=['左边的树', '右边的树'], key='crown')
ev('3.4', '三个一样大的圆', '同一树冠的三个圆大小相同，都是正圆；明显大小不一或压扁不满足。', PJ, 'zoom', members=['左边的树', '右边的树'], key='crown_eq')
ev('3.4', '右下的圆在最前面，盖住左下圆的一部分', '右下的圆在左下的圆前面，盖住它的一部分；左下的圆在前，或两个圆不相叠不满足。', J, 'zoom', members=['左边的树', '右边的树'], key='crown_front')
ev('3.4', '上面的圆在最后面', '上面的圆在最后面，下半部分被下面两个圆盖住；上面的圆压在下面的圆上不满足。', J, 'zoom', members=['左边的树', '右边的树'], key='crown_back')
ev('3.5', '上面的圆是鲜绿色', '左边树上面的圆是鲜绿色，是这棵树最亮的一个；墨绿或黄绿不满足。', PJ, 'zoom', key='lt')
ev('3.5+3.6', '左下的圆是很深的墨绿色', '左边树左下的圆、右边树上面的圆都是很深的墨绿色，是各自那棵树最深的一个。', PJ, 'zoom', members=['左边树左下的圆', '右边树上面的圆'], key='dk')
ev('3.5', '右下的圆是中等的深绿色', '左边树右下的圆是中等的深绿色，深浅在另外两个圆之间。', PJ, 'zoom', key='lr')
ev('3.6', '左下的圆是偏蓝的深绿色', '右边树左下的圆是偏蓝的深绿色；与左边树同色的正绿，或黄绿不满足。', PJ, 'zoom', key='rl')
ev('3.6', '右下的圆是浅绿色', '右边树右下的圆是浅绿色，是这棵树最浅的一个。', PJ, 'zoom', key='rr')
ev('3.7', '树在柱子、墙和草地的前面', '树画在柱子、墙和草地的前面，挡住后面的柱子和窗户；被柱子或墙盖住不满足。', J, 'zoom', members=['左边的树', '右边的树'], key='tree_front')

# ================================================================ main building and end towers
req('SR-04', '主楼的屋顶与烟囱', 'main.roof', 'element')
ev('4.1+1.1', '一整片横向的梯形，上边比下边短，两端是斜边', '主楼有一整片横向的梯形屋顶，上边水平，两端是斜边；没有屋顶、三角形屋顶，或两端是竖直的不满足。', PJ, key='roof')
ev('4.2', '高度约为主楼墙面高度的四分之一', '屋顶高度约为主楼墙面高度的四分之一；只剩一条窄边，或高到墙面的一半不满足。', P)
ev('4.2', '深灰色', '主楼屋顶为深灰色；红色、棕色、浅灰或其他色系不满足。', PJ)
ev('4.2', '没有瓦片纹理', '屋顶是一整块纯色，没有瓦片、条纹。', J)
ev('4.3', '四个，大小和样式相同', '屋顶上有四个烟囱；没有烟囱或数量不是四个不满足。', PJ, key='chimney')
ev('4.3', '大小和样式相同', '四个烟囱的大小和样式相同。', PJ, 'zoom', key='ch_same')
ev('4.3', '立在屋顶的上边沿', '烟囱立在屋顶的上边沿，伸到天空里；悬空，或整个画在屋顶中间不满足。', J, 'zoom', members=['四个烟囱'], key='ch_on')
ev('4.3', '靠中间的两个在小塔两侧', '靠中间的两个烟囱分别在小塔的左右两侧，不被它挡住。', PJ, members=['左侧', '右侧'], key='ch_in')
ev('4.3', '靠外的两个在老虎窗正上方', '靠外的两个烟囱在两个老虎窗的正上方；明显错开不满足。', PJ, members=['左侧', '右侧'], key='ch_out')
ev('4.3', '顶端是略宽的浅灰色窄条', '烟囱顶端有一条比主体略宽的窄条，颜色比主体浅；没有这一条，或与主体同宽、同色不满足。', PJ, 'zoom', members=['四个烟囱'], key='ch_cap')
ev('4.3', '中间是中灰色的方块', '烟囱主体是中灰色的方块，比屋顶浅；与屋顶同色、红砖色不满足。', PJ, 'zoom', members=['四个烟囱'], key='ch_body')
ev('4.3', '底部是略宽的窄条，颜色与屋顶相同', '烟囱底部有一条比主体略宽的窄条，颜色与屋顶相同。', PJ, 'zoom', members=['四个烟囱'], key='ch_foot')

req('SR-05', '主楼的檐口、墙面与老虎窗', 'main.wall', 'element')
ev('4.4', '屋顶与墙面之间的一条横条，横贯主楼', '屋顶与墙面之间有一条白色的横条，横贯主楼（被老虎窗和门廊挡住的部分除外）；没有这条，或只有一小段不满足。', PJ, 'zoom', key='cornice')
ev('4.4', '上半部分为纯白，下半部分较淡，透出墙面的橙色', '白色檐口分上下两截：上面纯白，下面较淡、透出墙面的橙色；整条同色不满足。', PJ, 'zoom', key='cornice2')
ev('4.5+1.6', '橙黄色', '主楼墙面为橙黄色；红砖色、米白、棕色或其他色系不满足。只看没有阴影的部分。', PJ)
ev('4.5+1.1', '由两条深橙色的水平楼层线分成三层', '墙面被两条水平的楼层线分成三层；没有楼层线，或层数不是三层不满足。', PJ, key='bands')
ev('4.5', '两条深橙色的水平楼层线', '楼层线为深橙色，比墙面深一点；白色、黑色，或与墙面同色看不出来不满足。', PJ, 'zoom', key='band_c')
ev('4.5', '最上面一层较矮，约为下面每层的一半，下面两层基本一样高', '最上面一层明显比下面两层矮，下面两层基本一样高；三层一样高，或上高下矮不满足。', PJ, key='floors')
ev('4.6', '左边的在左侧塔楼与左起第一根柱子之间的正中，右边的在第四根柱子与右侧塔楼之间的正中', '主楼有两个老虎窗，左边一个在左侧塔楼与门廊之间的正中，右边一个在门廊与右侧塔楼之间的正中；没有老虎窗、数量不是两个，或位置明显偏向一边不满足。', PJ, members=['左边的老虎窗', '右边的老虎窗'], key='dormer')
ev('4.6', '下半截在三层墙面上，上半截伸到屋顶里，挡住一段白色檐口', '老虎窗下半截在三层墙面上，上半截伸到屋顶里，把白色檐口断开；整个立在屋顶上、整个在墙面上，或被檐口横穿过去不满足。', J, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='dormer_pos')
ev('4.7', '正面与墙面同为橙黄色', '老虎窗的正面（含尖顶里的三角形）与墙面同为橙黄色。', PJ, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='dormer_c')
ev('4.7', '上端是三角形的尖顶', '老虎窗上端是三角形的尖顶；平顶或圆顶不满足。', J, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='dormer_top')
ev('4.7', '尖顶的两条斜边外面包着一层窄窄的中灰色屋檐', '尖顶的两条斜边外面包着一层窄窄的灰色屋檐，比主楼屋顶浅；没有屋檐，或整个尖顶都是灰色不满足。', PJ, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='dormer_eave')
ev('4.7', '屋檐比正面略宽', '老虎窗屋檐的两端略伸出正面的左右两边；与正面齐平不满足。', PJ, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='dormer_eave_w')

req('SR-06', '主楼的长窗与小窗，以及各类窗共同的颜色和样式', 'windows', 'element')
ev('4.9', '一层和二层各有八扇', '主楼的一层和二层各有八扇长窗；数量明显不对不满足。一层被树完全挡住的那扇看不到，不因此判不满足。拱窗、大门和塔楼的窗不计入。', PJ, members=['一层', '二层'], key='tall')
ev('4.7+4.9', '正面中间有一扇长窗', '每个老虎窗正面的中间有一扇长窗。', PJ, 'zoom', members=['左边的老虎窗', '右边的老虎窗'], key='tall_d')
ev('4.9', '大小都相同', '所有长窗大小相同，包括老虎窗里的两扇；有的明显大或小不满足。', P, 'zoom', key='tall_eq')
ev('4.9', '左侧塔楼与第一根柱子之间三扇，左起第一、第二根柱子之间一扇，第三、第四根柱子之间一扇，第四根柱子与右侧塔楼之间三扇', '每层的长窗按“三、一、一、三”分布：门廊外左右各三扇，门廊里左右两个外侧柱间各一扇；分布明显不同，或长窗被柱子挡住大半不满足。', PJ, members=['一层', '二层'], key='tall_dist')
ev('4.9', '上下两层的窗户对齐', '一层和二层的长窗上下对齐；错开不满足。', P, key='tall_align')
ev('4.9', '三扇一组的，中间那扇与上方的老虎窗对齐', '三扇一组的长窗，中间那扇与上方的老虎窗对齐；明显错开不满足。', P, members=['左侧一组', '右侧一组'], key='tall_dalign')
ev('4.8', '竖长方形，高约为宽的两倍', '长窗是竖长方形，高约为宽的两倍；接近正方形、横长，或细长到三倍以上不满足。', P, 'zoom', members=['所有长窗'], key='tall_shape')
ev('4.8+5.7+7.11', '奶白色的粗窗框', '长窗、塔楼大窗和拱窗都有奶白色的窗框（在阴影里会偏灰米色）；没有窗框、细成一条线，或是深色窗框不满足。', PJ, 'zoom', members=['主楼长窗', '塔楼大窗', '拱窗'], key='tall_frame')
ev('4.8+5.7+7.11', '深灰色玻璃', '长窗、塔楼大窗和拱窗的玻璃都是深灰色；蓝色、浅色不满足。', PJ, 'zoom', members=['主楼长窗', '塔楼大窗', '拱窗'], key='tall_glass')
ev('4.8', '中间一竖一横两根窗棂把玻璃分成四格', '长窗的玻璃被一竖一横两根窗棂分成四格；没有窗棂或格数不同不满足。', J, 'zoom', members=['所有长窗'], key='tall_cross')
ev('4.11', '六扇，都在三层，排成一行', '主楼三层有六扇小窗，排成一行；没有小窗、数量不对，或不在三层不满足。塔楼和小塔上的小窗不计入。', PJ, 'zoom', key='small')
ev('4.11', '每个老虎窗的左右两侧各一扇；左起第一、第二根柱子之间一扇，第三、第四根柱子之间一扇', '小窗的分布：每个老虎窗左右两侧各一扇，门廊里左右两个外侧柱间各一扇；分布明显不同不满足。', PJ, 'zoom', members=['左边老虎窗两侧', '右边老虎窗两侧', '门廊里两扇'], key='small_dist')
ev('4.10+5.5+6.5', '竖长方形，很小，高度不到长窗的一半', '小窗是很小的竖长方形，高度不到长窗的一半；与长窗差不多大，或是圆形、横长不满足。', PJ, 'zoom', members=['主楼三层的六扇', '塔楼屋顶上的两扇', '小塔上的一扇'], key='small_shape')
ev('4.10+5.5+6.5', '奶黄色的细窗框', '小窗有奶黄色的细窗框；没有窗框，或是深色窗框不满足。', PJ, 'zoom', members=['主楼三层的六扇', '塔楼屋顶上的两扇', '小塔上的一扇'], key='small_frame')
ev('4.10+5.5+6.5', '深灰褐色玻璃', '小窗的玻璃是深灰褐色；蓝色、浅色不满足。塔楼屋顶上的偏灰、墙上的偏褐都可以。', PJ, 'zoom', members=['主楼三层的六扇', '塔楼屋顶上的两扇', '小塔上的一扇'], key='small_glass')
ev('4.10+5.5+6.5', '十字窗棂分成四格', '小窗被十字窗棂分成四格；没有窗棂或格数不同不满足。', J, 'zoom', members=['主楼三层的六扇', '塔楼屋顶上的两扇', '小塔上的一扇'], key='small_cross')

req('SR-07', '两端塔楼的墙面与屋顶', 'towers', 'element')
ev('5.1+1.6', '两座，样式完全相同，立在主楼的左右两端', '主楼左右两端各有一座塔楼；没有塔楼，或只有一座不满足。', PJ, key='towers')
ev('5.1', '样式完全相同', '两座塔楼的大小和样式相同，左右对称。', PJ, key='tw_same')
ev('5.1', '挡在主楼前面', '塔楼在主楼前面，挡住主楼屋顶的两个下角；屋顶的角画在塔楼上面，或塔楼与主楼之间有空隙不满足。', J, 'zoom', members=['左塔楼', '右塔楼'], key='tw_front')
ev('5.2', '每座的宽度约为整座大楼宽度的八分之一', '每座塔楼的宽度约为整座大楼宽度的八分之一；不到十六分之一或超过五分之一不满足。', P, members=['左塔楼', '右塔楼'], key='tw_w')
ev('5.2', '比主楼墙面略高', '塔楼的墙面比主楼墙面略高；一样高、更矮，或高出一大截不满足。', P, members=['左塔楼', '右塔楼'], key='tw_h')
ev('5.3', '比主楼墙面浅一点的橙黄色', '塔楼墙面为橙黄色，比主楼墙面浅一点，看得出分界；与主楼完全同色或更深不满足。', PJ, 'zoom', members=['左塔楼', '右塔楼'], key='tw_c')
ev('5.3', '墙面最顶端有一条深橙色横条', '塔楼墙面最顶端、屋顶下面有一条深橙色横条。', PJ, 'zoom', members=['左塔楼', '右塔楼'], key='tw_top')
ev('5.3', '下面还有两条同色的楼层线把墙面分成三层', '塔楼墙面被两条深橙色楼层线分成三层；没有楼层线或层数不同不满足。', PJ, members=['左塔楼', '右塔楼'], key='tw_band')
ev('5.3', '与主楼的两条楼层线高度基本一致', '塔楼的楼层线与主楼的楼层线高度基本一致，能接上；明显错开不满足。', P, members=['左塔楼', '右塔楼'], key='tw_band_al')
ev('5.4', '三角形尖顶', '塔楼顶上是三角形的尖顶；平顶、圆顶或没有屋顶不满足。', J, members=['左塔楼', '右塔楼'], key='tw_roof')
ev('5.4', '中灰色的三角形尖顶，比主楼屋顶的颜色浅', '塔楼屋顶为中灰色，比主楼屋顶浅；与主楼屋顶同色或更深不满足。', PJ, 'zoom', members=['左塔楼', '右塔楼'], key='tw_roof_c')
ev('5.4', '底边比塔身略宽', '塔楼屋顶的底边比塔身略宽，两边稍微伸出；与塔身同宽、更窄，或伸出很多不满足。', PJ, 'zoom', members=['左塔楼', '右塔楼'], key='tw_roof_w')
ev('5.4', '顶端竖着一根同色的细小尖刺', '塔楼屋顶的顶端竖着一根与屋顶同色的细小尖刺；没有，或做成旗子、圆球不满足。', J, 'zoom', members=['左塔楼', '右塔楼'], key='tw_spike')
ev('5.4', '尖顶的顶点高过主楼屋顶', '塔楼尖顶的顶点高过主楼屋顶的上边；更低不满足。', P, members=['左塔楼', '右塔楼'], key='tw_apex')
ev('5.5', '一扇，在三角形的正中', '塔楼屋顶的三角形中间有一扇小窗；没有不满足。', PJ, 'zoom', members=['左塔楼', '右塔楼'], key='tw_small')

req('SR-08', '两端塔楼的大窗', 'towers.windows', 'element')
ev('5.6', '每座三扇，每层一扇', '每座塔楼有三扇大窗，每层一扇；数量不对不满足。', PJ, members=['左塔楼', '右塔楼'], key='big')
ev('5.6', '左右居中，上下对齐', '塔楼的大窗在塔身里左右居中，上下对齐。', P, members=['左塔楼', '右塔楼'], key='big_al')
ev('5.7', '接近正方形', '大窗接近正方形；明显竖长或横长不满足。', P, 'zoom', members=['六扇大窗'], key='big_sq')
ev('5.7', '宽度略多于塔楼宽度的一半', '大窗的宽度略多于塔楼宽度的一半；明显窄得多，或几乎占满塔身不满足。', P, 'zoom', members=['六扇大窗'], key='big_w')
ev('5.7', '共十六小格', '大窗被分成四行四列，共十六小格；只有四格，或格数明显不同不满足。', PJ, 'zoom', members=['六扇大窗'], key='big_grid')
ev('5.7', '粗的十字窗棂分成四大格，每一大格又被细的十字窗棂分成四小格', '大窗的窗棂有粗细两级：正中的十字粗，四个大格里的十字细；全部一样粗不满足。', J, 'zoom', members=['六扇大窗'], key='big_two')
ev('5.8', '窗框左右两侧的外边各有一列奶白色的小圆点', '大窗窗框左右两侧的外边各有一列奶白色的小圆点；没有圆点，或只有一侧不满足。', J, 'zoom', members=['六扇大窗'], key='dots')
ev('5.8', '从上到下均匀排列约六个', '每列小圆点均匀排列，约六个；少于四个或多于九个，或疏密不均不满足。', PJ, 'zoom', members=['六扇大窗'], key='dots_n')
ev('5.8', '紧贴窗框', '小圆点紧贴窗框，像窗框的花边；与窗框分开一段距离不满足。', J, 'zoom', members=['六扇大窗'], key='dots_t')
ev('5.8', '窗框上下两边没有', '窗框的上下两边没有小圆点。', J, 'zoom', members=['六扇大窗'], key='dots_tb')

# ================================================================ centre tower and portico
req('SR-09', '屋顶中央的小塔与旗子', 'center_tower', 'element')
ev('6.1+1.6', '在大楼正中', '大楼正中的屋顶上立着一座小塔；没有小塔，或明显偏离正中不满足。', PJ, key='ct')
ev('6.1', '立在门廊三角形山墙的后面，下部被山墙挡住', '小塔在山墙后面，下部被山墙的斜边挡住；画在山墙前面，或与山墙之间有空隙不满足。', J, 'zoom', key='ct_back')
ev('6.1', '它是整座楼最高的部分', '小塔是整座楼最高的部分，塔顶高过两端塔楼；更低不满足。', P, key='ct_high')
ev('6.2', '浅黄色，比主楼墙面浅', '小塔的塔身为浅黄色，比主楼墙面浅；与主楼同色或更深不满足。', PJ, 'zoom', key='ct_c')
ev('6.2', '宽度约为门廊宽度的五分之一', '塔身宽度约为门廊宽度的五分之一；不到十分之一或超过三分之一不满足。', P, key='ct_w')
ev('6.3', '塔身顶端的一条白色横条', '小塔塔身顶端、塔顶下面有一条白色横条。', PJ, 'zoom', key='ct_cor')
ev('6.3', '左右略宽出塔身', '这条白色横条左右略宽出塔身；与塔身齐平不满足。', PJ, 'zoom', key='ct_cor_w')
ev('6.3', '下沿较淡，呈半透明', '这条横条的下沿较淡，透出后面的颜色；整条都是纯白不满足。', J, 'zoom', key='ct_cor_2')
ev('6.4', '深灰色的三角形，比较扁', '塔顶是一个比较扁的三角形，底边长于高度；又高又尖、平顶或圆顶不满足。', PJ, 'zoom', key='ct_roof')
ev('6.4', '深灰色', '塔顶为深灰色；其他色系不满足。', PJ, 'zoom', key='ct_roof_c')
ev('6.4', '底边与塔身同宽', '塔顶的底边与塔身差不多宽，不超出白色横条；明显更宽或更窄不满足。', PJ, 'zoom', key='ct_roof_w')
ev('6.5', '一扇，在塔身上，大致居中', '小塔的塔身上有一扇小窗，大致居中；没有，或贴在一边不满足。', PJ, 'zoom', key='ct_win')
ev('6.6', '一根深灰色的细竖线，从塔顶的尖端向上伸出', '塔顶尖端向上伸出一根深灰色的细旗杆；没有旗杆、粗成柱子，或不在尖端不满足。', PJ, 'zoom', key='pole')
ev('6.7', '一面，挂在旗杆上端的右侧', '旗杆上端的右侧挂着一面旗子；没有旗子、在左侧，或在旗杆中下部不满足。', PJ, 'zoom', key='flag')
ev('6.7', '正红色', '旗子为正红色；橙色、暗红、蓝色不满足。', PJ, 'zoom', key='flag_c')
ev('6.7', '横长方形，宽约为高的两倍', '旗子是横长方形，宽约为高的两倍；三角旗、正方形或竖长不满足。', PJ, 'zoom', key='flag_s')
ev('6.7', '平展，没有图案', '旗子是平展的纯色，没有波浪形边缘，也没有图案。', J, 'zoom', key='flag_p')

req('SR-10', '门廊的三角形山墙与时钟', 'pediment', 'element')
ev('7.1+1.6', '在大楼正中，挡在主楼前面', '大楼正中有一个突出在主楼前面的门廊，由上面的山墙和下面的柱子组成；没有门廊，或被主楼的墙和屋顶盖住不满足。', PJ, key='portico')
ev('7.1', '宽度约为整座大楼的三分之一', '门廊的宽度约为整座大楼的三分之一；不到五分之一或超过一半不满足。', P, key='po_w')
ev('7.2', '左右对称的扁三角形，底边水平', '门廊顶上是一个左右对称的三角形山墙，底边水平；没有山墙、拱形，或一边高一边低不满足。', J, key='ped')
ev('7.2', '高度不到底边的三分之一', '山墙是扁的，高度不到底边的三分之一左右；高到底边的一半以上不满足。', P, key='ped_h')
ev('7.2', '底边大致在主楼屋顶的下沿', '山墙的底边大致在主楼屋顶的下沿；低到三层墙面中间，或整个浮在屋顶上方不满足。', PJ, key='ped_base')
ev('7.2', '顶点与两端塔楼的尖顶大致同高', '山墙的顶点高过主楼屋顶的上边，与两端塔楼的尖顶大致同高；低于主楼屋顶不满足。', P, key='ped_apex')
ev('7.3', '最外面是一圈白色的宽边', '山墙最外面有一圈白边，三条边都有；没有白边或缺边不满足。', PJ, 'zoom', key='ped_white')
ev('7.3', '中间是金黄色的三角形，里面是更浅的黄色三角形', '白边里面有深浅两层黄色三角形：外层金黄色，里层是更浅的黄色；只有一种黄色，或里深外浅不满足。', PJ, 'zoom', key='ped_two')
ev('7.3', '两个黄色三角形的底边在同一条水平线上，所以金黄色只在两条斜边内侧露出两道斜带', '金黄色只在两条斜边的内侧露出两道斜带，里层三角形的底边与外层对齐；底边也露出一道金黄色不满足。', J, 'zoom', key='ped_band')
ev('7.4', '在山墙正中', '山墙的正中有一个时钟；没有时钟，或明显偏离正中不满足。', PJ, 'zoom', key='clock')
ev('7.4', '正圆形，白色钟面', '时钟是正圆形，钟面为白色；椭圆、方形，或钟面是其他颜色不满足。', PJ, 'zoom', key='clock_f')
ev('7.4', '外面一圈深灰色细边', '钟面外面有一圈深灰色细边；没有边，或是金色、白色的边不满足。', PJ, 'zoom', key='clock_r')
ev('7.4', '直径约为山墙高度的四成多', '时钟的直径约为山墙高度的四成多；不到四分之一或超过六成不满足。', P, 'zoom', key='clock_s')
ev('7.4', '没有数字和刻度', '钟面上没有数字和刻度。', J, 'zoom', key='clock_n')
ev('7.5', '两根深灰色的短粗指针', '钟面上有两根深灰色的短粗指针，从中心伸出；没有指针、数量不对，或细成发丝不满足。', J, 'zoom', key='hands')
ev('7.5', '长短相同', '两根指针长短相同；明显一长一短不满足。', PJ, 'zoom', key='hands_l')
ev('7.5', '一根指向三点与四点之间，一根指向七点与八点之间', '一根指针指向三点与四点之间，另一根指向七点与八点之间；指向其他位置不满足。', PJ, 'zoom', key='hands_d')

req('SR-11', '门廊的横梁与柱子', 'columns', 'element')
ev('7.6', '山墙正下方的一条浅灰色细横条', '山墙正下方有一条浅灰色的细横条；没有，或粗成一块、是深色不满足。', PJ, 'zoom', key='beam')
ev('7.6', '比山墙底边略宽，搭在四根柱子的顶上', '这条横条比山墙底边略宽，横搭在所有柱子的顶上；断成几段，或短于柱子的范围不满足。', PJ, 'zoom', key='beam_w')
ev('7.7+1.6', '四根，样式相同', '门廊有四根柱子；没有柱子或数量不是四根不满足。', PJ, key='cols')
ev('7.7', '样式相同', '四根柱子的粗细和样式相同。', PJ, 'zoom', key='col_same')
ev('7.7', '间距相等', '四根柱子间距相等；疏密明显不同不满足。', P, key='col_gap')
ev('7.7', '从横梁一直立到草地上沿', '柱子从横条一直立到草地上沿，贯穿三层；只有一两层高、悬空，或上端接不到横条不满足。', PJ, members=['四根柱子'], key='col_h')
ev('7.7', '最外面两根靠近门廊的左右两端，中间两根分别在大门两侧', '最外面两根柱子靠近门廊的左右两端，中间两根在大门两侧；柱子挡在大门正前方，或都挤在一起不满足。', PJ, key='col_pos')
ev('7.8', '上下一样粗的细长竖条', '柱身是上下一样粗的细长竖条；上细下粗，或粗成墩子不满足。', PJ, 'zoom', members=['四根柱子'], key='col_shape')
ev('7.8', '左边约四成是浅杏色，右边约六成是更浅的米白色', '每根柱身分成两种颜色，左边是浅杏色，右边是更浅的米白色；只有一种颜色、左浅右深，或用了别的色系不满足。', PJ, 'zoom', members=['四根柱子'], key='col_two')
ev('7.8', '左边约四成', '柱身左边的深色部分略窄，约占四成；只剩一条细线，或明显超过一半不满足。', P, 'zoom', members=['四根柱子'], key='col_ratio')
ev('7.8', '分界是一条竖直线', '柱身两种颜色的分界是一条清晰的竖直线；柔和渐变不满足。', J, 'zoom', members=['四根柱子'], key='col_line')
ev('7.9+7.10', '柱子顶端的白色横块', '每根柱子的顶端和底端各有一个横块（柱头和柱础）；缺少柱头或柱础不满足。', PJ, 'zoom', members=['四个柱头', '四个柱础'], key='caps')
ev('7.9+7.10', '宽度约为柱身的一倍半', '柱头和柱础比柱身宽，约为柱身的一倍半；与柱身同宽，或超过两倍半不满足。', P, 'zoom', members=['柱头', '柱础'], key='caps_w')
ev('7.9', '白色横块', '柱头主体为白色；米色、灰色或黄色不满足。', PJ, 'zoom', members=['四个柱头'], key='cap_c')
ev('7.9', '下面两个角是大圆角', '柱头下面的两个角是大圆角；直角不满足。', J, 'zoom', members=['四个柱头'], key='cap_r')
ev('7.10', '上面两个角是大圆角', '柱础上面的两个角是大圆角；直角不满足。', J, 'zoom', members=['四个柱础'], key='foot_r')
ev('7.10', '上部白色，最下面一条是浅灰色', '柱础上部为白色，最下面有一条浅灰色；整块同色不满足。', PJ, 'zoom', members=['四个柱础'], key='foot_c')

req('SR-12', '拱窗与大门', 'arch_window_and_door', 'element')
ev('7.11', '在中间两根柱子之间、大门的正上方', '大门正上方、中间两根柱子之间有一扇拱窗；没有，或不在正中不满足。', PJ, key='arch')
ev('7.11', '跨二层和三层，盖住两层之间的楼层线', '拱窗跨二层和三层，盖住两层之间的楼层线；只在一层里，或被楼层线横穿过去不满足。', PJ, 'zoom', key='arch_span')
ev('7.11', '底边与二层长窗的底边对齐', '拱窗的底边与二层长窗的底边大致对齐；明显高出或低到一层不满足。', P, key='arch_b')
ev('7.11', '顶部是半圆形', '拱窗的顶部是半圆形；平顶、尖顶或只有小圆角不满足。', J, 'zoom', key='arch_top')
ev('7.11', '高度约为宽度的两倍多', '拱窗是竖长形，高度约为宽度的两倍多；不到一倍半或超过三倍半不满足。', P, 'zoom', key='arch_ratio')
ev('7.11', '一根竖窗棂和三根横窗棂把玻璃分成两列四行，共八格', '拱窗的玻璃被分成两列四行，共八格；没有窗棂或格数不同不满足。', PJ, 'zoom', key='arch_grid')
ev('7.12', '一扇双开门，在中间两根柱子之间，底边接着小路', '中间两根柱子之间有一扇大门，底边落到地面、接着小路；没有门、不在正中，或悬在墙上不满足。', PJ, key='door')
ev('7.12', '门的顶部是圆拱形', '门的顶部是圆拱形；方顶不满足。', J, 'zoom', key='door_top')
ev('7.12', '高度略矮于一层', '门的高度略矮于一层；明显矮一大截，或高到二层不满足。', P, key='door_h')
ev('7.12', '浅黄色', '门板为浅黄色；棕色、白色或其他色系不满足。', PJ, 'zoom', key='door_c')
ev('7.12', '正中一条深灰色细竖线分成左右两扇', '门的正中有一条深灰色细竖线，把门分成左右两扇；没有这条线，或不在正中不满足。', PJ, 'zoom', key='door_line')
ev('7.13', '两个深灰色的小圆点，在中线左右两侧对称', '门上有两个深灰色的小圆点作把手，在中线左右两侧对称；没有，或只有一个不满足。', PJ, 'zoom', key='knobs')
ev('7.13', '位于门高的中间', '两个把手位于门高的中间；明显靠上或靠下不满足。', P, 'zoom', key='knobs_h')
ev('7.14', '沿门的拱形外面有一圈白边', '门的拱形外面有一圈白边；没有白边，或是深色边不满足。', PJ, 'zoom', key='door_frame')
ev('7.14', '左右两侧大部分被中间两根柱子挡住', '白边的左右两侧大部分被中间两根柱子挡住；白边画在柱子上面，或两侧离柱子很远不满足。', J, 'zoom', key='door_occ')

# ================================================================ shadows on the wall, building as a whole
req('SR-13', '主楼墙上的两片斜阴影', 'wall_shadows', 'element')
ev('8.1', '两片', '主楼墙上有两片斜的阴影；没有阴影，或数量不是两片不满足。', PJ, key='shadow')
ev('8.1', '边缘是清晰的 45 度斜线', '阴影的边缘是清晰的直线；边缘模糊、弯曲不满足。', J, 'zoom', members=['第一片的两条边', '第二片的左上边'], key='sh_edge')
ev('8.1', '45 度斜线，从左下斜向右上', '阴影的边缘从左下斜向右上，约 45 度；水平、竖直，或从左上斜向右下不满足。', PJ, members=['第一片的两条边', '第二片的左上边'], key='sh_dir')
ev('8.1', '半透明的深色', '阴影是半透明的：被盖住的楼层线和窗户仍能看清；盖成一片实色不满足。', J, 'zoom', members=['第一片', '第二片'], key='sh_trans')
ev('8.1', '被盖住的墙面变成较深的棕橙色', '被盖住的墙面变成较深的棕橙色，仍是墙的色系；变成黑色、灰色，或几乎看不出变化不满足。', PJ, 'zoom', members=['第一片', '第二片'], key='sh_c')
ev('8.2', '一条很宽的斜带', '第一片是一条很宽的斜带，左上和右下两边平行，横跨墙面的左半部和门廊；是三角形、细条，或盖满整面墙不满足。', PJ, key='sh1')
ev('8.2+8.4', '左上边缘从左侧塔楼的内侧墙脚附近斜着向上，到左起第一根柱子的上段', '第一片的左上边缘从左侧塔楼旁边的墙脚附近斜着向上，到左起第一根柱子的上段；起止位置明显不同不满足。', PJ, key='sh1_l')
ev('8.2+8.4', '右下边缘从最右边柱子的上段斜着向下，经过大门顶部，到左边那棵树的树脚附近', '第一片的右下边缘从最右边柱子的上段斜着向下，经过大门顶部，到左边那棵树的树脚附近；起止位置明显不同不满足。', PJ, key='sh1_r')
ev('8.3+8.4', '左上边缘从右侧塔楼旁边的檐口斜着向下，穿过最右边的柱子后面，到第三、第四根柱子之间的墙脚', '第二片的左上边缘从右侧塔楼旁边的檐口斜着向下，穿过最右边的柱子后面，到第三、第四根柱子之间的墙脚；起止位置明显不同不满足。', PJ, key='sh2_l')
ev('8.3', '边缘右下方直到右侧塔楼的墙面全部在阴影里', '第二片盖住边缘右下方直到右侧塔楼的整块墙面；只是一条窄带，右边又亮起来不满足。', PJ, key='sh2')
ev('8.1+8.5', '窗框变成灰米色', '阴影也盖在墙上的窗户上，窗框跟着变成灰米色；窗户在阴影里仍和亮处一样白不满足。', PJ, 'zoom', members=['第一片里的窗', '第二片里的窗'], key='sh_win')
ev('8.5', '屋顶、老虎窗、塔楼、小塔、山墙、柱子、门板和树上都没有阴影', '屋顶、老虎窗、塔楼、小塔、山墙、柱子、门板和树上都没有阴影；阴影盖到其中任何一处不满足。', PJ, 'zoom', members=['屋顶', '老虎窗', '塔楼', '小塔', '山墙', '柱子', '门板', '树'], key='sh_not')

req('SR-14', '大楼整体：画法、位置、大小与缩放', 'building', 'region')
ev('1.2', '正面平视的扁平插画', '整幅画是正面平视的平面图形：看不到楼的侧面和屋顶顶面，也没有近大远小；画成立体透视或带厚度的模型不满足。', J)
ev('1.2', '全部是边缘清晰的纯色色块', '各部分都是边缘清晰的纯色色块；大面积使用渐变、高光、纹理，或模糊的阴影和发光不满足。柱子上左右两种颜色、檐口上下两截不算渐变。', J)
ev('1.2', '没有描边', '图形没有另加的轮廓线。时钟的深色细边、窗框和山墙的白边是需求里的部件，不算描边。', J)
ev('1.4', '左右居中', '大楼在页面中左右居中；明显偏向一侧不满足。', P, 'three', members=['1280×900', '1920×1080', '500×800'])
ev('1.4', '大楼在页面下半部分，上方是大片空白的天空', '大楼在页面下半部分，上方留出大片空白的天空；大楼在页面中间或顶部，或下方留出大片空白不满足。', PJ)
ev('1.4', '墙脚落在草地上沿', '大楼的墙脚落在草地上沿；悬空、与草地之间露出天空，或陷到马路里不满足。', PJ, 'zoom')
ev('1.5', '宽度约为页面宽度的三分之二', '1280×900 下，大楼的宽度约为页面宽度的三分之二；不到一半或超过六分之五不满足。', P)
ev('1.5', '高度约为大楼宽度的一半', '从墙脚到旗子顶端的高度约为大楼宽度的一半；不到三分之一或超过三分之二不满足。', P)
ev('1.7', '大楼、树和地面随页面宽、高中较短的一边等比缩放', '页面变大到 1920×1080、变窄到 500×800 时，大楼、树和地面都跟着等比放大、缩小；大小固定不变、被裁掉，或只在一个方向上拉伸不满足。', PJ, 'three', members=['1920×1080', '500×800'])
ev('1.7', '相对位置和比例不变', '不同大小的页面上，各部分的相对位置和比例保持不变；窗户、柱子、树等错位，或某一部分不跟着缩放不满足。', PJ, 'three', members=['1920×1080', '500×800'])

# ================================================================ dynamic
req('DR-01', '页面静止，没有交互', 'page', 'interaction', 'dynamic')
ev('M1.2', '整个画面始终静止', '页面加载后间隔 2 秒的截图相同：旗子不飘动，时钟的指针不走动，没有其他动画。', P, 'idle')
ev('M1.1', '鼠标悬停或点击都不会引起任何变化', '指针悬停在大楼、门、窗、时钟和树上，以及点击它们之后，画面没有变化。', P, 'poke', members=['悬停', '点击'])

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


prerequisites = [
    pre(KEYS['trees'], ids('SR-03', KEYS['trees']), '确认没有树；只缺一棵时只阻断那一棵的成员和条件'),
    pre(KEYS['trunk'], after('trunk_c', 'trunk_b'), '确认没有树干'),
    pre(KEYS['crown'], after('crown_eq', 'crown_front', 'crown_back', 'lt', 'dk', 'lr', 'rl', 'rr'), '确认树冠不是三个圆；仍能对应上的圆照常判'),
    pre(KEYS['chimney'], after('ch_same', 'ch_on', 'ch_in', 'ch_out', 'ch_cap', 'ch_body', 'ch_foot'), '确认没有烟囱；只是数量不对时，已有的照常判'),
    pre(KEYS['cornice'], after('cornice2'), '确认没有白色檐口'),
    pre(KEYS['bands'], after('band_c', 'floors'), '确认墙面没有楼层线'),
    pre(KEYS['dormer'], after('dormer_pos', 'dormer_c', 'dormer_top', 'dormer_eave', 'dormer_eave_w', 'tall_d', 'tall_dalign'), '确认没有老虎窗；只是位置偏时照常判'),
    pre(KEYS['tall'], after('tall_eq', 'tall_dist', 'tall_align', 'tall_dalign', 'tall_shape', 'tall_cross'), '确认主楼没有长窗；只是数量不对时，已有的照常判；窗框和玻璃的颜色按还在的窗判'),
    pre(KEYS['small'], after('small_dist'), '确认主楼三层没有小窗；塔楼上的小窗照常判'),
    pre(KEYS['towers'], ids('SR-07', KEYS['towers']) + ids('SR-08'), '确认没有塔楼；只缺一座时只阻断那一座的成员'),
    pre(KEYS['tw_roof'], after('tw_roof_c', 'tw_roof_w', 'tw_spike', 'tw_apex', 'tw_small'), '确认塔楼没有屋顶；只是形状不对时照常判'),
    pre(KEYS['big'], ids('SR-08', KEYS['big']), '确认塔楼没有大窗；只是数量不对时，已有的照常判'),
    pre(KEYS['dots'], after('dots_n', 'dots_t', 'dots_tb'), '确认大窗没有小圆点花边'),
    pre(KEYS['ct'], ids('SR-09', KEYS['ct']), '确认没有小塔；旗杆和旗子仍立在楼顶时照常判'),
    pre(KEYS['ct_cor'], after('ct_cor_w', 'ct_cor_2'), '确认小塔没有白色横条'),
    pre(KEYS['flag'], after('flag_c', 'flag_s', 'flag_p'), '确认没有旗子；只是位置不对时照常判'),
    pre(KEYS['ped'], after('ped_h', 'ped_base', 'ped_apex', 'ped_white', 'ped_two', 'ped_band'), '确认没有山墙'),
    pre(KEYS['ped_two'], after('ped_band'), '确认山墙里没有两层黄色三角形'),
    pre(KEYS['clock'], after('clock_f', 'clock_r', 'clock_s', 'clock_n', 'hands', 'hands_l', 'hands_d'), '确认没有时钟'),
    pre(KEYS['hands'], after('hands_l', 'hands_d'), '确认没有两根指针'),
    pre(KEYS['beam'], after('beam_w'), '确认没有横梁'),
    pre(KEYS['cols'], after('col_same', 'col_gap', 'col_h', 'col_pos', 'col_shape', 'col_two', 'col_ratio', 'col_line', 'caps', 'caps_w', 'cap_c', 'cap_r', 'foot_r', 'foot_c'), '确认没有柱子；只是数量不对时，已有的照常判'),
    pre(KEYS['col_two'], after('col_ratio', 'col_line'), '确认柱身只有一种颜色'),
    pre(KEYS['caps'], after('caps_w', 'cap_c', 'cap_r', 'foot_r', 'foot_c'), '确认没有柱头或柱础时，只阻断缺少的那一种'),
    pre(KEYS['arch'], after('arch_span', 'arch_b', 'arch_top', 'arch_ratio', 'arch_grid'), '确认没有拱窗'),
    pre(KEYS['door'], after('door_top', 'door_h', 'door_c', 'door_line', 'knobs', 'knobs_h', 'door_frame', 'door_occ'), '确认没有大门'),
    pre(KEYS['knobs'], after('knobs_h'), '确认没有门把手'),
    pre(KEYS['door_frame'], after('door_occ'), '确认大门没有白边'),
    pre(KEYS['shadow'], ids('SR-13', KEYS['shadow']), '确认墙上没有阴影；只画了一片时，只阻断缺少的那一片的条件和成员'),
]
for x in prerequisites:
    assert x['prerequisite'] in EV and all(b in EV for b in x['blocked']), x
n_s = sum(len(r['mandatory_evidence']) for r in STAT)
n_d = sum(len(r['mandatory_evidence']) for r in DYN)
MODULES = [  # caps set by the user, 2026-12-27
    {'id': 'M1', 'name': '页面背景', 'cap': 0.5, 'requirements': ['SR-01', 'DR-01']},
    {'id': 'M2', 'name': '主楼、塔楼和中央小塔、门廊、阴影', 'cap': 7.5,
     'requirements': ['SR-14', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10', 'SR-11', 'SR-12', 'SR-13']},
    {'id': 'M3', 'name': '地面和树', 'cap': 2.0, 'requirements': ['SR-02', 'SR-03']},
]
# input_full sections each module may draw from; section 1 holds both the page background and the building as a whole
SECTION = {'M1': {'1', 'M1'}, 'M2': {'1', '4', '5', '6', '7', '8'}, 'M3': {'2', '3'}}
for m in MODULES:
    for q in R:
        if q['id'] in m['requirements']:
            assert all(e['input_full_refs'][0].split('.')[0] in SECTION[m['id']] for e in q['mandatory_evidence']), q['id']
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-263',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '冻结，做到 GT 自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“都按清单改”），来源改为最终 input.json 的段落（F1–F15、M1）。'},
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
                      'note': '1920×1080 和 500×800 只用于居中、等比缩放和不滚动；其余在 1280×900 核对。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': '窗、柱头柱础、时钟、旗子、小圆点等只有几个到几十个像素，给 Judge 附 3 倍放大截图。',
        'resources': '不需要外部资源。环境或采证失败记 UNRESOLVED。',
        'known_artifacts': '尺寸取整造成的一两像素误差（如小窗的竖窗棂略偏左、窗格宽窄差一两像素），不作要求，也不因此判不满足。',
    },
    'measure_policy': {
        'left_right': '左右一律按页面方向；柱子从左数起。',
        'approximate': 'input 中的“约”和比例按清楚可辨的差别判，不设硬阈值；条件里只用大致说法排除明显不符。',
        'program_first': '尺寸、位置、角度、颜色、滚动和画面对比由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'drawing': '用元素、内嵌 SVG 或画布绘制都可以，只看画面。',
        'members': '同一要求作用在两棵树、两座塔楼、同类窗户、四根柱子或几个视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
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
        'status': '用户 2026-12-27 定：“模块改成页面背景0.5分，主楼、塔楼和中央小塔、门廊、阴影等7.5分，地面和树2分”。',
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
            '缩放': '不同视口下的大小和比例只由 SR-14 的两条缩放条件判，其余条件只看 1280×900。',
            '前后遮挡': '树在前由 SR-03 判，塔楼在前由 SR-07 判，小塔在山墙后由 SR-09 判，门廊在主楼前由 SR-10 判，各判一次。',
            '楼层线': '主楼楼层线的有无、颜色由 SR-05 判；塔楼的由 SR-07 判；阴影里的楼层线变深不算颜色错。',
            '窗的样式': '小窗（含塔楼屋顶和小塔上的）的形状、窗框、玻璃、窗棂，以及长窗、大窗、拱窗的窗框和玻璃颜色，都由 SR-06 判一次；各类窗自己的形状和格数由各自的条件判。',
            '颜色与阴影': '墙、窗框的颜色看没有阴影的部分；阴影里变深由 SR-13 判。',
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
