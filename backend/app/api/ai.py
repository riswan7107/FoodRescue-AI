from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.ai.safety_rules import run_safety_screening
from app.ai.surplus_model import get_model_and_metrics, predict_surplus, train_and_evaluate
from app.core.config import UPLOAD_DIR, settings
from app.core.security import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.all_models import FoodListing, FoodSurplusHistory, FoodSurplusPrediction, User
from app.schemas import SurplusHistoryAddRequest, SurplusPredictRequest

router = APIRouter(prefix="/api/ai", tags=["AI Food Safety & Surplus Prediction"])


def _load_history_dicts(db: Session):
    rows = db.query(FoodSurplusHistory).all()
    return [
        {
            "day_of_week": r.day_of_week,
            "event_type": r.event_type,
            "food_category": r.food_category,
            "prepared_kg": r.prepared_kg,
            "customer_count": r.customer_count,
            "leftover_kg": r.leftover_kg,
            "is_demo_data": r.is_demo_data,
        }
        for r in rows
    ]


@router.post("/screen")
async def standalone_food_screening(
    category: str = Form(...),
    description: str = Form(""),
    prepared_at: Optional[str] = Form(None),
    expiry_or_use_by: Optional[str] = Form(None),
    storage_method: Optional[str] = Form(None),
    storage_temp_c: Optional[str] = Form(None),
    packaging_type: Optional[str] = Form(None),
    handling_info: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
):
    temp_path = None
    if image and image.filename:
        if image.content_type not in settings.ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WebP images are permitted.")
        content = await image.read()
        if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
        ext = Path(image.filename).suffix.lower() or ".jpg"
        safe_name = f"screen_{uuid.uuid4().hex[:10]}{ext}"
        dest = UPLOAD_DIR / "food_images" / safe_name
        dest.write_bytes(content)
        temp_path = str(dest)

    def _parse_dt(s: Optional[str]):
        if not s or not s.strip():
            return None
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None

    temp_c = None
    if storage_temp_c and storage_temp_c.strip():
        try:
            temp_c = float(storage_temp_c)
        except ValueError:
            temp_c = None

    result = run_safety_screening(
        category=category,
        description=description,
        prepared_at=_parse_dt(prepared_at),
        expiry_or_use_by=_parse_dt(expiry_or_use_by),
        storage_method=storage_method,
        storage_temp_c=temp_c,
        packaging_type=packaging_type,
        handling_info=handling_info,
        image_path=temp_path,
    )
    return result


@router.get("/surplus/metrics")
def get_surplus_model_metrics(db: Session = Depends(get_db)):
    records = _load_history_dicts(db)
    _, metrics = get_model_and_metrics(records)
    recent_history = (
        db.query(FoodSurplusHistory)
        .order_by(FoodSurplusHistory.id.desc())
        .limit(15)
        .all()
    )
    return {
        "metrics": metrics,
        "history_sample": [
            {
                "id": r.id,
                "record_date": r.record_date,
                "day_of_week": r.day_of_week,
                "event_type": r.event_type,
                "food_category": r.food_category,
                "prepared_kg": r.prepared_kg,
                "customer_count": r.customer_count,
                "leftover_kg": r.leftover_kg,
                "is_demo_data": r.is_demo_data,
            }
            for r in recent_history
        ],
    }


@router.post("/surplus/predict")
def run_surplus_prediction(
    payload: SurplusPredictRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    records = _load_history_dicts(db)
    res = predict_surplus(
        day_of_week=payload.day_of_week,
        event_type=payload.event_type,
        food_category=payload.food_category,
        prepared_kg=payload.prepared_kg,
        customer_count=payload.customer_count,
        fallback_records=records,
    )
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Prediction failed."))

    db.add(
        FoodSurplusPrediction(
            user_id=current_user.id if current_user else None,
            day_of_week=payload.day_of_week,
            event_type=payload.event_type,
            food_category=payload.food_category,
            prepared_kg=payload.prepared_kg,
            customer_count=payload.customer_count,
            predicted_surplus_kg=res["predicted_surplus_kg"],
            mae_kg=res["model_metrics"].get("mae_kg"),
            r2_score=res["model_metrics"].get("r2_score"),
            recommendations=res["recommendations"],
        )
    )
    db.commit()
    return res


@router.post("/surplus/history")
def add_surplus_history_record(
    payload: SurplusHistoryAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = FoodSurplusHistory(
        donor_id=current_user.id,
        record_date=payload.record_date,
        day_of_week=payload.day_of_week,
        event_type=payload.event_type,
        food_category=payload.food_category,
        prepared_kg=payload.prepared_kg,
        customer_count=payload.customer_count,
        leftover_kg=payload.leftover_kg,
        is_demo_data=False,
    )
    db.add(rec)
    db.commit()
    return {"id": rec.id, "is_demo_data": False, "message": "Actual surplus log recorded."}


@router.post("/surplus/retrain")
def retrain_surplus_model(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in ("admin", "donor"):
        raise HTTPException(status_code=403, detail="Only admins or donors can trigger model retraining.")
    records = _load_history_dicts(db)
    metrics = train_and_evaluate(records)
    if not metrics.get("trained"):
        raise HTTPException(status_code=400, detail=metrics.get("error", "Retraining failed."))
    return metrics


@router.get("/donor-recommendations")
def get_donor_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listings = db.query(FoodListing).filter(FoodListing.donor_id == current_user.id).all()
    if not listings:
        return {
            "has_history": False,
            "tips": [
                "Submit your first surplus food listing to receive personalised preparation-sizing and timing recommendations.",
                "Pre-identifying nearby verified food banks before peak events helps prevent last-minute food waste.",
                "Keep clean sealed food-grade containers and a digital thermometer ready for smooth FSSAI-aligned checks.",
            ],
        }
    cat_counts = {}
    total_kg = 0.0
    for l in listings:
        cat_counts[l.category] = cat_counts.get(l.category, 0) + 1
        total_kg += l.estimated_kg or 0.0
    top_cat = max(cat_counts, key=cat_counts.get)
    avg_kg = round(total_kg / len(listings), 1)
    return {
        "has_history": True,
        "total_listings": len(listings),
        "most_frequent_category": top_cat,
        "average_batch_kg": avg_kg,
        "tips": [
            f"Your most frequent surplus category is '{top_cat}' (avg ~{avg_kg} kg per listing). Consider batch-cooking the final 15% of '{top_cat}' to reduce overproduction.",
            "Post listings 1.5–2 hours before collection deadlines so receiving organisations and volunteers have time to coordinate safe pickup.",
            "Use the Surplus Prediction tab to forecast leftovers before high-volume events and weekends.",
        ],
    }
