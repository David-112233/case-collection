# 模型 HTML 输出生成

本目录按实际模型身份隔离 DeepSeek、Qwen 和 Claude 的输出入口与计费账本。新生成入口共用 `output_prompt_v2.txt` 和 `generation_common.py`（案例解析、Prompt 拼接、HTML 清洗等与接口无关的函数），但不会共写账本。

| 模型 | 接口 | 生成脚本 | 默认 HTML | 计费目录 |
|---|---|---|---|---|
| `deepseek-v4-pro-0813` | 百炼工作空间 | `generate_deepseek_output.py` | `case-XXX-deepseek-v4-pro-0813.html` | `usage_records_deepseek_v4_pro_0813/` |
| `qwen3.8-max`（非思考） | 百炼工作空间 | `generate_qwen_output.py` | `case-XXX-qwen3.8-max.html` | `usage_records_qwen3_8_max/` |
| `anthropic/claude-opus-5.5` | OpenRouter | `generate_anthropic_claude_opus_5_5_output.py` | `case-XXX-anthropic-claude-opus-5.5.html` | `usage_records_claude/` |

历史账本只读保留，不再写入：`usage_records_deepseek_v4_flash/`、`usage_records_deepseek_flash/`（DeepSeek 官方 API）、`usage_records_qwen/`（千问官方 API）、`usage_records_deepseek_openrouter/`（OpenRouter，1 次调用）。

`output_prompt_v1.txt` 与 `prompt_template.txt` 是历史受限模板，原样保留；新轮次默认使用 v2。v2 放开 JS、外部字体及图片，保留页面 CSS 和 JS 内嵌。轮次已有 generation/prompt.txt 不自动替换；旧 input/规则也不能仅换 Prompt 就宣称迁移完成。

历史说明（2026-09-28，DEC-048 前）：两个旧模板的字体条款曾按用户确认的 DEC-028 同步：默认使用通用字体族；仅当当前 `input.json` 明确指定本地命名字体时允许按指定顺序使用，且必须保留通用字体回退；禁止引用或下载外部字体资源。2026-09-28 直接覆盖现有模板，默认文件名仍为 `output_prompt_v1.txt`。该更新用于后续生成，既有输出与实验记录仍按原生成口径解释。

## DeepSeek 与 Qwen（百炼）

2026-10-19 起两者改用百炼工作空间（主账号空间 `llm-c93i329isfnju6fv`，华北2 北京）的 OpenAI 兼容接口，被测模型按用户指定换为 `deepseek-v4-pro-0813` 与 `qwen3.8-max`（与此前 DeepSeek Flash / Qwen3.7 Plus 输出不可混用），OpenRouter 入口已删除。公共实现在 `bailian_generation.py`，两个入口只定义模型、配置、账本和计价规则。

配置文件为 `scripts/.env.deepseek_v4_pro_0813`、`scripts/.env.qwen`（2026-12-08 起由用户提交在私有仓库），字段：`LLM_BASE_URL`、`LLM_API_KEY`（百炼 key）、`LLM_MODEL_NAME`。

计价（元/百万 tokens，百炼价格页原价，不含控制台限时折扣；缓存命中按输入价 20% 计）：

| 模型 | 规则 | 输入 | 输出 |
|---|---|---:|---:|
| deepseek-v4-pro-0813 | 忙时（北京时间 08:00–22:00） | 9 | 27 |
| deepseek-v4-pro-0813 | 闲时（22:00–次日 08:00） | 4.5 | 13.5 |
| qwen3.8-max | 输入 ≤ 1M（单档） | 12 | 36 |

- Qwen 请求带 `enable_thinking: false`，保持原来的非思考模式；DeepSeek 不设思考开关。账本记录 `reasoning_tokens`，可核对是否产生推理 token。
- 响应模型必须以配置的模型名开头，否则不写 HTML 和账本，避免串账。
- 默认 `--max-tokens`：DeepSeek 65536，Qwen 32768。

```powershell
# 只检查路径，不调用 API
.\.venv\Scripts\python.exe scripts\model_output_generation\generate_deepseek_output.py 001 --dry-run

# 生成指定范围
.\.venv\Scripts\python.exe scripts\model_output_generation\generate_deepseek_output.py 1-6
.\.venv\Scripts\python.exe scripts\model_output_generation\generate_qwen_output.py 1-6
```

