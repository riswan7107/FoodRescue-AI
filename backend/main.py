from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import admin, ai, analytics, auth, listings, locations, notifications, offers, organisations, volunteers
from app.core.config import UPLOAD_DIR, settings
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import SessionLocal, engine
import app.models  # noqa: F401 — register all 24 SQLAlchemy models


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="FoodRescue AI API",
    description=(
        "Tamil Nadu Intelligent Food Rescue, Quality Assessment & Organisation Connection Platform. "
        "Covers all 38 Tamil Nadu districts with transparent FSSAI-aligned rule checks, OpenCV visual screening, "
        "Random Forest surplus prediction, geospatial Haversine matching, and provenance-tracked directory data."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Public static mounts ONLY for food images and collection confirmations.
# Private organisation verification documents (/uploads/documents) are intentionally NOT mounted.
app.mount(
    "/uploads/food_images",
    StaticFiles(directory=str(UPLOAD_DIR / "food_images")),
    name="food_images",
)
app.mount(
    "/uploads/confirmations",
    StaticFiles(directory=str(UPLOAD_DIR / "confirmations")),
    name="confirmations",
)

app.include_router(auth.router)
app.include_router(locations.router)
app.include_router(organisations.router)
app.include_router(listings.router)
app.include_router(offers.router)
app.include_router(volunteers.router)
app.include_router(ai.router)
app.include_router(analytics.router)
app.include_router(notifications.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
    }
