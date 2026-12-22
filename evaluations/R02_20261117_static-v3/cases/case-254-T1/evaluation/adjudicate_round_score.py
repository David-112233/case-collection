"""Case-254 R02 round score (2026-12-22, rules manual_v1 frozen 09:16Z): Claude review + module scoring (0 API).

Judge runs (Light Judge 1.2.2, qwen3.8-max, same Judge for all subjects):
- kimi-k3: paid_runs/kimi-k3 (release_candidate_01). 147 conditions answered for 2.434 CNY; the last batch's
  reservation would have passed the 3 CNY per-output cap, so 41 conditions were never sent and are judged here.
- qwen3.8-max: paid_runs/qwen3.8-max (rc01; batch 9 refused with HTTP 400) + qwen3.8-max_retry02
  (rc01, --evidence-file preparation/supplement_qwen3.8-max.json; user 09:41Z "接口已经恢复。用接口判") +
  qwen3.8-max_retry03 (release_candidate_02, preparation/supplement2_qwen3.8-max.json; user 09:51Z
  "按没计费，继续接口判": the three requests refused with HTTP 400 count 0 CNY, ledgers untouched).
- deepseek-v4-pro-0813: paid_runs/deepseek-v4-pro-0813 (first batch refused, 400) + _retry02 (refused again,
  400, nothing answered) + _retry03 (rc01, supplement_) + _retry04 (rc02, supplement2_).
Only conditions without a Judge answer were resent; the combined verdict takes each condition from the latest run
that sent it. Run directories are not modified.

Scoring (rules eval_rules.json score_modules; caps M1 0.5 / M2 3.0 / M3 3.0 / M4 3.5):
- Each FAIL keeps the Judge's in-band value unless overridden in ADJ; Claude's values use the same bands
  (light 0.25-0.75 / medium 0.75-1.25 / severe 1.25-1.75).
- Review principles (as the case-243 second pass the user confirmed): what cannot be seen is not charged by itself;
  a downstream condition of a confirmed-missing part fails at the light floor 0.25 (DEC-029); one fact is
  charged once (attribution_policy).
- UNRESOLVED rows are decided in ADJ; none may remain.
- D = sum over modules of max(0, cap - module deductions); Final = max(0, D - 2 x ordinary gate violations).
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed the scores and all 136 adjudications on 2026-12-22 11:13Z ("确认分数").
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
RUNS = {'kimi-k3': ['kimi-k3'],
        'qwen3.8-max': ['qwen3.8-max', ('qwen3.8-max_retry02', 'supplement_'), ('qwen3.8-max_retry03', 'supplement2_')],
        'deepseek-v4-pro-0813': ['deepseek-v4-pro-0813', ('deepseek-v4-pro-0813_retry03', 'supplement_'),
                                 ('deepseek-v4-pro-0813_retry04', 'supplement2_')]}
P = lambda reason: ('PASS', None, 0, reason)
F = lambda band, value, reason: ('FAIL', band, value, reason)
DEP = '下游条件：上游部件已确认缺失（{}），按依赖政策（DEC-029）判 FAIL，取轻档下沿 0.25'

KIMI = {
    'SR-01.C8': F('medium', 1.0, 'SVG 用 viewBox 1280×900 加 preserveAspectRatio slice，1600×900 下整幅画等比放大 1.25 倍并裁掉上下各约 112px：灯塔、礁石、远山、海面高度、帆船、月亮、水波纹全部变大。中档 1.0'),
    'SR-02.C3': P('1600 宽下星星随画面放大铺满全宽，右侧新增区域也有星星'),
    'SR-03.C3': P('月亮右缘离页面右边缘 1280 宽约 83px（6.5%）、1600 宽约 104px，随宽度变大，未贴边也非固定'),
    'SR-03.C4': F('medium', 0.75, '复核：Judge 判 PASS 与源码不符。月亮直径 90px，塔身宽只有 40–56px，月亮比塔身宽，条文列为不满足。中档下沿 0.75'),
    'SR-04.C2': P('远山组右端伸到页面右边缘（最右一座底边到 1300），没有远离右边缘'),
    'SR-04.C10': F('medium', 0.75, '复核：最高一座露出海平线 240px，塔身高 320px，约为塔身的四分之三，超过条文上限一半。中档下沿 0.75'),
    'SR-04.C14': F('medium', 1.0, '复核：四座山的顶角约 53°–64°（半底宽 120、高 240 等），明显小于直角，属“尖锐细高”。中档 1.0'),
    'SR-06.C5': P('1600 宽下水波纹随画面放大铺满整个海面宽度'),
    'SR-07.C1': F('medium', 0.75, '1280×900 下礁石在左下角、左端伸出、底边贴页面底边；但 1600×900 下 slice 裁掉画面下部，礁石（y 830–900）整块落在视口之外，看不到。按“两个视口下都有”判 FAIL，中档下沿 0.75'),
    'SR-07.C6': F('medium', 1.0, '复核：礁石右侧边从 (384,846) 斜到 (352,900)，是向左下斜，底边比顶面短，条文列为不满足。中档 1.0'),
    'SR-07.C9': F('light', 0.5, '复核：顶面亮边上的深色投影宽 102px（x 150–252），塔底只有 56px，约 1.8 倍，不算“与塔底相当”。轻档 0.5'),
    'SR-08.C2': P('帆船左端 1280 宽在 620（约 48%），1600 宽约 775（约 48%），随宽度右移'),
    'SR-08.C7': F('light', 0.5, '复核：两面帆底边都在 y=810，船身顶边也在 y=810，帆直接坐在船身上，没有细缝。轻档 0.5'),
    'SR-08.C11': F('medium', 0.75, '复核：左帆高 110px，船身高 16px，约 6.9 倍，超过条文上限 5 倍。中档下沿 0.75'),
    'SR-08.C13': F('medium', 1.0, '复核：两面帆的竖直直角边都在左侧（左帆 x=620、右帆 x=676），斜边都朝右，两面朝同一方向，条文列为不满足。中档 1.0'),
    'SR-08.C18': F('light', 0.5, '复核：船身右端在 x=700，右帆右端在 x=716，船身没有比右帆伸出更多。轻档 0.5'),
    'SR-10.C1': F('severe', 1.25, '灯塔塔底在 y=720（海平线上），礁石顶面在 y=830，灯塔没有立在礁石上，悬在海平线处；1600 宽下礁石还看不到。重档下沿 1.25'),
    'SR-10.C2': F('light', 0.5, '复核：灯塔没站在礁石上（已由 SR-10.C1 扣）；水平方向塔身中线在 200，礁石右端 384，右侧留出约 2.8 个塔身宽，也不是“靠右只留半个塔身宽”。轻档 0.5'),
    'SR-10.C3': F('light', 0.5, '复核：灯塔连同屋顶从尖杆 y=306 到塔底 720，高 414px，约为页面高度 0.46，不到一半，条文列为不满足（接近界线）。轻档 0.5'),
    'SR-10.C14': F('medium', 1.0, '复核：条纹图案 patternTransform="rotate(-40)"，3 倍渲染下条纹从左上斜向右下，与条文要求的左下到右上相反。中档 1.0'),
    'SR-11.C17': F('light', 0.5, '复核：台阶横线从 y=694 画到 718，占门连台阶（684–720）的约 72%，门只露出上面 10px，条文要求约三分之一。轻档 0.5'),
    'SR-12.C3': P('栏杆宽 48px，灯室宽 36px，略宽'), 'SR-12.C4': P('栏杆高 14px，灯室高 28px，约一半，明显矮于灯室'),
    'SR-12.C5': P('栏杆里九个浅黄小方格，由深色竖条隔开'),
    'SR-12.C6': F('medium', 0.75, '灯室高 28px、宽 36px，高约为宽的 0.78，接近方形，条文列为不满足。中档下沿 0.75'),
    'SR-12.C7': P('四块玻璃'), 'SR-12.C8': P('玻璃之间和两端共五根深色竖柱'), 'SR-12.C9': P('玻璃浅黄到灰紫渐变'),
    'SR-12.C10': P('栏杆框、竖柱、屋顶、窗户、门都是深藏青 #0a1230'), 'SR-12.C11': P('小方格 #f8e8a0、玻璃上部 #fff8c8，浅黄'),
    'SR-12.C12': P('窗台线和台阶横线 #b8a8d8，浅紫'), 'SR-12.C13': P('灯室四周椭圆径向渐变光晕，向外消散'),
    'SR-12.C14': P('光晕浅黄 #fff8c8'), 'SR-12.C15': P('光晕向外约 13–27px，与灯室高 28px 相当'),
    'SR-12.C16': P('屋顶底边 56px，比灯室 36、栏杆 48 都宽，两端挑出'), 'SR-12.C17': P('屋顶高 34px，约为灯室高的 1.2 倍'),
    'SR-12.C18': P('等腰三角形屋顶'), 'SR-12.C19': P('顶尖深色小圆球 r=3.5'), 'SR-12.C20': P('圆球上竖一根细短尖杆'),
    'SR-12.C21': P('屋顶斜向渐变到右下灰黄 #8a8a7a'),
    'SR-13.C1': P('光束从灯室右侧 (218, 358–386) 射向页面右侧'), 'SR-13.C2': P('光束伸到 x=1300，两个视口都伸出右边缘'),
    'SR-13.C3': P('光束在 SVG 最后画，盖在月亮上'), 'SR-13.C4': P('光束上沿在 x=1152 处约 y=275，穿过月亮下半部（225–315）'),
    'SR-13.C5': P('起点高 28px，与灯室高相同，接近灯室连栏杆'), 'SR-13.C6': P('右边缘处宽约 212px，约为起点 7.6 倍，未超过 8 倍'),
    'SR-13.C7': P('上沿上升约 5.1°'), 'SR-13.C8': P('下沿向右下约 4.9°，未超过 8°'), 'SR-13.C9': P('上下两边都是直线'),
    'SR-13.C10': P('边缘清晰'), 'SR-13.C11': P('近灯室一段 #fff8b0，亮浅黄'), 'SR-13.C12': P('近灯室不透明度 0.95，挡住天空'),
    'SR-13.C13': P('往右渐淡，远端带灰浅黄'), 'SR-13.C14': P('远段半透明，月亮和星星透得出来'),
}

QWEN = {
    'SR-01.C7': F('medium', 1.0, '复核：Judge 判 PASS 与画面不符。塔身条纹每两条色带之间留着没填色的空隙（fillRect 间距是 2 倍条宽），后面的天空和星星从空隙透出来，塔身下部能看到浅天蓝的天空，条文列为不满足。中档 1.0'),
    'SR-01.C8': F('light', 0.25, '礁石宽度写成 0.3×页面宽，1600 宽下变宽；灯塔、远山、帆船、月亮、水波纹、海面高度都按页面高度定，不变。只错一个成员，轻档下沿 0.25'),
    'SR-02.C3': P('星星横坐标按页面宽度分布，1600 宽下铺满全宽'),
    'SR-02.C4': P('复核：星星先画、海面远山月亮后画；塔身范围内能看到星星，是因为塔身条纹之间透空，这一事实已由 SR-01.C7 扣分，这里不重复扣'),
    'SR-03.C3': P('月亮中心在 0.9W，右缘离右边缘 1280 宽约 82px，1600 宽约 114px，随宽度变大'),
    'SR-04.C2': P('远山组右端在 0.98W 处，只留约 2% 页面宽的空隙'),
    'SR-04.C7': F('light', 0.5, '复核：最小一座的山顶在 x≈1118，在第三座山顶（≈1042）右边，不在第二、三座之间。轻档 0.5'),
    'SR-06.C1': P('复核：源码画了 30 条；左侧 30% 被礁石挡住，其余可见约 16 条，未少于条文下限十条'),
    'SR-06.C2': P('水波纹按种子数散布在海面各处，高低错落'), 'SR-06.C5': P('横坐标按页面宽度分布，1600 宽下右侧新增海面也有'),
    'SR-07.C1': P('两个视口下礁石都在左下角，左端伸出（x=−10），底边到页面底'),
    'SR-07.C9': P('塔底的深色投影与礁石同色，而亮边本身看不出（已由 SR-07.C8 扣），投影无从分辨；看不见的不因此再扣'),
    'SR-07.C10': P('同上，投影左端斜切画在源码里但看不出，不再扣'),
    'SR-08.C2': P('帆船左端在 0.48W，随宽度右移'),
    'SR-09.C1': P('复核：船身右端起有一条 2px、透明度 0.3 渐隐的浅紫白水痕向右拖出（1600 宽截图 y≈809 可见），Judge 漏看'),
    'SR-09.C2': P('水痕长 2.2 倍船宽，约为船身的两倍'), 'SR-09.C3': P('水痕 2px，细条'), 'SR-09.C4': P('水平'),
    'SR-09.C5': P('浅紫白 rgba(210,200,240)'), 'SR-09.C6': P('半透明，0.3 渐到 0'),
    'SR-10.C1': P('两个视口下灯塔都立在左下角礁石上'),
    'SR-10.C5': P('看得到的顺序是屋顶、灯室、塔身，少了灯室下面的栏杆；缺栏杆这一事实由 SR-12.C1 扣，这里不重复扣'),
    'SR-10.C13': F('light', 0.5, '复核：条纹按“浅、空、深、空”画，空隙透出天空，看上去浅色带窄、深色区约为浅色带的三倍宽，宽度不相同。轻档 0.5'),
    'SR-11.C11': P('门下沿离塔底还有约 22px，但这段本该是台阶；台阶看不出的事实由 SR-11.C16 扣，这里不重复扣'),
    'SR-11.C16': F('medium', 0.75, '台阶横线按 22px 间距画在 y 572–660，大部分穿过门和门上方的塔身，门下面只剩塔底一条；看不出门下有台阶。中档下沿 0.75'),
    **{e: F('light', 0.25, DEP.format('门下的台阶看不出，SR-11.C16')) for e in ('SR-11.C17', 'SR-11.C18', 'SR-11.C19', 'SR-11.C20')},
    'SR-12.C1': F('medium', 0.75, '复核：Judge 判 PASS 与画面不符。栏杆画在灯室上方（railTopY = 灯室顶 − 栏杆高），又被屋顶盖住，3 倍渲染下只在屋顶两角露出两点黄色；灯室直接坐在塔身上，看不到灯室下面的栏杆。中档下沿 0.75'),
    **{e: F('light', 0.25, DEP.format('灯室下方没有栏杆，SR-12.C1')) for e in ('SR-12.C2', 'SR-12.C3', 'SR-12.C4', 'SR-12.C5')},
    'SR-12.C13': F('medium', 0.75, '复核：光晕用径向渐变填一个 3 倍灯室宽、3 倍灯室高的矩形，上下边处透明度还没降到 0，画面上是一个有清晰上下边的灰黄方框（1600 宽截图 y≈48 和 155 两条横边），条文列为不满足。中档下沿 0.75'),
    'SR-12.C21': P('屋顶右下有一层到 rgba(200,190,150,0.2) 的渐变，放大可见'),
    'SR-13.C2': P('光束终点在 W+200，两个视口都伸出右边缘'),
}

DEEP = {
    'SR-01.C8': F('medium', 1.0, '复核：Judge 判 PASS 与源码不符。灯塔容器宽 12vw、礁石宽 30vw、帆船 12vw、月亮 7vw，1600 宽下都放大 1.25 倍；远山也按宽度百分比。多数成员出错，中档 1.0'),
    **{e: F('light', 0.25, DEP.format('远山整组没有画出来，SR-04.C1')) for e in
       ('SR-04.C2', 'SR-04.C3', 'SR-04.C4', 'SR-04.C5', 'SR-04.C6', 'SR-04.C7', 'SR-04.C8', 'SR-04.C9', 'SR-04.C10',
        'SR-04.C11', 'SR-04.C12', 'SR-04.C13', 'SR-04.C14', 'SR-04.C15', 'SR-04.C16', 'SR-04.C17', 'SR-04.C18', 'SR-04.C19')},
    'SR-07.C6': F('medium', 0.75, '复核：礁石是带右上圆角的矩形，右侧边竖直，条文列为不满足。中档下沿 0.75'),
    'SR-07.C9': F('light', 0.5, '复核：顶面亮边（inset 2px）整条连续，塔底处没有深色投影挡住。轻档 0.5'),
    'SR-07.C10': F('light', 0.25, DEP.format('塔底没有投影，SR-07.C9')),
    'SR-08.C7': F('light', 0.5, '复核：两面帆都倒过来画（直角在上方外侧），帆的下端是尖角，直接碰到船身顶边，没有细缝。轻档 0.5'),
    'SR-08.C13': F('medium', 1.0, '复核：Judge 判 PASS 与画面不符。左帆 clip-path (0 0, 100% 0, 0 100%)、右帆 (100% 0, 0 0, 100% 100%)，两面都是上宽下尖的倒三角，竖直直角边在两侧外缘、背对背，斜边朝中间下方。中档 1.0'),
    'SR-08.C18': F('light', 0.5, '复核：船身顶边只到 85% 宽，右帆右端在 100%，船身没有比右帆伸出更多。轻档 0.5'),
    'SR-08.C19': F('light', 0.5, '复核：船身 clip-path (0 0, 85% 0, 100% 100%, 0 100%)，斜切在右端、左端竖直，顶边比底边短，与条文相反。轻档 0.5'),
    'SR-08.C20': F('light', 0.25, '船身右端是斜边、不竖直；与 SR-08.C19 同是船身左右画反，同一事实只按轻档下沿 0.25 计'),
    'SR-09.C8': P('复核：船身底边下紧贴一块 skewX(−15°) 的深色渐变倒影（3 倍渲染下可见），Judge 判“几乎不可见”过严'),
    'SR-09.C9': P('倒影宽为船身的 90%，与船身相当'),
    'SR-09.C10': F('medium', 0.75, '倒影露出船底的部分只有约 9px，整船高约 95px，约十分之一，是细细一条。中档下沿 0.75'),
    'SR-09.C11': P('skewX 的平行四边形，左右两边斜'), 'SR-09.C12': P('skewX(−15°)，两边向左下倾斜'),
    'SR-09.C13': P('倒影颜色 #1a1c3a，深藏青'), 'SR-09.C14': P('上端最深、向下渐变到透明'),
    'SR-10.C2': F('medium', 0.75, '复核：礁石 0–384px，塔身 125–233px，中线约在礁石的 47% 处，右侧留出约 1.4 个塔身宽，属于“立在礁石中间”。中档下沿 0.75'),
    'SR-10.C14': F('medium', 1.0, '复核：Judge 判 PASS 与画面不符。repeating-linear-gradient(40deg) 的条纹垂直于 40° 方向，3 倍渲染下从左上斜向右下，方向相反。中档 1.0'),
    'SR-12.C8': F('light', 0.5, '复核：每块玻璃左右各有一条 2px 深色边，玻璃之间露出灯室底色，画面上是四对八根细线，不是五根竖柱。轻档 0.5'),
    'SR-12.C16': F('light', 0.5, '复核：屋顶宽 60%，栏杆宽 70%，屋顶底边比栏杆窄，条文要求比灯室和栏杆都略宽。轻档 0.5'),
    'SR-12.C21': F('light', 0.25, '屋顶是一整块 #1a1c3a，没有右下浅灰黄过渡。小细节，轻档下沿 0.25'),
    'SR-13.C2': F('medium', 1.0, '光束元素宽 300%、居中在灯塔上，向右只伸到约 0.32 页宽就淡没，没有伸出右边缘。Judge 1.3 改中档 1.0（方向问题已由 SR-13.C1 扣）'),
    'SR-13.C3': P('光束伸不到月亮，层次无从判断；z-index 光束在月亮之上。看不见的不因此判不满足'),
    'SR-13.C4': F('medium', 0.75, '光束碰不到月亮，条文列为不满足；根源是光束太短（SR-13.C2），中档下沿 0.75'),
    'SR-13.C6': F('medium', 1.0, 'clip-path (0 0, 100% 15%, 100% 85%, 0 100%) 让光束往右变窄（终点约为起点 0.7 倍），不是张开到约 4 倍。中档 1.0'),
    'SR-13.C12': F('medium', 0.75, '复核：光束最亮、不透明的一端在元素最左（页面左边缘外侧），灯室附近处在渐变 30%–70% 段，透明度约 0.2–0.5，一出灯室就是半透明。中档下沿 0.75'),
    'SR-13.C14': P('复核：远段透明度 0.05–0.2，能透出天空和星星；碰不到月亮已由 SR-13.C4 扣，这里不重复扣'),
}

ADJ = {'kimi-k3': KIMI, 'qwen3.8-max': QWEN, 'deepseek-v4-pro-0813': DEEP}


def load(run):
    rows = {r['evidence_id']: r for r in json.loads((HERE / 'paid_runs' / run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
    score = json.loads((HERE / 'paid_runs' / run / 'score_result.json').read_text(encoding='utf-8'))
    judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
    gates = json.loads((HERE / 'paid_runs' / run / 'gate_results.json').read_text(encoding='utf-8'))
    return rows, judged, gates


def module_scores(table):
    mods, d = [], 0
    for mod in MODULES:
        ded = round(sum(v['deduction'] for k, v in table.items() if k.rsplit('.', 1)[0] in mod['requirements']), 2)
        got = max(0, mod['cap'] - ded)
        d += got
        mods.append({'id': mod['id'], 'name': mod['name'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
    return mods, round(d, 2)


def main():
    out = {'case_id': 'case-254', 'round': 'R02_20261117_static-v3',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 09:16Z 冻结，188 条，M1 0.5 / M2 3.0 / M3 3.0 / M4 3.5）',
           'severity': 'Judge 同步给出档内值（continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各输出的整页图、3 倍重渲染和输出源码；运行目录未改动',
           'subjects': {}}
    for model, runs in RUNS.items():
        rows, judged, gates = load(runs[0])
        source = {k: runs[0] for k in rows}
        for run, prefix in runs[1:]:
            subset = json.loads((HERE / 'preparation' / f'{prefix}{model}.json').read_text(encoding='utf-8'))['evidence_ids']
            rows2, judged2, _ = load(run)
            for eid in subset:
                rows[eid], judged[eid], source[eid] = rows2[eid], judged2.get(eid, (None, 0)), run
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        final = {eid: {'verdict': r['verdict'], 'band': judged.get(eid, (None,))[0],
                       'deduction': (judged.get(eid, (None, 0))[1] or 0) if r['verdict'] == 'FAIL' else 0,
                       'source': source[eid]} for eid, r in rows.items()}
        pipe = {k: {'deduction': v['deduction']} for k, v in final.items()}
        records = []
        for eid, (verdict, band, value, reason) in ADJ[model].items():
            assert eid in final, (model, eid)
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (model, eid)
            records.append({'evidence_id': eid, 'pipeline': {**final[eid]}, 'verdict': verdict, 'band': band,
                            'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'agent_review'}
        unresolved = [k for k, v in final.items() if v['verdict'] not in ('PASS', 'FAIL')]
        assert not unresolved, (model, unresolved)
        assert not [k for k, v in final.items() if v['verdict'] == 'FAIL' and not v['deduction']], model
        pipe_modules, pipe_d = module_scores(pipe)
        modules, d = module_scores(final)
        counts = lambda t: {k: sum(v['verdict'] == k for v in t.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')}
        out['subjects'][model] = {
            'runs': [r if isinstance(r, str) else r[0] for r in runs],
            'pipeline': {'counts': counts({k: {'verdict': r['verdict']} for k, r in rows.items()}),
                         'failed_gates': failed_gates, 'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'adjudications': records, 'final_counts': counts(final),
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'USER_CONFIRMED_ADJUDICATIONS',
            'confirmation': '用户 2026-12-22 11:13Z 回复“确认分数”，确认复核后的分数和全部改判'}
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score'], x['deductions']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'],
              [(x['id'], x['score']) for x in s['pipeline']['modules_unresolved_as_zero']], '| adj', len(s['adjudications']), s['final_counts'])


if __name__ == '__main__':
    main()
