# FoodRescue AI
**Tamil Nadu Intelligent Food Rescue, Quality Assessment & Organisation Connection Platform**

> *"Rescue Food. Reduce Waste. Reach Those in Need."*

A full-stack, light-themed, bilingual (**English & தமிழ்**), **installable PWA web app** covering **all 38 districts of Tamil Nadu**. Built with **React + TypeScript + Vite + Tailwind CSS + Leaflet + Recharts** on the frontend, and **FastAPI + SQLAlchemy + OpenCV + Scikit-learn** on the backend.

## Key Features
- **All 38 Tamil Nadu Districts** with English & Unicode Tamil names, taluks, PIN prefixes, official `.nic.in` portals, and dynamic coverage tracking.
- **Authentic, Provenance-Tracked Directory** sourced from FSSAI IFSA (`sharefood.eatrightindia.gov.in`), `tn.gov.in`, district `.nic.in` portals, and official organisation websites — zero fabricated organisations or fake phone numbers.
- **Live Donation Reports & Demo Donors Showcase** (`/reports`) with South Indian food photographs, lifecycle statuses, confirmation handoff proof, and clickable organisation links.
- **Browser Geolocation + Manual Fallback** with OpenStreetMap/Leaflet & Nominatim reverse/forward geocoding (including Tamil & PIN code lookup).
- **AI-Assisted Food Quality & Safety Screening**: OpenCV visual checks + configurable FSSAI-aligned time/temperature rule engine returning the 6 exact safety statuses. Human confirmation is always required before redistribution.
- **Transparent Weighted Matching Engine**: Geo (25%) + Food category (25%) + Capacity (20%) + Availability (15%) + Dietary (10%) + Verification completeness (5%), with automatic radius expansion and Emergency Rescue Mode.
- **Complete 14-Step Donation Lifecycle** across 4 roles (Donor, Receiving Organisation, Volunteer, Administrator) with 6-character collection confirmation codes.
- **AI Surplus Prediction**: Random Forest Regression trained and evaluated on a held-out 20% split (reports real MAE, RMSE, and R²; clearly flags demo baseline data).
- **Installable App (PWA)**: Add directly to Home Screen on Android, iOS, Windows, or macOS via `manifest.json` + service worker.

## Quick Start (Local)

### 1. Backend (FastAPI)
```powershell
cd backend
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn main:app --reload --port 8000
```
- API Docs (Swagger UI): http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/api/health
- Automatically creates all 24 tables, seeds all 38 TN districts, imports authentic publicly documented TN organisations, seeds clearly labelled demo donors & photo reports, and trains the baseline Random Forest surplus model.

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
- Open: http://localhost:5173 (proxies `/api` and `/uploads` to port `8000`).

### 3. Demonstration Role Accounts (Local Evaluation)
| Role | Email | Password |
|------|-------|----------|
| Donor | `donor@foodrescue.local` | `Donor@123` |
| Organisation | `org@foodrescue.local` | `Org@123` |
| Volunteer | `volunteer@foodrescue.local` | `Volunteer@123` |
| Admin | `admin@foodrescue.local` | `Admin@123` |

## One-Click Cloud Deployment

### Step 1: Deploy Backend on Render
1. Go to [render.com](https://render.com) → **New +** → **Blueprint** (or **Web Service** pointing to `backend/`).
2. Connect GitHub repo `https://github.com/riswan7107/FoodRescue-AI`.
3. Render automatically reads `render.yaml` (`rootDir: backend`, `pip install -r requirements.txt`, `uvicorn main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`).
4. Note your deployed backend URL (e.g., `https://foodrescue-ai-api.onrender.com`).

### Step 2: Deploy Frontend on Vercel
1. Go to [vercel.com](https://vercel.com) → **Add New Project** → select `FoodRescue-AI`.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://foodrescue-ai-api.onrender.com` *(your Render URL, no trailing slash)*
4. Click **Deploy**. `frontend/vercel.json` handles SPA route rewrites automatically.

### Step 3: Install as an App (PWA)
Open the deployed Vercel URL in Chrome/Edge (desktop or Android) or Safari (iOS) and click **Install App** / **Add to Home Screen**.

### Optional: Docker Backend
```bash
docker build -f backend/Dockerfile -t foodrescue-ai-backend .
docker run -p 8000:8000 foodrescue-ai-backend
```

## Automated Tests
```powershell
cd backend
python -m pytest -v app/tests/test_api.py
```

## Documentation
- [Architecture, Database & Admin Guide](docs/ARCHITECTURE_AND_ADMIN_GUIDE.md)
- [ML Modules Guide](ml/README.md)
- [Sample CSV Import Template](scripts/import_organisations/sample_tn_import.csv)
