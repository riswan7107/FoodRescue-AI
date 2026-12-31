# FoodRescue AI — Architecture, Database, Deployment & Administrator Guide

## Database Schema (24 Relational Tables)
All 24 tables are defined via SQLAlchemy 2.0 in `backend/app/models/all_models.py`:
1. `users`
2. `donor_profiles`
3. `organisation_profiles`
4. `organisation_documents` *(private — never served via static URL)*
5. `organisation_verification`
6. `organisation_contacts`
7. `organisation_food_preferences`
8. `food_listings`
9. `food_images`
10. `food_quality_assessments`
11. `food_safety_reviews`
12. `food_offers`
13. `donation_requests`
14. `pickup_assignments`
15. `collection_confirmations`
16. `volunteers`
17. `notifications`
18. `organisation_sources`
19. `organisation_verification_logs`
20. `district_directory_coverage` *(seeded with all 38 Tamil Nadu districts)*
21. `food_surplus_history`
22. `food_surplus_predictions`
23. `user_reports`
24. `audit_logs`

## PostgreSQL + PostGIS Production Migration
Set `DATABASE_URL` in `backend/.env`:
```env
DATABASE_URL=postgresql+psycopg2://user:password@host:5432/foodrescue
```
Install `psycopg2-binary` (and optionally `geoalchemy2` for native PostGIS geometry columns).

## Administrator Guide
- Sign in at `/login` with your admin account (`admin@foodrescue.local` / `Admin@123` for local demo).
- **Organisations Tab**: Verify (`Verified`), flag (`Contact Unavailable`), or reject entries. Duplicates flagged by `dedup.py` appear highlighted at the top.
- **CSV / JSON Import Tab**: Upload official district or government directories following `scripts/import_organisations/sample_tn_import.csv`. Imported rows never auto-receive a `Verified` badge until reviewed.
- **Refresh 38-District Counts**: Recomputes live coverage counts across all 38 districts.
- **Audit Logs**: Every admin action, user registration, safety review, offer, and pickup confirmation is logged.

## Deployment
- **Backend**: Deploy `backend/` on Render / Railway / Fly.io using `uvicorn main:app --host 0.0.0.0 --port $PORT`. Configure env vars from `backend/.env.example`.
- **Frontend**: Deploy `frontend/` on Vercel (`npm run build`, output dir `dist`). Proxy or configure API base URL to your hosted FastAPI URL.
