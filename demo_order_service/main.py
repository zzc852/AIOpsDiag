"""一个最小但真实运行的订单服务。

它不是 AIOps Agent 的一部分，而是独立的被运维对象。服务使用 SQLite
持久化订单，并将每次请求及真实异常写入 JSON Lines 日志，供日志 MCP
服务器查询。
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

FaultMode = Literal["normal", "inventory_unavailable", "database_unavailable"]


@dataclass(frozen=True)
class OrderServiceSettings:
    """订单服务的本地运行配置。"""

    database_path: Path
    log_path: Path
    inventory_url: str

    @classmethod
    def from_environment(cls) -> OrderServiceSettings:
        return cls(
            database_path=Path(os.getenv("ORDER_SERVICE_DB_PATH", "data/order-service/orders.db")),
            log_path=Path(os.getenv("ORDER_SERVICE_LOG_PATH", "logs/order-service.jsonl")),
            inventory_url=os.getenv(
                "ORDER_SERVICE_INVENTORY_URL",
                "http://127.0.0.1:9101/inventory/health",
            ),
        )


class CreateOrderRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=100)


class FaultModeRequest(BaseModel):
    mode: FaultMode


def write_log(settings: OrderServiceSettings, level: str, event: str, **fields: object) -> None:
    """把服务实际运行事件追加为一条可检索的 JSON 日志。"""

    settings.log_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "service": "order-service",
        "level": level.upper(),
        "event": event,
        **fields,
    }
    with settings.log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(payload, ensure_ascii=False) + "\n")


def initialise_database(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """)


def save_order(database_path: Path, order_id: str, payload: CreateOrderRequest) -> None:
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO orders (id, product_name, quantity, status, created_at)
            VALUES (?, ?, ?, 'created', ?)
            """,
            (
                order_id,
                payload.product_name,
                payload.quantity,
                datetime.now(UTC).isoformat(),
            ),
        )


def create_app(settings: OrderServiceSettings | None = None) -> FastAPI:
    """创建订单服务应用；测试可传入临时目录配置。"""

    service_settings = settings or OrderServiceSettings.from_environment()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialise_database(service_settings.database_path)
        app.state.fault_mode = "normal"
        app.state.settings = service_settings
        write_log(
            service_settings,
            "INFO",
            "service_started",
            message="order-service started and SQLite database initialised",
        )
        yield
        write_log(service_settings, "INFO", "service_stopped", message="order-service stopped")

    app = FastAPI(
        title="Demo Order Service",
        version="1.0.0",
        description="AIOps Agent 的独立被运维对象",
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "order-service"}

    @app.get("/admin/fault-mode")
    async def get_fault_mode(request: Request) -> dict[str, str]:
        return {"mode": request.app.state.fault_mode}

    @app.post("/admin/fault-mode")
    async def set_fault_mode(payload: FaultModeRequest, request: Request) -> dict[str, str]:
        request.app.state.fault_mode = payload.mode
        write_log(
            service_settings,
            "WARN" if payload.mode != "normal" else "INFO",
            "fault_mode_changed",
            fault_mode=payload.mode,
            message=f"fault mode changed to {payload.mode}",
        )
        return {"mode": payload.mode}

    @app.post("/orders", status_code=201)
    async def create_order(payload: CreateOrderRequest, request: Request) -> dict[str, str | int]:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        order_id = str(uuid.uuid4())
        fault_mode: FaultMode = request.app.state.fault_mode

        write_log(
            service_settings,
            "INFO",
            "create_order_received",
            request_id=request_id,
            order_id=order_id,
            product_name=payload.product_name,
            quantity=payload.quantity,
            message="received create-order request",
        )

        if fault_mode == "inventory_unavailable":
            try:
                async with httpx.AsyncClient(timeout=1.0) as client:
                    await client.get(service_settings.inventory_url)
            except httpx.HTTPError as exc:
                write_log(
                    service_settings,
                    "ERROR",
                    "inventory_dependency_unavailable",
                    request_id=request_id,
                    order_id=order_id,
                    error_type=type(exc).__name__,
                    message=f"inventory dependency request failed: {exc}",
                )
                raise HTTPException(
                    status_code=503,
                    detail="inventory dependency is unavailable",
                ) from exc

        database_path = service_settings.database_path
        if fault_mode == "database_unavailable":
            # SQLite 会尝试打开一个父目录不存在的文件，进而真实抛出
            # sqlite3.OperationalError，而非人为拼接一条假错误日志。
            database_path = service_settings.database_path.parent / "unavailable" / "orders.db"

        try:
            save_order(database_path, order_id, payload)
        except sqlite3.Error as exc:
            write_log(
                service_settings,
                "ERROR",
                "database_write_failed",
                request_id=request_id,
                order_id=order_id,
                error_type=type(exc).__name__,
                message=f"database write failed: {exc}",
            )
            raise HTTPException(status_code=503, detail="database is unavailable") from exc

        write_log(
            service_settings,
            "INFO",
            "order_created",
            request_id=request_id,
            order_id=order_id,
            message="order saved to SQLite database",
        )
        return {"order_id": order_id, "status": "created", "fault_mode": fault_mode}

    return app


app = create_app()
