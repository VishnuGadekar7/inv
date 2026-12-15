import asyncio
import json
import logging
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .api.routes import router
from .db.session import engine, initialize
from .mcp_client import connect
from .schemas.api import Error

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    try:
        initialize()
        async with connect() as session:
            app.state.mcp = session
            yield
    finally:
        engine.dispose()


app = FastAPI(title="Inventory Agent", version="0.1.0", lifespan=lifespan)
app.include_router(router)

ERRORS = {
    404: ("not_found", "Resource not found."),
    405: ("method_not_allowed", "Method not allowed."),
    422: ("invalid_request", "Check the supplied fields, values and history roles."),
    500: ("internal_error", "Request could not be completed."),
    503: ("unavailable", "Inventory services unavailable."),
    504: ("timeout", "Request timed out. Verify inventory before repeating a change."),
}


def failure(status):
    code, message = ERRORS.get(status, ("request_error", "Request failed."))
    return JSONResponse(Error(error=code, message=message).model_dump(), status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return failure(422)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return failure(exc.status_code)


@app.middleware("http")
async def log_request(request: Request, call_next):
    started = perf_counter()
    request_id = uuid4().hex
    try:
        response = await call_next(request)
    except TimeoutError:
        response = failure(504)
    except Exception:
        response = failure(500)
    response.headers["X-Request-ID"] = request_id
    logger.info(json.dumps({
        "request_id": request_id, "method": request.method,
        "route": getattr(request.scope.get("route"), "path", "unknown"),
        "status": response.status_code,
        "duration_ms": round((perf_counter() - started) * 1000),
    }))
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
    expose_headers=["X-Request-ID"],
)
