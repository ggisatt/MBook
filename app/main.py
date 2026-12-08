import logging
import time
import uuid

from fastapi import FastAPI, Request, Response

from app.api.auth import router as auth_router
from app.api.categories import router as categories_router
from app.api.stats import router as stats_router
from app.api.tags import router as tags_router
from app.api.transactions import router as transactions_router
from app.errors import install_error_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("mbook.request")

app = FastAPI(title="MBook API", version="0.1.0")

install_error_handlers(app)

app.include_router(auth_router)
app.include_router(categories_router)
app.include_router(tags_router)
app.include_router(transactions_router)
app.include_router(stats_router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """为每个请求分配 X-Request-ID，并记录方法、路径、状态码、耗时。"""
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    client = request.client.host if request.client else "-"
    logger.info(
        "%s %s %s %.1fms client=%s rid=%s",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
        client,
        rid,
    )
    response.headers["X-Request-ID"] = rid
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    """浏览器自动请求的图标，返回空响应避免 404 噪音。"""
    return Response(status_code=204)
