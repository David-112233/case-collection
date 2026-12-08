# API 配置模板

这里是**不含密钥的模板**，下表“复制成”一列是对应的真实配置文件。**2026-12-08 起，这四个真实文件由用户直接提交在这个私有仓库里，每周轮换密钥**（用户操作，Duet 不改）。模板只用来看字段格式。其他 `.env*` 文件仍被忽略，不得提交。

| 模板 | 复制成（本地） | 用途 | 模型名（不要改） |
|---|---|---|---|
| `judge.env.example` | `scripts/.env` | Judge | `qwen3.8-max` |
| `qwen.env.example` | `scripts/.env.qwen` | Qwen 生成 | `qwen3.8-max` |
| `deepseek_v4_pro_0813.env.example` | `scripts/.env.deepseek_v4_pro_0813` | DeepSeek 生成 | `deepseek-v4-pro-0813` |
| `kimi_k3.env.example` | `scripts/.env.kimi_k3` | Kimi 生成 | `kimi-k3` |

`LLM_BASE_URL` 里的地址是通用的百炼兼容接口；如果你的工作空间有专用地址，用户会告诉你替换成什么。字段只有三个：`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL_NAME`。

检查：`python scripts/check_api_config.py`（只看文件是否存在、字段是否齐全、是否被 Git 忽略，**不联网、不打印密钥**）。
提交前自动扫描：`git config core.hooksPath .githooks`（一次性设置，之后每次提交都会拒绝带密钥的内容）。
`scripts/model_output_generation/config_templates/` 里是主仓库的其他模型模板（GLM、MiniMax 等），当前轮次不用。

**DeepSeek 的特别说明（2026-12-08）：** 旧的 `scripts/.env.deepseek` 已删除，被测的 DeepSeek 一律用 `scripts/.env.deepseek_v4_pro_0813`。共享生成入口 `generate_deepseek_output.py` 的默认路径仍写着旧的 `.env.deepseek`（共享代码与主仓库逐字节一致，不改），所以运行它时**必须加 `--env-file scripts/.env.deepseek_v4_pro_0813`**。如果某个共享代码路径（例如语义冻结用的 DeepSeek 配置）不接受这个参数而报找不到 `.env.deepseek`，不要自己改代码，记进 `EVALUATION_NOTES.md` 并告诉用户。
