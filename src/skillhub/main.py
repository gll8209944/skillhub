"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from skillhub.api.v1.health import router as health_router
from skillhub.api.v1.marketplace import router as marketplace_router
from skillhub.api.v1.public_config import router as public_config_router
from skillhub.api.v1.resolve import router as resolve_router
from skillhub.api.v1.skills import router as skills_router
from skillhub.api.v1.stats import router as stats_router
from skillhub.api.v1.versions import router as versions_router
from skillhub.config import settings
from skillhub.core.exceptions import (
    InvalidPackageError,
    SkillAlreadyExistsError,
    SkillNotFoundError,
    StorageError,
    VersionConflictError,
)
from skillhub.core.minio_init import ensure_buckets
from skillhub.dep.domain.errors import ConflictError, CyclicDependencyError, MissingDependencyError
from skillhub.middleware.request_id import RequestIDMiddleware

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("startup", service="skillhub-api")
    try:
        ensure_buckets()
    except Exception:
        logger.warning("minio_init_skipped", reason="MinIO not reachable at startup")
    yield
    logger.info("shutdown", service="skillhub-api")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(public_config_router, prefix="/api/v1")
app.include_router(resolve_router, prefix="/api/v1")
app.include_router(marketplace_router, prefix="/api/v1")
app.include_router(stats_router, prefix="/api/v1")
app.include_router(versions_router, prefix="/api/v1")
app.include_router(skills_router, prefix="/api/v1")


@app.get("/api/v1/info")
async def api_info() -> dict[str, str]:
    return {"name": settings.app_name, "version": "0.1.0"}


def _error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, "detail": None}},
    )


@app.exception_handler(SkillNotFoundError)
async def _skill_not_found(_req: Request, exc: SkillNotFoundError) -> JSONResponse:
    return _error_response(404, "SKILL_NOT_FOUND", str(exc))


@app.exception_handler(SkillAlreadyExistsError)
async def _skill_exists(_req: Request, exc: SkillAlreadyExistsError) -> JSONResponse:
    return _error_response(409, "SKILL_ALREADY_EXISTS", str(exc))


@app.exception_handler(VersionConflictError)
async def _version_conflict(_req: Request, exc: VersionConflictError) -> JSONResponse:
    return _error_response(409, "VERSION_CONFLICT", str(exc))


@app.exception_handler(InvalidPackageError)
async def _invalid_package(_req: Request, exc: InvalidPackageError) -> JSONResponse:
    msg = str(exc)
    code = "INVALID_PACKAGE"
    if "semver" in msg.lower():
        code = "INVALID_SEMVER"
    return _error_response(400, code, msg)


@app.exception_handler(StorageError)
async def _storage_error(_req: Request, exc: StorageError) -> JSONResponse:
    logger.error("storage_error", error=str(exc))
    return _error_response(500, "STORAGE_ERROR", "Internal storage error")


@app.exception_handler(CyclicDependencyError)
async def _cyclic_dep(_req: Request, exc: CyclicDependencyError) -> JSONResponse:
    return _error_response(422, "CYCLIC_DEPENDENCY", str(exc))


@app.exception_handler(ConflictError)
async def _dep_conflict(_req: Request, exc: ConflictError) -> JSONResponse:
    return _error_response(409, "DEPENDENCY_CONFLICT", str(exc))


@app.exception_handler(MissingDependencyError)
async def _missing_dep(_req: Request, exc: MissingDependencyError) -> JSONResponse:
    return _error_response(404, "MISSING_DEPENDENCY", str(exc))


# --- Auth error handlers (HTTPException 401/403 are handled by FastAPI defaults) ---
# Routes that require auth should use Depends(get_current_user) or Depends(require_role(...))
# from skillhub.auth.dependencies.
