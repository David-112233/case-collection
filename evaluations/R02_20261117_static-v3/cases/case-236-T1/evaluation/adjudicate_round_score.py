"""Case-236 R02 round score (2026-12-08, rules manual_v1, release_candidate_01): Agent review + module scoring (0 API).

Reads paid_runs/<model>, measures each run's own full-page image (dark blobs: buttons, shoulders, ports),
applies the review adjudications below and writes round_final_score.json. Run directories are not modified.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the Judge's reason is the same fact as another condition; it is charged once, on that condition.
- UNRESOLVED rows are decided in ADJ; none may remain.
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01/02, DR-01) cap 1, M2 (SR-03..07) cap 7,
  M3 (SR-08) cap 2; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status USER_CONFIRMED_ADJUDICATIONS: Rong confirmed all 22 adjudications on 2026-12-22 ("定下并推 main").

2026-12-22, user: "case-236重新获取qwen的输出并进行评分，然后GT的左肩键视为通过". qwen is scored from the
regenerated output (run paid_runs/qwen3.8-max_retry03); the Dec 8 run (blank page, 0) stays on record.
GT SR-07.C1 is recorded as PASS by the user's adjudication; the GT run directory is not changed.
"""
import json
from collections import deque
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')
RUN_DIRS = {'qwen3.8-max': 'qwen3.8-max_retry03'}   # user 2026-12-22: regenerate qwen and score it


