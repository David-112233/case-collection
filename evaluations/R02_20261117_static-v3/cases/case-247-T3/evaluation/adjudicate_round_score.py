"""Case-247 R02 round score (2026-12-22, rules manual_v1 frozen 09:17Z): Agent review + module scoring (0 API).

Judge runs (Light Judge 1.2.2, qwen3.8-max, same Judge for all subjects, release_candidate_01): paid_runs/<model>.
Each run stopped at the per-output 3 CNY cap (kimi 2.46, qwen 2.50, deepseek 2.28 settled): the runtime split every
fixed 16-condition batch into two requests, so the last batches were never sent (kimi 52, qwen 44, deepseek 45
conditions). User 2026-12-22 10:06Z, asked whether to raise the cap for a supplementary run or let Claude judge them:
"我来判". Claude judged every condition the pipeline left UNRESOLVED (never sent, a Judge UNRESOLVED, or blocked
captures) and reviewed the Judge's PASS/FAIL, from the run captures, 4-8x re-renders with the same SwiftShader flags,
clicks on each output's own buttons and the output source. Run directories are not modified.

Scoring (rules eval_rules.json score_modules; caps M1 0.5 / M2 1 / M3 0.5 / M4 8):
- Each FAIL keeps the Judge's in-band value unless overridden in ADJ; an Agent value uses the same bands
  (light 0.25-0.75 / medium 0.75-1.25 / severe 1.25-1.75).
- Dependency policy model-dependency-fail/1.0 (DEC-029): a downstream condition fails when its upstream object is
  confirmed missing (rules dependency_policy); such rows take the light floor 0.25. One fact is charged once.
- D = sum over modules of max(0, cap - module deductions); Final = max(0, D - 2 x ordinary gate violations).
- First pass 10:12Z (kimi 1.7, qwen 0, deepseek 0.5). Rong 10:13Z "再复核一遍": second pass (one fact charged once -> DUPLICATE,
  consequences of an already charged fact at the light floor 0.25, Judge PASS re-checked against the source geometry).
- Second pass 10:20Z (kimi 1.2, qwen 0.25, deepseek 0.5). Rong 11:04Z "再复核一遍": third pass checked every kimi PASS against the
  SVG source coordinates (kimi is the only output whose score depends on it); qwen/deepseek module totals re-checked.
- Third pass 11:06Z (kimi 0.5, qwen 0.25, deepseek 0.5). Rong 11:07Z "再复核一遍": fourth pass looked for over-tight verdicts
  (kimi shadow measured pixel by pixel, invisible monitor stands charged once) and re-checked the PASS items that carry
  qwen's and deepseek's points.
- Status AGENT_ADJUDICATED_PENDING_USER_CONFIRMATION until Rong confirms. Rong 2026-12-22T11:08:53Z "确认" → USER_CONFIRMED (fourth pass final).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')
ALL_IDS = [r['id'] + '.' + c['id'] for r in RULES['static_requirements'] + RULES['dynamic_requirements']
           for c in r['mandatory_evidence']]


def ids(*prefixes):
    return [e for e in ALL_IDS if any(e == p or e.startswith(p + '.') for p in prefixes)]


def P(reason):
    return ('PASS', None, 0, reason)


def F(band, value, reason):
    return ('FAIL', band, value, reason)


# ---------------------------------------------------------------- kimi-k3
K_BTN = ('kimi 的两个 button 没有加 .btn 类，样式不生效：两个 16×21 的默认空白按钮挤在页面左上角，图标不显示。'
         '右下角确认没有按钮（SR-02.C1 已判 FAIL），按依赖政策下游判 FAIL，取轻档下沿 0.25；M2 已扣到 0，不影响得分')
K_OK = '复核：kimi 用 SVG 画出整间房，4 倍重渲染可见此项与条文相符'
K_NIGHT = ('点 kimi 自己的灯光按钮（左上角那个）后的夜间画面，4 倍重渲染与源码夜间配色（body.night）都与条文相符。'
           '自动采证的定位器只在右下角找按钮，没找到，属评测侧缺口，由 Claude 补判')
KIMI = {
    'SR-01.C2': P('复核：Judge 说左上角两个白块是多余控件。那是 kimi 放错位置的两个必需按钮，已在 SR-02 扣分；同一事实只扣一次，本条改判 PASS'),
    'SR-02.C6': F('light', 0.25, K_BTN),
    'SR-03.C2': F('light', 0.25, '第四遍复核：Judge 的 0.5 偏紧。整页图逐像素看，阴影从地板前角正下方（y≈436）就开始变暗，'
                                 '和地板连着，主要在前面两条边下方，不是“远离地板”；只是椭圆比地板宽约四成，比“略大”大了一些。取轻档下沿 0.25'),
    'SR-04.C6': P('500×800 下房间宽约 150px（0.3×500），1280×800 下约 240px（0.3×800），按较短一边等比缩放，形状不变'),
    'SR-04.C7': P('两个视口下房间都完整显示在页面内，没有被裁掉'),
    'SR-04.C11': F('light', 0.25, '第三遍复核：源码墙高 150、地板边长 240（墙沿坐标 260→500），墙高约为地板边长的 0.63，'
                                  '明显矮于“略小于地板边长”，但不到条文列出的“明显矮于一半”。第二遍写的“约一半”是屏幕长度的量法，已更正；取轻档下沿 0.25'),
    'SR-05.C5': F('light', 0.5, '复核：Judge 判 PASS 过松。地板木条画成屏幕上的水平线（接缝是竖线），不沿左墙方向（屏幕上约 −27°），'
                                '也不沿右墙，属于斜铺。木条和接缝本身都有，轻档 0.5'),
    **{e: P(K_OK) for e in ids('SR-17.C2', 'SR-17.C3', 'SR-17.C4', 'SR-17.C5', 'SR-18', 'SR-19')},
    'SR-18.C5': P('第三遍复核：右侧是两颗浅粉色键帽（源码 c-keyP 两块），只有一排；条文“几列”从宽判'),
    'SR-18.C4': P('复核：键帽画成一排白色短块，6 倍渲染能分出一颗颗，从宽判'),
    **{e: P(K_OK) for e in ids('SR-20.C1', 'SR-20.C2', 'SR-20.C3', 'SR-20.C4', 'SR-20.C5', 'SR-20.C6', 'SR-20.C7')},
    'SR-20.C8': F('light', 0.5, '灯板是一块水平的扁平长方板（源码 c-lampH 两块平行四边形，与墙同向平放），看不出向墙和上方倾斜'),
    'SR-21.C1': P(K_OK), 'SR-21.C2': P(K_OK),
    'SR-21.C3': F('light', 0.5, '椅子在书桌远离左墙那一端之外（按源码坐标沿书桌长边投影，椅子中心在书桌末端再往外约四成桌长），不在书桌中部前方'),
    'SR-21.C4': F('light', 0.5, '椅子朝着房间后方墙角（靠背背面和熊头标志正对观者），不朝向沿左墙摆放的书桌'),
    **{e: P(K_OK) for e in ids('SR-22')},
    'SR-22.C9': F('light', 0.25, '靠背画成竖直的平面，看不出后仰'),
    **{e: P(K_OK) for e in ids('SR-23')},
    'DR-01.C1': P('源码没有任何 animation 或持续变化的脚本；默认、夜间、缩放三种状态 2 秒间隔重渲染相同'),
    'DR-01.C3': P('切换只改 body 的类名，源码唯一的 transition 是 .sh-sign{transition:none}，点击后立即到达新状态'),
    'DR-02.C1': P(K_NIGHT + '：夜间背景 #0d1526 深藏青'),
    'DR-02.C2': P(K_NIGHT + '：再点回到浅天蓝'),
    **{e: F('light', 0.25, K_BTN) for e in ids('DR-03')},
    **{e: P(K_NIGHT) for e in ids('DR-04')},
    'DR-04.C8': P(K_NIGHT + '：源码注释“11 slats”，11 条木条'),
    'DR-05.C1': F('medium', 1.0, '点缩放后只是把整间房按 2.05 倍放大并下移（#stage scale(2.05)），仍看到整间房，书桌和显示器远没有横向铺满画面'),
    'DR-05.C2': F('medium', 1.0, '缩放后仍是 45 度斜视的同一视角，没有转成正对左墙'),
    'DR-05.C3': F('light', 0.25, '缩放后主显示器在画面左上方的房间里，不在画面中部。这是没有做出正对书桌的近景（C1、C2）的直接结果，第二遍复核取轻档下沿 0.25'),
    'DR-05.C4': F('light', 0.25, '缩放后看不到横贯画面下部的桌面前沿，画面下部是地板和投影。同样是没做出近景的结果，第二遍复核取轻档下沿 0.25'),
    'SR-14.C1': F('medium', 1.0, '第二遍复核：Judge 判 PASS 过松，第一遍也漏看。源码书桌台面四角 (320,300)(500,390)(428,426)(248,336)，'
                                 '长边沿 (2,1) 方向，与右墙平行；左墙沿 (−2,1)。书桌只有一个短边挨着左墙，整张桌子从左墙伸进房间，'
                                 '不是“长边贴着左墙”。中档 1.0'),
    **{e: ('DUPLICATE', None, 0, '第二遍复核：书桌垂直于左墙（SR-14.C1 已扣），本条的偏差是同一事实的结果，不再重复扣分')
       for e in ('SR-14.C2', 'SR-16.C4', 'SR-16.C5')},
    'SR-14.C12': P('第三遍复核：横脚沿 (2,1) 方向，确实与左墙垂直，按字面满足（第二遍记为重复，改回 PASS）'),
    'SR-08.C4': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码牌子沿墙宽 80、高 28（多边形 458,168 378,208 378,236 458,196），'
                                '宽约为高的 2.9 倍，是条文列为不满足的“很扁的长条”，不是约 1.5 倍。轻档 0.5'),
    'SR-09.C4': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码画板沿墙宽 64、高 40（680,300 744,332 744,372 680,340），宽高比 1.6，是横长方形，不是正方形。轻档 0.5'),
    'SR-10.C2': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码搁板在 x=700 处离地 140（右墙地线 y=400，墙顶 y=250，搁板 y≈260），'
                                '约为墙高的 0.93，贴近墙顶，不是约三分之二。轻档 0.5'),
    'SR-14.C5': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码注释写桌面高度取 96（墙高 150，作者把三分之一误算成 100），'
                                '画面上桌面约在左墙高度的 0.55–0.64，不是约三分之一。轻档 0.5'),
    'SR-14.C11': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码每条桌腿只有一块贴地横脚和一个 12×6 的小块（330,402…），'
                                 '没有从地面立到桌面下的竖直方柱，桌面看起来悬空。两条腿都一样，轻档 0.5'),
    'SR-14.C13': F('light', 0.25, '第三遍复核：横脚长 40（沿墙坐标），桌面进深 80，约为进深的一半，不是约四分之三。轻档下沿 0.25'),
    'SR-16.C6': F('light', 0.5, '第三遍复核：Judge 判 PASS 过松。源码主显示器下沿（y 331–392）落在桌面上，立柱从 352 画到 306，整根被屏幕挡住、只在屏幕上沿露出一小截；'
                                '下沿没有高出桌面，也看不到下方露出的立柱。轻档 0.5'),
    **{e: ('DUPLICATE', None, 0, '第四遍复核：两根立柱都存在于源码，主显示器的立柱被屏幕挡住（已在 SR-16.C6 扣），竖屏的立柱被椅子挡住；'
                                  '立柱看不见，它是否两台都有、是否偏左都看不出，是同一事实，不再单独扣分（第三遍各扣 0.25，过紧）')
       for e in ('SR-16.C7', 'SR-16.C8')},
    'SR-21.C5': F('light', 0.75, '第三遍复核：源码椅子从轮子 y≈528 到头枕顶 y=330，约 170–200 个单位，比墙高 150 还高；画面上椅子明显高过墙的一半，接近或超过墙高。'
                                 '比桌面高出不少这一半满足。轻档上沿 0.75'),
    'DR-05.C5': P('缩放时 #chairG display:none，椅子消失'),
    'DR-05.C6': P(K_NIGHT + '：夜间进入缩放仍是夜间配色，台灯光晕可见'),
    'DR-05.C7': P('再点缩放回到默认视角，椅子重新出现'),
}

# ---------------------------------------------------------------- qwen3.8-max
Q_GONE = ('qwen 用 canvas 自绘，默认视角的比例算错：1280×800 和 500×800 下画面都是放大到画布外的几块深色斜面（桌面石材斑点、墙角），'
          '看不到整间房，此部件无法辨认。按依赖政策（房间确认缺失）判 FAIL，取轻档下沿 0.25；M4 已扣到 0，不影响得分')
Q_BTN = ('默认状态 qwen 的图标没有画出来（绘图函数的参数遮住了 ctx，控制台报 ctx.beginPath is not a function），'
         '右下角看不到按钮（SR-02.C1 已判 FAIL），按依赖政策判 FAIL，轻档下沿 0.25；M2 已扣到 0')
QWEN = {
    'SR-01.C2': P('页面上没有标题、说明文字或额外控件；Judge 因画面看不清判 UNRESOLVED，按源码和截图判 PASS'),
    'SR-01.C1': F('light', 0.25, '第二遍复核：源码背景确实是浅天蓝 #87CEEB，但比例算错的画面盖满了整页，两个视口里浅天蓝像素为 0，'
                                 '看到的是深色斜面。页面上确实看不到浅天蓝背景，按未满足计；原因是同一个比例错误（已在 M4 扣），'
                                 '由 Judge 的 1.3 降到轻档下沿 0.25'),
    **{e: F('light', 0.25, Q_BTN) for e in ids('SR-02.C6', 'SR-02.C10', 'SR-02.C11', 'SR-02.C12', 'SR-02.C13', 'SR-02.C14', 'SR-02.C15')},
    **{e: F('light', 0.25, Q_GONE) for e in ids('SR-03', 'SR-04', 'SR-05', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-10',
                                               'SR-11', 'SR-12', 'SR-13', 'SR-14', 'SR-15', 'SR-16', 'SR-17', 'SR-18',
                                               'SR-19', 'SR-20', 'SR-21', 'SR-22', 'SR-23', 'DR-04')},
    'DR-02.C1': P('夜间背景变为接近黑色的深藏青（夜间截图左上角）'),
    'DR-02.C2': P('再点灯光按钮回到初始状态；初始背景被放大的画面遮住已在 SR-01.C1 扣分，不重复扣'),
    'DR-03.C2': P('夜间灯光按钮显示实心圆加一圈短光芒的太阳'),
    'DR-03.C3': F('light', 0.25, Q_BTN + '：白天没有图标可比'),
    'DR-03.C4': P('夜间缩放按钮仍是加号放大镜，位置不变'),
    'DR-03.C5': F('light', 0.5, '再点灯光按钮回到白天后，两个按钮的图标又不显示，没有换回月牙'),
    'DR-03.C7': P('缩放状态下灯光按钮隐藏'),
    'DR-03.C8': F('light', 0.5, '缩放后缩放按钮移到原来灯光按钮的位置（下移约 46px），没有留在原位'),
    'DR-03.C9': P('缩放状态下缩放按钮出现白色圆底'),
    'DR-03.C10': F('light', 0.5, '白天进入缩放时白色圆底里没有图标（夜间缩放才画出减号放大镜）'),
    'DR-03.C11': F('light', 0.5, '退出缩放后灯光按钮的位置是空白，看不到按钮图标'),
    'DR-03.C12': F('light', 0.5, '退出缩放后白底消失，但没有换回加号放大镜，按钮空白'),
    'DR-05.C1': P('缩放后画面是正对书桌的近景，书桌和两台显示器横向铺满画面'),
    'DR-05.C2': P('缩放后视线正对左墙和书桌，房间不再倾斜'),
    'DR-05.C3': P('主显示器在画面中部'),
    'DR-05.C4': P('黑色带斑点的桌面前沿横贯画面下部'),
    'DR-05.C5': P('缩放视图里没有椅子'),
    'DR-05.C6': P('夜间进入缩放保持夜间配色，左侧台灯光晕可见'),
    'DR-05.C7': F('light', 0.25, Q_GONE + '：退出缩放回到看不出房间的默认画面，看不到椅子'),
}

# ---------------------------------------------------------------- deepseek-v4-pro-0813
D_GONE = ('deepseek 的 3D 房间塌缩成页面中间约 15px 的一小团（8 倍重渲染只见一块熊头图片和几道白边），'
          '地板、墙和家具都看不出。按依赖政策（房间确认缺失，SR-04.C1 已判 FAIL）判 FAIL，取轻档下沿 0.25；M4 已扣到 0，不影响得分')
DEEP = {
    'SR-02.C6': P('500×800 下两个按钮与宽屏同样大小'),
    'SR-02.C12': F('light', 0.5, '复核：Judge 判 PASS 与画面不符。月牙鼓起的一边朝左下、缺口朝右上，与条文“鼓起的一边朝右”相反'),
    **{e: F('light', 0.25, D_GONE) for e in ids('SR-04.C6', 'SR-04.C7', 'SR-06', 'SR-07', 'SR-08', 'SR-09', 'SR-16',
                                               'SR-17', 'SR-22', 'SR-23', 'DR-04', 'DR-05')},
    'DR-02.C1': P('夜间背景变为接近黑色的深藏青'),
    'DR-02.C2': P('再点回到浅天蓝'),
    'DR-03.C2': F('light', 0.5, '夜间灯光按钮换成一个黄色实心圆点，没有一圈短光芒'),
    'DR-03.C3': F('light', 0.5, '夜间灯光图标变成黄色，与白天的灰蓝色不同'),
    'DR-03.C4': P('夜间缩放按钮图标、位置不变'),
    'DR-03.C5': P('再点后换回月牙'),
    'DR-03.C6': P('点击序列截图可见：缩放按钮进入缩放并保持，再点回到默认视角（这条没送到 Judge）'),
    'DR-03.C7': P('缩放状态下灯光按钮隐藏'),
    'DR-03.C8': P('缩放按钮在原来的位置（下面那个，与默认相同）'),
    'DR-03.C9': P('缩放状态下缩放按钮出现白色圆底'),
    'DR-03.C10': P('缩放状态下图标换成减号放大镜'),
    'DR-03.C11': P('退出缩放后灯光按钮重新出现'),
    'DR-03.C12': P('退出缩放后白底消失，换回加号放大镜'),
}

ADJ = {'kimi-k3': KIMI, 'qwen3.8-max': QWEN, 'deepseek-v4-pro-0813': DEEP}


def load(run):
    rows = {r['evidence_id']: r for r in json.loads((run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
    score = json.loads((run / 'score_result.json').read_text(encoding='utf-8'))
    judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
    return rows, judged


def module_scores(table):
    mods, d = [], 0
    for mod in MODULES:
        ded = round(sum(v['deduction'] for k, v in table.items() if k.rsplit('.', 1)[0] in mod['requirements']), 2)
        got = max(0, mod['cap'] - ded)
        d += got
        mods.append({'id': mod['id'], 'name': mod['name'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
    return mods, round(d, 2)


def main():
    out = {'case_id': 'case-247', 'round': 'R02_20261117_static-v3',
           'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 09:17Z 冻结，242 条，M1 0.5 / M2 1 / M3 0.5 / M4 8）',
           'user_words': {'budget': 'GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元',
                          'remainder': '我来判（10:06Z，回答提额补判还是由 Claude 判没送出的条件）'},
           'severity': 'Judge 同步给出档内值（continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各输出的整页图、4–8 倍重渲染、点击各输出自己的按钮后的画面和输出源码；运行目录未改动',
           'subjects': {}}
    for model in SUBJECTS:
        rows, judged = load(HERE / 'paid_runs' / model)
        gates = json.loads((HERE / 'paid_runs' / model / 'gate_results.json').read_text(encoding='utf-8'))
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        final = {}
        for eid, r in rows.items():
            final[eid] = {'verdict': r['verdict'], 'band': judged.get(eid, (None,))[0],
                          'deduction': (judged.get(eid, (None, 0))[1] or 0) if r['verdict'] == 'FAIL' else 0,
                          'source': 'program' if r.get('program_proof') else 'judge'}
        pipe_table = {k: {'deduction': v['deduction']} for k, v in final.items()}
        records = []
        for eid, (verdict, band, value, reason) in ADJ[model].items():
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
        counts = lambda table: {k: sum(v['verdict'] == k for v in table.values()) for k in ('PASS', 'FAIL', 'DUPLICATE', 'UNRESOLVED')}
        out['subjects'][model] = {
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
            'status': 'USER_CONFIRMED', 'confirmed_by_user': 'Rong 2026-12-22T11:08:53Z: 确认'}
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score'], x['deductions']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'],
              '| adj', len(s['adjudications']), s['final_counts'])


if __name__ == '__main__':
    main()
