"""
Duplicate organisation detection using name similarity, phone matching,
district matching, and geographic proximity.
"""

from difflib import SequenceMatcher
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.all_models import OrganisationProfile
from app.geospatial.haversine import haversine_km


def _norm_phone(phone: Optional[str]) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    return digits[-10:] if len(digits) >= 10 else digits


def _norm_name(name: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (name or "").lower()).strip()


def find_potential_duplicates(
    db: Session,
    *,
    name: str,
    district: str,
    phone: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    exclude_org_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    candidates = (
        db.query(OrganisationProfile)
        .options(joinedload(OrganisationProfile.contacts))
        .filter(OrganisationProfile.verification_status != "Rejected")
        .all()
    )

    nn = _norm_name(name)
    np_in = _norm_phone(phone)
    matches = []

    for org in candidates:
        if exclude_org_id and org.id == exclude_org_id:
            continue
        reasons = []
        sim = SequenceMatcher(None, nn, _norm_name(org.name)).ratio()
        if sim >= 0.80:
            reasons.append(f"Name similarity {sim * 100:.0f}%")

        org_phones = []
        for c in org.contacts:
            if c.phone_primary:
                org_phones.append(_norm_phone(c.phone_primary))
            if c.phone_alt:
                org_phones.append(_norm_phone(c.phone_alt))
        if np_in and len(np_in) >= 8 and np_in in org_phones:
            reasons.append("Matching telephone number")

        if latitude is not None and longitude is not None and org.latitude is not None and org.longitude is not None:
            d = haversine_km(latitude, longitude, org.latitude, org.longitude)
            if d is not None and d < 0.25 and sim >= 0.55:
                reasons.append(f"Located within {int(d * 1000)}m with similar name")

        if reasons and (org.district.lower() == (district or "").lower() or "Matching telephone number" in reasons):
            matches.append(
                {
                    "id": org.id,
                    "name": org.name,
                    "district": org.district,
                    "verification_status": org.verification_status,
                    "reasons": reasons,
                    "similarity": round(sim, 2),
                }
            )

    return sorted(matches, key=lambda x: -x["similarity"])