已有同名 HTML 默认跳过，只有 `--overwrite` 才覆盖。已有的 `case-XXX-deepseek.html`、`case-XXX-qwen.html` 来自官方 API 或 OpenRouter，与百炼新输出同名但来源不同，按账本区分，不得混用于同一实验。

## Token 与费用文件

每套账本均包含：

- `call_details.jsonl`：每次成功调用的模型、token、适用单价和费用明细；
- `usage_summary.json`：成功调用次数、token 总量、总费用、平均单次费用及平均 prompt/completion/total token；
- `per_case_tokens.csv`：每个成功案例一行的 token 消耗和费用。

只有 API 响应提供 usage 时，才会先写计费记录再写 HTML。

## 新增六个被测模型入口（2026-10-20）

以下入口完全复用 DeepSeek/Qwen 的 `bailian_generation.py`：相同 Prompt、批量案例解析、`--dry-run`、`--overwrite`、`--env-file`、`--output-name`、响应模型核对和 token/费用记录。每个模型使用独立配置、HTML 文件名和账本。

| 模型 | 生成脚本 | 配置（scripts/下） | 默认 HTML | 账本目录 |
|---|---|---|---|---|
| Kimi K3 | `generate_kimi_k3_output.py` | `.env.kimi_k3` | `case-XXX-kimi-k3.html` | `usage_records_kimi_k3/` |
| GLM 5.3 | `generate_glm_5_3_output.py` | `.env.glm_5_3` | `case-XXX-glm-5.3.html` | `usage_records_glm_5_3/` |
| GLM 5.2 | `generate_glm_5_2_output.py` | `.env.glm_5_2` | `case-XXX-glm-5.2.html` | `usage_records_glm_5_2/` |
| MiMo V2.5 Pro | `generate_mimo_v2_5_pro_output.py` | `.env.mimo_v2_5_pro` | `case-XXX-mimo-v2.5-pro.html` | `usage_records_mimo_v2_5_pro/` |
| MiniMax M3 | `generate_minimax_m3_output.py` | `.env.minimax_m3` | `case-XXX-minimax-m3.html` | `usage_records_minimax_m3/` |
| DeepSeek V4 Flash 0731 | `generate_deepseek_flash_output.py` | `.env.deepseek_flash` | `case-XXX-deepseek-v4-flash-0731.html` | `usage_records_deepseek_v4_flash_0731/` |

已建立上述本地配置文件，API Key 留空，不读取或复制已有凭据。使用前在相应配置中填写同一百炼工作空间的 `LLM_API_KEY`，并核对 `LLM_BASE_URL` 是否与已有 DeepSeek/Qwen 的实际工作空间地址一致。无凭据的可复用模板在 `config_templates/*.env.example`，本地 `.env.*` 仍由 Git 忽略。

模型 ID：`kimi-k3`、`glm-5.3`、`glm-5.2`、`xiaomi/mimo-v2.5-pro`、`MiniMax/MiniMax-M3`、`deepseek-v4-flash-0731`。配置须使用对应 ID，不能把其他模型放入该入口的账本。MiMo/MiniMax 的供应商前缀用于请求身份，默认 HTML 文件名不含 `/`。

2026-10-20修复GLM截断后：GLM 5.2/5.3默认 `--max-tokens 131072`，其他四入口仍为32768，可通过命令行覆盖。GLM 5.2关闭思考；GLM 5.3保留思考并使用low强度；Kimi当时使用服务默认思考；MiMo、MiniMax、DeepSeek Flash关闭思考。2026-11-30起，Kimi生成入口明确设置 `enable_thinking: false`；历史输出和已冻结请求保持原样。GLM截断或文档不闭合时保留原响应输出和usage，但报未完成，不以“文件已保存”认定成功；重试须换新文件名。24例历史截断的独立修复与路径清单见[修复说明](../../evaluations/R01_20261020_48x8/generation/batches/generation_v2_24_20261020/additional_six/glm_truncation_repair/README.md)。连通性脚本仅验证接口，不代表批量生成的token预算或完成状态。

