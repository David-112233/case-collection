"""Case-230 R02 round score (2026-12-01 input, release_ready_01): Agent review + module scoring (0 API).

Reads paid_runs/<model>, measures each run's own full-page image, applies the review adjudications below and
writes round_final_score.json. Run directories are not modified.

Scoring (rules eval_rules.json score_modules / severity_policy):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent FAIL value follows the same scale used by the Judge for
  the same phenomenon on another model.
- D = sum over modules of max(0, cap - module deductions), M1 (SR-01/02/07) cap 2, M2 (SR-03..06) cap 8;
  Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'preparation'))
import case_page_facts as probe  # noqa: E402  (same paper statistics as the program proof)

RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')


def blue(p):
    return p[2] > p[0] + 30


def runs(points):
    out, start = [], None
    for k, p in points:
        if blue(p) and start is None:
            start = k
        if not blue(p) and start is not None:
            out.append([start, k - start])
            start = None
    return out


def measure(subject):
    """Paper fill / gradient (same statistic as the SR-04 program proof) and exposed-blue facts."""
    image = Image.open(HERE / 'paid_runs' / subject / 'collection-01/assets/s0000-document-context.png').convert('RGB')
    box = ImageChops.difference(image, Image.new('RGB', image.size, image.getpixel((0, 0)))).convert('L') \
        .point(lambda v: 255 if v > 8 else 0).getbbox()
    if subject.startswith('deepseek'):      # skip the visible code-fence text in the top corners (G4)
        box = (box[0] + 60, 60, box[2] - 60, box[3])
    paper = probe.paper_facts(image, box)
    drops = sorted(paper['drops'])
    pixels = [(y, image.getpixel((x, y))) for y in range(box[1], box[3]) for x in range(box[0], box[2])]
    blues = sorted((p for p in pixels if blue(p[1])), key=lambda t: -sum(t[1]))
    top = blues[:max(1, len(blues) // 20)]
    facts = {'content_box': list(box), 'paper_mode_grey': paper['mode_grey'], 'paper_runs': paper['runs'],
             'paper_median_left_minus_right': drops[len(drops) // 2] if drops else None,
             'paper_runs_right_greyer_share': round(sum(x >= 1.5 for x in drops) / len(drops), 2) if drops else None,
             'blue_pixels': len(blues),
             'blue_brightest5pct_rgb': [round(sum(t[1][i] for t in top) / len(top)) for i in range(3)],
             'blue_brightest5pct_median_rel_y': round(sorted((t[0] - box[1]) / (box[3] - box[1]) for t in top)[len(top) // 2], 2)}
    scans = {'qwen3.8-max': [('col', x) for x in (450, 475, 500, 625, 650, 675)] + [('row', y) for y in (260, 300, 340, 380, 410)],
             'kimi-k3': [('col', x) for x in (385, 430, 460)] + [('row', y) for y in (200, 240)]}
    facts['blue_runs'] = [{'axis': a, 'at': v, 'runs': runs([(y, image.getpixel((v, y))) for y in range(box[1] - 5, box[3] + 5)]
                                                            if a == 'col' else [(x, image.getpixel((x, v))) for x in range(box[0] - 5, box[2] + 5)])}
                          for a, v in scans.get(subject, [])]
    return facts


# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'kimi-k3': {
        'SR-04.C5': ('FAIL', 'medium', 1.0,
                     '用户 2026-12-01 复核改判：画面上只看到纸片相对蓝色字母平移，看不出以左侧为轴抬起、也没有立体感。测量：L 底横下方露蓝从左到右 12→13→14px（blue_runs col 385/430/460），L 竖笔右侧露蓝 y=200→240 为 9→8px；GT 同位置 5→9px。'
                     'Judge 理由逐字复述判定文字（“左侧与蓝色贴合、右侧露出蓝色渐宽”），没有给出具体观察；“右侧有蓝、左侧没有”在向左上平移时同样成立，'
                     '能区分抬起的只有“越往右越宽”，而这里只差 1–2px。与 DeepSeek 同一现象（整体平移，Judge 判中 1.0）取同一尺度：中档 1.0'),
    },
    'qwen3.8-max': {
        'SR-04.C5': ('FAIL', 'medium', 1.0,
                     '用户 2026-12-01 复核改判：画面上只看到纸片相对蓝色字母平移，看不出以左侧为轴抬起、也没有立体感。测量：右侧露蓝在 L 竖笔（靠左）3–4px、L 横笔末端与 E、N 右侧（靠右）3–4px（blue_runs row 260–380），从左到右不变宽；GT 同位置 5→9px。'
                     'Judge 理由逐字复述判定文字（“左侧与蓝色贴合、右侧露出蓝色渐宽”），没有给出具体观察；“右侧有蓝、左侧没有”在向左上平移时同样成立，'
                     '能区分抬起的只有“越往右越宽”，而这里只差 1–2px。与 DeepSeek 同一现象（整体平移，Judge 判中 1.0）取同一尺度：中档 1.0'),
        'SR-05.C2': ('FAIL', 'medium', 1.0,
                     '复核：五个字母外轮廓的下边都没有露出蓝色（blue_runs 各列在字母底边 y≈405–415 处无蓝色，y=410 整行无蓝）；'
                     '蓝色只出现在笔画右边和 L 横笔、E 底横的上沿。Judge 判 PASS 与截图不符。外侧下边露蓝在五个字母上整体缺失，'
                     '但右边露蓝和内侧露蓝仍在，判中档 1.0'),
    },
    'deepseek-v4-pro-0813': {
        'SR-01.C3': ('DUPLICATE', None, 0,
                     'Judge 的 FAIL 理由是左上角可见 ```html 等多余文字，即 G4 门禁违规（代码围栏）的同一事实；同一事实只扣一次，本条记 0，归 G4'),
        'SR-04.C2': ('PASS', None, 0,
                     '复核：纸片内部横向剖面左段比右段平均亮约 4.6 级，92% 的剖面右侧更灰（paper_median_left_minus_right），'
                     '与 Qwen 由程序判 PASS 的 3.1 级同一尺度；纸片整体发灰已由 SR-04.C1 扣。Judge 把整体灰色当成“均匀无渐变”，改判 PASS。'
                     '程序未判是因为页面上有代码围栏文字，不满足“只有标题”的前提'),
        'SR-04.C3': ('PASS', None, 0, '同上，右侧更灰，方向正确，改判 PASS'),
        'SR-05.C6': ('FAIL', 'light', 0.5,
                     '流水线 UNRESOLVED（Judge 认为截图中无法确定）。复核：露出蓝色最亮的 5% 平均为 rgb(70,88,106)，仍是深藏青，'
                     '且多位于内容区中下部（median rel-y 0.63），靠上没有较亮、接近天蓝的位置；GT 最亮处约 rgb(185,215,230)。'
                     '只缺明暗变化这一细节，轻档 0.5（与 11-24 同一现象同值）'),
    },
}


def main():
    out = {'case_id': 'case-230', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_ready_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（2026-12-01 input，26 条，score_modules M1 2 / M2 8）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各运行自身整页图的测量（measurements）与输出源码；运行目录未改动',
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
        modules, d = [], 0
        for mod in MODULES:
            ded = round(sum(v['deduction'] for k, v in final.items() if k.split('.')[0] in mod['requirements']), 2)
            got = max(0, mod['cap'] - ded)
            d += got
            modules.append({'id': mod['id'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
        out['subjects'][model] = {
            'pipeline': {'counts': {k: sum(r['verdict'] == k for r in rows.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')},
                         'publication_status': score['publication_status'], 'judged_deductions': {k: v[1] for k, v in judged.items()},
                         'failed_gates': failed_gates},
            'measurements': measure(model),
            'adjudications': records,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': round(d, 2), 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'USER_CONFIRMED_ADJUDICATIONS',
            'confirmation': '用户 2026-12-01 确认 4 处 Agent 改判，并改判 Kimi、Qwen 的 SR-04.C5 为 FAIL（只见平移、无抬起感）'}
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, s['modules'], 'D', s['D'], 'gates', s['pipeline']['failed_gates'], '->', s['round_score'], s['final_fails'])


if __name__ == '__main__':
    main()
