"""
Transparent Weighted Geospatial Matching Engine for FoodRescue AI.

Weights (Section 7):
- Geographic suitability:            25%
- Food category acceptance:          25%
- Quantity / capacity compatibility: 20%
- Collection availability:           15%
- Food preference compatibility:     10%
- Verified contact & completeness:    5%

Note: Match score is a compatibility ranking, NOT a probability of acceptance.
Organisations with unavailable coordinates are excluded from precise distance
ranking and flagged transparently.
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.all_models import OrganisationProfile
from app.geospatial.haversine import haversine_km, DEFAULT_SEARCH_RADII_KM

COOKED_CATS = {"Cooked rice", "Cooked meals", "Chapati and roti", "Idli and dosa", "Catering surplus"}
PACKAGED_CATS = {"Packaged food"}
DRY_CATS = {"Dry groceries"}
BAKERY_CATS = {"Bakery products", "Snacks"}
PRODUCE_CATS = {"Fruits", "Vegetables"}


def _serialize_org(org: OrganisationProfile, distance_km: Optional[float] = None) -> Dict[str, Any]:
    contact = org.contacts[0] if org.contacts else None
    pref = org.food_preferences

    primary_phone = contact.phone_primary if (contact and contact.is_publicly_listed) else None
    alt_phone = contact.phone_alt if (contact and contact.is_publicly_listed) else None
    email = contact.email if (contact and contact.is_publicly_listed) else None
    contact_person = contact.contact_person if (contact and contact.is_publicly_listed) else None
    whatsapp_verified = bool(contact and contact.whatsapp_verified and contact.whatsapp_number)
    whatsapp_number = contact.whatsapp_number if whatsapp_verified else None

    return {
        "id": org.id,
        "name": org.name,
        "name_ta": org.name_ta,
        "legal_name": org.legal_name,
        "category": org.category,
        "description": org.description,
        "registration_number": org.registration_number,
        "full_address": org.full_address or "Not publicly available",
        "district": org.district,
        "taluk": org.taluk,
        "city": org.city,
        "pin_code": org.pin_code,
        "latitude": org.latitude,
        "longitude": org.longitude,
        "coordinates_verified": org.coordinates_verified,
        "geocode_note": org.geocode_note,
        "website": org.website,
        "beneficiaries_count": org.beneficiaries_count,
        "receiving_capacity_kg": org.receiving_capacity_kg,
        "receiving_capacity_meals": org.receiving_capacity_meals,
        "collection_timings": org.collection_timings or "Not publicly available — confirm by phone",
        "pickup_preference": org.pickup_preference,
        "availability_status": org.availability_status,
        "verification_status": org.verification_status,
        "data_confidence": org.data_confidence,
        "source_url": org.source_url,
        "source_label": org.source_label,
        "is_demo_data": org.is_demo_data,
        "is_duplicate_flagged": org.is_duplicate_flagged,
        "last_verified_at": org.last_verified_at.isoformat() if org.last_verified_at else None,
        "last_contact_confirmed_at": org.last_contact_confirmed_at.isoformat() if org.last_contact_confirmed_at else None,
        "distance_km": distance_km,
        "contact": {
            "contact_person": contact_person,
            "designation": contact.designation if contact else None,
            "phone_primary": primary_phone,
            "phone_alt": alt_phone,
            "email": email,
            "whatsapp_verified": whatsapp_verified,
            "whatsapp_number": whatsapp_number,
            "is_phone_confirmed": bool(contact and contact.is_phone_confirmed),
        },
        "food_preferences": {
            "acceptance_confirmed": bool(pref.acceptance_confirmed) if pref else False,
            "accepts_cooked_food": pref.accepts_cooked_food if pref else None,
            "accepts_packaged_food": pref.accepts_packaged_food if pref else None,
            "accepts_dry_groceries": pref.accepts_dry_groceries if pref else None,
            "accepts_bakery": pref.accepts_bakery if pref else None,
            "accepts_fruits_vegetables": pref.accepts_fruits_vegetables if pref else None,
            "accepted_categories": pref.accepted_categories if (pref and pref.accepted_categories) else [],
            "dietary_preferences": pref.dietary_preferences if (pref and pref.dietary_preferences) else [],
            "max_quantity_kg": pref.max_quantity_kg if pref else None,
            "special_notes": pref.special_notes if pref else None,
        },
    }


def _category_score(org: OrganisationProfile, food_category: Optional[str]) -> tuple[float, str]:
    pref = org.food_preferences
    if not food_category:
        if pref and pref.acceptance_confirmed:
            return 20.0, "Food acceptance profile is confirmed."
        return 12.0, "Acceptance policy requires direct confirmation."

    if not pref or not pref.acceptance_confirmed:
        return 8.0, f"Acceptance of '{food_category}' is unconfirmed — please verify before dispatch."

    cats = [c.lower() for c in (pref.accepted_categories or [])]
    if food_category.lower() in cats or "all" in cats:
        return 25.0, f"Confirmed acceptance for '{food_category}'."

    if food_category in COOKED_CATS:
        if pref.accepts_cooked_food is True:
            return 24.0, "Confirmed acceptance for cooked surplus food."
        if pref.accepts_cooked_food is False:
            return 0.0, "Does NOT accept cooked food (dry/packaged only)."
    if food_category in PACKAGED_CATS and pref.accepts_packaged_food is True:
        return 24.0, "Confirmed acceptance for packaged food."
    if food_category in DRY_CATS and pref.accepts_dry_groceries is True:
        return 24.0, "Confirmed acceptance for dry groceries/rations."
    if food_category in BAKERY_CATS and pref.accepts_bakery is True:
        return 22.0, "Confirmed acceptance for bakery items/snacks."
    if food_category in PRODUCE_CATS and pref.accepts_fruits_vegetables is True:
        return 22.0, "Confirmed acceptance for fresh fruits/vegetables."

    return 7.0, f"Category '{food_category}' not explicitly listed; confirm with organisation."


def _compute_match(
    org: OrganisationProfile,
    lat: Optional[float],
    lng: Optional[float],
    food_category: Optional[str],
    quantity_kg: Optional[float],
    dietary_type: Optional[str],
    emergency: bool = False,
) -> Dict[str, Any]:
    dist = haversine_km(lat, lng, org.latitude, org.longitude) if (lat is not None and lng is not None and org.latitude is not None and org.longitude is not None) else None
    reasons: List[str] = []

    # 1. Geographic suitability (25%)
    if dist is not None:
        if dist <= 3:
            geo_s = 25.0
        elif dist <= 10:
            geo_s = 22.0
        elif dist <= 25:
            geo_s = 18.0
        elif dist <= 50:
            geo_s = 13.0
        elif dist <= 100:
            geo_s = 8.0
        else:
            geo_s = max(2.0, 8.0 - (dist - 100) / 100.0)
        reasons.append(f"Located {dist:.1f} km from donor point.")
    else:
        geo_s = 6.0
        reasons.append("Exact coordinates unavailable — distance ranking pending verification.")

    # 2. Food category acceptance (25%)
    cat_s, cat_reason = _category_score(org, food_category)
    reasons.append(cat_reason)

    # 3. Quantity / capacity compatibility (20%)
    if quantity_kg is None:
        cap_s = 12.0
    elif org.receiving_capacity_kg is not None:
        if quantity_kg <= org.receiving_capacity_kg:
            cap_s = 20.0
            reasons.append(f"Reported capacity (~{org.receiving_capacity_kg:.0f} kg) covers {quantity_kg:.1f} kg donation.")
        else:
            ratio = org.receiving_capacity_kg / max(quantity_kg, 0.1)
            cap_s = round(max(4.0, 20.0 * ratio), 1)
            reasons.append(f"Partial capacity (~{org.receiving_capacity_kg:.0f} kg vs {quantity_kg:.1f} kg offered).")
    else:
        cap_s = 10.0
        reasons.append("Receiving capacity not publicly reported — confirm quantity by phone.")

    # 4. Collection availability (15%)
    if org.availability_status == "available":
        avail_s = 15.0
        reasons.append("Collection availability confirmed.")
    elif org.availability_status == "limited":
        avail_s = 9.0
        reasons.append("Limited availability — call to confirm pickup window.")
    elif org.availability_status == "unavailable":
        avail_s = 0.0
        reasons.append("Temporarily marked unavailable.")
    else:
        avail_s = 5.0
        reasons.append("Availability status unconfirmed — verify before sending food.")

    # 5. Dietary preference compatibility (10%)
    pref = org.food_preferences
    diet_list = [d.lower() for d in (pref.dietary_preferences or [])] if pref else []
    if not dietary_type or not diet_list:
        diet_s = 5.0
    elif dietary_type.lower() in diet_list or "all" in diet_list:
        diet_s = 10.0
        reasons.append(f"Matches dietary preference ({dietary_type}).")
    else:
        diet_s = 1.0
        reasons.append(f"Dietary preference mismatch (organisation lists {', '.join(diet_list)}).")

    # 6. Verified contact & completeness (5%)
    contact = org.contacts[0] if org.contacts else None
    comp_s = 0.0
    if contact and contact.phone_primary:
        comp_s += 2.0
    if org.verification_status == "Verified":
        comp_s += 2.0
        reasons.append("Verified organisation record.")
    elif org.verification_status == "Official Source":
        comp_s += 1.5
        reasons.append("Sourced from an official public/government record.")
    if org.website:
        comp_s += 0.5
    if org.full_address:
        comp_s += 0.5

    total_score = round(geo_s + cat_s + cap_s + avail_s + diet_s + comp_s, 1)
    if emergency and org.availability_status == "available" and contact and contact.phone_primary:
        total_score = min(100.0, round(total_score + 4.0, 1))
        reasons.append("Prioritised in Emergency Rescue Mode (confirmed phone & availability).")

    data = _serialize_org(org, distance_km=dist)
    data["match_score"] = total_score
    data["score_breakdown"] = {
        "geographic_suitability": round(geo_s, 1),
        "food_category_acceptance": round(cat_s, 1),
        "capacity_compatibility": round(cap_s, 1),
        "collection_availability": round(avail_s, 1),
        "dietary_compatibility": round(diet_s, 1),
        "verified_completeness": round(comp_s, 1),
    }
    data["match_reasons"] = reasons
    return data


def find_matching_organisations(
    db: Session,
    *,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    district: Optional[str] = None,
    radius_km: Optional[float] = 10.0,
    search_all_tn: bool = False,
    auto_expand: bool = True,
    food_category: Optional[str] = None,
    quantity_kg: Optional[float] = None,
    dietary_type: Optional[str] = None,
    org_category: Optional[str] = None,
    verification_status: Optional[str] = None,
    query: Optional[str] = None,
    emergency: bool = False,
    limit: int = 40,
) -> Dict[str, Any]:
    q = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
        )
        .filter(OrganisationProfile.verification_status != "Rejected")
    )

    if org_category and org_category != "All":
        q = q.filter(OrganisationProfile.category == org_category)
    if verification_status and verification_status != "All":
        q = q.filter(OrganisationProfile.verification_status == verification_status)

    orgs = q.all()

    # Bilingual search query filter (English + Tamil + district + taluk + PIN)
    if query and query.strip():
        qt = query.strip().lower()
        filtered = []
        for o in orgs:
            haystack = " ".join(
                filter(
                    None,
                    [
                        o.name,
                        o.name_ta,
                        o.category,
                        o.full_address,
                        o.district,
                        o.taluk,
                        o.city,
                        o.pin_code,
                        o.source_label,
                    ],
                )
            ).lower()
            if qt in haystack:
                filtered.append(o)
        orgs = filtered

    # Score all candidates
    scored = [
        _compute_match(
            o,
            latitude,
            longitude,
            food_category,
            quantity_kg,
            dietary_type,
            emergency=emergency,
        )
        for o in orgs
    ]

    # Exclude orgs that explicitly do NOT accept the offered cooked food when filtering by cooked category
    if food_category in COOKED_CATS:
        scored = [s for s in scored if s["score_breakdown"]["food_category_acceptance"] > 0 or not s["food_preferences"]["acceptance_confirmed"]]

    expanded = False
    effective_radius = radius_km
    expansion_message = None

    if not search_all_tn and latitude is not None and longitude is not None and radius_km:
        if emergency:
            # Emergency mode starts wider
            start_radii = [r for r in DEFAULT_SEARCH_RADII_KM if r >= max(radius_km, 25)]
        else:
            start_radii = [radius_km] + [r for r in DEFAULT_SEARCH_RADII_KM if r > radius_km]

        selected = []
        for r in start_radii:
            selected = [s for s in scored if s["distance_km"] is not None and s["distance_km"] <= r]
            if selected:
                if r > radius_km:
                    expanded = True
                    effective_radius = r
                    expansion_message = (
                        f"No eligible organisation found within {radius_km:g} km. "
                        f"Search radius was automatically expanded to {r:g} km."
                    )
                break

        if not selected and auto_expand and scored:
            expanded = True
            effective_radius = None
            selected = scored
            expansion_message = (
                f"No eligible organisation found within {radius_km:g} km or 100 km. "
                "Showing available organisations across Tamil Nadu with distances."
            )
        results = selected
    elif district and not search_all_tn:
        in_dist = [s for s in scored if s["district"].lower() == district.lower()]
        if in_dist:
            results = in_dist
        elif auto_expand and scored:
            expanded = True
            results = scored
            expansion_message = (
                f"No organisations currently listed in {district} district. "
                "Showing nearest available organisations across other Tamil Nadu districts."
            )
        else:
            results = []
    else:
        results = scored

    # Sort: highest match score, then closest distance
    results.sort(
        key=lambda x: (
            -(x["match_score"] or 0),
            x["distance_km"] if x["distance_km"] is not None else 99999,
        )
    )

    return {
        "total_found": len(results),
        "requested_radius_km": radius_km,
        "effective_radius_km": effective_radius,
        "radius_expanded": expanded,
        "expansion_message": expansion_message,
        "emergency_mode": emergency,
        "score_weights": {
            "geographic_suitability": 25,
            "food_category_acceptance": 25,
            "capacity_compatibility": 20,
            "collection_availability": 15,
            "dietary_compatibility": 10,
            "verified_completeness": 5,
        },
        "disclaimer": (
            "Match score is a compatibility ranking, not a probability of acceptance. "
            "Always confirm current acceptance and collection availability directly before dispatching food."
        ),
        "results": results[:limit],
    }
