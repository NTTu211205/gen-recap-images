# Run the FastAPI server from the repository root: uv run python app.py.

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from src.api.v1.router import api_router
from src.core.config import settings
from src.db.orders_repository import DatabaseConnectionError
from src.services.intro_recap_service import IntroRecapService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        service = await run_in_threadpool(
            IntroRecapService.from_settings, settings,
        )
        await run_in_threadpool(service.check_database_connection)
    except (ValueError, DatabaseConnectionError) as error:
        logger.error("Startup aborted: %s", error)
        raise
    app.state.intro_recap_service = service
    service.warm_up_gif()
    try:
        yield
    finally:
        await run_in_threadpool(service.close)
        app.state.intro_recap_service = None


app = FastAPI(
    title=settings.APP_NAME, version=settings.APP_VERSION,
    debug=settings.APP_DEBUG, lifespan=lifespan,
    docs_url="/api/docs", redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins_list(),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Health"])
async def root() -> dict[str, str]:
    return {"status": "ok", "message": f"Welcome to {settings.APP_NAME}"}


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
