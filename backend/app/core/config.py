import json
import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / "food_images").mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / "documents").mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / "confirmations").mkdir(parents=True, exist_ok=True)

MODEL_DIR = BASE_DIR.parent / "ml" / "saved_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_db_url(url: str) -> str:
    """SQLAlchemy 2.0 requires postgresql:// instead of legacy postgres://."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def _parse_cors_origins() -> List[str]:
    defaults = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return defaults
    if raw.startswith("["):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return list(dict.fromkeys(defaults + [str(x).strip() for x in parsed if str(x).strip()]))
        except json.JSONDecodeError:
            pass
    extras = [x.strip() for x in raw.split(",") if x.strip()]
    return list(dict.fromkeys(defaults + extras))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "FoodRescue AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Database: SQLite by default for zero-friction local/single-instance execution;
    # set DATABASE_URL to postgresql://... for production PostgreSQL/PostGIS
    DATABASE_URL: str = _normalize_db_url(
        os.getenv(
            "DATABASE_URL",
            f"sqlite:///{(BASE_DIR / 'foodrescue.db').as_posix()}",
        )
    )

    # Auth
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "foodrescue-ai-dev-secret-change-in-production-tn-2026"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Geocoding (OpenStreetMap Nominatim by default — respects usage limits with custom User-Agent)
    GEOCODING_PROVIDER: str = os.getenv("GEOCODING_PROVIDER", "nominatim")
    NOMINATIM_URL: str = os.getenv(
        "NOMINATIM_URL", "https://nominatim.openstreetmap.org"
    )
    NOMINATIM_USER_AGENT: str = os.getenv(
        "NOMINATIM_USER_AGENT", "FoodRescueAI-TamilNadu/1.0 (contact@foodrescue-tn.org)"
    )

    # Optional external notification credentials (honestly reported if unconfigured)
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMS_PROVIDER_KEY: str = os.getenv("SMS_PROVIDER_KEY", "")
    WHATSAPP_BUSINESS_TOKEN: str = os.getenv("WHATSAPP_BUSINESS_TOKEN", "")

    # CORS (supports localhost + comma-separated CORS_ORIGINS + Vercel/Render preview URLs)
    CORS_ORIGINS: List[str] = _parse_cors_origins()
    CORS_ORIGIN_REGEX: str = os.getenv(
        "CORS_ORIGIN_REGEX",
        r"https?://(localhost|127\.0\.0\.1)(:\d+)?|https://.*\.vercel\.app|https://.*\.onrender\.com",
    )

    # File uploads
    MAX_UPLOAD_SIZE_MB: int = 8
    ALLOWED_IMAGE_TYPES: List[str] = [
        "image/jpeg",
        "image/png",
        "image/webp",
    ]
    ALLOWED_DOC_TYPES: List[str] = [
        "application/pdf",
        "image/jpeg",
        "image/png",
    ]

    # Configurable Food Safety Guidelines (aligned with FSSAI Surplus Food Regulations 2019
    # & general safe holding principles — human review always required before redistribution)
    SAFETY_COOKED_AMBIENT_MAX_HOURS: float = float(
        os.getenv("SAFETY_COOKED_AMBIENT_MAX_HOURS", "2.0")
    )
    SAFETY_COOKED_AMBIENT_WARN_HOURS: float = float(
        os.getenv("SAFETY_COOKED_AMBIENT_WARN_HOURS", "1.5")
    )
    SAFETY_COOKED_HOT_HELD_MAX_HOURS: float = float(
        os.getenv("SAFETY_COOKED_HOT_HELD_MAX_HOURS", "4.0")
    )
    SAFETY_COOKED_REFRIGERATED_MAX_HOURS: float = float(
        os.getenv("SAFETY_COOKED_REFRIGERATED_MAX_HOURS", "24.0")
    )
    SAFETY_HOT_TEMP_MIN_C: float = float(os.getenv("SAFETY_HOT_TEMP_MIN_C", "60.0"))
    SAFETY_COLD_TEMP_MAX_C: float = float(os.getenv("SAFETY_COLD_TEMP_MAX_C", "5.0"))
    SAFETY_DAIRY_AMBIENT_MAX_HOURS: float = float(
        os.getenv("SAFETY_DAIRY_AMBIENT_MAX_HOURS", "2.0")
    )
    SAFETY_BAKERY_AMBIENT_MAX_HOURS: float = float(
        os.getenv("SAFETY_BAKERY_AMBIENT_MAX_HOURS", "48.0")
    )


settings = Settings()
