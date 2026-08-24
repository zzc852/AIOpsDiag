"""Order-service 日志 MCP Server。

保留 cls_server.py 文件名和 8003 端口以兼容既有启动配置，但不再模拟 CLS
主题、时间戳或日志。所有查询都读取 demo_order_service 实际运行时写入的
JSON Lines 日志文件。
"""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

mcp = FastMCP("Order Service Logs")


def get_log_path() -> Path:
    """获取订单服务日志路径，支持通过环境变量覆盖。"""

    return Path(os.getenv("ORDER_SERVICE_LOG_PATH", "logs/order-service.jsonl"))


def read_order_logs() -> tuple[list[dict[str, Any]], int]:
    """读取 JSONL 日志；损坏的行不会中断诊断。"""

    log_path = get_log_path()
    if not log_path.exists():
        return [], 0

    records: list[dict[str, Any]] = []
    invalid_lines = 0
    with log_path.open("r", encoding="utf-8") as log_file:
        for raw_line in log_file:
            line = raw_line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                invalid_lines += 1
                continue
            if isinstance(payload, dict):
                records.append(payload)
            else:
                invalid_lines += 1
    return records, invalid_lines


def log_projection(record: dict[str, Any]) -> dict[str, Any]:
    """仅返回诊断需要的字段，保持 MCP 响应精简可读。"""

    keys = (
        "timestamp",
        "service",
        "level",
        "event",
        "request_id",
        "order_id",
        "fault_mode",
        "error_type",
        "message",
    )
    return {key: record[key] for key in keys if key in record}


@mcp.tool()
def get_order_log_source_info() -> dict[str, Any]:
    """确认订单服务日志是否存在，并返回实际日志源的基础信息。

    在排查开始时调用此工具。如果日志不存在，说明 order-service 尚未启动或
    尚未接收到请求；不能据此虚构故障结论。
    """

    log_path = get_log_path()
    logs, invalid_lines = read_order_logs()
    return {
        "source_type": "order-service runtime JSONL logs",
        "log_path": str(log_path),
        "exists": log_path.exists(),
        "log_count": len(logs),
        "invalid_line_count": invalid_lines,
        "message": (
            "日志源可用，可以继续检索。"
            if logs
            else "暂无订单服务运行日志；请先启动 order-service 并创建一次订单或触发故障场景。"
        ),
    }


@mcp.tool()
def search_order_service_logs(
    query: str = "",
    level: str = "",
    request_id: str = "",
    limit: int = 20,
) -> dict[str, Any]:
    """在 order-service 真实运行日志中检索事件。

    Args:
        query: 搜索词，支持错误类型、事件名或消息中的多个空格分隔关键词。
        level: 可选日志级别，例如 ERROR、WARN、INFO。
        request_id: 可选请求 ID。已知请求 ID 时优先使用它缩小范围。
        limit: 最多返回多少条日志，范围为 1 到 100。

    返回的每条日志均来自 order-service 的 JSONL 文件，不会生成或补全模拟日志。
    """

    safe_limit = max(1, min(limit, 100))
    query_terms = [term.lower() for term in query.split() if term.strip()]
    desired_level = level.upper().strip()
    desired_request_id = request_id.strip()

    logs, invalid_lines = read_order_logs()
    matches: list[dict[str, Any]] = []
    for record in logs:
        if desired_level and str(record.get("level", "")).upper() != desired_level:
            continue
        if desired_request_id and record.get("request_id") != desired_request_id:
            continue
        searchable_text = json.dumps(record, ensure_ascii=False).lower()
        if query_terms and not all(term in searchable_text for term in query_terms):
            continue
        matches.append(record)

    # 保持写入顺序，方便 Agent 查看同一故障的发生过程。
    selected = matches[-safe_limit:]
    return {
        "source_type": "order-service runtime JSONL logs",
        "query": {"query": query, "level": desired_level, "request_id": desired_request_id},
        "total_matches": len(matches),
        "returned": len(selected),
        "invalid_line_count": invalid_lines,
        "logs": [log_projection(record) for record in selected],
        "message": "查询完成" if matches else "未命中日志；请调整关键词或确认订单服务已运行。",
    }


@mcp.tool()
def get_request_log_context(request_id: str) -> dict[str, Any]:
    """获取同一个 request_id 的完整日志上下文。

    用于把一条 ERROR 与该订单请求前面的接收事件、后续结果串起来，避免只根据
    单行日志下结论。
    """

    normalized_request_id = request_id.strip()
    if not normalized_request_id:
        return {"error": "request_id 不能为空", "logs": []}

    logs, invalid_lines = read_order_logs()
    context = [record for record in logs if record.get("request_id") == normalized_request_id]
    return {
        "request_id": normalized_request_id,
        "total": len(context),
        "invalid_line_count": invalid_lines,
        "logs": [log_projection(record) for record in context],
        "message": "已返回同一请求的日志上下文" if context else "未找到该 request_id 的日志。",
    }


@mcp.tool()
def summarize_order_service_errors(limit: int = 100) -> dict[str, Any]:
    """统计最近 order-service 日志中的真实 ERROR 事件类型。

    在用户只描述“订单创建失败”而没有给出 request_id 时，先调用此工具定位近期
    最常见的错误事件，再用 search_order_service_logs 和 get_request_log_context 深挖。
    """

    safe_limit = max(1, min(limit, 500))
    logs, invalid_lines = read_order_logs()
    recent_logs = logs[-safe_limit:]
    errors = [record for record in recent_logs if str(record.get("level", "")).upper() == "ERROR"]
    event_counts = Counter(str(record.get("event", "unknown")) for record in errors)
    error_type_counts = Counter(str(record.get("error_type", "unknown")) for record in errors)
    return {
        "source_type": "order-service runtime JSONL logs",
        "scanned_logs": len(recent_logs),
        "error_count": len(errors),
        "error_events": dict(event_counts),
        "error_types": dict(error_type_counts),
        "recent_errors": [log_projection(record) for record in errors[-20:]],
        "invalid_line_count": invalid_lines,
        "message": "已完成最近错误统计" if errors else "最近日志中没有 ERROR 级别事件。",
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8003, path="/mcp")
