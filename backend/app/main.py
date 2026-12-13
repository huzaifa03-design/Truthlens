from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.database import Base, SessionLocal, engine, run_safe_schema_migrations
from app.middleware.security_middleware import RateLimitAndSecurityMiddleware
from app.routes import admin, auth, chat, dashboard, detect, education, threat_intel
from app.services.seed_data import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_safe_schema_migrations()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TruthLens API",
    description="AI-Powered Digital Trust & Safety Platform — Detect. Verify. Explain. Protect.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(RateLimitAndSecurityMiddleware, requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Guest-Session"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(detect.router, prefix="/api")
app.include_router(threat_intel.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(education.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(admin.router, prefix="/api")

media_dir = Path(__file__).resolve().parent.parent / "media"
media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(media_dir)), name="media")


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "llm_provider": settings.LLM_PROVIDER,
    }


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend_assets")
    icons_dir = frontend_dist / "icons"
    if icons_dir.exists():
        app.mount("/icons", StaticFiles(directory=str(icons_dir)), name="frontend_icons")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "media/", "docs", "openapi.json", "redoc")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (frontend_dist / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(frontend_dist.resolve())):
            return FileResponse(candidate)
        return FileResponse(frontend_dist / "index.html")
