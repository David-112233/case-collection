import json, pathlib, sys
ROOT = pathlib.Path("/home/user/case-collection/evaluations/R02_20261117_static-v3")
COST = {"case-238": 0.5359, "case-239": 0.3944, "case-240": 1.2343, "case-241": 0.5521, "case-242": 0.7247}
CASES = ["case-238-T1", "case-239-T2", "case-240-T1", "case-241-T1", "case-242-T1"]
NAMES = {"kimi-k3": "kimi-k3", "qwen3.8-max": "qwen3.8-max", "deepseek-v4-pro-0813": "deepseek-v4-pro-0813"}
BAND = {"light": "轻", "medium": "中", "severe": "重"}
EXTRA = {
 "case-238": ["deepseek 的 SR-09.C5（手写体）记未决：只写了系统手写字体栈、没引网络字体，云端没有这些字体。本地装有 Segoe Print 等字体时请复核，若通过分数不变（未决不扣分），若不通过按档扣分。"],
 "case-239": ["GT 门禁 G4 不过（外链 jQuery、prefixfree，来源作品自带），GT 只作参照，不影响三份模型输出的分数。"],
 "case-240": ["deepseek 的 SR-09.C1（窄高字体）记未决：只写了 Arial Narrow 等系统字体栈，云端没有。本地复核同上。"],
 "case-241": [],
 "case-242": ["GT 门禁 G4 不过（外链 codepen 样式表和脚本，来源作品自带），GT 只作参照。",
              "渲染：不加参数时云端无头浏览器会丢掉 GT 的部分 3D 平面（12-08 记录的白缝就是这个）；加 ANGLE SwiftShader 参数后 GT 完整。五个案例的全部截图都按同一参数重采过，238–241 的画面与之前一致（只有 240 的局部放大图边界差 2px），判定不受影响。",
              "qwen 整页黑屏是它自己的脚本错误（第 33 行给 const 变量重新赋值），与 case-236 的 qwen 同类。可以像 236 那样重新生成一份再评，约 0.1–0.3 元。"],
}

