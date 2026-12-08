"""Case-237 R02 round score (2026-12-08, rules manual_v1, release_candidate_02): Agent review + module scoring (0 API).

Reads paid_runs/<model>, measures each run's own full-page image (the panel's dark bounding box),
applies the review adjudications below and writes round_final_score.json. Run directories are not modified.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the reason is the same fact as another condition; it is charged once, on that condition.
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01) cap 1, M2 (SR-02..SR-10) cap 7,
  M3 (DR-01..DR-03) cap 2; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed all 10 adjudications on 2026-12-08 14:44Z ("确认，修改后提交到云端仓库").
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')


def panel_box(subject):
    """Bounding box of the near-black panel (rows/columns with > 200 pixels of luminance < 25) in the desktop image."""
    image = np.asarray(Image.open(HERE / 'paid_runs' / subject / 'collection-01/assets/s0000-document-context.png').convert('L'))
    dark = image < 25
    rows, cols = np.where(dark.sum(1) > 200)[0], np.where(dark.sum(0) > 200)[0]
    x0, x1, y0, y1 = int(cols.min()), int(cols.max()), int(rows.min()), int(rows.max())
    return {'xyxy': [x0, y0, x1, y1], 'centre': [(x0 + x1) / 2, (y0 + y1) / 2],
            'margin_top_bottom': [y0, image.shape[0] - 1 - y1]}


# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'kimi-k3': {
        'SR-03.C1': ('FAIL', 'light', 0.75,
                     '复核：图标路径（svg path）没有右侧竖笔，画出来是一个“C”形，认不出是镜像的 D；“RECORD PLAYERS”末尾的 R、S 被唱片盖住。'
                     'Judge 只看到文字被遮，漏了图标。两项出错，轻档上沿 0.75'),
        'SR-06.C2': ('FAIL', 'light', 0.5,
                     '复核：唱臂竖直、位于电源键上方，但下半段压在唱片上，唱头（整页图 x≈831–860, y≈470–500）落在唱片纹路上，不在唱片外。'
                     '判定文字把“唱头不在唱片外”列为不满足；Judge 理由是复述条文。只错位置一项，轻档 0.5'),
        'SR-07.C3': ('FAIL', 'light', 0.5,
                     '复核：源码把 9 个刻度放在 150°→30°（0° 朝上、顺时针），画面上刻度 1 在旋钮正下偏右，沿旋钮右侧往上排到右上方的 9，'
                     '不经过旋钮上方。起点位置明显不对（应在左下方），刻度逐个变长是对的。轻档 0.5'),
        'SR-08.C4': ('FAIL', 'light', 0.5,
                     '复核：箭头和“CLICK ME”在面板外、水平居中于面板（整页图 x≈640），电源键在面板右下角（x≈880），明显不在电源键正下方。'
                     '箭头朝上、文字在下都对，只错位置，轻档 0.5'),
    },
    'qwen3.8-max': {
        'SR-01.C3': ('FAIL', 'light', 0.25,
                     '复核：面板（不含下方提示）上边距 88px、下边距 206px，中心比视口中心高约 60px（panel_box）。水平居中正确；'
                     '判定文字要求竖直方向没有明显偏移，提示不计入面板。偏移可见但不靠向一角，轻档下沿 0.25'),
    },
    'deepseek-v4-pro-0813': {
        'SR-06.C2': ('FAIL', 'medium', 1.0,
                     '复核：.tonearm-arm 用 translate(-50%, -100%) 把唱臂画在底座圆心的上方，唱头（.tonearm-head）留在底座圆心。'
                     '默认状态下唱臂朝上、很短，没有贴着唱片右缘，唱头在底座上而不在电源键上方。Judge 理由是复述条文。位置要求整体不成立，中档 1.0'),
        'SR-06.C1': ('DUPLICATE', None, 0,
                     '底座、唱臂、方块唱头三部分都有，底座在右上方；“唱臂向上伸出、唱头在底座上”是 SR-06.C2 的同一事实，本条记 0，归 SR-06.C2'),
        'SR-07.C2': ('FAIL', 'light', 0.5,
                     '复核：9 个刻度和数字 1–9 排成一圈，但这圈的圆心是空的，VOL 旋钮在这圈刻度的正下方（源码 knobCenter 22.5px 与旋钮实际位置不符），'
                     '刻度没有围着旋钮。数量、数字、顺序都对，只错位置，轻档 0.5。刻度 1 相对旋钮在左上方（SR-07.C3）是同一事实，不另扣'),
        'SR-08.C4': ('FAIL', 'light', 0.5,
                     '复核：箭头和“CLICK ME”在面板外、水平居中于面板（整页图 x≈640），电源键在面板右下角（x≈846），明显不在电源键正下方。'
                     '只错位置，轻档 0.5（与 kimi 同一尺度）'),
        'DR-02.C1': ('FAIL', 'medium', 1.0,
                     '复核：刻度方位按 cos/sin（0° 朝右）摆放，指示线按 CSS rotate（0° 朝上）转动，两者差 90°。点刻度 5（在圈的正下方）后指示线指向右，'
                     '点刻度 9（右上方）后指向左上方，两次都没指向被点的刻度。Judge 只记了刻度 9。与 qwen（指示线会转、两次都指错）同一情形，中档 1.0'),
    },
}

NOTES = {
    'kimi-k3': '刻度点不动是输出自身的问题：.tick line { pointer-events: none } 同时作用在透明的点击热区线上，刻度和数字都点不到（本地点击核对，指示线不动）。DR-02.C1 维持 Judge 重档 1.3。',
    'qwen3.8-max': '指示线会转，但两次都指错（点 5 指向左侧，点 9 指向 3、4 之间）。',
    'deepseek-v4-pro-0813': ('门禁 G3/G4 为 UNRESOLVED（Google Fonts 样式表内容没取到），不算违规、不扣分。'
                             '“RECORD PLAYERS”最后的 S 下半被唱片遮住，字仍读得出，SR-03.C1 维持 PASS。'
                             'DR-01.C1 唱头碰不到唱片与 SR-06 的唱臂画反有关，但它是点击后的落点要求，三家同样计入，维持 1.0。'),
}


def main():
    out = {'case_id': 'case-237', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_02.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-08 冻结，39 条，score_modules M1 1 / M2 7 / M3 2）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各运行自身的截图（整页图、动作状态图）、panel_box 测量与输出源码；运行目录未改动',
           'gt_note': 'GT 自测 GT_retry03（release_candidate_02）39 条全部 PASS。release_candidate_02 只比 01 多一个 3 倍放大图（case_dynamic_zoom），'
                      '在第二次 GT 自测后、任何模型评测前加入，四个被测对象同样使用。',
           'judge_note': 'Judge 的多条 PASS 理由逐字复述判定文字（三家同条理由几乎相同），复核时对照截图逐条看过 39×3 条；下列改判即复核结果。',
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
                          'source': 'program' if r.get('evidence_refs') and not r.get('judge_required') else 'judge'}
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
                         'gates': {g['gate_id']: g.get('verdict') for g in gates}, 'failed_gates': failed_gates,
                         'modules': pipe_modules,
                         'score': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'measurements': {'panel_box_px': panel_box(model)},
            'adjudications': records,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'note': NOTES[model],
            'status': 'USER_CONFIRMED_ADJUDICATIONS',
            'confirmed': {'by': 'Rong', 'at': '2026-12-08T14:44:52Z', 'words': '确认，修改后提交到云端仓库'}}
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score'])


if __name__ == '__main__':
    main()
