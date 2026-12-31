"""
Random Forest Regression model for surplus food quantity prediction.

Trains on database FoodSurplusHistory records (clearly labeled as demonstration or actual),
evaluates on a held-out 20% test split, persists the trained model via joblib, and reports
real MAE, RMSE, and R² metrics without fabricating accuracy claims.
"""

from pathlib import Path
from typing import Dict, Any, List
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.core.config import MODEL_DIR

MODEL_PATH = MODEL_DIR / "surplus_rf_v1.joblib"
METRICS_PATH = MODEL_DIR / "surplus_rf_metrics.joblib"

FEATURES = ["day_of_week", "event_type", "food_category", "prepared_kg", "customer_count"]


def train_and_evaluate(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    if len(records) < 20:
        return {
            "trained": False,
            "error": f"At least 20 historical records are needed to train and evaluate on a held-out split (found {len(records)}).",
        }

    df = pd.DataFrame(records)
    df = df.dropna(subset=FEATURES + ["leftover_kg"])
    X = df[FEATURES]
    y = df["leftover_kg"].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["event_type", "food_category"]),
            ("num", "passthrough", ["day_of_week", "prepared_kg", "customer_count"]),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocess", preprocessor),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=150,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)
    preds = pipeline.predict(X_test)

    mae = float(mean_absolute_error(y_test, preds))
    rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
    r2 = float(r2_score(y_test, preds))

    demo_count = int(df["is_demo_data"].sum()) if "is_demo_data" in df.columns else 0
    actual_count = len(df) - demo_count

    metrics = {
        "trained": True,
        "model_version": "rf-v1",
        "algorithm": "Random Forest Regressor (n_estimators=150, max_depth=10)",
        "total_records": len(df),
        "train_records": len(X_train),
        "test_records": len(X_test),
        "demo_records": demo_count,
        "actual_records": actual_count,
        "mae_kg": round(mae, 2),
        "rmse_kg": round(rmse, 2),
        "r2_score": round(r2, 4),
        "data_note": (
            "Includes clearly labelled demonstration historical records for baseline model testing. "
            "Replace or augment with actual donor logs for production accuracy."
            if demo_count > 0
            else "Trained exclusively on actual recorded surplus history."
        ),
    }

    joblib.dump(pipeline, MODEL_PATH)
    joblib.dump(metrics, METRICS_PATH)
    return metrics


def get_model_and_metrics(fallback_records: List[Dict[str, Any]] = None):
    if MODEL_PATH.exists() and METRICS_PATH.exists():
        return joblib.load(MODEL_PATH), joblib.load(METRICS_PATH)
    if fallback_records and len(fallback_records) >= 20:
        metrics = train_and_evaluate(fallback_records)
        if metrics.get("trained"):
            return joblib.load(MODEL_PATH), metrics
    return None, {"trained": False, "error": "Surplus prediction model has not been trained yet."}


def predict_surplus(
    *,
    day_of_week: int,
    event_type: str,
    food_category: str,
    prepared_kg: float,
    customer_count: int,
    fallback_records: List[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    pipeline, metrics = get_model_and_metrics(fallback_records)
    if pipeline is None:
        return {"ok": False, "error": metrics.get("error", "Model unavailable.")}

    input_df = pd.DataFrame(
        [
            {
                "day_of_week": int(day_of_week),
                "event_type": event_type,
                "food_category": food_category,
                "prepared_kg": float(prepared_kg),
                "customer_count": int(customer_count),
            }
        ]
    )
    pred_kg = max(0.0, float(pipeline.predict(input_df)[0]))
    pred_kg = min(pred_kg, float(prepared_kg))
    surplus_pct = (pred_kg / max(prepared_kg, 0.1)) * 100.0

    recommendations = []
    if surplus_pct >= 18:
        recommended_prep = max(1.0, prepared_kg - pred_kg * 0.7)
        recommendations.append(
            f"High predicted surplus ({surplus_pct:.1f}%). Consider reducing preparation to ~{recommended_prep:.1f} kg."
        )
        recommendations.append("Pre-notify verified local food banks/NGOs 2 hours before closing/event end.")
    elif surplus_pct >= 10:
        recommendations.append(
            f"Moderate predicted surplus ({surplus_pct:.1f}%). Prepare final ~15% in smaller staggered batches."
        )
        recommendations.append("Keep clean sealed food-grade containers ready for safe redistribution.")
    else:
        recommendations.append(
            f"Low predicted surplus ({surplus_pct:.1f}%). Current preparation sizing aligns closely with expected demand."
        )

    if event_type in ("Wedding", "Festival", "College Event"):
        recommendations.append("For events, confirm RSVPs/headcount 24 hours prior and track peak serving waves.")

    return {
        "ok": True,
        "predicted_surplus_kg": round(pred_kg, 2),
        "predicted_surplus_pct": round(surplus_pct, 1),
        "estimated_meals_at_risk": int(round(pred_kg * 3.0)),
        "model_metrics": metrics,
        "recommendations": recommendations,
    }
