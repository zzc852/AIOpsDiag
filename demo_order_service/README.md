# Demo Order Service

这是 AIOps Agent 的独立被运维对象，而不是 AIOps 服务自身。

它提供一个真实的下单流程：`POST /orders` 接收订单后写入本地 SQLite
数据库。每次请求和异常都会写入 `logs/order-service.jsonl`，日志 MCP Server
只读取该文件，因此 Agent 的结论可回溯到服务实际运行时的证据。

## 启动

在项目根目录执行：

```bash
uv run uvicorn demo_order_service.main:app --port 9100
```

## 生成正常日志

```bash
curl -X POST http://127.0.0.1:9100/orders \
  -H 'Content-Type: application/json' \
  -d '{"product_name":"keyboard","quantity":1}'
```

## 可控故障场景

故障用于演练；错误日志由运行中的服务捕获真实异常后写入，并非 MCP Server
预先伪造。

```bash
# 下游库存依赖不可用：服务实际请求一个没有监听的地址，产生 ConnectError
curl -X POST http://127.0.0.1:9100/admin/fault-mode \
  -H 'Content-Type: application/json' \
  -d '{"mode":"inventory_unavailable"}'

# SQLite 数据库不可用：服务实际触发 sqlite3.OperationalError
curl -X POST http://127.0.0.1:9100/admin/fault-mode \
  -H 'Content-Type: application/json' \
  -d '{"mode":"database_unavailable"}'

# 恢复正常模式
curl -X POST http://127.0.0.1:9100/admin/fault-mode \
  -H 'Content-Type: application/json' \
  -d '{"mode":"normal"}'
```

设置故障后，再发送一次创建订单请求即可产生待诊断日志。
