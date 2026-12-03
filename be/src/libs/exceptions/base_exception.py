from http import HTTPStatus
from typing import Any

from fastapi import HTTPException

from .error_codes import ErrorCode


class BaseException(HTTPException):
    """Every error leaves the API as {"error": {"code", "message", "details"}}."""

    def __init__(
        self, status_code: int, detail: Any, code: ErrorCode | str = ErrorCode.INTERNAL, details: dict | None = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.code = str(code)
        self.details = details or {}


class NotFoundException(BaseException):
    def __init__(
        self, detail: Any = "Resource not found", code: ErrorCode | str = "NOT_FOUND", details: dict | None = None
    ):
        super().__init__(HTTPStatus.NOT_FOUND, detail, code, details)


class BadRequestException(BaseException):
    def __init__(self, detail: Any = "Bad request", code: ErrorCode | str = "BAD_REQUEST", details: dict | None = None):
        super().__init__(HTTPStatus.BAD_REQUEST, detail, code, details)


class UnauthorizedException(BaseException):
    def __init__(
        self, detail: Any = "Unauthorized", code: ErrorCode | str = "UNAUTHORIZED", details: dict | None = None
    ):
        super().__init__(HTTPStatus.UNAUTHORIZED, detail, code, details)


class ForbiddenException(BaseException):
    def __init__(self, detail: Any = "Forbidden", code: ErrorCode | str = "FORBIDDEN", details: dict | None = None):
        super().__init__(HTTPStatus.FORBIDDEN, detail, code, details)


class InternalServerErrorException(BaseException):
    def __init__(
        self,
        detail: Any = "Internal server error",
        code: ErrorCode | str = ErrorCode.INTERNAL,
        details: dict | None = None,
    ):
        super().__init__(HTTPStatus.INTERNAL_SERVER_ERROR, detail, code, details)
