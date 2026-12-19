from fastapi import APIRouter

from app.config import get_settings
from app.core.security import RequireAuth
from app.store.db import get_pool

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """Unauthenticated: lets the web UI detect that the agent is running."""
    return {"status": "ok", "service": "localmind-agent"}


@router.get("/health/detail", dependencies=[RequireAuth])
async def health_detail() -> dict:
    settings = get_settings()
    db_ok = False
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        db_ok = True
    except Exception:
        pass
    return {
        "status": "ok",
        "db": db_ok,
        "embedding_model": settings.embedding_model,
        "llm_provider": settings.llm_provider,
        "supported_extensions": sorted(_supported()),
    }


def _supported() -> set[str]:
    from app.parsers import supported_extensions

    return supported_extensions()
