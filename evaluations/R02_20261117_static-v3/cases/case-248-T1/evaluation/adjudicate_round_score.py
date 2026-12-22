"""Case-248 R02 round score (2026-12-22, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<subject>, applies the review adjudications below and writes round_final_score.json.
Run directories are not modified. Evidence for each adjudication: the output source (outputs/<model>.html),
renders at 1280x800 and 375x812, and pixel columns under the first poster's bottom edge.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the Judge's reason is the same fact as another condition; charged once, on that condition.
- UNRESOLVED rows are decided in ADJ; none may remain. GT's open rows come from agent_judge_gt/gt_supplement.json
  (user 08:49Z: GT self-test API at most 1 CNY, Claude judges the rest).
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01, DR-01) cap 1, M2 (SR-02) cap 1,
  M3 (SR-03..08) cap 8; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status USER_CONFIRMED: Rong 09:40Z "确认" (second review). kimi SR-02.C3 kept as FAIL per the rule's exact wording (no leniency given).
- Second review (Rong 09:33Z: 这改判变化很大，请你再次复核一遍，确认评分合理，不要出现过松或过紧的现象): all 62 conditions re-checked
  for every output, PASS rows included; one fact is charged once, on the condition that names it.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('GT', 'kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')

GT_SUPPLEMENT = json.loads((HERE / 'agent_judge_gt/gt_supplement.json').read_text(encoding='utf-8'))

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'GT': {r['evidence_id']: ('PASS', None, 0, 'Claude 判（GT 自测接口 1 元用完后）：' + r['reason'])
           for r in GT_SUPPLEMENT['verdicts'] if r['decided_by'] == 'claude_agent'},
    'kimi-k3': {
        'SR-08.C8': ('FAIL', 'light', 0.4,
                     '二次复核（Judge 判 PASS，过松）：纸下阴影带取色两端 R≈193、正中 R≈194，中间和两头一样深，'
                     '两头往里还各有一段更浅的空档；规则写明“处处一样深不满足”。阴影带本身很细，取轻档 0.4'),
    },
    'qwen3.8-max': {
        'SR-01.C3': ('DUPLICATE', None, 0,
                     'Judge 理由是多出的第七张空白纸让页面变成四行。六个规定元素确实排成三行两列；多余元素按规则 attribution_policy 只由 SR-01.C2 判，本条不重复扣'),
        'SR-01.C12': ('FAIL', 'medium', 0.8,
                      'Judge 判 PASS。复核：375 宽时内容区居中溢出，左列原图左边缘在 x=-126，左侧约半张被截在视口外且滚不到，与 deepseek 同一现象，取同值中档 0.8'),
        'SR-04.C2': ('FAIL', 'light', 0.3,
                     '二次复核（Judge 判 PASS，过松）：白边取色 RGB(217,216,213)，GT 为 236；底色 #eae7e2 再经褪色，'
                     '看上去是浅灰而不是很浅的灰白。仍属浅色，取轻档低段 0.3'),
        'SR-06.C3': ('FAIL', 'severe', 1.5,
                     '二次复核（Judge 判 PASS，过松）：暗带由脚本按坐标生成，位置算错。第一张只有左上右边缘一条在对的边上，'
                     '其余落在纸的左边缘、纸的下边缘等处；第二、三张各只有一条，且都不在规定的边上。'
                     '三张应有 21 条，对的只有 1 条，另有多条贴错边，取重档 1.5。暗带的深浅、一头宽一头窄只按出现的暗带判，不因缺位重复扣'),
        'SR-08.C1': ('PASS', None, 0,
                     'Judge 说纸下只有灰色投影。源码有单独的阴影带 .shd（top:100%，左右各收 10px，高 8px，rgba(150,75,25) 暗橙色，向下渐隐）；'
                     '取色：纸下第一行两端 R≈209、中间 R≈228，背景 245，看得出。Judge 漏看'),
        'SR-08.C2': ('PASS', None, 0, '阴影带 top:100%，上沿正贴纸的下边，没有空隙'),
        'SR-08.C3': ('PASS', None, 0, '阴影带左右各比纸边往里收 10px（纸宽 307），比纸短'),
        'SR-08.C4': ('PASS', None, 0, '阴影带高 8px，纸高约 440，约五十分之一，很窄，没有明显宽得多'),
        'SR-08.C5': ('FAIL', 'light', 0.3,
                     '二次复核（初次复核判 PASS）：clip-path 把中段上部整块切掉，剩下的下部又被向下渐隐遮罩吃掉；'
                     '取色中段 R≈228，和只有投影的地方一样，阴影带实际只剩两头各约 12% 长的两截，中间不是“约六成”而是几乎没有。'
                     '方向对（中间更窄），取轻档低段 0.3'),
        'SR-08.C6': ('PASS', None, 0, '颜色 rgba(150,75,25)，叠在背景上是暗橙色'),
        'SR-08.C7': ('PASS', None, 0, '纵向遮罩由上到下从实到透明，贴纸处最深，往下融进背景'),
        'SR-08.C8': ('PASS', None, 0, '横向渐变两头 0.22、中间 0.13，取色两端 R≈209、中间 R≈228，两头更深'),
    },
    'deepseek-v4-pro-0813': {
        'SR-05.C1': ('DUPLICATE', None, 0,
                     'Judge 理由是竖折痕画成了宽的深色带。二次复核看源码：折痕本身是 2px 细线（.fold-vertical/.fold-horizontal），'
                     '一条竖、两条横都在；那条宽深色带是三条竖向暗带按整张纸定位后叠在一起（见 SR-06.C3），只在 SR-06 扣'),
        'SR-05.C2': ('DUPLICATE', None, 0,
                     'Judge 自己写了“竖折痕位于纸张左右正中并贯穿顶底”，判 FAIL 只因旁边的宽带，宽带记在 SR-06.C3'),
        'SR-05.C5': ('DUPLICATE', None, 0,
                     '二次复核（初次复核保留 Judge 的 1.0）：折痕本身是 2px 灰色细线，横折痕截图上就是细线；'
                     '竖折痕右侧那条宽深色带是暗带叠加，不是折痕，记在 SR-06.C3，不在折痕上重复扣'),
        'SR-05.C6': ('PASS', None, 0,
                     'Judge 判不了（UNRESOLVED）。源码竖折痕 box-shadow -1px 0 白色、横折痕 0 -1px 白色，亮边在竖折痕左侧、横折痕上侧，方向正确'),
        'SR-06.C2': ('FAIL', 'medium', 0.8,
                     '二次复核（Judge 判 PASS，过松）：暗带的渐变方向是顺着边走的（从上到下、从左到右），'
                     '垂直于边的方向没有渐淡，竖带和底部那块都是边界清楚的矩形色块；全部暗带如此，取中档 0.8'),
        'SR-06.C3': ('FAIL', 'severe', 1.4,
                     '二次复核（Judge 判 PASS，过松）：七条暗带都按整张纸定位，没有按折面。三条竖带都叠在竖折痕右侧、从纸顶到纸底，'
                     '四条横带都叠在纸的最下沿。对的只有右中左边缘一条（被竖带盖住），左上右边缘、左下右边缘落在折痕另一侧，'
                     '左上、右上、左中、右中下边缘的四条都不在横折痕上，右上、右下还多出暗带。三张海报相同，取重档 1.4'),
        'SR-06.C4': ('FAIL', 'medium', 0.8,
                     '二次复核（Judge 判 PASS，过松）：出现的暗带都是等宽矩形（只 skew 2°），沿边看不出一头宽一头窄，取中档 0.8'),
        'SR-06.C5': ('DUPLICATE', None, 0,
                     'Judge 判 FAIL 1.0，理由是看不出深浅两级。深浅不分是七条暗带叠成一条竖带和一块底带造成的，'
                     '已在 SR-06.C3 按重档扣，不重复扣'),
        'SR-08.C1': ('PASS', None, 0,
                     'Judge 说纸下只有灰色投影。源码有单独的阴影带 .poster-shadow-bottom（左右各收 8px 再缩到 0.9 宽，高 12px，rgba(180,90,40) 暗橙色径向渐变）；'
                     '取色：纸下第一行 R≈217–224，背景 247，看得出。Judge 漏看'),
        'SR-08.C2': ('PASS', None, 0, '阴影带 bottom:-6px，上半压在纸的下沿，与纸之间没有空隙'),
        'SR-08.C3': ('PASS', None, 0, '左右各收 8px 后再缩到九成宽，两头都比纸边往里收'),
        'SR-08.C4': ('PASS', None, 0, '露在纸外约 6px，纸高约 440，很窄，没有明显宽得多'),
        'SR-08.C5': ('FAIL', 'light', 0.5,
                     '椭圆径向渐变，中间最高、两头收尖，与“越往中间越窄”相反；阴影带本身细，取轻档 0.5'),
        'SR-08.C6': ('PASS', None, 0, '颜色 rgba(180,90,40)，叠在背景上是暗橙色'),
        'SR-08.C7': ('PASS', None, 0, '渐变中心在上沿，贴纸处最深，往下变淡'),
        'SR-08.C8': ('FAIL', 'light', 0.5,
                     '取色纸下第一行：两端 R≈224、正中 R≈217，中间最深，与“两头更深”相反；取轻档 0.5'),
    },
}

NOTES = {
    'kimi-k3': 'SR-02.C3（程序判）：三张原图里两张的替代文字把弯引号 ’ 写成了直引号 \'，按规则“逐字”判 FAIL；用户确认二次复核时未要求从宽，按规则保留 FAIL。二次复核另判 SR-08.C8 FAIL 0.4。',
    'qwen3.8-max': '页面底部多出一张空白的折叠海报纸（第四行右侧），只在 SR-01.C2 扣一次。',
}


def main():
    out = {'case_id': 'case-248', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 冻结，62 条，score_modules M1 1 / M2 1 / M3 8）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码、1280 与 375 宽的截图和纸下取色；运行目录未改动',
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
            'status': 'REFERENCE_ONLY' if model == 'GT' else 'USER_CONFIRMED'}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'])


if __name__ == '__main__':
    main()
