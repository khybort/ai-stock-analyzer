"""Error handling middleware"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
from src.config import settings

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base application exception"""
    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class NotFoundError(AppException):
    """Resource not found exception"""
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status.HTTP_404_NOT_FOUND)


class UnauthorizedError(AppException):
    """Unauthorized exception"""
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, status.HTTP_401_UNAUTHORIZED)


class ForbiddenError(AppException):
    """Forbidden exception"""
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status.HTTP_403_FORBIDDEN)


class ValidationError(AppException):
    """Validation exception"""
    def __init__(self, message: str = "Validation error"):
        super().__init__(message, status.HTTP_400_BAD_REQUEST)


class RateLimitError(AppException):
    """Rate limit exceeded exception"""
    def __init__(self, message: str = "Rate limit exceeded", retry_after: int = None):
        super().__init__(message, status.HTTP_429_TOO_MANY_REQUESTS)
        self.retry_after = retry_after


class ServiceUnavailableError(AppException):
    """Service unavailable exception"""
    def __init__(self, message: str = "Service temporarily unavailable", service: str = None):
        super().__init__(message, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.service = service


class ConflictError(AppException):
    """Resource conflict exception"""
    def __init__(self, message: str = "Resource conflict"):
        super().__init__(message, status.HTTP_409_CONFLICT)


async def exception_handler(request: Request, exc: Exception):
    """Global exception handler with detailed error information"""
    if isinstance(exc, AppException):
        response_content = {
            "error": exc.message,
            "status_code": exc.status_code,
        }
        
        # Add specific fields for certain exception types
        if isinstance(exc, RateLimitError) and exc.retry_after:
            response_content["retry_after"] = exc.retry_after
        
        if isinstance(exc, ServiceUnavailableError) and exc.service:
            response_content["service"] = exc.service
        
        return JSONResponse(
            status_code=exc.status_code,
            content=response_content,
        )
    
    # Log the exception with context
    logger.exception(
        f"Unhandled exception in {request.method} {request.url.path}: {exc}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "user_id": getattr(request.state, "user_id", None),
        }
    )
    
    # Return more detailed error in development/debug mode
    error_message = str(exc) if str(exc) else "Internal server error"
    
    # Check for common error patterns and provide helpful hints
    error_lower = error_message.lower()
    
    # LLM/Model errors
    if any(keyword in error_lower for keyword in ["llm", "model", "openai", "anthropic", "gemini"]):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "AI service unavailable",
                "details": error_message,
                "status_code": status.HTTP_503_SERVICE_UNAVAILABLE,
                "hint": "Please configure an LLM API key in Settings, or verify the system ANTHROPIC_API_KEY is set.",
            },
        )
    
    # Database errors
    if any(keyword in error_lower for keyword in ["database", "connection", "postgres", "sql"]):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "Database service unavailable",
                "details": "Database connection error. Please try again later.",
                "status_code": status.HTTP_503_SERVICE_UNAVAILABLE,
            },
        )
    
    # External API errors
    if any(keyword in error_lower for keyword in ["yahoo", "finance", "api", "timeout", "network"]):
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "error": "External service unavailable",
                "details": "Unable to fetch data from external service. Please try again later.",
                "status_code": status.HTTP_502_BAD_GATEWAY,
            },
        )
    
    # Generic server error
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "details": error_message if settings.DEBUG else "An unexpected error occurred. Please try again later.",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
        },
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Validation exception handler"""
    # Convert errors to serializable format
    errors = exc.errors()
    serializable_errors = []
    for error in errors:
        serializable_error = {
            "loc": [str(loc) for loc in error.get("loc", [])],
            "msg": str(error.get("msg", "")),
            "type": str(error.get("type", "")),
        }
        if "ctx" in error:
            serializable_error["ctx"] = {k: str(v) for k, v in error["ctx"].items()}
        serializable_errors.append(serializable_error)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation error",
            "details": serializable_errors,
            "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
        },
    )

