from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import campaigns
from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title="Amanah Tazkiyah",
        version=settings.engine_version,
        description="Campaign-intelligence engine for LaunchGood",
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        # Also accept any *.vercel.app preview URL (set via regex) so PR
        # preview deploys reach the API without per-deploy config.
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/v1/health")
    async def health() -> dict:
        return {"status": "ok", "engine_version": settings.engine_version}

    app.include_router(campaigns.router)
    return app


app = create_app()
