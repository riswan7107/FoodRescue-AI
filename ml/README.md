# FoodRescue AI — Machine Learning Modules

## 1. AI Food Quality & Safety Screening (`backend/app/ai/`)
- **`image_analyzer.py`**: Deterministic OpenCV visual screening (resolution, Laplacian sharpness/blur, brightness, exposure, and HSV blue-green/dark anomaly ratios). **Does NOT claim to detect bacteria, pathogens, or toxins.**
- **`safety_rules.py`**: Configurable FSSAI-aligned time & temperature safety rules returning one of the 6 exact required statuses:
  1. `Information Complete – Pending Human Review`
  2. `Potentially Suitable for Further Verification`
  3. `High Concern – Do Not Redistribute`
  4. `Expired / Outside Permitted Time Limits`
  5. `Insufficient Information`
  6. `Manual Inspection Required`

## 2. Surplus Food Prediction (`backend/app/ai/surplus_model.py`)
- **Algorithm**: `RandomForestRegressor` (`n_estimators=150, max_depth=10`) inside a Scikit-learn `Pipeline` with `OneHotEncoder`.
- **Features**: `day_of_week`, `event_type`, `food_category`, `prepared_kg`, `customer_count`.
- **Evaluation**: Held-out 80/20 train/test split reporting real `MAE (kg)`, `RMSE (kg)`, and `R²`.
- **Model persistence**: Saved to `ml/saved_models/surplus_rf_v1.joblib`.
- **Retraining**: Add real donor logs via `POST /api/ai/surplus/history` and retrain via `POST /api/ai/surplus/retrain`.