def dark_blobs(subject, threshold=70, min_px=6):
    """Connected dark regions (mean RGB < threshold) of the desktop full-page image: x, y, w, h, pixels."""
    run = RUN_DIRS.get(subject, subject)
    image = Image.open(HERE / 'paid_runs' / run / 'collection-01/assets/s0000-document-context.png').convert('RGB')
    w, h = image.size
    px = image.load()
    dark = [[sum(px[x, y]) / 3 < threshold for x in range(w)] for y in range(h)]
    seen = [[False] * w for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if dark[y][x] and not seen[y][x]:
                seen[y][x] = True
                queue, pts = deque([(y, x)]), []
                while queue:
                    a, b = queue.popleft()
                    pts.append((a, b))
                    for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= c < h and 0 <= d < w and dark[c][d] and not seen[c][d]:
                            seen[c][d] = True
                            queue.append((c, d))
                if min_px <= len(pts) < 3000:
                    ys, xs = [p[0] for p in pts], [p[1] for p in pts]
                    out.append([min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, len(pts)])
    return sorted(out)


# evidence_id -> (verdict, band, value, reason)
ADJ = {
    'kimi-k3': {
        'SR-02.C3': ('FAIL', 'medium', 0.75,
                     '复核：输出是一张 SVG，整体只用 rotate(38) 旋转，没有 perspective、skew 或 matrix；画面上主机顶面和屏幕都是保持直角的矩形，'
                     '互相平行的棱完全不汇聚，正是判定文字写明不满足的“严格平行投影”。Judge 理由与 DeepSeek 逐字相同，是复述条文。整条要求没有体现，取中档下沿 0.75'),
        'SR-03.C2': ('FAIL', 'light', 0.5,
                     '复核：主机侧面（rect y=500–522）画在主机顶面（y=430–570）之下，被顶面完全盖住；两个手柄的侧面画到 y=582，露出约 12px 的深色边。'
                     '画面上两个手柄有厚度、主机看不出厚度，三段不像等厚。主机仍与手柄顶面齐平，轻档 0.5'),
        'SR-03.C5': ('FAIL', 'medium', 1.0,
                     '复核：沿长轴手柄长 180、主机长 340（SVG 源码 rect 宽度），比值 0.53，整页图上同样是手柄约为主机一半。'
                     '判定文字把“接近一半”列为不满足；Judge 说“约为四分之一”与画面不符。两个手柄都如此，中档 1.0'),
        'SR-06.C1': ('DUPLICATE', None, 0,
                     '复核：两个手柄各有 1 个大圆键（约 33px）和 4 个小圆键（约 15px），右手柄另有 1 个单独小键（dark_blobs），数量和圆形都对。'
                     'Judge 的 FAIL 理由是“排成方阵而非菱形”，即 C2 的同一事实；同一事实只扣一次，本条记 0，归 SR-06.C2'),
        'SR-07.C3': ('FAIL', 'medium', 1.0,
                     '流水线 UNRESOLVED（Judge：看不到主机朝向观者的长侧面）。复核：源码在主机侧面画了长条插口和两个圆孔（y=506–516），'
                     '但侧面整个被主机顶面盖住（见 SR-03.C2），画面上一个接口都看不到。采证完整，看不到是输出本身造成的，按模型缺失判 FAIL；'
                     '源码里有接口、数量形状都对，取中档 1.0'),
        'SR-07.C2': ('FAIL', 'light', 0.25,
                     '流水线 UNRESOLVED。肩键两块都是黑色；接口成员因 SR-07.C3 缺失而无法成立，按依赖政策（DEC-029）下游判 FAIL，只缺一个成员，轻档下沿 0.25'),
        'SR-07.C4': ('FAIL', 'light', 0.25,
                     '流水线 UNRESOLVED。接口在画面上不存在，位置条件因 SR-07.C3 无法成立，按依赖政策（DEC-029）下游判 FAIL；源码里接口居中，轻档下沿 0.25'),
    },
    'qwen3.8-max': {   # regenerated output, run qwen3.8-max_retry03 (2026-12-22)
        'SR-02.C1': ('FAIL', 'medium', 1.0,
                     '复核：源码用 CSS 3D 拼了 24px 厚的盒子，但侧面的变换算错，整页图上看不到任何侧面；三段是平铺在一个平面上的菱形，'
                     '接口悬在前沿外面。画面上没有厚度，与 DeepSeek 同一现象同值，中档 1.0'),
        'SR-02.C2': ('DUPLICATE', None, 0,
                     '视线方向是斜上方；看不到侧面厚度是 SR-02.C1 的同一事实，本条记 0，归 SR-02.C1'),
        'SR-03.C5': ('FAIL', 'medium', 1.0,
                     '复核：源码 LW=150、CW=300、RW=150，手柄是主机的一半；整页图上沿长轴量也是约一半。条文把“接近一半”列为不满足；'
                     'Judge 说“约四分之一”与画面不符。与 Kimi 同一现象同值，中档 1.0'),
        'SR-06.C1': ('PASS', None, 0,
                     '复核：两个手柄各有 1 个大圆键和 4 个小圆键，排成 2×2；其中一个小键被一条斜黑线压过，Judge 误数成 3 个。数量和圆形都对'),
        'SR-06.C2': ('FAIL', 'medium', 0.8,
                     '复核：四个小键排成 2×2 方阵，不是菱形（Judge 的理由“只有 3 个”不对，但结论对）。两个手柄都如此，沿用 Judge 的中档 0.8，与 Kimi 同值'),
        'SR-06.C3': ('PASS', None, 0,
                     '复核：右手柄大键左下方有一个单独的小圆键，不属于那 2×2 四个，Judge 漏看'),
        'SR-06.C5': ('FAIL', 'light', 0.5,
                     '流水线 UNRESOLVED（Judge：看不出高度差）。复核：源码给按键画了侧面，但和机身侧面一样没渲染出来，整页图上大小按键都是平的圆片，'
                     '看不出凸起。条文把“按键都没有凸起”列为不满足；按键其他方面都对，轻档 0.5'),
        'SR-06.C8': ('PASS', None, 0,
                     '复核：单独的小键在右手柄所有按键中最靠下（Judge 以为它不存在才判 FAIL）'),
        'SR-07.C2': ('PASS', None, 0,
                     '复核：源码两块肩键都是 #1A1A1A，整页图上也是两块黑色长方块；三个接口是黑色。Judge 把两条手柄颜色的突出条当成肩键，'
                     '那是渲染错位的侧面，已记在 SR-08.C3'),
        'SR-07.C3': ('FAIL', 'light', 0.5,
                     '复核：中间长条、两侧小圆点的排列对，但机身没有侧面，接口悬在主机前沿外面。与 DeepSeek（接口画在顶面）同一尺度，轻档 0.5'),
        'SR-08.C3': ('FAIL', 'light', 0.5,
                     '复核：两个手柄上各有一条与光照无关的斜黑线，手柄外端各伸出一条手柄颜色的渐变条，都是侧面变换出错的面片。整体明暗仍平顺，轻档 0.5'),
    },
    'deepseek-v4-pro-0813': {
        'SR-02.C1': ('FAIL', 'medium', 1.0,
                     '复核：三段都是没有厚度的平面 div，经 rotateX(55deg) rotateZ(-28deg) 放倒；源码没有任何侧面元素，整页图上机身边缘只有接触阴影和左侧光照叠层，'
                     '看不到侧面。判定文字把“没有厚度的平面图”列为不满足；它确实平放、顶面朝上，中档 1.0'),
        'SR-02.C2': ('DUPLICATE', None, 0,
                     '视线方向确是斜上方俯视；看不到侧面厚度是 SR-02.C1 的同一事实（机身没有厚度），本条记 0，归 SR-02.C1'),
        'SR-06.C4': ('FAIL', 'medium', 1.0,
                     '复核：整页图上大按键直径约 24–26px，小按键约 3–4px（dark_blobs），约 6 倍；判定文字把“三倍以上”列为不满足。'
                     '源码写的是 22% 对 11%，但小键的 11% 是相对于只占手柄 40% 的菱形框，实际约 4.4%。两个手柄都如此，中档 1.0'),
        'SR-07.C3': ('FAIL', 'light', 0.5,
                     '复核：三个接口画在主机顶面靠前沿处，不在侧面（机身没有侧面，见 SR-02.C1）；两侧圆孔直径约 31px，比大按键还大，不是小圆孔。'
                     '数量和“中间长条、两侧圆孔”的排列对，位置问题与 SR-02.C1 有重叠，轻档 0.5'),
    },
}


def main():
    out = {'case_id': 'case-236', 'round': 'R02_20261117_static-v3', 'release': 'evaluation/runtime/release_candidate_01.json',
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-08 冻结，37 条，score_modules M1 1 / M2 7 / M3 2）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据各运行自身整页图的测量（measurements）与输出源码；运行目录未改动',
           'gt_note': 'GT 的 SR-07.C1（左肩键被视角遮住）流水线判 FAIL；规则备注写明“完全看不见记 UNRESOLVED”，但备注没有进入 Judge 提示词。用户 2026-12-22 改判通过（原话：GT的左肩键视为通过），GT 运行目录不改。validation_record 只认 GT 运行全部 PASS，v6 发布工具没有人工裁定入口，所以按现状记录、不写 validation_01 和 release_ready_01（用户 2026-12-27 原话：按现状记录）。',
           'subjects': {}}
    for model in SUBJECTS:
        run = HERE / 'paid_runs' / RUN_DIRS.get(model, model)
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
            'measurements': {'dark_blobs_xywh_px': dark_blobs(model)},
            'adjudications': records,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'USER_CONFIRMED_ADJUDICATIONS',
            'confirmation': '用户 2026-12-22 04:21Z 选“定下并推 main”，确认 kimi、deepseek 的 11 处和新 qwen 的 11 处改判'}
    out['subjects']['qwen3.8-max']['run_directory'] = 'paid_runs/qwen3.8-max_retry03'
    out['subjects']['qwen3.8-max']['note'] = (
        '用户 2026-12-22：“case-236重新获取qwen的输出并进行评分”。新输出在 outputs/qwen3.8-max_regen20261222.html'
        '（批次 generation/case-236_qwen_regen_20261222_01）。12-08 的旧输出页面只有背景（脚本对 null 调用 .map），'
        '旧运行 paid_runs/qwen3.8-max 记 0 分，作为记录保留，不再计入。qwen3.8-max 同时是 Judge 模型，评自己的输出。'
        'qwen3.8-max_retry02 是环境检查未过的空运行（容器内核版本号变了，0 次调用）；retry03 由 run_qwen_regen_20261222.py 接受了'
        '只差内核构建号的 host_platform，其余环境检查全过。')
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'])


if __name__ == '__main__':
    main()
