from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.geospatial.geocoding import forward_geocode, reverse_geocode
from app.geospatial.tn_districts import TAMIL_NADU_DISTRICTS, find_districts_by_pin, resolve_district
from app.models.all_models import DistrictDirectoryCoverage
from app.schemas import ForwardGeocodeRequest, ReverseGeocodeRequest

router = APIRouter(prefix="/api/locations", tags=["Locations & Tamil Nadu Geography"])


@router.get("/districts")
def list_districts(q: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    rows = (
        db.query(DistrictDirectoryCoverage)
        .order_by(DistrictDirectoryCoverage.district.asc())
        .all()
    )
    items = []
    ql = (q or "").strip().lower()
    qt = (q or "").strip()

    for r in rows:
        if q:
            hay = " ".join([r.district, r.district_ta, " ".join(r.taluks or []), " ".join(r.pin_prefixes or [])]).lower()
            if ql not in hay and qt not in r.district_ta:
                resolved = resolve_district(qt)
                if not resolved or resolved["name"].lower() != r.district.lower():
                    continue
        items.append(
            {
                "district": r.district,
                "district_ta": r.district_ta,
                "hq_lat": r.hq_lat,
                "hq_lng": r.hq_lng,
                "pin_prefixes": r.pin_prefixes or [],
                "taluks": r.taluks or [],
                "official_portal": r.official_portal,
                "total_discovered": r.total_discovered,
                "verified_count": r.verified_count,
                "pending_count": r.pending_count,
                "accepts_cooked_count": r.accepts_cooked_count,
                "accepts_packaged_count": r.accepts_packaged_count,
                "confirmed_phone_count": r.confirmed_phone_count,
                "missing_info_count": r.missing_info_count,
                "coverage_level": r.coverage_level,
                "last_updated_at": r.last_updated_at.isoformat() if r.last_updated_at else None,
            }
        )

    return {
        "total_districts": len(TAMIL_NADU_DISTRICTS),
        "returned": len(items),
        "districts": items,
    }


@router.get("/resolve")
def resolve_location_query(q: str = Query(..., min_length=2)):
    digits = "".join(ch for ch in q if ch.isdigit())
    if len(digits) >= 3 and len(digits) <= 6 and digits == q.strip():
        matches = find_districts_by_pin(digits)
        return {"type": "pin_lookup", "query": q, "matches": matches}
    d = resolve_district(q)
    return {"type": "district_lookup", "query": q, "match": d}


@router.post("/reverse-geocode")
def api_reverse_geocode(payload: ReverseGeocodeRequest):
    return reverse_geocode(payload.latitude, payload.longitude)


@router.post("/forward-geocode")
def api_forward_geocode(payload: ForwardGeocodeRequest):
    return forward_geocode(payload.query)
