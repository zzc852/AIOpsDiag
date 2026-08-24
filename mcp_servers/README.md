# MCP Servers

当前 AIOps 演练环境只启用一个 MCP Server：`cls_server.py`。

尽管保留了旧文件名，它现在不再模拟腾讯云 CLS 主题或日志，而是读取独立
`demo_order_service` 运行时追加的 `logs/order-service.jsonl` 文件。

## 日志 MCP Server

启动：

```bash
uv run python mcp_servers/cls_server.py
```

地址：`http://127.0.0.1:8003/mcp`

可供 LangGraph Agent 调用的工具：

- `get_order_log_source_info`：确认真实日志源是否已就绪；
- `summarize_order_service_errors`：统计最近错误事件；
- `search_order_service_logs`：按关键词、级别或 request_id 检索；
- `get_request_log_context`：获取同一请求的完整上下文。

当订单服务尚未启动或尚未接收到订单请求时，工具会明确返回“没有日志”，不会生成
Mock 数据。`monitor_server.py` 仅作为历史学习代码保留，不会被 AIOps Agent 加载。
