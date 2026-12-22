"""Case-251 R02 round score (2026-12-22, rules manual_v1, release_candidate_01..03): Agent review + module scoring (0 API).

Reads paid_runs/<run> for every run of a subject, merges them, applies the adjudications below and writes
round_final_score.json. Run directories are not modified.

Runs (user 2026-12-22 09:14Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元"):
- GT: the Judge API answered 2 batches (0.27 CNY); the next reservation would pass the 1 CNY cap, so the other
  100 conditions are judged by Claude below (AGENT_PASS).
- kimi-k3: one run, every condition answered (2.17 CNY).
- qwen3.8-max: the 5th batch got HTTP 400 at 09:36Z and the run stopped; qwen3.8-max_retry02 (release_candidate_02,
  --evidence-file preparation/supplement_qwen3.8-max.json) sent only the 84 conditions without a Judge answer and
  stopped at the subject cap with 27 left (0.76 CNY of the cap is held by the 400 attempt).
- deepseek-v4-pro-0813: frozen batch 1 got HTTP 400 twice (09:37Z first run, 09:39Z retry02, same content);
  deepseek-v4-pro-0813_retry03 (release_candidate_03, supplement without batch 1) stopped at the subject cap
  (1.50 CNY held by the two 400 attempts).
Merge: a later run's answer replaces an earlier placeholder (budget halt, HTTP 400, batch never sent); the Judge's
own answers, UNRESOLVED included, are never replaced by a placeholder. Conditions still without an answer are
judged by Claude (AGENT_PASS or ADJ).

Evidence for each adjudication: the output source (outputs/<model>.html), renders at 1280x900, 1920x1080, 700x900,
600x900, 500x800, 375x667 and 1280x640 (full page and scrolled to the bottom), a 2x zoom of the card column at
1280x900, and computed font sizes / boxes read in the browser.

Scoring (rules eval_rules.json score_modules):
- Each FAIL keeps the Judge's in-band value (DEC-052, continuous bands light 0.25-0.75 / medium 0.75-1.25 /
  severe 1.25-1.75) unless overridden in ADJ; an Agent value uses the same bands.
- DUPLICATE: the reason is the same fact as another condition; charged once, on that condition.
- Second review (user 09:52Z: "再复核一遍"): every condition re-read, PASS included. Rules applied as in case-243's second
  pass: what cannot be seen is not charged; a downstream FAIL only when the upstream object is confirmed missing; one
  fact is charged once. SR-05.C10/C11 are DUPLICATE of SR-05.C9 (the triangle exists but is misplaced).
- D = sum over modules of max(0, cap - module deductions): M1 (SR-01, SR-02, DR-01) cap 1.5, M2 (SR-03..SR-08)
  cap 8.5; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
- Status USER_CONFIRMED_ADJUDICATIONS: the user confirmed the second-review adjudications and scores on 2026-12-22
  09:56Z ("确认"): kimi 7.2, qwen 6.55, deepseek 5.5.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
RUNS = {
    'GT': ['GT'],
    'kimi-k3': ['kimi-k3'],
    'qwen3.8-max': ['qwen3.8-max', 'qwen3.8-max_retry02'],
    'deepseek-v4-pro-0813': ['deepseek-v4-pro-0813', 'deepseek-v4-pro-0813_retry02', 'deepseek-v4-pro-0813_retry03'],
}
PLACEHOLDER_PREFIXES = ('Light JSON/answer structure', 'Light transport/model/budget')

DUP_C9 = ('DUPLICATE', None, 0,
          '第二遍复核：页面上有三角形，只是没贴在斜边下半段；顶点位置、沿底边伸到哪里都是“位置不对”这一个事实，'
          '已在 SR-05.C9 扣过。上游“没有三角形”没有确认，不按依赖政策连带 FAIL（第一遍按依赖取 0.25，改为不重复扣）')

GT_ALL = ('PASS', None, 0, 'Judge 接口在 GT 1 元额度前停发，由 Claude 判：对照 GT 在 1280×900、1920×1080、700、600、500×800、375×667、'
          '1280×640（滚到底）的截图和源码逐条核对，符合；这些条件在第四步一致性检查时已逐条对 GT 核过')

AGENT_PASS = {
    'GT': None,   # every remaining GT condition, see GT_ALL
    'qwen3.8-max': (
        ['SR-02.C1', 'SR-02.C3', 'SR-02.C6', 'SR-02.C10', 'SR-02.C11', 'SR-02.C12', 'SR-03.C16', 'SR-03.C17', 'SR-03.C18',
         'SR-04.C2', 'SR-04.C7', 'SR-04.C13', 'SR-05.C14', 'SR-05.C15', 'SR-05.C16', 'SR-05.C17', 'SR-05.C18',
         'SR-06.C10', 'SR-06.C11', 'SR-06.C12', 'SR-06.C13', 'SR-06.C14', 'SR-06.C15', 'SR-06.C16',
         'SR-07.C6', 'SR-07.C17', 'SR-07.C19', 'SR-08.C4', 'SR-08.C5', 'SR-08.C6'],
        'Judge 没有答（第 5 批 400、补判到额度停发）或因遮挡答 UNRESOLVED，由 Claude 判：700 宽是宽屏版式、600 宽是窄屏版式；'
        '1280 与 1920 卡片同为 624 宽；窄屏卡片占满宽度、直角；滚到底照片铺满、末张下方留白且投影完整；窄屏横条占满宽度、'
        '高约标题区一半、01/03 深色在左、02/04 在右；编号 20.8px 稍粗、OPTION 20.8px 细体，同排居中、间隔约两字宽、比标题 28px 小；'
        '图标在标题高度右端、彩色、28px 比宽屏 24px 大；说明文字常规、窄屏一行或自动换行。源码里 LAVA CAKE 和两段说明文字逐字正确，'
        '宽屏被折角挡住的部分记在 SR-05.C9'),
    'deepseek-v4-pro-0813': (
        ['SR-01.C3', 'SR-01.C4', 'SR-01.C6', 'SR-01.C8', 'SR-02.C1', 'SR-02.C2', 'SR-02.C3', 'SR-02.C4', 'SR-02.C5',
         'SR-02.C6', 'SR-02.C10', 'SR-02.C11', 'SR-02.C12', 'SR-03.C13', 'SR-03.C14', 'SR-03.C15', 'SR-04.C2', 'SR-04.C7',
         'SR-04.C13', 'SR-05.C14', 'SR-05.C15', 'SR-05.C16', 'SR-05.C17', 'SR-05.C18', 'SR-06.C10', 'SR-06.C11',
         'SR-06.C13', 'SR-06.C14', 'SR-06.C16', 'SR-07.C6', 'SR-07.C7', 'SR-07.C8', 'SR-07.C10', 'SR-07.C11',
         'SR-07.C12', 'SR-07.C13', 'SR-07.C14', 'SR-07.C15', 'SR-07.C16', 'SR-07.C17', 'SR-07.C19',
         'SR-08.C4', 'SR-08.C5', 'SR-08.C6'],
        'Judge 没有答（第 1 批两次 400、补判到额度停发），由 Claude 判：照片居中、白罩半透明、四张卡片、无多余内容；'
        '宽屏卡片 39rem（624px）在 1280 与 1920 下相同、水平居中、高 156 约为宽度四分之一；700 宽屏、600 窄屏；'
        '窄屏卡片占满宽度、直角，横条占满宽度、01/03 深色在左、02/04 在右，编号与 OPTION 同排居中、字号相同、编号更粗；'
        '标题文字正确，两行同字号、第一行细第二行粗、都是该卡深色；5 个等距实心圆点由深到浅；说明文字黑色常规，窄屏一行或自动换行；'
        '窄屏图标在标题高度右端、32px 比宽屏 28.8px 大；滚到底照片铺满、末张下方约 16–19px 留白、投影完整'),
}

ADJ = {
    'GT': {},
    'kimi-k3': {
        'SR-02.C11': ('PASS', None, 0,
                      'Judge 看的是整页截图：body 背景 fixed+cover，整页截图在 640 高以下画出照片底边的黑色署名条和一段浅色空白，'
                      '真实滚到底时没有这条黑带。1280×640 滚到底（scrollY 62）末张卡片下沿 688、页面底 702，留白约 14px，与卡片间距 15.6px 相近，'
                      '右下投影可见；375×667 末张下方 16px'),
        'SR-02.C12': ('PASS', None, 0,
                      '同上：黑带是 fixed 背景在整页截图里的假象；真实滚动时照片和白罩一直铺到页面最底部'),
        'SR-05.C9': ('FAIL', 'severe', 1.3,
                     '保留 Judge 判定与值：深色三角形没有贴在色块斜边下半段里侧，而是另画在卡片中部到另一端的下沿（01/03 在右侧、02/04 在左侧），'
                     '与色块分离，四张都错，并盖在说明文字和圆点上（文字仍画在三角形上方、可读）'),
        'SR-05.C10': DUP_C9,
        'SR-05.C11': DUP_C9,
        'SR-07.C11': ('DUPLICATE', None, 0,
                      '源码每张 5 个圆点；02/04 后两个被错位的三角形挡住，同一事实记在 SR-05.C9'),
        'SR-04.C13': ('FAIL', 'medium', 0.75,
                      'Judge 判 PASS。复核 600、500、375 宽：横条高 3.1em 压在标题第一行上，DELICIOUS 上半约 14px（共 31px）被横条盖住，四张都一样；'
                      '标题没有完整落在横条下方'),
        'SR-08.C5': ('FAIL', 'medium', 0.75,
                     'Judge 判 PASS。复核窄屏：图标在说明文字那一行（500 宽图标 y 132，标题在 52–115），不在标题高度；500 宽时还压住说明文字末尾'
                     '（"muffin"、"chocolate" 末字被盖），四张都一样'),
    },
    'qwen3.8-max': {
        'SR-02.C7': ('FAIL', 'light', 0.25,
                     'Judge 判 PASS。宽屏首张上方留白 38px（2.4rem），卡片之间只有 16px，约 2.4 倍，不算大致相同；窄屏两者都是 38px，合格。'
                     '只错宽屏一个成员，取轻档下沿'),
        'SR-03.C13': ('DUPLICATE', None, 0,
                      '源码甜点名为 GINGERBREAD，宽屏末尾被错位的三角形挡住，同一事实记在 SR-05.C9'),
        'SR-03.C14': ('DUPLICATE', None, 0,
                      '源码甜点名为 BROWNIE，宽屏后半被错位的三角形挡住，同一事实记在 SR-05.C9'),
        'SR-05.C5': ('DUPLICATE', None, 0,
                     'Judge 的理由是色块内侧是竖直边，与 SR-05.C4 同一事实，记在 SR-05.C4'),
        'SR-05.C6': ('DUPLICATE', None, 0,
                     'Judge 的理由是色块内侧是竖直边（0 度），与 SR-05.C4 同一事实，记在 SR-05.C4'),
        'SR-05.C8': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。源码宽屏色块一律 linear-gradient(to right, dark, light)：01/03 外端（左）深、合格；02/04 色块在右，'
                     '外端（右）反而是浅色、靠内侧是深色，方向相反。四张错两张'),
        'SR-05.C9': ('FAIL', 'severe', 1.5,
                     'Judge 判 FAIL（1.3）。色块没有斜边，深色直角三角形另画在卡片中部，竖边贴着文字区、斜边朝外，与色块分离；'
                     '四张都错，并且完全挡住标题和说明文字的中段（BROWNIE 只剩 BROW、LAVA CAKE 中间缺字），比 kimi 的错位更影响阅读，取 1.5'),
        'SR-05.C10': DUP_C9,
        'SR-05.C11': DUP_C9,
        'SR-05.C12': ('PASS', None, 0,
                      'Judge 的理由是“不存在三角形”。页面上有三角形，颜色比色块深色更深，明显比旁边的浅色深；位置错误记在 SR-05.C9'),
        'SR-07.C2': ('DUPLICATE', None, 0,
                     '01/03 文字区从色块右边稍空开一点开始，位置合格；Judge 的理由是被三角形遮挡，同一事实记在 SR-05.C9'),
        'SR-07.C3': ('DUPLICATE', None, 0,
                     '02/04 文字区从图标右侧稍空开开始，位置合格；Judge 的理由是被三角形遮挡，同一事实记在 SR-05.C9'),
        'SR-07.C11': ('DUPLICATE', None, 0,
                      '源码每张 5 个圆点；02/04 宽屏后两个被三角形挡住，同一事实记在 SR-05.C9'),
    },
    'deepseek-v4-pro-0813': {
        'SR-05.C4': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。01/03 内侧是斜边，合格；02/04 色块靠卡片中部的一边是竖直边（x≈744），斜边被画到外端，'
                     '在圆头里留出一块白色楔形。四张错两张，取中档 1.0'),
        'SR-05.C2': ('DUPLICATE', None, 0,
                     'Judge 说 02/04 圆头没填满，属实，但这是斜边画到外端的同一事实，记在 SR-05.C4'),
        'SR-05.C9': ('FAIL', 'medium', 1.0,
                     'Judge 判 PASS。深色三角形画在色块内部靠外端的下角（01 在 x≈345–397，离斜边下端 474 还有约 80px），尖朝上，'
                     '不贴着斜边下半段里侧；四张都这样。三角形仍在色块里、像一块折角，也不挡内容，比 kimi、qwen 轻，取中档 1.0'),
        'SR-05.C10': DUP_C9,
        'SR-05.C11': DUP_C9,
        'SR-08.C1': ('FAIL', 'light', 0.5,
                     'Judge 判 PASS。宽屏图标框 y 75–112，卡片 16–172，中线 94：图标压在上下两半的分界线上，不在上半部分；四张都这样'),
        'SR-08.C2': ('FAIL', 'medium', 0.75,
                     'Judge 判 PASS。01/03 图标在右端圆头内侧，合格；02/04 图标紧挨色块左边（x≈715），夹在文字区和色块之间，'
                     '没有色块的左端反而空着。四张错两张。SR-04.C10 的“另一端是图标”和 SR-07.C3 的文字起点是同一事实，都记在这里'),
        'SR-07.C3': ('DUPLICATE', None, 0,
                     'Judge 判 FAIL（1.0），理由是 02/04 文字不从图标右侧开始：原因是图标被放到色块旁边，同一事实记在 SR-08.C2'),
        'SR-06.C12': ('FAIL', 'light', 0.25,
                      '窄屏编号右端 214、OPTION 左端 227，间隔 13px，按 22.4px 字号不到一个字宽（要求约两个字宽）；不算紧挨，取轻档下沿'),
        'SR-06.C15': ('DUPLICATE', None, 0,
                      '窄屏编号与 OPTION 22.4px，比标题 19.2px 大；横条字号接近 GT，原因是标题偏小，同一事实记在 SR-07.C9'
                      '（第二遍复核：第一遍单独扣 0.25，改为不重复扣）'),
        'SR-07.C9': ('FAIL', 'light', 0.5,
                     '宽屏标题 22.4px、说明 16px，约 1.4 倍，可接受；窄屏标题 19.2px、说明 16px，只有 1.2 倍，与说明文字差不多大，'
                     '四张都一样，并因此比横条里的编号还小（SR-06.C15）、横条显得和标题区一样高（SR-05.C15）。两个视口错一个，'
                     '这三处只在这里扣一次，取轻档中段 0.5（第二遍复核由 0.25 调高）'),
        'SR-04.C3': ('FAIL', 'light', 0.25,
                     '第二遍复核新增（第一遍 Judge 判 PASS）：卡片投影是 box-shadow 0 12px 24px，横向偏移为 0，正对下方，'
                     '不偏向右下方；GT、kimi、qwen 都向右下偏。投影本身柔和、半透明，只错方向，取轻档下沿'),
        'SR-05.C13': ('FAIL', 'light', 0.25,
                      '第二遍复核新增（第一遍 Judge 判 PASS）：三处边缘里，三角形和窄屏横条下边有阴影；宽屏色块的斜边没有阴影'
                      '（源码色块无 box-shadow 或 drop-shadow，放大图上斜边是干净的硬边）。错一个成员，取轻档下沿'),
    },
}

NOTES = {
    'GT': 'GT 五道门禁全过；Judge 接口判 20 条（含程序判定 6 条）全过，其余 100 条在 1 元额度前停发，由 Claude 判，全过。GT 分只作对照。',
    'qwen3.8-max': '首轮第 5 批接口回 HTTP 400 停下；补判只送没有答案的 84 条，到 3 元额度（含 400 那次占用的 0.76 元）停发，余下由 Claude 判。',
    'deepseek-v4-pro-0813': '冻结的第 1 批（10 条）两次回 HTTP 400，补判跳过这一批，其余到 3 元额度（含两次 400 占用的 1.50 元）停发；'
                            '没有答案的 44 条由 Claude 判。Judge 对本份很宽：色块、折角、图标位置的明显错误都判了 PASS，复核改判见上。',
}


def placeholder(run_dir, eid, row):
    if row['verdict'] != 'UNRESOLVED':
        return False
    path = run_dir / 'judge' / eid / 'result.json'
    if not path.exists():
        return True
    return json.loads(path.read_text(encoding='utf-8'))['reason'].startswith(PLACEHOLDER_PREFIXES)


def merged(subject):
    rows, ded, gates, source = {}, {}, None, {}
    for name in RUNS[subject]:
        run = HERE / 'paid_runs' / name
        verdicts = {r['evidence_id']: r for r in json.loads((run / 'evidence_verdicts.json').read_text(encoding='utf-8'))}
        score = json.loads((run / 'score_result.json').read_text(encoding='utf-8'))
        judged = {e['evidence_id']: (e['level'], e['deduction']) for e in score['evidence_scores']}
        if gates is None:
            g = json.loads((run / 'gate_results.json').read_text(encoding='utf-8'))
            gates = g if isinstance(g, list) else g.get('gates', [])
        for eid, r in verdicts.items():
            if eid not in rows or (rows[eid]['_placeholder'] and not placeholder(run, eid, r)):
                rows[eid] = dict(r, _placeholder=placeholder(run, eid, r))
                ded[eid] = judged.get(eid, (None, 0))
                source[eid] = name
    return rows, ded, gates, source


def module_scores(table):
    mods, d = [], 0
    for mod in MODULES:
        x = round(sum(v['deduction'] for k, v in table.items() if k.split('.')[0] in mod['requirements']), 2)
        got = max(0, mod['cap'] - x)
        d += got
        mods.append({'id': mod['id'], 'cap': mod['cap'], 'deductions': x, 'score': round(got, 2)})
    return mods, round(d, 2)


def main():
    out = {'case_id': 'case-251', 'round': 'R02_20261117_static-v3',
           'releases': ['evaluation/runtime/release_candidate_01.json', 'evaluation/runtime/release_candidate_02.json',
                        'evaluation/runtime/release_candidate_03.json'],
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 09:14Z 冻结，120 条，score_modules M1 1.5 / M2 8.5）',
           'severity': 'Judge 同步给出档内值（DEC-052，continuous-band/1.0）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES,
           'adjudicator': 'Claude (Agent)，依据输出源码、七种视口的截图（整页与滚到底）、卡片列 2 倍放大图和浏览器里读到的字号与位置；运行目录未改动',
           'subjects': {}}
    for subject in RUNS:
        rows, ded, gates, source = merged(subject)
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        final = {eid: {'verdict': r['verdict'], 'band': ded[eid][0] if r['verdict'] == 'FAIL' else None,
                       'deduction': ded[eid][1] if r['verdict'] == 'FAIL' else 0,
                       'source': 'program' if r.get('program_proof') else 'judge:' + source[eid]} for eid, r in rows.items()}
        pipe_table = {k: {'deduction': v['deduction']} for k, v in final.items()}
        pipe_modules, pipe_d = module_scores(pipe_table)
        pipeline_counts = {k: sum(v['verdict'] == k for v in final.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')}
        records = []
        if subject == 'GT':
            agent_ids, agent_reason = [k for k, v in final.items() if v['verdict'] == 'UNRESOLVED'], GT_ALL[3]
        else:
            agent_ids, agent_reason = AGENT_PASS.get(subject, ([], ''))
        for eid in agent_ids:
            assert final[eid]['verdict'] == 'UNRESOLVED', (subject, eid, final[eid])
            final[eid] = {'verdict': 'PASS', 'band': None, 'deduction': 0, 'source': 'agent_judge'}
        for eid, (verdict, band, value, reason) in ADJ[subject].items():
            assert eid not in agent_ids, (subject, eid)
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (subject, eid)
            records.append({'evidence_id': eid, 'pipeline': final[eid].copy(), 'verdict': verdict, 'band': band,
                            'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'agent_review'}
        left = [k for k, v in final.items() if v['verdict'] not in ('PASS', 'FAIL', 'DUPLICATE')]
        assert not left, (subject, left)
        modules, d = module_scores(final)
        out['subjects'][subject] = {
            'runs': RUNS[subject],
            'pipeline': {'counts_after_merge': pipeline_counts, 'failed_gates': failed_gates,
                         'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'agent_judged': {'count': len(agent_ids), 'verdict': 'PASS', 'reason': agent_reason, 'evidence_ids': sorted(agent_ids)},
            'adjudications': records,
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'REFERENCE_ONLY' if subject == 'GT' else 'USER_CONFIRMED_ADJUDICATIONS'}
        if subject in NOTES:
            out['subjects'][subject]['note'] = NOTES[subject]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, s['pipeline']['counts_after_merge'], [(x['id'], x['score']) for x in s['modules']], 'D', s['D'],
              'gates', s['pipeline']['failed_gates'], '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'],
              '| agent', s['agent_judged']['count'], 'adj', len(s['adjudications']))


if __name__ == '__main__':
    main()
