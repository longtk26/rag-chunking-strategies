from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.configs import config, get_logger
from src.libs.exceptions import BaseException, ErrorCode
from src.libs.rate_limit import limiter
from src.routers import API_PREFIX, all_router

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("api started", extra={"datasets_dir": str(config.datasets_dir)})
    yield


app = FastAPI(title=config.app_name, lifespan=lifespan)

# Routers are included at import time (not in lifespan) so tests and the
# OpenAPI schema see them without starting the app.
for router in all_router:
    app.include_router(router, prefix=API_PREFIX)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message, "details": details or {}}}
    )


@app.exception_handler(BaseException)
async def handle_app_error(_: Request, exc: BaseException):
    return _error(exc.status_code, exc.code, str(exc.detail), exc.details)


@app.exception_handler(StarletteHTTPException)
async def handle_http_error(_: Request, exc: StarletteHTTPException):
    return _error(exc.status_code, "HTTP_ERROR", str(exc.detail))


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError):
    errors = [{"loc": list(e.get("loc", [])), "msg": e.get("msg"), "type": e.get("type")} for e in exc.errors()]
    return _error(422, "VALIDATION_ERROR", "Request is invalid", {"errors": errors})


@app.exception_handler(RateLimitExceeded)
async def handle_rate_limit(_: Request, exc: RateLimitExceeded):
    return _error(429, ErrorCode.RATE_LIMITED, f"Too many requests: {exc.detail}")


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception):
    log.exception("unhandled error", extra={"path": request.url.path})
    return _error(500, ErrorCode.INTERNAL, "Internal server error")
