# API 配置模板

这里只有**不含密钥的模板**。密钥由用户私下发给 Duet，Duet 把模板复制成下表的本地文件、填入自己的值。本地文件已被 `.gitignore` 忽略，绝不提交。

| 模板 | 复制成（本地） | 用途 | 模型名（不要改） |
|---|---|---|---|
| `judge.env.example` | `scripts/.env` | Judge | `qwen3.8-max` |
| `qwen.env.example` | `scripts/.env.qwen` | Qwen 生成 | `qwen3.8-max` |
| `deepseek.env.example` | `scripts/.env.deepseek` | DeepSeek 生成 | `deepseek-v4-pro-0813` |
| `kimi_k3.env.example` | `scripts/.env.kimi_k3` | Kimi 生成 | `kimi-k3` |

`LLM_BASE_URL` 里的地址是通用的百炼兼容接口；如果你的工作空间有专用地址，用户会告诉你替换成什么。字段只有三个：`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL_NAME`。

检查：`python scripts/check_api_config.py`（只看文件是否存在、字段是否齐全、是否被 Git 忽略，**不联网、不打印密钥**）。
提交前自动扫描：`git config core.hooksPath .githooks`（一次性设置，之后每次提交都会拒绝带密钥的内容）。
`scripts/model_output_generation/config_templates/` 里是主仓库的其他模型模板（GLM、MiniMax 等），当前轮次不用。
