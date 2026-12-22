"""Case-245 R02 round score (2026-12-22, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<subject>, applies the review adjudications below and writes round_final_score.json.
Run directories are not modified. Evidence for each adjudication: the output source (outputs/<model>.html), the run's
captures and Claude's own renders of the outputs and the GT with the same SwiftShader flags (whole-group crops at about
2x, single cells at 4-8x), compared cell by cell with the GT.

Why so many adjudications: the Judge API passed almost every condition for kimi (71 of 75) and deepseek (70 of 75)
with generic reasons, including facts the screenshots plainly contradict (kimi's 76 % width, deepseek's gaps between
all cells). On the GT it judged four room-corner conditions FAIL because it read the pattern as solid cubes.

Scoring (rules eval_rules.json score_modules, user "按 1 / 9 定"):
- Each FAIL keeps the Judge's in-band value (DEC-052, light 0.25-0.75 / medium 0.75-1.25 / severe 1.25-1.75)
  unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the same fact as another condition; charged once, on that condition.
- Second pass (user 09:53Z "再次复核，确保评分合理，不要出现过松或过紧现象"): one fact is charged once (DUPLICATE on the
  other conditions); downstream conditions fail by dependency (DEC-029) only when the upstream object is confirmed
  missing, which no output here needs; conditions about a broken object are judged on what is visible.
- GT UNRESOLVED rows take Claude's verdicts from agent_judge_gt/gt_supplement.json (user: GT self-test at most 1 CNY,
  Claude judges the rest).
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01, DR-01) cap 1.0, M2 (SR-02..SR-12) cap 9.0;
  Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed the second-pass adjudications and scores on 2026-12-22 10:11Z ("确认").
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parents[0] / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('GT', 'kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')

ROOM = ('Judge 把图案读成实心方块（红顶、浅驼左面、黑右面），六边形整体错开半格，所以说边缘露出的部分不对。'
        '规则按房间墙角读（近黑左墙、浅驼右墙、中心以下菱形地面）。')


GT_REVIEW = {eid: ('PASS', None, 0, ROOM + '复核：GT 正合条文（' + reason + '）')
             for eid, reason in {
                 'SR-02.C7': '上边穿过第 1 排中心，露出的是地面下半',
                 'SR-02.C8': '下边穿过第 13 排中心，露出的是两面墙的上半',
                 'SR-02.C9': '奇数排两端各切掉半格，偶数排两端完整',
                 'SR-03.C1': '每格中心向上一条墙棱、左黑右浅驼两面墙、中心以下菱形地面'}.items()}

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'GT': GT_REVIEW,
    'kimi-k3': {
        'SR-01.C6': ('FAIL', 'light', 0.6,
                     'Judge 判 PASS。程序测得 1280×900 下图案 970×700，宽只占视口 75.8%，左右各露出约 12% 背景，不是“九成多、各约 4%”；'
                     '刚过四分之三的硬线，取轻档上段 0.6'),
        'SR-02.C7': ('PASS', None, 0,
                     ROOM + '复核源码：第 1 排格子中心 y=0，正是矩形上边，露出的是地面下半。Judge 判错'),
        'SR-02.C9': ('DUPLICATE', None, 0,
                     '源码奇数排左端格子中心在 x=0，被切成一半，满足；右端最后一格中心在 13W，右边留出半格空白，'
                     '这是 SR-02.C6 的锯齿右边，记在 SR-02.C6'),
        'SR-03.C5': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。条纹周期 6px、深条 2.2px，格子只有 69px 宽，1280 下一眼就是一道道粗条纹，不是“极细线、远看均匀”'),
        'SR-03.C6': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。条纹图案 rotate(30)，放大看条纹从左上斜向右下，与地面左上边相交，正是条文说的“另一个斜向”；所有条纹地面都如此，取中档 1.0'),
        'SR-08.C2': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。源码小方块顶面下尖角在格子中心上方半格（cy−S/2），前棱从那里只到格子中心；方块整体高出一截，'
                     '底角落在墙角点上，没有坐在地上挡住墙角。四个方块都这样，但仍在墙角、大小颜色对，取轻档 0.5'),
        'SR-09.C2': ('FAIL', 'light', 0.6,
                     'Judge 判 PASS。每格都按自己的六边形裁切，近黑窄面伸不出格子上沿；4-2、4-5 里另画了一个黑浅驼三角，'
                     '但画在地面右前方，不在前尖角，也和窄面不相连。坑的样子有，位置和来由不对，取轻档 0.6'),
        'SR-09.C5': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。1-3、1-6 不画自己的地面，要靠 1-2、1-5 的加长地面，但加长地面被裁在 1-2、1-5 自己的六边形里，'
                     '所以 1-3、1-6 的地面位置是空的，露出深炭灰背景，地面没有连成一片'),
        'SR-10.C2': ('DUPLICATE', None, 0,
                     '3-3、3-6 左墙用的是和地面同一个条纹图案，条纹从左上斜向右下；与墙的上下边同向的要求和地面条纹方向是同一个斜向，'
                     '同一事实记在 SR-03.C6'),
        'SR-10.C3': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。长方块按格子六边形裁切，端面多边形退化成一条线，长侧面只剩一个黑三角；'
                     '画面上只有地面右半边一块竖着的暗红平行四边形和下方黑三角，看不出立着的长方块（没有浅驼端面）；3-3、3-6 都这样。'
                     '位置（右半边、从墙脚到地面前端）、宽度、红顶照条文仍算满足；高度、端面颜色、门洞都因端面不存在而无从满足，记在本条一次'),
        'SR-10.C5': ('DUPLICATE', None, 0, '长方块只剩竖着的红片和黑三角，看不出高度；与 SR-10.C3 同一事实'),
        'SR-10.C8': ('DUPLICATE', None, 0, '近黑长侧面有（黑三角），浅驼端面不存在；与 SR-10.C3 同一事实'),
        'SR-10.C9': ('DUPLICATE', None, 0, '门洞画在了地面上（端面不存在）；与 SR-10.C3 同一事实'),
        'SR-10.C10': ('DUPLICATE', None, 0, '同上，门洞不在端面上，与 SR-10.C3 同一事实'),
        'SR-10.C11': ('DUPLICATE', None, 0, '同上，与 SR-10.C3 同一事实'),
        'SR-11.C1': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。4-3 有小方块；4-6 的方块被裁得只剩浅驼和背景色的碎块，看不出方块，也看不到条纹顶面'),
        'SR-11.C2': ('FAIL', 'light', 0.4,
                     'Judge 判 PASS。4-3 方块左边齐格子左边、右棱在中心，位置对；但侧面向下伸出格子下边被裁掉，上方多出浅驼、近黑两个三角，'
                     '不像贴着左墙坐在地上的方块，取轻档 0.4'),
        'SR-11.C4': ('DUPLICATE', None, 0, '4-6 的方块碎掉、看不到顶面；与 SR-11.C1 同一事实'),
        'SR-11.C5': ('DUPLICATE', None, 0, '4-3 方块左浅驼右近黑，满足；4-6 方块碎掉是 SR-11.C1 的同一事实'),
        'SR-12.C1': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。3-3、3-6 右墙有窗；1-6 的窗开在 1-6 自己的右墙上，不在左墙位置的退后浅驼墙上'),
        'SR-12.C2': ('DUPLICATE', None, 0,
                     '窗洞随墙倾斜，高约墙高五分之二也对；不竖长是因为宽到墙宽一半，与 SR-12.C3 同一事实'),
        'SR-12.C3': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。窗洞宽 W/4，正是墙宽（W/2）的一半，远大于五分之一，到了条文的不满足边界'),
        'SR-12.C5': ('FAIL', 'light', 0.4,
                     'Judge 判 PASS。窗洞上沿 cy−13S/16 正好落在墙顶线上，窗洞贴着墙顶'),
        'SR-12.C6': ('FAIL', 'light', 0.4,
                     'Judge 判 PASS。窗洞左沿离墙棱 3W/16，是墙宽的八分之三，窗洞占墙宽的 3/8 到 7/8，在墙的中间偏右'),
    },
    'deepseek-v4-pro-0813': {
        'SR-01.C5': ('FAIL', 'medium', 0.8,
                     'Judge 判 PASS。程序测得图案 920×799，宽只是高的 1.15 倍，接近正方形，低于条文的 1.2 倍硬线'),
        'SR-02.C2': ('FAIL', 'severe', 1.5,
                     'Judge 判 PASS。格子没有拼在一起：每格四周、上下两排之间都露出深炭灰背景缝，条纹格的斜线还画出六边形外缘'),
        'SR-02.C6': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。没有矩形裁切，每排都是完整的六边形，四边都是锯齿，奇偶排参差'),
        'SR-02.C7': ('DUPLICATE', None, 0, 'Judge 判 PASS。第 1 排是完整格子：没有矩形裁切，记在 SR-02.C6'),
        'SR-02.C8': ('DUPLICATE', None, 0, 'Judge 判 PASS。最后一排是完整格子：没有矩形裁切，记在 SR-02.C6'),
        'SR-02.C9': ('DUPLICATE', None, 0, 'Judge 判 PASS。两端都是完整格子：没有矩形裁切，记在 SR-02.C6'),
        'SR-03.C1': ('FAIL', 'medium', 0.8,
                     'Judge 判 PASS。两面墙画成上边水平的长方形，不是平行四边形；墙棱、地面、三块交于中心这些对。'
                     '六边形上角露出背景是 SR-02.C2 的缝，不在这里重复'),
        'SR-03.C2': ('FAIL', 'light', 0.6,
                     'Judge 判 PASS。条纹地面的格子把粗斜线画满整个六边形，左墙也盖上了灰褐条纹，不再是近黑色（约半数格子）；'
                     '右墙被盖上条纹是同一事实，不在 SR-03.C3 重复扣'),
        'SR-03.C5': ('FAIL', 'light', 0.5, 'Judge 判 PASS。条纹是一道道看得见的粗线，还越出地面画到墙上和格子外'),
        'SR-07.C2': ('FAIL', 'light', 0.5, 'Judge 判 PASS。缺口菱形以地面前尖为中心，一半伸到地面外面，下尖角不与地面下尖角重合'),
        'SR-07.C3': ('FAIL', 'light', 0.5, 'Judge 判 PASS。缺口是细长的竖菱形，宽只有地面的约六分之一，不是约一半'),
        'SR-08.C1': ('FAIL', 'medium', 0.8,
                     'Judge 判 PASS。2-1、2-4 有小方块；1-3、1-6 没有（1-3 是普通暗红格，1-6 是带浅驼竖条的条纹格），四个缺两个'),
        'SR-08.C4': ('PASS', None, 0,
                     'Judge 的理由是 4-6 的方块顶面是灰色，但 4-6 不属于本条（本条是 2-1、2-4、1-3、1-6 的墙角方块）；'
                     '2-1、2-4 的方块顶面都是暗红。1-3、1-6 缺方块记在 SR-08.C1'),
        'SR-09.C1': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。1-2、1-5 右墙上只有一根很细的近黑竖条，不到墙宽的一半，看不出墙从一半处退进去'),
        'SR-09.C2': ('FAIL', 'medium', 0.75,
                     'Judge 判 PASS。细黑条伸出格子上沿后停在格子之间的背景里，带个圆头，没有伸进 4-2、4-5 的地面，也没有三角缺口'),
        'SR-09.C3': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。1-3 是普通格子，左墙仍是近黑墙；1-6 也没有退后的浅驼墙'),
        'SR-09.C4': ('DUPLICATE', None, 0, '1-3、1-6 左墙位置整面近黑，没有“约四分之一的近黑平行四边形”，与 SR-09.C3 同一事实'),
        'SR-09.C5': ('FAIL', 'medium', 0.75, 'Judge 判 PASS。1-2 的地面没有加长，与 1-3（1-5 与 1-6）是各自的六边形，中间隔着背景缝'),
        'SR-10.C2': ('FAIL', 'light', 0.5, 'Judge 判 PASS。墙是上边水平的长方形，墙上条纹沿另一个斜向，与条文的“顺着墙的上下边、从左下斜向右上”不符'),
        'SR-10.C4': ('FAIL', 'light', 0.5, 'Judge 判 PASS。长方块是贴在右墙脚的小盒子，没有伸到地面最前端，左边露出大半块地面'),
        'SR-10.C6': ('FAIL', 'light', 0.5, 'Judge 判 PASS。长方块宽只有地面的约五分之一'),
        'SR-11.C2': ('FAIL', 'light', 0.4, 'Judge 判 PASS。4-3、4-6 的方块浮在地面中部偏左，左边离格子左边还有一段，没有贴着左墙'),
        'SR-11.C4': ('FAIL', 'light', 0.5, 'Judge 判 PASS。8 倍放大看，4-6 方块顶面是平涂的灰色，没有条纹'),
        'SR-12.C1': ('FAIL', 'light', 0.5, 'Judge 判 PASS。3-3、3-6 右墙有窗；1-6 上没有窗'),
        'SR-12.C2': ('FAIL', 'light', 0.6, 'Judge 判 PASS。窗洞是正放的竖长方形，没有随墙倾斜，条文明说正放的矩形不满足'),
        'SR-12.C7': ('FAIL', 'light', 0.5, 'Judge 判 PASS。窗洞下面没有灰褐色小三角'),
    },
}

NOTES = {
    'GT': 'GT 门禁全过。接口只判了 39 条（0.469 元）就到 1 元上限前停下，其余 36 条由 Claude 判，见 agent_judge_gt/gt_supplement.json；'
          '接口判 FAIL 的 4 条是把图案读成实心方块，复核为满足。GT 分只作对照。',
    'qwen3.8-max': '页面全空：qwen 自己的脚本在 drawWindow 里给 tri() 少传了点，抛出 “Cannot read properties of undefined”，'
                   '画布什么都没画。Judge 判 70 条 FAIL 属实（依赖政策下同样全部 FAIL），不改判；只有背景色、不滚动、静止三条由程序判满足。',
    'kimi-k3': '整体结构对（房间墙角、配色、4×6 一组、缺口、墙角方块的格位都对），但每格按自己的六边形裁切，越格的部件（加长地面、长方块、'
               '左前方块、退后墙的窄面）都被裁掉或露出背景；条纹方向反了；窗洞大小位置不对；图案只占屏宽 76%，右边缘锯齿，共 12 排。',
    'deepseek-v4-pro-0813': '格子没有拼合，每格四周露出背景，墙画成长方形，条纹画满整个条纹格；整块偏左，宽高比 1.15。各格的配色和部件位置大体照 4×6 一组的顺序。',
}

def main():
    out = {'case_id': 'case-245', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 冻结，75 条，score_modules M1 1.0 / M2 9.0）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码、运行截图和自渲染的整组与单格放大图，与 GT 逐格对照；运行目录未改动',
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
            sup = json.loads((HERE / 'agent_judge_gt/gt_supplement.json').read_text(encoding='utf-8'))
            for row in sup['rows']:
                if row['decided_by'] == 'claude_agent':
                    final[row['evidence_id']] = {'verdict': row['verdict'], 'band': None, 'deduction': 0, 'source': 'agent_gt_supplement'}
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
            'status': 'REFERENCE_ONLY' if model == 'GT' else 'USER_CONFIRMED_ADJUDICATIONS'}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'])


if __name__ == '__main__':
    main()
