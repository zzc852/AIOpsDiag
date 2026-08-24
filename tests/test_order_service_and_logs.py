from pathlib import Path

from fastapi.testclient import TestClient

from demo_order_service.main import OrderServiceSettings, create_app
from mcp_servers import cls_server


def test_order_service_writes_runtime_logs_and_mcp_reads_context(tmp_path, monkeypatch):
    settings = OrderServiceSettings(
        database_path=tmp_path / "data" / "orders.db",
        log_path=tmp_path / "logs" / "order-service.jsonl",
        inventory_url="http://127.0.0.1:9199/inventory/health",
    )

    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/orders",
            headers={"X-Request-ID": "request-normal"},
            json={"product_name": "keyboard", "quantity": 1},
        )
        assert response.status_code == 201

        inventory_mode_response = client.post(
            "/admin/fault-mode", json={"mode": "inventory_unavailable"}
        )
        assert inventory_mode_response.status_code == 200
        inventory_failed_response = client.post(
            "/orders",
            headers={"X-Request-ID": "request-inventory-failure"},
            json={"product_name": "mouse", "quantity": 1},
        )
        assert inventory_failed_response.status_code == 503

        database_mode_response = client.post(
            "/admin/fault-mode", json={"mode": "database_unavailable"}
        )
        assert database_mode_response.status_code == 200
        database_failed_response = client.post(
            "/orders",
            headers={"X-Request-ID": "request-db-failure"},
            json={"product_name": "mouse", "quantity": 1},
        )
        assert database_failed_response.status_code == 503

    monkeypatch.setenv("ORDER_SERVICE_LOG_PATH", str(settings.log_path))
    source = cls_server.get_order_log_source_info()
    errors = cls_server.search_order_service_logs(level="ERROR")
    context = cls_server.get_request_log_context("request-db-failure")

    assert source["exists"] is True
    assert source["log_count"] >= 9
    assert errors["total_matches"] == 2
    assert {record["event"] for record in errors["logs"]} == {
        "inventory_dependency_unavailable",
        "database_write_failed",
    }
    assert [record["event"] for record in context["logs"]] == [
        "create_order_received",
        "database_write_failed",
    ]


def test_log_mcp_reports_missing_source_without_creating_mock_data(tmp_path, monkeypatch):
    missing_path = Path(tmp_path) / "no" / "order-service.jsonl"
    monkeypatch.setenv("ORDER_SERVICE_LOG_PATH", str(missing_path))

    source = cls_server.get_order_log_source_info()
    result = cls_server.search_order_service_logs(query="database")

    assert source["exists"] is False
    assert source["log_count"] == 0
    assert result["total_matches"] == 0
    assert result["logs"] == []