def main():
    for c in CASES:
        d = ROOT / "cases" / c
        r = json.loads((d / "evaluation/round_final_score.json").read_text())
        v = json.loads((d / "evaluation/agent_judge_01/verdicts.json").read_text())["verdicts"]
        rules = json.loads((d / "rules_drafts/manual_v2/eval_rules.json").read_text())
        cid = r["case_id"]
        mods = r["modules"]
        nev = sum(len(q["mandatory_evidence"]) for q in rules["static_requirements"] + rules["dynamic_requirements"])
        L = [f"# {cid} R02 评测报告", "",
             "日期：2026-12-22。执行：Claude。Judge：Claude 逐条件判定和判档，没有调用 Judge API（用户 12-22 要求）。",
             f"- 规则：[manual_v2](rules_drafts/manual_v2/review.md)，{nev} 条 Evidence。按用户 12-22 的要求修订（删去从需求、常识和可查资料都推不出的条件），在看到任何输出之前冻结。",
             "- 计分：按模块封底（" + "，".join(f"{m['id']} {m['name']}上限 {m['cap']:g}" for m in mods) + "），只算一个总分；普通门禁每违规一项扣 2 分。模块上限是 12-08 的提议，用户没有另定，按提议冻结。",
             "- 判档：FAIL 按档取值（轻 0.25–0.75、中 0.75–1.25、重 1.25–1.75）；同一事实只扣一次；缺失前置部件时上下游都判 FAIL、各自判档（DEC-029）；环境造成看不清的记未决，不扣分。",
             "- 流程记录见 [EVALUATION_NOTES](evaluation/EVALUATION_NOTES.md)；逐条理由在 `evaluation/agent_verdicts.py`，汇总在 `evaluation/round_final_score.json` 和 `evaluation/agent_judge_01/verdicts.json`。",
             "", "## 得分（Claude 判定，待用户确认）", "",
             "| 主体 | " + " | ".join(f"{m['id']}（/{m['cap']:g}）" for m in mods) + " | 门禁 | **得分** | 通过 / 不通过 / 未决 |",
             "|---|" + "---:|" * len(mods) + "---|---:|---|"]
        for s, x in r["subjects"].items():
            g = "全过" if not x["failed_ordinary_gates"] else "、".join(x["failed_ordinary_gates"]) + " 不过（−2）"
            fs = f"**{x['final_score']:g}**" + ("（暂定）" if x["provisional"] else "")
            name = "GT（参照）" if s == "GT" else s
            cnt = x["counts"]
            L.append(f"| {name} | " + " | ".join(f"{m['score']:g}" for m in x["modules"]) + f" | {g} | {fs} | {cnt['PASS']} / {cnt['FAIL']} / {cnt['UNRESOLVED']} |")
        L += ["", "## 各模型一句话", ""]
        for s, x in r["subjects"].items():
            L.append(f"- **{s}**：{x['summary']}")
        L += ["", "## 不通过与未决条件", ""]
        for s, rows in v.items():
            bad = [x for x in rows if x["verdict"] != "PASS"]
            if s == "GT" and not bad:
                continue
            L += [f"### {s}", ""]
            if not bad:
                L += ["全部通过。", ""]; continue
            if s == "qwen3.8-max" and cid == "case-242":
                L += ["整页黑屏，DR-01 以外的 25 条全部不通过：SR-01.C1、SR-02.C1、SR-04.C1、SR-05.C1 各重 1.5，其余下游各轻 0.5，四个模块都扣到 0。", ""]; continue
            L += ["| 条件 | 结果 | 扣分 | 理由 |", "|---|---|---:|---|"]
            for x in bad:
                res = "未决" if x["verdict"] == "UNRESOLVED" else f"不通过（{BAND[x['band']]}）"
                L.append(f"| {x['evidence_id']} | {res} | {x['deduction']:g} | {x['reason'].replace('|', '｜')} |")
            L.append("")
        L += ["## 说明", ""]
        for s, x in r["subjects"].items():
            if x["gate_note"]:
                L.append(f"- 门禁（{s}）：{x['gate_note']}")
        for e in EXTRA[cid]:
            L.append(f"- {e}")
        L.append(f"- 费用：生成 {COST[cid]:.4f} 元（三个模型各一次，思考关闭，全部正常结束）；Judge 0 元。")
        (d / "评测报告.md").write_text("\n".join(L) + "\n")

        N = [f"# {cid} 评测流程记录（R02，2026-12-22）", "",
             "1. 规则修订：用户 12-22 批准按 16 条不可推出的条件修改规则（input 也可改），目标是检验模型能否凭需求、常识和可查资料完成任务。新规则 `rules_drafts/manual_v2/`，check_rules 通过。",
             "2. 冻结：用户要求直接开始完整评测，规则与 12-08 提议的模块上限按原样冻结（registry 阶段 input_approved → rules_draft → ready_for_review → frozen）。冻结前没有读任何模型输出。",
             f"3. 生成：`generation/{cid}_3models_non_thinking_20261222_01/`，kimi-k3、qwen3.8-max、deepseek-v4-pro-0813 各一次，思考关闭，提示词只含 input.json，不含规则。费用 {COST[cid]:.4f} 元，五个案例合计 3.44 元，在用户 20 元总上限内。",
             "4. 采证：`evaluation/preparation/collect_agent_judge.py`，云端 Chromium 152 headless、Playwright 1.62.0、ANGLE SwiftShader；每个视口截取加载后 1 秒、3 秒和整页图，比较静置差异，记录滚动、背景、外部资源、字体和控制台错误；有交互要求的另做悬停、点击探测。结果在 `evaluation/agent_judge_01/<主体>/`。",
             "5. 判定：Claude 看截图、局部放大和取色，结合源码，逐条判 PASS / FAIL / UNRESOLVED 并判档，写在 `evaluation/agent_verdicts.py`。GT 用同样口径先判，作为规则自检。",
             "6. 计分：`evaluation/preparation/score_agent_judge.py` 按模块封底算分，写 `evaluation/round_final_score.json`。",
             "7. 未做：没有走 release 包和 Judge API 流水线，所以没有 paid_runs、validation_01、release_ready_01。",
             ""]
        (d / "evaluation/EVALUATION_NOTES.md").write_text("\n".join(N))
        print(cid, "ok")
main()
