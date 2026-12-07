"""FastAPI application entrypoint for WorldSim (API + WebSockets + Production SPA)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.api.routes import ws_router
from app.core.config import get_settings
from app.db.database import init_db
from app.services.simulation.runtime import runtime_manager

FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(*, init_database: bool = True, serve_spa: bool = True) -> FastAPI:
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

    allowed_origins = [
        origin.strip()
        for origin in settings.frontend_origin.split(",")
        if origin.strip()
    ]
    for local_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        if local_origin not in allowed_origins:
            allowed_origins.append(local_origin)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    app.include_router(ws_router)

    # In production (or after `npm run build`), serve the compiled React SPA on the same origin
    if serve_spa and (FRONTEND_DIST_DIR / "index.html").is_file():
        assets_dir = FRONTEND_DIST_DIR / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_frontend(full_path: str):
            if full_path.startswith("api/") or full_path.startswith("ws/"):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (FRONTEND_DIST_DIR / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and FRONTEND_DIST_DIR.resolve() in candidate.parents
            ):
                return FileResponse(str(candidate))
            return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))

    return app


app = create_app()
