"""
Unified API response structure.
"""
from typing import Any, Optional, Generic, TypeVar
from datetime import datetime
from pydantic import BaseModel, Field
import uuid

T = TypeVar("T")


class ResponseMeta(BaseModel):
    """Response metadata."""
    source: Optional[str] = None
    updated_at: Optional[str] = None
    is_stale: bool = False
    trace_id: Optional[str] = None
    data_status: str = "real"
    data_version: str = "v1"


class ApiResponse(BaseModel, Generic[T]):
    """Unified API response format."""
    code: int = Field(default=0, description="Response code, 0 means success")
    message: str = Field(default="success", description="Response message")
    data: Optional[T] = Field(default=None, description="Response data")
    meta: ResponseMeta = Field(default_factory=ResponseMeta, description="Response metadata")


def success_response(
    data: Any,
    source: Optional[str] = None,
    updated_at: Optional[str] = None,
    trace_id: Optional[str] = None,
    data_status: str = "real",
    is_stale: bool = False,
) -> ApiResponse:
    """Create a success response."""
    return ApiResponse(
        code=0,
        message="success",
        data=data,
        meta=ResponseMeta(
            source=source,
            updated_at=updated_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            is_stale=is_stale,
            trace_id=trace_id or generate_trace_id(),
            data_status=data_status,
        )
    )


def error_response(
    code: int,
    message: str,
    trace_id: Optional[str] = None,
    data: Any = None,
) -> ApiResponse:
    """Create an error response."""
    return ApiResponse(
        code=code,
        message=message,
        data=data,
        meta=ResponseMeta(
            trace_id=trace_id or generate_trace_id(),
            data_status="error",
        )
    )


def no_data_response(
    reason: str = "no_data",
    source: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> ApiResponse:
    """Create a response when no data is available."""
    return ApiResponse(
        code=0,
        message="No data available",
        data=None,
        meta=ResponseMeta(
            source=source,
            data_status=reason,
            trace_id=trace_id or generate_trace_id(),
        )
    )


def generate_trace_id() -> str:
    """Generate a unique trace ID."""
    return str(uuid.uuid4())[:8]
