import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import documents, folders, health, indexing, query
from app.config import get_settings
from app.scanner.watcher import folder_watcher
from app.store.db import close_pool

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    folder_watcher.start(asyncio.get_running_loop())
    try:
        await folder_watcher.sync_folders()
    except Exception:
        # DB may not be up yet; watches sync on first folder registration.
        log.warning("folder watch sync skipped", exc_info=True)
    yield
    await folder_watcher.stop()
    await close_pool()


def create_app() -> FastAPI:
    app = FastAPI(title="LocalMind Agent", version="0.1.0", lifespan=lifespan)

    # Local API: only the local Next.js dev server / backend may call it.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:8080",
            "http://127.0.0.1:3000",
        ],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api")
    app.include_router(folders.router, prefix="/api")
    app.include_router(indexing.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(query.router, prefix="/api")
    return app


app = create_app()


def main() -> None:
    import uvicorn

    settings = get_settings()
    # Bind to localhost only — the agent must never be reachable from the LAN.
    uvicorn.run("app.main:app", host="127.0.0.1", port=settings.agent_port)


if __name__ == "__main__":
    main()
