# AIOpsDiag：日志驱动的订单服务诊断 Agent

这是一个面向 AIOps 学习与演示的智能诊断系统。它把独立运行的
`order-service` 作为被运维对象：订单服务写入 SQLite 并产生真实运行日志；
AIOps Agent 通过 MCP 读取这些日志，结合 RAG Runbook，以 LangGraph 的
Planner → Executor → Replanner 流程形成可追溯的诊断报告。

> 系统只读日志并给出处置建议；不会自动修改订单、数据库、配置或服务进程。

## 项目解决的问题

运维人员看到“订单创建失败”时，需要手动找错误日志、检查同一请求的上下文、
再查排障手册。本项目把这一过程编排为 Agent 工作流：

```text
运维人员描述故障
        ↓
Planner 制定排查步骤
        ↓
Order Log MCP 检索真实运行日志
        ↓
RAG 检索对应 Runbook
        ↓
Replanner 判断证据是否充分
        ↓
SSE 实时输出结构化诊断报告
```

## 角色与数据来源

| 角色 | 对应实现 | 作用 |
|---|---|---|
| 被运维对象 | `demo_order_service/` | 接收订单、写入 SQLite、记录实际运行日志 |
| 日志工具 | `mcp_servers/cls_server.py` | 查询 `logs/order-service.jsonl`，不产生 Mock 日志 |
| 运维 Agent | `app/agent/aiops/` | 规划排查、调用工具、整理证据与建议 |
| 运维 Runbook | `aiops-docs/` + Milvus | 提供故障现象、排查步骤和处置建议 |

故障场景是可控注入的，方便演示；但错误日志由订单服务执行真实网络请求或 SQLite
操作时产生，日志 MCP Server 不会随机生成任何 CPU、内存或错误数据。

## 可演示的故障

| 场景 | 订单服务的真实行为 | 日志中的关键事件 |
|---|---|---|
| 正常下单 | 将订单写入 SQLite | `create_order_received` → `order_created` |
| 库存依赖不可用 | 请求没有监听的库存地址并捕获连接异常 | `inventory_dependency_unavailable` |
| 数据库不可用 | SQLite 打开不可用路径并捕获 `OperationalError` | `database_write_failed` |

## 核心技术

- FastAPI + SSE：AIOps 接口和前端诊断过程展示
- LangGraph：Planner、Executor、Replanner 状态图
- LangChain / 通义千问：工具选择、计划和报告生成
- MCP：将日志检索能力暴露给 Agent
- Milvus：存储并检索故障 Runbook
- SQLite：订单服务的真实本地持久化

## 项目结构

```text
app/                         # AIOps Agent、RAG、SSE API
demo_order_service/          # 独立运行的被运维订单服务
  main.py                    # 下单、SQLite 持久化、可控故障、JSONL 日志
mcp_servers/cls_server.py    # 订单服务日志 MCP（端口 8003）
aiops-docs/                  # RAG Runbook
tests/                        # 订单服务和日志 MCP 的集成测试
```

## 快速启动

### 1. 准备配置

创建 `.env`，至少配置 DashScope Key：

```dotenv
DASHSCOPE_API_KEY=your-key
```

### 2. 安装依赖并启动 Milvus

```bash
uv sync
docker compose -f vector-database.yml up -d
```

### 3. 启动三个服务

在三个终端分别执行：

```bash
uv run uvicorn demo_order_service.main:app --port 9100
uv run python mcp_servers/cls_server.py
uv run uvicorn app.main:app --port 9900
```

也可在完成 `uv sync` 后执行：

```bash
make start
```

### 4. 上传 Runbook

```bash
for file in aiops-docs/*.md; do
  curl -X POST http://127.0.0.1:9900/api/upload -F "file=@$file"
done
```

### 5. 制造一个可诊断的订单故障

```bash
curl -X POST http://127.0.0.1:9100/admin/fault-mode \
  -H 'Content-Type: application/json' \
  -d '{"mode":"database_unavailable"}'

curl -X POST http://127.0.0.1:9100/orders \
  -H 'Content-Type: application/json' \
  -d '{"product_name":"keyboard","quantity":1}'
```

### 6. 请求诊断

```bash
curl -N -X POST http://127.0.0.1:9900/api/aiops \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"demo-db-1","problem":"订单创建失败，请检查最近日志并定位原因。"}'
```

前端地址：`http://127.0.0.1:9900`。输入故障描述后点击 **AI Ops**，即可查看
Planner、Executor、Replanner 的流式过程和最终报告。

## MCP 日志工具

| 工具 | 用途 |
|---|---|
| `get_order_log_source_info` | 检查真实订单服务日志是否存在 |
| `summarize_order_service_errors` | 统计近期 ERROR 事件 |
| `search_order_service_logs` | 按关键词、级别、request_id 搜索日志 |
| `get_request_log_context` | 查看同一请求的完整上下文 |

## 项目边界

- 这不是生产监控平台，也不接入 Prometheus、Grafana 或 Loki。
- 这是一个可复现的日志驱动故障诊断演练环境。
- 故障由演示接口控制注入，但日志、SQLite 错误和下游连接错误均由实际运行过程产生。
- Agent 只生成诊断和处置建议，最终执行仍由人工完成。
