"""Case-250 R02 round score (2026-12-22, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<run>, applies the review adjudications below and writes round_final_score.json.
Run directories are not modified. Evidence for each adjudication: the output source
(generation/case-250_3models_non_thinking_20261222_01/<model>/original.html) and Claude's own renders of it at
1280x900 / 1920x1080 / 720x900 / 1280x640 / 560x900 / 400x900 / 200x600 with the SwiftShader flags.

Runs used: the first run of each model got HTTP 400 on its first Judge batch (provider-wide, 09:36-09:39Z) and
halted with every condition UNRESOLVED; the *_retry02 runs are the scored ones. GT uses its first run.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the same fact as another condition; charged once, on that condition.
- UNRESOLVED rows: decided in ADJ; any UNRESOLVED row not listed was judged by Claude from the renders and is PASS
  (GT: Judge budget for GT self-test is 1 CNY, user 09:13Z "剩余没判完的条件你亲自做Judge来评";
  kimi-k3: the run stopped at its 3 CNY cap with 36 rows unjudged).
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01..03, DR-01) cap 2, M2 (SR-04) cap 1,
  M3 (SR-05..11) cap 7; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Second pass (Rong 10:05Z "再复核一遍"): every condition of the three outputs re-checked against DOM measurements
  and the renders; kimi SR-04.C11 and qwen SR-05.C11 loosened to PASS (first pass too strict), the rest kept.
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed the second-pass adjudications and scores on 2026-12-22 10:08Z ("确认").
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
RUNS = {'GT': 'GT', 'kimi-k3': 'kimi-k3_retry02', 'qwen3.8-max': 'qwen3.8-max_retry02',
        'deepseek-v4-pro-0813': 'deepseek-v4-pro-0813_retry02'}
STATUS = 'USER_CONFIRMED_ADJUDICATIONS'

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'GT': {},
    'kimi-k3': {
        'SR-01.C3': ('FAIL', 'light', 0.25,
                     '程序判定：720 宽时 03、01 的圆片伸出页面右边，页面能左右滚 12px；其他五个宽度都不滚。Judge 定档调用因预算用尽未返回，按只在一个宽度、滚动很少取轻档下沿'),
        'SR-04.C2': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。源码：投影是横幅自身的 ::before（z-index -1），但横幅设了 z-index 1，自成层叠上下文，投影画在横幅底色之上；'
                     '截图上四条横幅下半部都压着一团深灰模糊（ice cream、gingerbread 左下最明显），窄屏下每条横幅底部也是一道深色。中档 1.0'),
        'SR-04.C11': ('PASS', None, 0,
                      '第二遍复核（首遍判 FAIL 轻 0.25）：中等宽度投影仍偏向外侧；窄屏横幅占满整宽，没有“外侧”可言，投影仍可见。'
                      '条文只把投影消失判不满足，首遍过紧'),
        'SR-06.C6': ('DUPLICATE', None, 0,
                     '02、04 的标题离圆片右缘约 176px，是因为圆片整个脱离横幅（记在 SR-09.C4）；标题在横幅内的位置（左距 122px）本身合理'),
        'SR-07.C6': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。文字逐字正确，但宽屏下 01、03 横幅高 120px，说明文字第四行“chocolate.”超出横幅下沿：03 的被下方 02 横幅挡住一半，'
                     '01 的白字落在白底上几乎看不见。读者读不全这两段，取轻档 0.5'),
        'SR-09.C4': ('FAIL', 'severe', 1.3,
                     'Judge 判 PASS。源码圆片以整行（横幅 + 144px 错开边距）为参照 right/left:-60px，结果四个圆片都整个落在横幅端部之外约 54px，'
                     '与横幅完全分离，没有一处压在横幅上；截图上圆片悬在横幅外侧。重档 1.3'),
        'SR-09.C5': ('PASS', None, 0, '圆片与横幅不重叠，没有被横幅盖住；与横幅脱离已记在 SR-09.C4'),
        'SR-09.C13': ('DUPLICATE', None, 0, '圆片的阴影有，但落在白底上而不是横幅上，原因是圆片脱离横幅（SR-09.C4）'),
    },
    'qwen3.8-max': {
        'SR-04.C6': ('FAIL', 'light', 0.25,
                     'Judge 判 PASS。投影块宽 88%、向外偏 4%，截图上 01、03 的投影从横幅左端多伸出约 20px，02、04 从右端伸出约 20px。轻档下沿'),
        'SR-04.C8': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。投影是 rgba(0,0,0,.06) 的实色矩形加一圈很淡的 drop-shadow，截图上是边缘清楚的浅灰方块（横幅左下、右下的灰色矩形），'
                     '不是模糊的投影。中档 1.0'),
        'SR-04.C11': ('DUPLICATE', None, 0, '中等宽度和窄屏的投影改为居中的 box-shadow，源于中等宽度套用了窄屏版式（记在 SR-10.C2）'),

        'SR-06.C10': ('FAIL', 'light', 0.5,
                      'Judge 判 PASS。01 的图标是一个话筒（上部圆角长条、下面竖杆和底座），不是电脑鼠标。只错一个图标，轻档 0.5'),
        'SR-10.C2': ('FAIL', 'severe', 1.3,
                     '保留 Judge 的结论与档位：560 宽时 CSS 套用了窄屏版式（max-width 623px），圆片全部隐藏，编号改成左上角白字，文字铺满横幅。'
                     '四个圆片同一事实只记一次'),
        'SR-10.C3': ('DUPLICATE', None, 0, '同 SR-10.C2：中等宽度套用窄屏版式，圆片全部消失'),
        'SR-10.C4': ('DUPLICATE', None, 0, '同 SR-10.C2：没有圆片后文字铺满横幅，是同一版式错误的后果'),
        'SR-10.C6': ('DUPLICATE', None, 0, '同 SR-10.C2：与宽屏不同的只是圆片缺失；横幅颜色、文字内容与宽屏相同'),
    },
    'deepseek-v4-pro-0813': {
        'SR-02.C4': ('PASS', None, 0,
                     'Judge 说缝隙远超五分之一。源码相邻横幅间距 160/20=8px，截图上四条横幅之间都是约 8px 的窄缝；Judge 可能把圆片高出部分当成了缝'),
        'SR-03.C3': ('PASS', None, 0,
                     'Judge 说中等宽度缝隙没变大。源码 560 宽时间距改为 160×0.3=48px，截图上横幅 34–194、242–402，缝 48px，正合条文；混乱的是文字，记在 SR-10.C5'),
        'SR-05.C1': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。02、04 的文字区从横幅左端留 32px 起排，而圆片伸进横幅 128px，宽屏下 02、04 的图标、标题前几个字母和说明文字左半都压在圆片下面'
                     '（截图上只露出“ce cream”“macaroon”和半句说明）。圆片压在文字上，中档 1.0'),
        'SR-06.C2': ('DUPLICATE', None, 0,
                     'Judge 说 02、04 没有图标。源码 02、04 都有图标（✔️、⭐），被圆片盖住，窄屏下可见；同一事实记在 SR-05.C1'),
        'SR-07.C4': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。说明文字 160×0.4/1.75/1.75≈20.9px，标题约 36.6px，都明显大于默认正文；文字块高过横幅，宽屏下每条横幅的标题顶出横幅上沿、'
                     '最后一行掉出下沿（01、03 的“pie chocolate.”被下一条横幅和圆片挡住）。中档 1.0'),
        'SR-06.C4': ('DUPLICATE', None, 0, '标题顶出横幅上沿是文字过大、整块垂直居中的后果，记在 SR-07.C4'),
        'SR-09.C16': ('FAIL', 'light', 0.5,
                      'Judge 判 PASS。四个圆片共用 box-shadow 8px 12px，阴影都偏向右下；01、03 的文字在左边，阴影应偏左，结果偏向页面右侧。轻档 0.5'),
        'SR-10.C2': ('PASS', None, 0,
                     'Judge 说圆片仍伸出右端。源码 560 宽时 01、03 的圆片 right:0，截图上圆片右缘与横幅右端（x=520）对齐，没有伸出'),
        'SR-10.C3': ('PASS', None, 0,
                     'Judge 说圆片仍伸出左端。源码 02、04 的圆片 left:0，截图上圆片左缘与横幅左端（x=40）对齐'),
        'SR-10.C4': ('DUPLICATE', None, 0,
                     '文字区宽度按 0.42 设置，是对的；文字压到圆片下、溢出横幅是同一个中等宽度文字错乱的事实，记在 SR-10.C5'),
        'SR-11.C4': ('PASS', None, 0,
                     'Judge 说窄屏仍有米白圆底。源码窄屏 .disc-wrapper display:none；截图上编号旁的白色小圆块是鼠标表情图标，被编号压住，记在 SR-11.C8'),
    },
}

NOTES = {
    'GT': 'GT 门禁全过。Judge 接口判 23 条、程序判 9 条，全部 PASS；第 4 批遭接口 400 拒绝后停止，其余 90 条由 Claude 按 GT 七种宽度截图判，全部 PASS。',
    'kimi-k3': '首轮第 1 批遭接口 400 拒绝，计费未知 0.71 元；重跑（retry02）10 次调用 1.33 元后到 3 元上限，余下 36 条由 Claude 判。',
    'deepseek-v4-pro-0813': '首轮第 1 批遭接口 400 拒绝，计费未知 0.72 元；重跑（retry02）1.49 元，6 条未判完由 Claude 判（图标、标题、说明文字逐字都正确）。',
    'qwen3.8-max': '首轮第 1 批遭接口 400 拒绝，计费未知 0.73 元；重跑（retry02）122 条全部判完，1.60 元。',
}


def main():
    out = {'case_id': 'case-250', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 冻结，122 条，score_modules M1 2 / M2 1 / M3 7）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码和七种宽度的截图；运行目录未改动',
           'subjects': {}}
    for model, run_name in RUNS.items():
        run = HERE / 'paid_runs' / run_name
        rows = {r['evidence_id']: r for r in json.loads((run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
        score = json.loads((run / 'score_result.json').read_text(encoding='utf-8'))
        gates = json.loads((run / 'gate_results.json').read_text(encoding='utf-8'))
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
        final = {}
        for eid, r in rows.items():
            final[eid] = {'verdict': r['verdict'], 'band': judged.get(eid, (None,))[0],
                          'deduction': (judged.get(eid, (None, 0))[1] or 0) if r['verdict'] == 'FAIL' else 0,
                          'source': 'program' if any(a.get('decision_source', {}).get('kind') == 'program'
                                                     for a in r.get('atoms', [])) else 'judge'}
        records = []
        for eid, (verdict, band, value, reason) in ADJ.get(model, {}).items():
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (model, eid)
            records.append({'evidence_id': eid, 'pipeline': final[eid].copy(), 'verdict': verdict, 'band': band,
                            'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'agent_review'}
        agent_pass = sorted(k for k, v in final.items() if v['verdict'] == 'UNRESOLVED')
        for eid in agent_pass:
            final[eid] = {'verdict': 'PASS', 'band': None, 'deduction': 0, 'source': 'agent_judge'}
        unjudged_fail = [k for k, v in final.items() if v['verdict'] == 'FAIL' and v['band'] is None]
        assert not unjudged_fail, (model, unjudged_fail)

        def module_scores(table):
            mods, d = [], 0
            for mod in MODULES:
                ded = round(sum(v['deduction'] for k, v in table.items() if k.split('.')[0] in mod['requirements']), 2)
                got = max(0, mod['cap'] - ded)
                d += got
                mods.append({'id': mod['id'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
            return mods, round(d, 2)

        pipe_table = {k: {'deduction': (judged.get(k, (None, 0))[1] or 0) if r['verdict'] == 'FAIL' else 0}
                      for k, r in rows.items()}
        pipe_modules, pipe_d = module_scores(pipe_table)
        modules, d = module_scores(final)
        out['subjects'][model] = {
            'run_directory': 'paid_runs/' + run_name,
            'pipeline': {'counts': {k: sum(r['verdict'] == k for r in rows.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')},
                         'publication_status': score['publication_status'], 'judged_deductions': {k: v[1] for k, v in judged.items()},
                         'failed_gates': failed_gates,
                         'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'adjudications': records,
            'agent_judged_pass': agent_pass,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'REFERENCE_ONLY' if model == 'GT' else STATUS}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'],
              '| agent pass', len(s['agent_judged_pass']))


if __name__ == '__main__':
    main()
