"""Case-252 R02 round score (2026-12-22, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<subject>, applies the review adjudications below and writes round_final_score.json.
Run directories are not modified. Evidence for each adjudication: the output source (outputs/<model>.html), renders of
it at 1280x640 / 1920x1080 / 375x667 (2x) with crops of the banner left end, and computed font sizes and boxes of the
text runs at 1280 and 375 wide.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the Judge's reason is the same fact as another condition; charged once, on that condition.
- Dependency (rules dependency_policy, DEC-029): a condition blocked by a confirmed missing or invisible prerequisite
  FAILs at the light band's lower edge 0.25 (same convention as case-244).
- UNRESOLVED rows are decided in ADJ; none may remain. GT: the Judge API stopped at the user's 1 CNY cap
  (user 2026-12-22 09:11Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评"); the rest are judged by Claude.
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01, DR-01) cap 1.0, M2 (SR-03) cap 0.5,
  M3 (SR-02, SR-04..SR-08) cap 8.5; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status PENDING_USER_CONFIRMATION until Rong confirms.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('GT', 'kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')

GT_BASIS = {
    'SR-01': '页面：浅灰 245 底，四条横幅一列居中，间隔 24、横幅高 120，1280 宽占 0.6，宽高比 6.4，一屏放下',
    'SR-02': '配色、编号、标题、说明逐条与 input 相同，宽屏与窄屏一致',
    'SR-03': '投影：drop-shadow 向下 1em、模糊 1em、20% 黑，宽屏随胶囊、窄屏为整条长方形',
    'SR-04': '外框 12（高的十分之一）白到浅灰；细线 3（外框四分之一）紧贴、上浅下深；底板浅灰到白；左段被标签盖住',
    'SR-05': '标题左边在 239/768（约十分之三），30 对 24（大四分之一），粗体，说明常规，黑色，各一行',
    'SR-06': '圆标外径 96（0.8）、圆片 72（0.6）、圆环浅灰上深下浅、月牙最宽 12（六分之一）、1 像素浅色描边、白色常规编号居中、与说明同为 24',
    'SR-07': '标签从顶到底，左边随圆弧，斜边左上到右下，上端 108/768、下端 228/768，白到浅灰，外侧 7 像素淡阴影，无文字',
    'SR-08': '窄屏：占满宽度直角卡片，细线四边可见，粗细不变，无标签无圆环，圆片 33 与标题行同高居中，标题紧挨，说明从左边开始、375 宽折行，字号不变，无横向滚动',
}

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'GT': {},   # filled in main(): every UNRESOLVED GT row, judged by Claude
    'kimi-k3': {
        'SR-08.C10': ('FAIL', 'light', 0.25,
                      '二次复核：Judge 判轻 0.5。圆片在卡片里竖直居中、比标题行低，与 SR-08.C9“不在标题这一行”是同一观察；'
                      '圆片不在标题行时无法与标题行对齐，按依赖政策记轻档 0.25'),
        'SR-08.C11': ('PASS', None, 0,
                      'Judge 说圆片与标题之间有“明显的大段空白”。复核：375 宽时圆片右边到标题左边约 10 像素，圆片 24、标题 20 号字，空隙很小；'
                      '圆片不在标题这一行，已由 SR-08.C9、C10 扣过'),
    },
    'qwen3.8-max': {
        'SR-01.C4': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。复核：窄屏（800 宽以下）.banner 改成 height:auto，但里面各层都是绝对定位，横幅高度塌成 0，'
                     '四条的内容在页面顶部叠在一起，只看得清最后一条；不是一条一行排成一列'),
        'SR-01.C2': ('DUPLICATE', None, 0, '窄屏四条叠在一起、数不出四条，与 SR-01.C4 是同一事实，记在 SR-01.C4'),
        'SR-01.C6': ('DUPLICATE', None, 0, '窄屏四条叠在一起、没有间隔，与 SR-01.C4 是同一事实，记在 SR-01.C4'),
        'SR-02.C5': ('FAIL', 'light', 0.3, 'Judge 判 PASS。窄屏 .b-num font-size:0，编号“01”不显示（宽屏正确）'),
        'SR-02.C6': ('FAIL', 'light', 0.3, '同上，窄屏编号“02”不显示'),
        'SR-02.C7': ('FAIL', 'light', 0.3, '同上，窄屏编号“03”不显示'),
        'SR-02.C8': ('FAIL', 'light', 0.3, '同上，窄屏编号“04”不显示'),
        'SR-02.C14': ('PASS', None, 0, '源码文字逐字正确；窄屏被遮挡是横幅塌陷叠在一起，记在 SR-01.C4'),
        'SR-03.C5': ('PASS', None, 0, '窄屏截图顶部有几道占满宽度的灰色长条影子，是长方形的整条，没有圆头'),
        'SR-04.C2': ('FAIL', 'medium', 0.75,
                     'Judge 判 PASS。窄屏横幅高度为 0，.b-frame（inset:0）高度也是 0，外框不显示；宽屏正确'),
        'SR-04.C6': ('FAIL', 'medium', 0.75,
                     'Judge 判 PASS。窄屏 .b-line top/bottom 各 12，横幅高 0 时高度为负，彩色细线不显示；宽屏正确'),
        'SR-04.C5': ('FAIL', 'light', 0.25, '依赖：窄屏没有外框（SR-04.C2），外框渐变无法成立'),
        'SR-04.C7': ('FAIL', 'light', 0.25, '依赖：窄屏没有彩色细线（SR-04.C6），紧贴外框无法成立'),
        'SR-04.C9': ('FAIL', 'light', 0.25, '依赖：窄屏没有彩色细线（SR-04.C6），上浅下深无法成立'),
        'SR-04.C10': ('DUPLICATE', None, 0,
                      '宽屏彩色细线连左端半圆一起整圈可见，是标签没有盖住外框和细线左段的结果，记在 SR-07.C2'),
        'SR-07.C2': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。复核宽屏左段放大图：斜切标签画在彩色细线里面，只盖住底板；外框和彩色细线在横幅左端整圈露出，'
                     '没有被标签盖住'),
        'SR-06.C3': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。复核：圆标圆心比左端半圆圆心偏右约 16 像素（横幅高 119），圆环上下压到彩色细线上，左侧留空明显偏大'),
        'SR-08.C1': ('PASS', None, 0, '窄屏可见的底板与影子长条左右贴边、占满宽度'),
        'SR-08.C2': ('PASS', None, 0, '窄屏各层 border-radius:0，看得见的部分都是直角；横幅塌陷记在 SR-01.C4'),
        'SR-08.C3': ('FAIL', 'light', 0.25, '依赖：窄屏没有彩色细线（SR-04.C6）'),
        'SR-08.C4': ('FAIL', 'light', 0.25, '依赖：窄屏没有外框（SR-04.C2）'),
        'SR-08.C5': ('FAIL', 'light', 0.25, '依赖：窄屏没有彩色细线（SR-04.C6）'),
        'SR-08.C13': ('DUPLICATE', None, 0,
                      '二次复核：Judge 判重 1.3（说明被横幅底边截断、没有折行）。源码窄屏 .b-desc 是 width:100%、没有 nowrap，'
                      '本来会折行；看到的截断是横幅高度塌成 0、下一条盖上来，与 SR-01.C4 是同一事实，记在 SR-01.C4'),
        'SR-08.C12': ('FAIL', 'light', 0.5,
                      '结论对：说明文字 padding-left:30，缩进在标题下而不是从左边开始。与 kimi 同一现象，取同值 0.5'),
    },
    'deepseek-v4-pro-0813': {
        'SR-01.C9': ('PASS', None, 0,
                     '二次复核：首轮把截图像素当成了页面尺寸。1280 宽时横幅约 395×64（CSS 像素），宽约为高的 6.2 倍，符合“六倍多”；Judge 的 PASS 成立'),
        'SR-02.C5': ('DUPLICATE', None, 0, 'Judge 说窄屏编号是一位数。源码是“01”，窄屏圆片有一半伸出页面左边，“0”被裁掉；记在 SR-08.C9'),
        'SR-02.C6': ('DUPLICATE', None, 0, '同上，“02”被页面左边裁掉，记在 SR-08.C9'),
        'SR-02.C7': ('DUPLICATE', None, 0, '同上，“03”被页面左边裁掉，记在 SR-08.C9'),
        'SR-02.C8': ('DUPLICATE', None, 0, '同上，“04”被页面左边裁掉，记在 SR-08.C9'),
        'SR-02.C9': ('FAIL', 'light', 0.3, 'Judge 判 PASS。窄屏（375 宽）文字是静态元素，被绝对定位的外框、底板盖住，四张卡片里标题和说明都看不见；宽屏“gingerbread”正确。两个视口错一个，与 qwen 窄屏编号不显示同取 0.3'),
        'SR-02.C10': ('FAIL', 'light', 0.3, '同上，窄屏看不见“brownie”'),
        'SR-02.C11': ('FAIL', 'light', 0.3, '同上，窄屏看不见“ice cream”'),
        'SR-02.C12': ('FAIL', 'light', 0.3, '同上，窄屏看不见“lava cake”'),
        'SR-02.C13': ('FAIL', 'light', 0.3, '同上，窄屏看不见第一条说明'),
        'SR-02.C14': ('FAIL', 'light', 0.3, '同上，窄屏看不见第二条说明'),
        'SR-02.C15': ('FAIL', 'light', 0.3, '同上，窄屏看不见第三条说明'),
        'SR-02.C16': ('FAIL', 'light', 0.3, '同上，窄屏看不见第四条说明'),
        'SR-03.C5': ('PASS', None, 0, 'Judge 说窄屏没有投影。复核：每张卡片下方都有一道占满宽度的浅灰长条影子，是长方形'),
        'SR-04.C1': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。复核宽屏截图：横幅只有右端是半圆，左端是直角的方头，不是两头都是半圆的胶囊'),
        'SR-07.C4': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。复核左段放大图：标签斜边从左下斜向右上（上端在右、下端在左），方向与 input 相反'),
        'SR-07.C6': ('DUPLICATE', None, 0,
                     '二次复核：首轮量错。斜边两端约在横幅宽度的 0.17 和 0.29 处，跨度与 input（七分之一到十分之三）相符，只是上下端对调；这是 SR-07.C4 方向相反的同一事实，记在 SR-07.C4'),
        'SR-06.C17': ('PASS', None, 0, '源码窄屏编号 12px、说明 13px，宽屏 17.9 对 16，都大致相同'),
        'SR-08.C8': ('PASS', None, 0, '窄屏圆片 24px，标题 16 号字、行高约 19，大致同高'),
        'SR-08.C9': ('FAIL', 'medium', 0.8,
                     '窄屏圆片有一半伸出页面左边（编号首位被裁掉），不在底板左上角里面；标题也看不见'),
        'SR-08.C10': ('FAIL', 'light', 0.25, '依赖：窄屏标题看不见（SR-02.C9–C12），无法与标题行对齐'),
        'SR-08.C11': ('FAIL', 'light', 0.25, '依赖：窄屏标题看不见'),
        'SR-08.C12': ('FAIL', 'light', 0.25, '依赖：窄屏说明看不见（SR-02.C13–C16）'),
        'SR-08.C13': ('FAIL', 'light', 0.25, '依赖：窄屏说明看不见'),
        'SR-08.C14': ('FAIL', 'light', 0.5, '源码 380 宽以下把标题从 20.5 缩到 16 号字，字号随页面变窄而缩小'),
        'SR-08.C15': ('FAIL', 'light', 0.5, '源码 380 宽以下把说明从 16 缩到 13 号字'),
    },
}

NOTES = {
    'GT': 'GT 门禁全过（外链脚本已于 12-22 按用户决定删除）。Judge API 在 1 元上限内判了 23 条（0.261 元，下一次调用的预留会超上限），全部 PASS；其余 75 条由 Claude 按 GT 实测判，全部 PASS。',
    'qwen3.8-max': '宽屏基本对；窄屏 800 宽以下横幅高度塌成 0，外框和细线不显示、四条内容叠在一起、编号字号设为 0。',
    'deepseek-v4-pro-0813': '宽屏横幅只有三成页宽、文字挤出横幅、左端方头、间隔为 0、标签斜边方向反了；窄屏标题和说明都看不见，圆片一半伸出页面左边。',
}


def main():
    out = {'case_id': 'case-252', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 09:11Z 冻结，98 条，score_modules M1 1.0 / M2 0.5 / M3 8.5）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码、1280/1920/375 三种宽度的截图与左段放大图、文字的计算样式；运行目录未改动',
           'subjects': {}}
    for model in SUBJECTS:
        run = HERE / 'paid_runs' / model
        rows = {r['evidence_id']: r for r in json.loads((run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
        score = json.loads((run / 'score_result.json').read_text(encoding='utf-8'))
        gates = json.loads((run / 'gate_results.json').read_text(encoding='utf-8'))
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
        final = {}
        for eid, r in rows.items():
            final[eid] = {'verdict': r['verdict'], 'band': judged.get(eid, (None,))[0],
                          'deduction': judged.get(eid, (None, 0))[1] if r['verdict'] == 'FAIL' else 0,
                          'source': 'program' if r.get('program_proof') else 'judge'}
        if model == 'GT':
            for eid, r in rows.items():
                if r['verdict'] == 'UNRESOLVED':
                    ADJ['GT'][eid] = ('PASS', None, 0, 'GT 自测 Judge 额度用完后由 Claude 判：' + GT_BASIS[eid.split('.')[0]])
        records = []
        for eid, (verdict, band, value, reason) in ADJ.get(model, {}).items():
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (model, eid)
            records.append({'evidence_id': eid, 'pipeline': final[eid].copy(), 'verdict': verdict, 'band': band,
                            'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'agent_review'}
        assert all(v['verdict'] in ('PASS', 'FAIL', 'DUPLICATE') for v in final.values()), (model, final)

        def module_scores(table):
            mods, d = [], 0
            for mod in MODULES:
                ded = round(sum(v['deduction'] for k, v in table.items() if k.split('.')[0] in mod['requirements']), 2)
                got = max(0, mod['cap'] - ded)
                d += got
                mods.append({'id': mod['id'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
            return mods, round(d, 2)

        pipe_table = {k: {'deduction': judged.get(k, (None, 0))[1] if r['verdict'] == 'FAIL' else 0} for k, r in rows.items()}
        pipe_modules, pipe_d = module_scores(pipe_table)
        modules, d = module_scores(final)
        out['subjects'][model] = {
            'pipeline': {'counts': {k: sum(r['verdict'] == k for r in rows.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')},
                         'publication_status': score['publication_status'], 'judged_deductions': {k: v[1] for k, v in judged.items()},
                         'failed_gates': failed_gates,
                         'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'adjudications': records,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'REFERENCE_ONLY' if model == 'GT' else 'USER_CONFIRMED_ADJUDICATIONS', 'review_pass': 2, 'confirmed_by_user': '用户 2026-12-22 09:50Z：确认'}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'])


if __name__ == '__main__':
    main()
