# order-service：库存依赖不可用 Runbook

## 适用现象

- 创建订单接口返回 HTTP 503。
- 日志事件为 `inventory_dependency_unavailable`。
- 日志消息包含 `inventory dependency request failed`、`ConnectError` 或
  `Connection refused`。

## 排查步骤

1. 用 `summarize_order_service_errors` 确认近期是否集中出现该错误事件。
2. 用 `search_order_service_logs` 找到 ERROR 日志并提取 `request_id`。
3. 调用 `get_request_log_context`，确认请求已进入下单流程，失败点位于库存依赖
   调用而不是订单参数校验或数据库写入。

## 处理建议

1. 确认库存服务地址和端口是否正确，服务是否正在监听。
2. 检查服务间网络连通性、DNS 与防火墙规则。
3. 依赖恢复后，切换为 `normal` 模式并重新创建测试订单，确认出现
   `order_created` 日志。

## 诊断边界

`ConnectError` 可以说明 order-service 无法连接库存依赖，但不能区分是库存服务
未启动、网络策略拒绝还是地址配置错误；报告应写为“下游库存依赖不可用”，而非
未经证实的单一根因。
