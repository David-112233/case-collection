# 案例收集全流程

从找到候选作品，到案例入库、按构建流程逐步审核、评测、同步回主仓库。图在 GitHub 上会直接渲染；各步骤的命令和规则见 [data_intake/README.md](README.md)（采集）与 [cases/README.md](../cases/README.md)（入库后的加工）。

颜色：绿色是 dot、duet 在云端做的，橙色是用户做的，紫色是 Claude 在本地做的，灰色是结果。云端评测的文件布局见 [评测文件布局手册](../reference/docs/EVALUATION_FILE_MAP.md)。

## 一、从发现到用户标注（步骤 1–6）

```mermaid
flowchart TD
    A["1 发现候选<br/>网页搜索 CodePen 链接"] --> B["2 认领<br/>先推 main，自动查重"]
    B --> C["3 抓取源码<br/>存入 pending/"]
    C --> D["4 筛选并记录<br/>写入 batches/ 的筛选表"]
    D --> E["5 整理审核清单<br/>放进 review_lists/"]
    E --> F["6 用户逐个标 1 或 0<br/>本地审核清单"]
    F -->|标 0| G["二轮备选<br/>只留原作链接，不删"]
    F -->|标 1| H["进入入库<br/>见第二张图"]

    classDef cloud fill:#E1F5EE,stroke:#0F6E56,color:#085041
    classDef user fill:#FAEEDA,stroke:#854F0B,color:#633806
    classDef result fill:#F1EFE8,stroke:#5F5E5A,color:#444441
    class A,B,C,D,E cloud
    class F,H user
    class G result
```

## 二、从入库到评测、同步回主仓库（步骤 7–17）

加工按案例构建流程（DEC-054）。第 8–12 步每一步做完都停下，用户通过后再做下一步。

```mermaid
flowchart TD
    H["7 入库（dot）<br/>编号从 case-228 起"] --> I["8 准备：确认 GT"]
    I --> J["9 第一步：完整版<br/>input_full.json"]
    J --> K["10 第二步：写规则"]
    K --> L["11 第三步：精简改写<br/>input.json"]
    L --> M["12 第四步：三方一致性检查"]
    M --> P["13 用户冻结"]
    P --> R["14 生成并评测（Judge 接口）"]
    R --> T["15 写报告"]
    T --> U["16 用户本地复核"]
    U --> Q["17 同步主仓库"]

    classDef cloud fill:#E1F5EE,stroke:#0F6E56,color:#085041
    classDef user fill:#FAEEDA,stroke:#854F0B,color:#633806
    classDef local fill:#EEEDFE,stroke:#534AB7,color:#3C3489
    class H,I,J,K,L,M,R,T cloud
    class P,U user
    class Q local
```

## 每一步对应的位置

| 步骤 | 谁 | 工具 | 产出位置 |
|---|---|---|---|
| 1 发现 | dot / duet | 网页搜索 | `data_intake/batches/<批次>/candidates.csv` |
| 2 认领 | dot / duet | `tools/claim.py` | `data_intake/ledger/claims.csv` |
| 3 抓取 | dot / duet | `scripts/codepen_collection/fetch_cdpn.py` | `data_intake/pending/<作者__ID>/` |
| 4 筛选 | dot / duet | `tools/peek.py`、`shot.py`、`decide.py` | `data_intake/batches/<批次>/screening.csv` |
| 5 清单 | dot / duet | — | `data_intake/review_lists/<日期>_<agent>/` |
| 6 标注 | 用户 | — | 审核清单里的 1 / 0；状态记入 `ledger/review.csv` |
| 7 入库 | dot | `tools/admit_case.py`（先预演，再 `--apply`） | `cases/case-NNN-TX/`（档位暂定）、`cases/registry.csv` |
| 8 确认 GT | duet | Playwright 自检 | `ground_truth.html`、`review_<日期>/`；阶段 `gt_ready` |
| 9 完整版 | duet | — | `input_full.json`；阶段 `full_draft` |
| 10 规则 | duet | `scripts/case_tools/check_rules.py` | `rules_drafts/manual_v1/`；阶段 `rules_draft` |
| 11 精简改写 | duet | — | `input.json`、`input_condense.md`；阶段 `input_draft` |
| 12 一致性检查 | duet | — | 先列不一致与改法，确认后修改；阶段 `consistency_review` |
| 13 冻结 | **用户** | `registry.py set-stage … frozen --by-user … --local` | 冻结记录、发布包 |
| 14 生成并评测 | duet | `generate_*_output.py`、`run_paid_evaluation.py`；先过 `check_api_config.py` | `evaluations/R02…/`；阶段 `generated`、`evaluated` |
| 15 报告 | duet | `adjudicate_round_score.py` | `round_final_score.json`、`评测报告.md`；阶段 `reported` |
| 16 复核 | 用户 | — | — |
| 17 同步 | Claude（本地） | `registry.py set-stage … synced --local` | 主仓库 |
