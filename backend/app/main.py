"""FastAPI application entrypoint for WorldSim."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.api.routes import ws_router
from app.core.config import get_settings
from app.db.database import init_db
from app.services.simulation.runtime import runtime_manager


def create_app(*, init_database: bool = True) -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if init_database:
            init_db()
            runtime_manager.recover_stale_running_simulations()
        yield
        await runtime_manager.shutdown()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-Powered Open-Ended Simulation Sandbox",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    app.include_router(ws_router)
    return app


app = create_app()
