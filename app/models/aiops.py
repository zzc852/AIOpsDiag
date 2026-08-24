"""
AIOps 请求和响应模型
"""

from typing import Any

from pydantic import BaseModel, Field


class AIOpsRequest(BaseModel):
    """AIOps 诊断请求"""

    session_id: str | None = Field(default="default", description="会话ID，用于追踪诊断历史")

    problem: str = Field(
        default="请检查 order-service 最近的错误日志，判断是否存在故障并给出处理建议。",
        min_length=5,
        max_length=2000,
        description="运维人员观察到的故障现象或希望诊断的问题",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session-123",
                "problem": "订单创建失败，请检查 order-service 的最近错误日志。",
            }
        }


class AlertInfo(BaseModel):
    """告警信息"""

    alertname: str
    severity: str
    instance: str
    duration: str
    description: str | None = None


class DiagnosisResponse(BaseModel):
    """诊断响应（非流式）"""

    code: int = 200
    message: str = "success"
    data: dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "success",
                "data": {
                    "status": "completed",
                    "target_alert": {"alertname": "HighCPUUsage", "severity": "critical"},
                    "diagnosis": {
                        "root_cause": "数据库连接池耗尽",
                        "recommendations": ["扩容数据库连接池", "优化SQL查询"],
                    },
                },
            }
        }
