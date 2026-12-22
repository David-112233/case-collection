"""Case-244 R02 round score (2026-12-22, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<subject>, applies the review adjudications below and writes round_final_score.json.
Run directories are not modified. Evidence for each adjudication: the output source (outputs/<model>.html) and
renders of it at 1280x800 / 1600x900 / 500x800 with per-crossing pixel crops (which ring colour is on top).

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the Judge's reason is the same fact as another condition; charged once, on that condition.
- UNRESOLVED rows are decided in ADJ; none may remain.
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01, DR-01) cap 1.5, M2 (SR-02..04) cap 8.5;
  Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Second review (user 09:22Z: "请你复核一遍，确认各条件判定是合理的，避免出现过松或过紧的现象"; 09:30Z "按方案改"):
  kimi SR-01.C5 PASS->FAIL; merged conditions take the in-band segment by the number of failed members (rule text,
  DEC-052 segments). Status USER_CONFIRMED_ADJUDICATIONS.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('GT', 'kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')

DEP_C2 = ('FAIL', 'light', 0.25,
          '依赖政策（规则 dependency_policy 第三条、DEC-029）：四对环在两个交点都是下排环在上，没有一对扣在一起，方向条件无法判定，一并 FAIL；'
          '叠放这一事实已在 SR-04.C1 扣过，本条取轻档下沿 0.25')

# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'GT': {
        'SR-02.C4': ('PASS', None, 0,
                     'Judge 说同排相邻两环直接相交。复核：GT 上排环左距 250（--u 计），外径 230，缝宽 20，环线 15，缝比环线略宽，三道缝等宽，'
                     '截图上蓝黑、黑红之间都有白缝。Judge 判错'),
        'SR-03.C5': ('PASS', None, 0,
                     'Judge 说环线约为直径的 1/10–1/12。复核：环线 15、外径 230，约 1/15.3，正合条文。Judge 目测偏差'),
    },
    'kimi-k3': {
        'SR-01.C5': ('FAIL', 'light', 0.7,
                     '二次复核（Judge 判 PASS，判松）：1280 宽时五环包围盒 396–883，占页面 0.381；条文“明显窄于半个页面不满足”。程序失败线 0.38，'
                     '它刚高出一点，交给 Judge 后判了通过。比 deepseek（0.25，中档 0.8）偏得少，取轻档上段 0.7'),
        'SR-02.C4': ('FAIL', 'medium', 1.15,
                     '二次复核改档内段：Judge 结论对（中 1.0）。蓝黑、黑红、黄绿三处缝都约 54px，是环线 8 的六七倍，三个成员全错，按条文取中档上段 1.15'),
        'SR-04.C1': ('FAIL', 'severe', 1.65,
                     '二次复核改档内段：Judge 结论对（重 1.3）。八个交点都是下排环在上，四对全是叠放，成员全错，取重档上段 1.65'),
        'SR-04.C3': ('FAIL', 'medium', 1.15,
                     '二次复核改档内段：Judge 结论对（中 1.0）。四对环旁都多画了一段错位的短弧（蓝、黑×2、红环内，黄、绿环顶），交点处有断口，四对都受影响，取中档上段 1.15'),
        'SR-02.C7': ('PASS', None, 0,
                     'Judge 的理由是“蓝与黑、黑与红不相交”，但条文要求相交的是蓝黄、黄黑、黑绿、绿红四对；源码与截图上这四对都各有两个交点。'
                     '扣合与断口由 SR-04.C1/C3 判'),
        'SR-02.C8': ('PASS', None, 0,
                     'Judge 说有“重影和双线效果”。复核：环是 SVG 纯色描边，没有阴影、外描边或立体效果；交点附近多出的短弧和断口是叠放分段画错，'
                     '同一事实已在 SR-04.C3 扣过，本条不重复'),
        'SR-04.C2': DEP_C2,
    },
    'qwen3.8-max': {
        'SR-03.C5': ('PASS', None, 0,
                     'Judge 说环线“明显比十五分之一粗很多”。复核：源码环线 13、外径约 213，约 1/16，截图上是细环。Judge 判错'),
        'SR-02.C4': ('FAIL', 'medium', 1.15,
                     '二次复核改档内段：Judge 结论对（中 1.0）。上排圆心距 200、外径 207，蓝黑、黑红各重叠约 7px；下排黄绿同样重叠约 7px。三个成员全错，取中档上段 1.15'),
        'SR-04.C1': ('FAIL', 'severe', 1.45,
                     'Judge 判 PASS。逐个交点取色：蓝黄两个交点都是黄在上，绿红两个交点都是绿在上；黄黑两个交点（与蓝、绿挤在一起）都是黑在上。'
                     '三对只是叠放，只有黑绿一上一下。初次复核记“黄黑看不清、中 1.0”不准，二次复核改为三对失败，取重档中段 1.45'),
    },
    'deepseek-v4-pro-0813': {
        'SR-01.C8': ('DUPLICATE', None, 0,
                     'Judge 理由是 500 宽时“依然残缺”。源码 SVG 固定 360×180，500 宽时放得下、不需要缩小，排列与宽屏一致；'
                     '“残缺”是上排三环被 SVG 顶边裁掉的同一事实，记在 SR-02.C1'),
        'SR-02.C2': ('PASS', None, 0,
                     'Judge 说上排左侧是黄色。复核：上排从左到右是蓝、黑、红的弧（蓝在 x≈460–520、黑居中、红在右），下排是黄、绿，位置颜色都对。Judge 看错'),
        'SR-02.C3': ('PASS', None, 0,
                     '源码上排圆心 (0,0)、(130,0)、(260,0)，同一水平线、等距 130；截图上三段弧的底部也在同一高度。残缺记在 SR-02.C1'),
        'SR-02.C4': ('FAIL', 'medium', 1.15,
                     '结论对、理由不对（不是“严重重叠”）。源码同排圆心距 130、外径 128，三处缝都只有约 2px，环线 8，接近相切。三个成员全错，取中档上段 1.15（二次复核由 1.0 改）'),
        'SR-02.C5': ('PASS', None, 0,
                     '源码下排圆心同在 y=60，比上排低 60，外径 128，不到半个直径；截图上黄、绿两环等高。Judge 理由是残缺带来的错觉'),
        'SR-02.C6': ('PASS', None, 0,
                     '源码黄环 cx=65 正在蓝 0 与黑 130 之间，绿环 cx=195 正在黑 130 与红 260 之间。Judge 把下排当成上排看错'),
        'SR-02.C7': ('PASS', None, 0,
                     '源码蓝(0,0) 与黄(65,60) 圆心距约 88，小于两倍半径 120，其余三对同理，四对都各有两个交点，截图上也都相交。扣合由 SR-04 判'),
        'SR-03.C1': ('PASS', None, 0,
                     '五个圆 r 都是 60、环线都是 8，外径相同；上排看起来小是被裁掉，记在 SR-02.C1'),
        'SR-03.C2': ('DUPLICATE', None, 0,
                     'Judge 理由是蓝、红环“未闭合、是残缺的弧线”，即上排被裁的同一事实，记在 SR-02.C1；看得见的部分是正圆弧，不是椭圆或多边形'),
        'SR-03.C4': ('PASS', None, 0,
                     '五个圆 stroke-width 都是 8，截图上环线粗细均匀；Judge 理由是残缺，记在 SR-02.C1'),
        'SR-03.C5': ('PASS', None, 0,
                     'Judge 说环线“明显过粗”。源码环线 8、外径 128，约 1/16，截图上是细环。Judge 判错'),
        'SR-03.C6': ('PASS', None, 0,
                     '颜色为 #0081c8、#000000、#ee334e、#fcb131、#00a651，正是中蓝、纯黑、鲜红、金黄、鲜绿；Judge 理由是位置与残缺，不是色相'),
        'SR-03.C7': ('PASS', None, 0,
                     '每个环都是单一纯色描边，没有渐变或纹理；Judge 理由是残缺，记在 SR-02.C1'),
        'SR-04.C1': ('FAIL', 'severe', 1.65,
                     '结论对、理由不对（不是“残缺无法形成”）。源码先画五个整圆，再用裁剪路径补画上层弧，但补画的弧落在环外；逐个交点截图八处都是黄或绿（下排）在上，'
                     '四对全是叠放。与 kimi 同一现象同值，成员全错取重档上段 1.65（二次复核由 1.3 改）'),
        'SR-04.C2': DEP_C2,
        'SR-04.C3': ('FAIL', 'light', 0.35,
                     '复核：蓝黄、黑绿两处交点外侧各有一个约 4px 的蓝色或黑色小方块，是补画弧的裁剪路径边角，属于条文说的杂色；其余交点干净。'
                     'Judge 的“断口”说法夸大。八个交点里两处出错，取轻档下段 0.35（二次复核由 0.5 改）'),
    },
}

NOTES = {
    'GT': 'GT 门禁 G4 FAIL：冻结的 GT 沿用了源文件里嵌套的 <html><head><body> 骨架，判成“不是一个完整 HTML 文档”。GT 已冻结，没有改；'
          '用户 12-22 09:11Z：“照现状记录： 和 case-237 一样，不写 release_ready_01。”validation_01 / release_ready_01 不写。下面的 GT 分只作对照。',
    'deepseek-v4-pro-0813': '门禁 G4 FAIL：<style> 写在 <head> 之外。上排三环的圆心放在 SVG 的 y=0，上半圈被 SVG 顶边裁掉，蓝环只剩约四分之一；'
                            '这一事实只在 SR-02.C1 扣一次，其余因“残缺”判 FAIL 的条件按各自要看的事实重判。',
}


def main():
    out = {'case_id': 'case-244', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 冻结，27 条，score_modules M1 1.5 / M2 8.5）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码和三种宽度的截图、逐个交点的取色；运行目录未改动',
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
            'status': 'REFERENCE_ONLY' if model == 'GT' else 'USER_CONFIRMED_ADJUDICATIONS'}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'])


if __name__ == '__main__':
    main()
