import csv
import io
from collections import defaultdict
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.all_models import (
    DistrictDirectoryCoverage,
    FoodListing,
    FoodOffer,
    OrganisationProfile,
    User,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics & District Coverage"])


@router.get("/overview")
def get_overview_analytics(db: Session = Depends(get_db)):
    total_donors = db.query(User).filter(User.role == "donor").count()
    total_volunteers = db.query(User).filter(User.role == "volunteer").count()
    orgs = db.query(OrganisationProfile).filter(OrganisationProfile.verification_status != "Rejected").all()

    total_orgs = len(orgs)
    verified_orgs = sum(1 for o in orgs if o.verification_status == "Verified")
    official_source_orgs = sum(1 for o in orgs if o.verification_status == "Official Source")
    pending_orgs = sum(1 for o in orgs if o.verification_status == "Pending Verification")
    orgs_with_phone = sum(1 for o in orgs if any(c.phone_primary for c in o.contacts))
    orgs_accepting_cooked = sum(1 for o in orgs if o.food_preferences and o.food_preferences.accepts_cooked_food is True)

    listings = db.query(FoodListing).filter(FoodListing.status != "Draft").all()
    completed = [l for l in listings if l.status == "Completed"]
    pending_pickups = sum(1 for l in listings if l.status in ("Accepted", "Pickup Scheduled", "Collected", "Delivered"))
    rejected = sum(1 for l in listings if l.status == "Rejected")
    expired = sum(1 for l in listings if l.status == "Expired")

    # ONLY count completed and confirmed donations as rescued food!
    rescued_kg = round(sum(l.estimated_kg or 0.0 for l in completed), 1)
    estimated_meals_rescued = sum(l.servings_estimate or 0 for l in completed)

    # Category distribution
    cat_counts = defaultdict(int)
    for l in listings:
        cat_counts[l.category] += 1

    # Org category distribution
    org_cat_counts = defaultdict(int)
    for o in orgs:
        org_cat_counts[o.category] += 1

    # District-wise activity & coverage
    districts = db.query(DistrictDirectoryCoverage).order_by(DistrictDirectoryCoverage.district.asc()).all()
    listing_by_dist = defaultdict(int)
    rescued_by_dist = defaultdict(float)
    uncollected_by_dist = defaultdict(int)
    for l in listings:
        listing_by_dist[l.district] += 1
        if l.status == "Completed":
            rescued_by_dist[l.district] += l.estimated_kg or 0.0
        if l.status in ("Expired", "Cancelled"):
            uncollected_by_dist[l.district] += 1

    district_rows = []
    districts_with_data = 0
    for d in districts:
        if d.total_discovered > 0:
            districts_with_data += 1
        district_rows.append(
            {
                "district": d.district,
                "district_ta": d.district_ta,
                "hq_lat": d.hq_lat,
                "hq_lng": d.hq_lng,
                "organisations": d.total_discovered,
                "verified": d.verified_count,
                "pending": d.pending_count,
                "confirmed_phone": d.confirmed_phone_count,
                "accepts_cooked": d.accepts_cooked_count,
                "coverage_level": d.coverage_level,
                "food_listings": listing_by_dist.get(d.district, 0),
                "rescued_kg": round(rescued_by_dist.get(d.district, 0.0), 1),
                "uncollected": uncollected_by_dist.get(d.district, 0),
            }
        )

    # Monthly trend from real listings
    monthly = defaultdict(lambda: {"listings": 0, "completed": 0, "rescued_kg": 0.0})
    for l in listings:
        key = l.created_at.strftime("%Y-%m") if l.created_at else "Unknown"
        monthly[key]["listings"] += 1
        if l.status == "Completed":
            monthly[key]["completed"] += 1
            monthly[key]["rescued_kg"] = round(monthly[key]["rescued_kg"] + (l.estimated_kg or 0.0), 1)
    monthly_trends = [{"month": k, **v} for k, v in sorted(monthly.items())]

    return {
        "summary": {
            "total_donors": total_donors,
            "total_volunteers": total_volunteers,
            "total_organisations": total_orgs,
            "verified_organisations": verified_orgs,
            "official_source_organisations": official_source_orgs,
            "pending_organisations": pending_orgs,
            "contact_verified_rate_pct": round((orgs_with_phone / max(total_orgs, 1)) * 100, 1),
            "orgs_accepting_cooked": orgs_accepting_cooked,
            "total_food_listings": len(listings),
            "completed_collections": len(completed),
            "pending_collections": pending_pickups,
            "rejected_donations": rejected,
            "expired_listings": expired,
            "food_rescued_kg": rescued_kg,
            "estimated_meals_rescued": estimated_meals_rescued,
            "total_tn_districts": len(districts),
            "districts_with_organisations": districts_with_data,
        },
        "food_category_distribution": [{"category": k, "count": v} for k, v in sorted(cat_counts.items(), key=lambda x: -x[1])],
        "org_category_distribution": [{"category": k, "count": v} for k, v in sorted(org_cat_counts.items(), key=lambda x: -x[1])],
        "monthly_trends": monthly_trends,
        "district_stats": district_rows,
        "data_integrity_note": (
            "All metrics are computed strictly from live database records. "
            "Only Completed and Confirmed collections count toward 'Food Rescued (kg)' and 'Meals Rescued'."
        ),
    }


@router.get("/export/csv")
def export_district_coverage_csv(db: Session = Depends(get_db)):
    districts = db.query(DistrictDirectoryCoverage).order_by(DistrictDirectoryCoverage.district.asc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "District (English)",
        "District (Tamil)",
        "Total Discovered",
        "Verified",
        "Pending / Unverified",
        "Accepts Cooked Food",
        "Confirmed Phone",
        "Missing Info",
        "Coverage Level",
        "Official Portal",
    ])
    for d in districts:
        writer.writerow([
            d.district,
            d.district_ta,
            d.total_discovered,
            d.verified_count,
            d.pending_count,
            d.accepts_cooked_count,
            d.confirmed_phone_count,
            d.missing_info_count,
            d.coverage_level,
            d.official_portal or "",
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=foodrescue_tn_district_coverage.csv"},
    )
