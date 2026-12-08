# 公共 API 客户端

`llm_client.py` 统一加载 `scripts/.env`，创建 OpenAI 兼容客户端，并提供文本或 JSON 模式的聊天补全调用。

注意：真实环境变量会覆盖 `.env`；调用方应按任务选择 `json_mode`；本模块只负责通信，不验证具体业务输出。

