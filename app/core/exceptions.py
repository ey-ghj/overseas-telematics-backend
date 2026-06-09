"""
Custom exceptions and global exception handlers.
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
import logging

from app.core.response import error_response, generate_trace_id

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception."""
    
    def __init__(
        self,
        code: int = 500,
        message: str = "Internal server error",
        details: dict = None,
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DataSourceException(AppException):
    """Exception raised when data source fails."""
    
    def __init__(self, source_code: str, message: str = "Data source error"):
        super().__init__(
            code=503,
            message=message,
            details={"source_code": source_code}
        )


class ValidationException(AppException):
    """Exception raised for validation errors."""
    
    def __init__(self, message: str = "Validation error", details: dict = None):
        super().__init__(
            code=400,
            message=message,
            details=details
        )


class AuthenticationException(AppException):
    """Exception raised for authentication errors."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            code=401,
            message=message
        )


class NotFoundException(AppException):
    """Exception raised when resource is not found."""
    
    def __init__(self, resource: str = "Resource"):
        super().__init__(
            code=404,
            message=f"{resource} not found"
        )


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle application exceptions."""
    trace_id = generate_trace_id()
    logger.error(
        f"AppException: {exc.message}",
        extra={
            "trace_id": trace_id,
            "code": exc.code,
            "details": exc.details,
            "path": request.url.path,
        }
    )
    
    response = error_response(
        code=exc.code,
        message=exc.message,
        trace_id=trace_id,
    )
    
    return JSONResponse(
        status_code=exc.code if exc.code < 500 else 500,
        content=response.model_dump(),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle validation errors from Pydantic."""
    trace_id = generate_trace_id()
    errors = exc.errors()
    
    logger.warning(
        f"Validation error: {errors}",
        extra={
            "trace_id": trace_id,
            "path": request.url.path,
        }
    )
    
    response = error_response(
        code=400,
        message="Validation error",
        trace_id=trace_id,
        data={"errors": errors},
    )
    
    return JSONResponse(
        status_code=400,
        content=response.model_dump(),
    )


async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """Handle database errors."""
    trace_id = generate_trace_id()
    
    logger.error(
        f"Database error: {str(exc)}",
        extra={
            "trace_id": trace_id,
            "path": request.url.path,
        }
    )
    
    response = error_response(
        code=500,
        message="Database error",
        trace_id=trace_id,
    )
    
    return JSONResponse(
        status_code=500,
        content=response.model_dump(),
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions."""
    trace_id = generate_trace_id()
    
    logger.exception(
        f"Unexpected error: {str(exc)}",
        extra={
            "trace_id": trace_id,
            "path": request.url.path,
        }
    )
    
    response = error_response(
        code=500,
        message="Internal server error",
        trace_id=trace_id,
    )
    
    return JSONResponse(
        status_code=500,
        content=response.model_dump(),
    )
