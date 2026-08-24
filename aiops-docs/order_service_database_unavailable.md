# order-service：SQLite 数据库写入失败 Runbook

## 适用现象

- 创建订单接口返回 HTTP 503。
- 日志事件为 `database_write_failed`。
- 日志消息包含 `database write failed`、`unable to open database file` 或
  `OperationalError`。

## 排查步骤

1. 用 `search_order_service_logs` 检索 `database_write_failed` 和 `ERROR` 日志。
2. 记录命中日志中的 `request_id`，再调用 `get_request_log_context`。
3. 确认同一请求先出现 `create_order_received`，随后出现
   `database_write_failed`，从而定位到订单持久化阶段。
4. 检查错误消息；`unable to open database file` 通常说明数据库路径、目录或
   挂载不可用。

## 处理建议

1. 确认订单数据库路径存在，且服务账户具有读写权限。
2. 检查挂载目录或卷是否被删除、只读或空间不足。
3. 修复后将故障模式恢复为 `normal`，创建一笔测试订单并确认日志出现
   `order_created`。

## 诊断边界

日志可以确认写入在 SQLite 阶段失败，但不能仅凭一条日志断定是权限、磁盘还是
挂载故障；报告必须保留原始错误信息并说明仍需人工确认的项。
