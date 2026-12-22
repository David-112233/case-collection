"""Case-243 R02 round score (2026-12-22, rules manual_v1 frozen 08:26Z): Agent review + module scoring (0 API).

Judge runs (Light Judge 1.2.2, qwen3.8-max, same Judge for all subjects):
- deepseek-v4-pro-0813: paid_runs/deepseek-v4-pro-0813 (release_candidate_03), all 150 conditions sent.
- kimi-k3, qwen3.8-max: paid_runs/<model> (release_candidate_02) stopped at the subject cap; the conditions that
  never got a Judge answer were sent in paid_runs/<model>_retry02 (release_candidate_04, --evidence-file
  preparation/supplement_<model>.json). User 2026-12-22 08:58Z: "不要整份重跑，只跑还没有判完的条件".
  The combined pipeline verdict takes those conditions from retry02 and every other condition from the first run.
Run directories are not modified.

Scoring (rules eval_rules.json score_modules; caps M1 0.5 / M2 0.5 / M3 0.5 / M4 8.5):
- Each FAIL keeps the Judge's in-band value (continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- UNRESOLVED rows are decided in ADJ; none may remain.
- Requirement ids contain dots (SR-4.8.6), so a condition's requirement is evidence_id.rsplit('.', 1)[0].
- D = sum over modules of max(0, cap - module deductions); Final = max(0, D - 2 x ordinary gate violations).
- 2026-12-22 09:16Z Rong confirmed the first review ("确认"); 09:22Z asked for a second full pass ("请你复核一遍，确认各条件判定是合理的，避免出现过松或过紧的现象").
  Second pass principle: a condition whose text says "看不见的不因此判不满足" is not charged for a feature that cannot be seen;
  downstream conditions fail only when the upstream object is confirmed missing (DEC-029); one fact is charged once (DUPLICATE).
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed the second pass on 2026-12-22 09:33Z ("定下").
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')
SUPPLEMENT = {'kimi-k3': 'kimi-k3_retry02', 'qwen3.8-max': 'qwen3.8-max_retry02'}

KIMI_HIDDEN = ('复核：kimi 的四个工位是四张正立面平面图，都画在同一个原点上再旋转，叠成一团，这一特征在画面上看不出来。'
               '条文写明“看不见的不因此判不满足”，不扣分（之前判 FAIL 过紧，12-22 复核改回）')
KIMI_PILLAR = ('复核：方柱被压在最上层的纸巾盒工位下面，画面上看不到它的侧面，条文要求的明暗关系没有显出来。本条没有“看不见不判”的写法，按未满足计；'
               'M3 已扣到 0，不影响得分，取轻档下沿 0.25')
DS_HIDDEN = '复核：方柱平躺，底座在画面上看不出来。条文写明“看不见的不因此判不满足”，不扣分（之前判 FAIL 过紧，12-22 复核改回）'
DS_FLAT = ('复核：deepseek 的 3D 变换失效，方柱、隔板、显示器都平躺在地面上（整页图上方柱是一条横放的白色长块，隔板是平铺的绿色长方块，'
           '屏幕朝上）。源码里有这一部件，但画面上看不出这一特征，按缺失判 FAIL；所在模块扣分已超过上限，本条不影响得分，取轻档')

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'kimi-k3': {
        'SR-2.2.C1': ('FAIL', 'light', 0.5,
                      '复核：地面中心有径向变暗，但另画了一个十字形暗带（两条 60 宽的直线）和一圈 80 宽的深色描边（源码“地面中心十字暗带”），'
                      '外围出现明显图案，条文把“外围有明显图案”列为不满足。中心变暗是对的，轻档 0.5'),
        'SR-3.4.C1': ('FAIL', 'light', 0.25, KIMI_PILLAR),
        'SR-3.4.C2': ('FAIL', 'light', 0.25, KIMI_PILLAR),
        **{e: ('PASS', None, 0, KIMI_HIDDEN) for e in (
            'SR-3.4.C3', 'SR-3.4.C4', 'SR-3.4.C5', 'SR-4.2.C1', 'SR-4.2.C2', 'SR-4.3.C2', 'SR-4.3.C5', 'SR-4.3.C6',
            'SR-4.3.C8', 'SR-4.4.C1', 'SR-4.4.C2', 'SR-4.4.C3', 'SR-4.6.C2', 'SR-4.6.C5', 'SR-4.6.C7', 'SR-4.6.C9',
            'SR-4.6.C10', 'SR-4.6.C11', 'SR-4.7.C6', 'SR-4.8.6.C2', 'SR-4.8.6.C3', 'SR-4.8.6.C5', 'SR-4.8.6.C6',
            'SR-4.8.6.C7', 'SR-4.8.6.C9', 'SR-4.8.6.C10', 'SR-4.8.7.C8', 'SR-5.5.C9')},
        'SR-4.8.6.C8': ('FAIL', 'light', 0.5,
                        '复核：源码顶部格栅是一排 6 道竖线（“顶部格栅”），不是两排两列四组；画在最上层的纸巾盒工位上看得见。轻档 0.5'),
        'SR-4.1.C1': ('PASS', None, 0,
                      '复核：Judge 说纸巾盒工位看不到椅垫，与画面不符：画在最上层的纸巾盒工位六样部件都在（椅垫是右侧那块深青绿圆角块）。'
                      '其余三个工位被它压住，按条文不因看不见判不满足'),
        'SR-5.5.C10': ('PASS', None, 0,
                       '复核：Judge 说椅垫被挡住，与画面不符：纸巾盒工位的椅垫（源码注释“完整露出”）整块露在地上、轮廓完整'),
        'SR-4.4.C5': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 过松。每个工位都是一张正立面平面图，整组旋转后平铺在地面上，隔板是一块平铺的深绿长方形，'
                      '看不出竖直立着的板。重档 1.5'),
        'SR-4.8.6.C1': ('FAIL', 'medium', 1.0,
                        '复核：Judge 判 PASS 过松。显示器只是正立面上的一个方框，没有顶面和侧面，看不出方正的盒子。中档 1.0'),
        'SR-4.7.C14': ('FAIL', 'light', 0.5,
                       '复核：Judge 判 PASS 过松。源码按键是 5 列 3 排，条文把“少于七列”列为不满足。轻档 0.5'),
        'SR-5.3.C2': ('PASS', None, 0,
                      '左手工位的椅垫完全看不见（已在 SR-5.3.C1 扣分），没有“整块或大半块露出”，本条不再扣'),
        'SR-5.5.C1': ('FAIL', 'light', 0.5,
                      '复核：纸巾盒画在隔板那块深绿色大面上（源码 translate(85, 5)，隔板占 y −80..60，桌面在 y 20..32），不在桌面右端抽屉柜上方。轻档 0.5'),
        'SR-5.5.C8': ('PASS', None, 0, '复核：开口里画了一道深灰细线（stroke #666），3 倍渲染下可见'),
    },
    'qwen3.8-max': {
        'SR-1.1.C3': ('FAIL', 'light', 0.25,
                      '程序判定：1000×800 下文档宽 1100（画布固定 1200 宽），scrollTo 能横移 100；body overflow:hidden，看不到滚动条。轻档下沿 0.25'),
        'SR-1.3.C3': ('FAIL', 'medium', 1.0,
                      '复核：Judge 判 PASS 与画面不符。四个工位和方柱合起来约占视口宽度的 485–780 px，约 23%，条文把“不到三分之一宽”列为不满足。中档 1.0'),
        'SR-1.3.C4': ('FAIL', 'medium', 1.0,
                      '复核：Judge 判 PASS 与画面不符。地面菱形约 735×367 px，面积约占视口的 13%，条文要求超过一半。中档 1.0'),
        'SR-1.4.C2': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。输出是 canvas 上的等轴平行投影（P(x,y,z) 只做线性变换），平行线不收拢、远近一样大，'
                      '正是条文列出的“正投影”。与 kimi 同一现象同值，重档 1.5'),
        'SR-1.4.C3': ('FAIL', 'medium', 0.8,
                      '复核：离观者最近的是左下方贴便签的工位，纸巾盒工位在方柱右侧，不是最近的；视线确实沿对角线、地面是菱形。中档 0.8'),
        'SR-1.4.C4': ('FAIL', 'medium', 1.0,
                      '复核：Judge 判 PASS 与画面不符。地面最近的角在视口内（约 y=560），最远的角露在工位外面，两项都错。中档 1.0'),
        'SR-2.1.C4': ('FAIL', 'light', 0.5,
                      '复核：Judge 判 PASS 与画面不符。地面只占视口中间一小块，四周露出很大一片浅灰背景（近角以下整片都是背景），'
                      '条文把“背景露出很大一片”列为不满足；远边可见、下方两角露背景这两项是对的。轻档 0.5'),
        'SR-3.1.C5': ('FAIL', 'medium', 0.8,
                      '复核：源码方柱高 ph=52、宽 2×pw=28，高约为宽的 1.9 倍，条文把“不到宽度的两倍半”列为不满足；画面上柱顶被桌子挡住，看得见的部分同样粗矮。中档 0.8'),
        'SR-4.3.C1': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。隔板沿 gdx/gdy 方向从方柱外伸出，桌子沿 tdx/tdy 方向摆放，两者互相垂直；'
                      '整页图上四块隔板都立在离桌子很远的外圈，没有一张桌子的后边贴着隔板。四个工位都错，重档 1.5'),
        'SR-4.4.C2': ('FAIL', 'medium', 1.0,
                      '复核：源码隔板顶 GT=72，桌面 dz≈55.5，显示器顶约 81.5，四台显示器都比隔板高。条文把“与电脑差不多高或更低”列为不满足。中档 1.0'),
        'SR-4.5.C8': ('PASS', None, 0, '复核：每块椅垫在一角画了径向的浅色高光（rgba(100,180,150,0.3)），4 倍渲染下可见'),
        'SR-4.8.6.C8': ('FAIL', 'light', 0.5,
                        '复核：源码循环画了四组格栅，但每条短缝的前后位置都写成 moy+md*0.1，四组叠成顶面前沿的一排，画面上看不出两排两列。轻档 0.5'),
        'SR-4.8.6.C9': ('FAIL', 'light', 0.25, '复核：每组三条短线首尾相叠连成一条，看不出“几道平行的短缝”。轻档下沿 0.25'),
        'SR-4.8.6.C10': ('PASS', None, 0, '复核：顶面那道缝线是深灰色（#555）'),
        'SR-4.8.7.C8': ('PASS', None, 0,
                        '复核：源码在边框上边 35% 处、下边 70% 处各画一个深色小圆点（#0a1a3a），4 倍渲染下可见，位置符合“上边中部偏左、下边偏右”'),
        'SR-4.6.C7': ('FAIL', 'light', 0.5,
                      '复核：Judge 判 PASS 过松。源码抽屉柜没有画两侧薄侧板，正面看不到左右两条侧板边。四个工位都如此，轻档 0.5'),
        'SR-4.6.C10': ('FAIL', 'light', 0.5,
                       '复核：Judge 判 PASS 过松。分隔线画在离底部 35% 处（ly = ddz + DH*0.35），上层约占三分之二、下层三分之一，正好上大下小，条文列为不满足。轻档 0.5'),
        'SR-4.8.C3': ('FAIL', 'medium', 1.25,
                      '复核：Judge 判 PASS 过松。显示器和键盘按画布的固定坐标轴画，四台屏幕朝同一个方向，不随工位转；单独渲染每个工位可见，'
                      '只有一个工位的屏幕朝向坐人一侧，其余三个朝侧面或隔板。中档上沿 1.25'),
        'SR-4.8.6.C6': ('FAIL', 'light', 0.5,
                        '复核：Judge 判 PASS 过松。源码显示器侧面只有纯色填充，没有半高处的横向细缝，侧面看得见。轻档 0.5'),
        'SR-5.3.C2': ('FAIL', 'light', 0.5,
                      '复核：Judge 判 PASS 过松。左手工位的椅垫整块露在地上，不是“只露出一小部分”；与 SR-5.3.C1（从哪里露出）是不同的事实。轻档 0.5'),
        'SR-5.4.C2': ('FAIL', 'light', 0.5,
                      '复核：Judge 判 PASS 过松。便签宽 nw=10、高 nh≈7（GH×0.14），横长，画面上也是近正方的横块，条文要求高大于宽。轻档 0.5'),
        'SR-5.5.C2': ('FAIL', 'light', 0.5,
                      '复核：Judge 判 PASS 过松。纸巾盒按画布坐标轴画成长方体，边与桌边平行，条文把“与桌边平行”列为不满足。轻档 0.5'),
        'SR-5.2.C1': ('FAIL', 'medium', 0.8,
                      '复核：Judge 只指出便签工位，对面工位的椅垫也整块露在地上（单独渲染可见），两个工位都错，由 0.5 提到中档 0.8'),
        'SR-5.1.C2': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。隔板起点在 (±pw, ±TL) 一带，离方柱侧面约一个桌长，四块隔板都没有顶在方柱上。重档 1.5'),
        'SR-5.1.C3': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。隔板都在外圈，四张桌子挤在方柱四周互相交叠，没有一张桌子的左端顶着下一个工位隔板的背面。重档 1.5'),
    },
    'deepseek-v4-pro-0813': {
        'SR-1.3.C3': ('FAIL', 'medium', 0.75,
                      '复核：场景从 y≈225 一直延伸到文档底部 850，超出 800 高的视口，下半部占了大半。中档下沿 0.75'),
        'SR-3.1.C2': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。方柱在整页图上是一条横放的白色长块，不是竖直立着的四棱柱。M3 扣分已超上限，不影响得分'),
        'SR-3.1.C4': ('PASS', None, 0, '复核：方柱虽平躺，横放的白色长块宽约为桌长的三成，宽度比例符合'),
        'SR-3.1.C6': ('FAIL', 'light', 0.5, DS_FLAT),
        'SR-3.3.C1': ('PASS', None, 0, DS_HIDDEN),
        'SR-3.3.C2': ('PASS', None, 0, DS_HIDDEN),
        'SR-3.3.C3': ('PASS', None, 0, DS_HIDDEN),
        'SR-3.3.C4': ('PASS', None, 0, DS_HIDDEN),
        'SR-3.4.C4': ('FAIL', 'light', 0.25, '竖条在画面上看不见（SR-3.4.C3 已判 FAIL），按依赖政策（DEC-029）下游判 FAIL，轻档下沿 0.25'),
        'SR-3.4.C5': ('FAIL', 'light', 0.25, '竖条在画面上看不见（SR-3.4.C3 已判 FAIL），按依赖政策（DEC-029）下游判 FAIL，轻档下沿 0.25'),
        'SR-4.4.C5': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。四块隔板都平躺在地面上（整页图上是平铺的绿色长方块），不是竖直立着的板。重档 1.5'),
        'SR-4.8.C3': ('FAIL', 'medium', 1.0,
                      '复核：Judge 判 PASS 与画面不符。显示器平躺，屏幕朝上，不是朝向坐人的一侧。中档 1.0'),
        'SR-4.8.6.C1': ('FAIL', 'medium', 1.0,
                        '复核：Judge 判 PASS 与画面不符。显示器画成平躺的扁平面板，看不出方正的盒子。中档 1.0'),
        'SR-5.1.C1': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符（同一次评测里 Judge 在 SR-3.1.C1 写明“工位布局未呈现围绕方柱的风车状对称结构”）。'
                      '四个工位散在画面各处，不是以方柱为中心依次转 90 度。重档 1.5'),
        'SR-5.1.C2': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。隔板平铺在地上，没有一块顶在方柱侧面。重档 1.5'),
        'SR-5.1.C3': ('FAIL', 'severe', 1.5,
                      '复核：Judge 判 PASS 与画面不符。桌子之间没有“左端顶着下一个隔板背面”的连接，工位彼此分散。重档 1.5'),
        'SR-4.8.5.C2': ('PASS', None, 0, '复核：源码只有一根居中的立柱（.monitor-stand，高 40、显示器高 80），“两侧各一根”已在 C1 扣分；这一根高约为显示器一半，不判不满足'),
        'SR-4.8.5.C3': ('PASS', None, 0, '复核：那一根立柱是白色（#e0e0e0）'),
        **{e: ('FAIL', 'light', 0.25, '源码和画面都没有旋钮（SR-4.8.5.C4 已判 FAIL），按依赖政策（DEC-029）下游判 FAIL，轻档下沿 0.25')
           for e in ('SR-4.8.5.C5', 'SR-4.8.5.C6', 'SR-4.8.5.C7', 'SR-4.8.5.C8')},
        'SR-4.8.6.C8': ('FAIL', 'light', 0.5, '复核：每台显示器只有一个 .monitor-grille 元素，画面上是一小块深灰，不是两排两列四组。轻档 0.5'),
        'SR-4.8.6.C9': ('FAIL', 'light', 0.25, '复核：格栅是一块实心深灰，看不出平行短缝。轻档下沿 0.25'),
        'SR-4.8.6.C10': ('PASS', None, 0, '复核：那块格栅是深灰色'),
        'SR-4.8.7.C8': ('FAIL', 'light', 0.5, '复核：源码没有边框圆点，画面上也没有。轻档 0.5'),
        'SR-5.4.C1': ('PASS', None, 0, '复核：3 倍渲染下，左下方便签工位的隔板上部有一条白色便签，带暗红圆点和几道黑线；位置在隔板上部、偏远离方柱一端'),
        'SR-5.4.C2': ('FAIL', 'light', 0.25, '复核：隔板被压扁，便签在画面上是一条细长的横条，看不出竖长的小长方形（源码 30×40）。轻档下沿 0.25'),
        **{e: ('PASS', None, 0, '复核：便签看得见，大小约为隔板高的七分之一量级、白色、上部有暗红圆点（#a03030）、圆点一侧有四道黑线，按便签自身方向判符合')
           for e in ('SR-5.4.C3', 'SR-5.4.C4', 'SR-5.4.C5', 'SR-5.4.C6', 'SR-5.4.C7', 'SR-5.4.C8')},
        'SR-1.2.C1': ('PASS', None, 0, '复核：Judge 说只认出两个工位，过紧：画面上四块隔板、四个工位都在（左上、右侧、左下便签工位、右下纸巾盒工位），只是被压扁变形；地面、方柱各一'),
        'SR-1.3.C1': ('PASS', None, 0, '复核：Judge 说方柱偏上，过紧：横放的方柱中心约在 (635, 390)，与视口中心 (640, 400) 几乎重合'),
        'SR-1.4.C3': ('PASS', None, 0, '复核：Judge 理由是“无法确认”，过紧：右下方有纸巾盒的工位离观者最近，观者在它的右前方，看得到桌面和电脑正面；地面是沿对角线的菱形'),
        'SR-1.4.C4': ('FAIL', 'light', 0.5, '复核：Judge 判 PASS 过松。地面近角在视口下边之外，对；最远的角在视口上部 (640, 105) 整个露在工位外面，一项错。轻档 0.5'),
        'SR-1.5.C2': ('PASS', None, 0, '复核：Judge 说方柱和左侧工位下有深色投影，过紧：那块深色圆角形是半透明的椅垫（条文写明椅垫不算影子），其余是地面中心的径向变暗；各元素只有很淡的 box-shadow，没有明显投影'),
        'SR-3.1.C1': ('PASS', None, 0, '复核：Judge 说方柱偏到左上，过紧：横放的方柱中心距地面菱形中心不到 90 px，四个工位分在它的左上、右、左下、右下；风车排列另在 SR-5.1.C1 判'),
        'SR-4.4.C1': ('DUPLICATE', None, 0, '复核：隔板下没有空隙是因为隔板平躺，与 SR-4.4.C5 同一事实，只在 C5 扣一次'),
    },
}


def load(run):
    rows = {r['evidence_id']: r for r in json.loads((run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
    score = json.loads((run / 'score_result.json').read_text(encoding='utf-8'))
    judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
    return rows, judged, score


def module_scores(table):
    mods, d = [], 0
    for mod in MODULES:
        ded = round(sum(v['deduction'] for k, v in table.items() if k.rsplit('.', 1)[0] in mod['requirements']), 2)
        got = max(0, mod['cap'] - ded)
        d += got
        mods.append({'id': mod['id'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
    return mods, round(d, 2)


def main():
    out = {'case_id': 'case-243', 'round': 'R02_20261117_static-v3',
           'releases': {'deepseek-v4-pro-0813': 'evaluation/runtime/release_candidate_03.json',
                        'kimi-k3': 'release_candidate_02（首轮）+ release_candidate_04（补判）',
                        'qwen3.8-max': 'release_candidate_02（首轮）+ release_candidate_04（补判）'},
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 08:26Z 冻结，150 条，M1 0.5 / M2 0.5 / M3 0.5 / M4 8.5）',
           'severity': 'Judge 同步给出档内值（continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各输出的整页图、3–4 倍重渲染和输出源码；运行目录未改动',
           'subjects': {}}
    for model in SUBJECTS:
        rows, judged, score = load(HERE / 'paid_runs' / model)
        source = {k: model for k in rows}
        if model in SUPPLEMENT:
            subset = json.loads((HERE / 'preparation' / f'supplement_{model}.json').read_text(encoding='utf-8'))['evidence_ids']
            rows2, judged2, _ = load(HERE / 'paid_runs' / SUPPLEMENT[model])
            for eid in subset:
                rows[eid] = rows2[eid]
                judged[eid] = judged2.get(eid, (None, 0))
                source[eid] = SUPPLEMENT[model]
        gates = json.loads((HERE / 'paid_runs' / model / 'gate_results.json').read_text(encoding='utf-8'))
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        final = {}
        for eid, r in rows.items():
            final[eid] = {'verdict': r['verdict'], 'band': judged.get(eid, (None,))[0],
                          'deduction': (judged.get(eid, (None, 0))[1] or 0) if r['verdict'] == 'FAIL' else 0,
                          'source': ('program' if r.get('program_proof') else 'judge') + '@' + source[eid]}
        pipe_table = {k: {'deduction': v['deduction']} for k, v in final.items()}
        records = []
        for eid, (verdict, band, value, reason) in ADJ.get(model, {}).items():
            assert eid in final, (model, eid)
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (model, eid)
            records.append({'evidence_id': eid, 'pipeline': {**final[eid], 'verdict': rows[eid]['verdict']},
                            'verdict': verdict, 'band': band, 'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'agent_review'}
        unresolved = [k for k, v in final.items() if v['verdict'] not in ('PASS', 'FAIL', 'DUPLICATE')]
        assert not unresolved, (model, unresolved)
        unpriced = [k for k, v in final.items() if v['verdict'] == 'FAIL' and not v['deduction']]
        assert not unpriced, (model, unpriced)
        pipe_modules, pipe_d = module_scores(pipe_table)
        modules, d = module_scores(final)
        counts = lambda table: {k: sum(v['verdict'] == k for v in table.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')}
        out['subjects'][model] = {
            'runs': sorted(set(source.values())),
            'pipeline': {'counts': counts({k: {'verdict': r['verdict']} for k, r in rows.items()}),
                         'failed_gates': failed_gates,
                         'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'adjudications': records,
            'final_counts': counts(final),
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'USER_CONFIRMED_ADJUDICATIONS',
            'confirmation': '用户 2026-12-22 09:33Z 回复“定下”，确认第二遍复核的改判和分数'}
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score'], x['deductions']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'], s['pipeline']['modules_unresolved_as_zero'],
              '| adj', len(s['adjudications']), s['final_counts'])


if __name__ == '__main__':
    main()