2026-10-20真实连通性检查：Kimi、MiMo、MiniMax、DeepSeek Flash 返回成功；两个 `ZHIPU/GLM-*` 返回 HTTP 400 `The product is not activated`；随后按用户要求改用 `glm-5.3`、`glm-5.2`，两者均成功返回 `OK`，响应模型与请求一致。当前入口使用这两个无前缀名称。MiMo 请求 `xiaomi/mimo-v2.5-pro`，实际响应 `model=mimo-v2.5-pro`；生成器仅为该入口接受这个已实测的精确别名，账本同时保留请求模型 `requested_model` 与实际响应 `model`，不泛化去掉供应商前缀。

计价核对自[百炼官方价格页](https://help.aliyun.com/zh/model-studio/model-pricing)，使用华北2北京原价，元/百万 tokens，不含账户优惠；GLM缓存输入按[模型页](https://help.aliyun.com/zh/model-studio/glm-5-3)的2元/百万tokens计，其余模型沿用各自profile。旧GLM账本中通用20%折扣得到的1.6元估算保留为历史记录，新调用使用更正价格。

| 模型 | 输入价 | 输出价 |
|---|---:|---:|
| Kimi K3 | 20 | 100 |
| GLM 5.3 / GLM 5.2 | 8 | 28 |
| MiMo V2.5 Pro，输入≤256K | 7 | 21 |
| MiMo V2.5 Pro，输入>256K至1M | 14 | 42 |
| MiniMax M3 | 4.2 | 16.8 |
| DeepSeek V4 Flash 0731，北京时间08:00–22:00 | 3 | 9 |
| DeepSeek V4 Flash 0731，其余时间 | 1.5 | 4.5 |

```powershell
# 离线预演，不调用 API 或写入 HTML/账本
.\.venv\Scripts\python.exe -B scripts/model_output_generation/generate_kimi_k3_output.py 004 --dry-run

# 填好配置后生成；其他模型换成表中的脚本名
.\.venv\Scripts\python.exe -B scripts/model_output_generation/generate_kimi_k3_output.py 004

# 六个新增入口的离线模拟回归，不读取本地凭据、不调用 API
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_bailian_model_entries.py -v
```

## 第九个被测模型入口（2026-10-21）

| 模型 | 生成脚本 | 配置（scripts/下） | 默认 HTML | 账本目录 |
|---|---|---|---|---|
| DeepSeek V4.1 Flash 1017 | `generate_deepseek_v4_1_flash_1017_output.py` | `.env.deepseek_v4_1_flash_1017` | `case-XXX-deepseek-v4.1-flash-1017.html` | `usage_records_deepseek_v4_1_flash_1017/` |

- 与前述 8 个百炼被测模型（DS-Pro、Qwen、Kimi、GLM 5.3/5.2、MiMo、MiniMax、DS-Flash）共用同一接口地址与 API Key；仅 `LLM_MODEL_NAME=deepseek-v4.1-flash-1017` 不同。
- 请求参数沿用 DeepSeek Flash：`enable_thinking: false`、`max_tokens 32768`，不额外设温度。响应模型必须与请求模型一致，否则不写 HTML/账本。
- 官方价格页尚未单列该 checkpoint，账本暂按 DS-Flash 的峰谷价（3/9、1.5/4.5 元/百万 tokens）估算，`pricing_version=2026-10-21-flash-tier-assumed`；获得官方价格后应新开版本，不追改历史账本。
- 2026-10-21 连通性测试通过：`RESPONSE MODEL=deepseek-v4.1-flash-1017`，约 2.5s。
- 当前 48 例输出批次见 `batches/generation_v2_48_dsv41_20261021/`：21 例用 24 例批次的模板 Prompt，27 例用 b27 冻结 Prompt；文件名分别沿用 `case-NNN-v2-20261020-<model>.html` 与 `case-NNN-v2-20261020-b27-<model>.html`。48/48 份输出完成（46 份首轮正常结束，116/159 截断后分别以 chunked、65536 修复并另存），累计 537,232 tokens、估算 ¥1.851474；未评分。该批次账本在批次目录 `usage/deepseek-v4.1-flash-1017/` 下，不写入 `usage_records_deepseek_v4_1_flash_1017/`。

## 三个模型的新接口配置（2026-10-27）

`generate_kimi_k3_output.py`、`generate_deepseek_v4_1_flash_1017_output.py`、`generate_qwen_output.py` 分别读取 `scripts/.env.kimi_k3`、`scripts/.env.deepseek_v4_1_flash_1017`、`scripts/.env.qwen`。共享生成器直接使用所选配置文件中的模型名、地址和密钥创建客户端；不会被通用 `.env` 的地址覆盖。

三个本地配置现使用 `https://ws-2cnucuhio4jkn4gd.cn-beijing.maas.aliyuncs.com/compatible-mode/v1`，模型名保持 `kimi-k3`、`deepseek-v4.1-flash-1017`、`qwen3.8-max`。2026-10-27 用户手动确认凭据后的最小文本请求全部通过，见 [重测记录](../api_test/connectivity_20261027_retest.json)。此变更只适用于这三个入口，不代表其余模型已切换工作空间；调用时使用默认配置即可，显式传入 `--env-file` 会选择其他配置。

案例 218 的本轮生成记录见 `batches/generation_case218_three_20261027/`，命名采用与既有批次相同的“案例号－版本－日期－模型名”结构；使用本轮日期与版本标签，避免混入旧 48 例的冻结批次。

## Muse Wonder（OpenRouter，2026-10-27）

`generate_meta_muse_wonder_output.py` 读取独立配置 `scripts/.env.meta-muse-wonder`，模型为 `meta/muse-wonder`。本地配置按用户要求复制Claude的API Key与URL，采用自动provider路由。模板为 `config_templates/meta-muse-wonder.env.example`；实际配置被Git忽略。

默认输出为 `case-XXX-meta-muse-wonder.html`，使用相同的共享Prompt。原始响应、实际输入与Prompt、请求参数、用量分别保存在 `usage_records_muse_wonder/responses/`、`call_details.jsonl`、`per_case_tokens.csv`、`usage_summary.json`，与Claude账本隔离。费用直接记录OpenRouter响应的 `usage.cost`（美元），缺失时记未知；不复制Claude的单价。默认32768输出上限、600秒超时、禁用自动重试；已有目标文件时跳过，截断响应保留并报未完成。

```powershell
.\.venv\Scripts\python.exe -B scripts/api_test/test_meta_muse_wonder_api.py --prompt 'Reply only OK.' --max-retries 0
.\.venv\Scripts\python.exe -B scripts/model_output_generation/generate_meta_muse_wonder_output.py 218 --dry-run
.\.venv\Scripts\python.exe -u -B scripts/model_output_generation/generate_meta_muse_wonder_output.py 218 --output-name 'case-{case_num}-v2-20261027-meta-muse-wonder.html'
```

## Claude（原有 OpenRouter 入口）

Claude 入口读取 `scripts/.env.anthropic-claude-opus-5.5`，通过 OpenRouter 调用（`LLM_BASE_URL=https://openrouter.ai/api/v1`，模型 `anthropic/claude-opus-5.5`），并用 `LLM_PROVIDER=anthropic` 固定只路由到 Anthropic provider、禁止回退（请求体 `provider: {only: [anthropic], allow_fallbacks: false}`）。价格取自 OpenRouter 上 Anthropic provider 的标价（输入 $4、缓存读 $0.20、输出 $20 /百万 tokens），留空会拒绝运行。

```powershell
# 只检查路径，不调用 API
.\.venv\Scripts\python.exe scripts\model_output_generation\generate_anthropic_claude_opus_5_5_output.py 040 --dry-run

# 生成指定范围
.\.venv\Scripts\python.exe scripts\model_output_generation\generate_anthropic_claude_opus_5_5_output.py 1-6
```

输出为 `case-XXX-anthropic-claude-opus-5.5.html`，账本位于 `usage_records_claude/`：

- `call_details.jsonl`、`usage_summary.json`：与其他入口相同的总计费记录；
- `per_case_tokens.csv`：每个成功案例一行，记录 `case_id`、模型、输入/输出/总 token 和响应 ID，例如 `case-040-T5` 的消耗。
