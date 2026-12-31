from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import UPLOAD_DIR, settings
from app.core.security import get_current_user, get_optional_user
from app.database.seed import recalculate_district_coverage
from app.database.session import get_db
from app.directory.dedup import find_potential_duplicates
from app.directory.matching_engine import _serialize_org, find_matching_organisations
from app.geospatial.tn_districts import resolve_district
from app.models.all_models import (
    OrganisationContact,
    OrganisationDocument,
    OrganisationFoodPreference,
    OrganisationProfile,
    OrganisationSource,
    OrganisationVerificationLog,
    User,
    UserReport,
)
from app.notifications.service import notify_user
from app.schemas import (
    OrganisationRegisterRequest,
    OrganisationUpdateRequest,
    OrgMatchRequest,
    UserReportCreateRequest,
)
from app.services.audit import log_audit

router = APIRouter(prefix="/api/organisations", tags=["Organisations Directory & Matching"])

ORG_CATEGORIES = [
    "Orphanage",
    "Children's Home",
    "Old-Age Home",
    "Charitable Trust",
    "Registered NGO",
    "Food Bank",
    "Community Kitchen",
    "Homeless Shelter",
    "Destitute Home",
    "Disability Support Home",
    "Community Welfare Organisation",
    "Other",
]


@router.get("/categories")
def list_categories():
    return {"categories": ORG_CATEGORIES}


@router.get("")
def list_organisations(
    district: Optional[str] = None,
    category: Optional[str] = None,
    verification_status: Optional[str] = None,
    accepts_cooked: Optional[bool] = None,
    q: Optional[str] = None,
    has_coords: Optional[bool] = None,
    limit: int = Query(default=100, le=300),
    db: Session = Depends(get_db),
):
    query = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
        )
        .filter(OrganisationProfile.verification_status != "Rejected")
    )

    if district and district != "All":
        resolved = resolve_district(district)
        target_dist = resolved["name"] if resolved else district
        query = query.filter(OrganisationProfile.district.ilike(target_dist))
    if category and category != "All":
        query = query.filter(OrganisationProfile.category == category)
    if verification_status and verification_status != "All":
        query = query.filter(OrganisationProfile.verification_status == verification_status)
    if has_coords is True:
        query = query.filter(
            OrganisationProfile.latitude.isnot(None),
            OrganisationProfile.longitude.isnot(None),
        )

    orgs = query.order_by(OrganisationProfile.name.asc()).all()

    if accepts_cooked is True:
        orgs = [o for o in orgs if o.food_preferences and o.food_preferences.accepts_cooked_food is True]

    if q and q.strip():
        ql = q.strip().lower()
        qt = q.strip()
        resolved = resolve_district(qt)
        target_dist_name = resolved["name"].lower() if resolved else None
        filtered = []
        for o in orgs:
            hay = " ".join(
                filter(
                    None,
                    [o.name, o.name_ta, o.category, o.full_address, o.district, o.taluk, o.city, o.pin_code, o.source_label],
                )
            ).lower()
            if ql in hay or (o.name_ta and qt in o.name_ta) or (target_dist_name and o.district.lower() == target_dist_name):
                filtered.append(o)
        orgs = filtered

    results = [_serialize_org(o) for o in orgs[:limit]]
    return {
        "total": len(orgs),
        "returned": len(results),
        "organisations": results,
    }


@router.post("/match")
def match_organisations(payload: OrgMatchRequest, db: Session = Depends(get_db)):
    dist_name = payload.district
    if dist_name and dist_name != "All":
        res = resolve_district(dist_name)
        if res:
            dist_name = res["name"]

    return find_matching_organisations(
        db,
        latitude=payload.latitude,
        longitude=payload.longitude,
        district=dist_name if dist_name != "All" else None,
        radius_km=payload.radius_km,
        search_all_tn=payload.search_all_tn,
        auto_expand=payload.auto_expand,
        food_category=payload.food_category,
        quantity_kg=payload.quantity_kg,
        dietary_type=payload.dietary_type,
        org_category=payload.org_category,
        verification_status=payload.verification_status,
        query=payload.query,
        emergency=payload.emergency,
        limit=payload.limit,
    )


@router.get("/my/owned")
def get_my_organisations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orgs = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
        )
        .filter(OrganisationProfile.owner_user_id == current_user.id)
        .all()
    )
    return {"organisations": [_serialize_org(o) for o in orgs]}


@router.get("/{org_id}")
def get_organisation(org_id: int, db: Session = Depends(get_db)):
    org = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
            joinedload(OrganisationProfile.verification_logs),
        )
        .filter(OrganisationProfile.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found.")
    data = _serialize_org(org)
    data["verification_logs"] = [
        {
            "previous_status": log.previous_status,
            "new_status": log.new_status,
            "reason": log.reason,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in sorted(org.verification_logs, key=lambda x: x.created_at or datetime.min, reverse=True)[:10]
    ]
    return data


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_organisation(
    payload: OrganisationRegisterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resolved = resolve_district(payload.district)
    if not resolved:
        raise HTTPException(
            status_code=400,
            detail="Please select a valid district from Tamil Nadu's 38 districts.",
        )
    district_name = resolved["name"]

    dups = find_potential_duplicates(
        db,
        name=payload.name,
        district=district_name,
        phone=payload.phone_primary,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )

    src = db.query(OrganisationSource).filter_by(source_type="self_registration").first()

    has_coords = payload.latitude is not None and payload.longitude is not None
    org = OrganisationProfile(
        owner_user_id=current_user.id,
        source_id=src.id if src else None,
        name=payload.name.strip(),
        name_ta=payload.name_ta,
        legal_name=payload.legal_name,
        category=payload.category,
        description=payload.description,
        registration_number=payload.registration_number,
        full_address=payload.full_address.strip(),
        district=district_name,
        taluk=payload.taluk,
        city=payload.city,
        pin_code=payload.pin_code,
        latitude=payload.latitude,
        longitude=payload.longitude,
        coordinates_verified=has_coords,
        geocode_note=None if has_coords else "Coordinates unavailable — excluded from precise distance ranking until mapped",
        website=payload.website,
        beneficiaries_count=payload.beneficiaries_count,
        receiving_capacity_kg=payload.receiving_capacity_kg,
        receiving_capacity_meals=payload.receiving_capacity_meals,
        collection_timings=payload.collection_timings,
        pickup_preference=payload.pickup_preference,
        availability_status="available" if payload.collection_timings else "unconfirmed",
        verification_status="Pending Verification",
        data_confidence="medium",
        source_label="Organisation Self-Registration",
        is_duplicate_flagged=bool(dups),
        duplicate_of_id=dups[0]["id"] if dups else None,
    )
    db.add(org)
    db.flush()

    db.add(
        OrganisationContact(
            organisation_id=org.id,
            contact_person=payload.contact_person,
            designation=payload.designation,
            phone_primary=payload.phone_primary,
            phone_alt=payload.phone_alt,
            email=payload.email,
            whatsapp_number=payload.whatsapp_number,
            whatsapp_verified=False,  # Admin/org confirmation required
            is_publicly_listed=True,
            is_phone_confirmed=False,
        )
    )
    db.add(
        OrganisationFoodPreference(
            organisation_id=org.id,
            acceptance_confirmed=any(
                x is True
                for x in [
                    payload.accepts_cooked_food,
                    payload.accepts_packaged_food,
                    payload.accepts_dry_groceries,
                ]
            ),
            accepts_cooked_food=payload.accepts_cooked_food,
            accepts_packaged_food=payload.accepts_packaged_food,
            accepts_dry_groceries=payload.accepts_dry_groceries,
            accepts_bakery=payload.accepts_bakery,
            accepts_fruits_vegetables=payload.accepts_fruits_vegetables,
            accepted_categories=payload.accepted_categories,
            dietary_preferences=payload.dietary_preferences,
            max_quantity_kg=payload.receiving_capacity_kg,
            special_notes=payload.special_notes,
        )
    )
    db.add(
        OrganisationVerificationLog(
            organisation_id=org.id,
            actor_user_id=current_user.id,
            previous_status=None,
            new_status="Pending Verification",
            reason="Submitted via Organisation Registration Portal"
            + (" (potential duplicate flagged for admin review)" if dups else ""),
        )
    )

    # Notify admins
    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        notify_user(
            db,
            user_id=admin.id,
            title="New Organisation Registration",
            message=f"{org.name} ({district_name}) submitted for verification."
            + (" Possible duplicate detected." if dups else ""),
            notification_type="verification",
            link="/admin",
        )

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action="ORG_REGISTERED",
        entity_type="organisation",
        entity_id=org.id,
        details={"name": org.name, "district": district_name, "duplicates_found": len(dups)},
    )
    db.commit()
    recalculate_district_coverage(db)

    return {
        "organisation": _serialize_org(org),
        "potential_duplicates": dups,
        "message": (
            "Organisation registered and awaiting administrator verification."
            + (f" Note: {len(dups)} potential duplicate listing(s) flagged for review." if dups else "")
        ),
    }


@router.put("/{org_id}")
def update_organisation(
    org_id: int,
    payload: OrganisationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
        )
        .filter(OrganisationProfile.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found.")
    if current_user.role != "admin" and org.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the organisation owner or an administrator can edit this profile.")

    for field in [
        "description",
        "full_address",
        "collection_timings",
        "pickup_preference",
        "availability_status",
        "receiving_capacity_kg",
        "receiving_capacity_meals",
        "beneficiaries_count",
        "website",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(org, field, val)

    contact = org.contacts[0] if org.contacts else None
    if not contact:
        contact = OrganisationContact(organisation_id=org.id)
        db.add(contact)
    for field in ["phone_primary", "phone_alt", "email"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(contact, field, val)

    pref = org.food_preferences
    if not pref:
        pref = OrganisationFoodPreference(organisation_id=org.id)
        db.add(pref)
    for field in [
        "acceptance_confirmed",
        "accepts_cooked_food",
        "accepts_packaged_food",
        "accepts_dry_groceries",
        "accepts_bakery",
        "accepts_fruits_vegetables",
        "accepted_categories",
        "dietary_preferences",
        "special_notes",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(pref, field, val)

    db.commit()
    recalculate_district_coverage(db)
    db.refresh(org)
    return _serialize_org(org)


@router.post("/{org_id}/documents")
async def upload_verification_document(
    org_id: int,
    doc_type: str = Form("registration_cert"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(OrganisationProfile).filter(OrganisationProfile.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found.")
    if current_user.role != "admin" and org.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorised to upload documents for this organisation.")
    if file.content_type not in settings.ALLOWED_DOC_TYPES:
        raise HTTPException(status_code=400, detail="Allowed document types: PDF, JPEG, PNG.")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    ext = Path(file.filename or "doc.pdf").suffix.lower() or ".pdf"
    safe_name = f"org_{org_id}_{uuid.uuid4().hex[:10]}{ext}"
    dest = UPLOAD_DIR / "documents" / safe_name
    dest.write_bytes(content)

    doc = OrganisationDocument(
        organisation_id=org_id,
        doc_type=doc_type,
        file_name=file.filename or safe_name,
        file_path=str(dest),
        uploaded_by_user_id=current_user.id,
    )
    db.add(doc)
    db.commit()
    return {"id": doc.id, "doc_type": doc.doc_type, "file_name": doc.file_name, "uploaded_at": doc.uploaded_at.isoformat()}


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def submit_user_report(
    payload: UserReportCreateRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Allow anyone to suggest a missing organisation, flag incorrect data, or report an issue."""
    allowed = {"missing_organisation", "complaint", "suspicious_listing", "data_correction"}
    if payload.report_type not in allowed:
        raise HTTPException(status_code=400, detail=f"report_type must be one of {sorted(allowed)}")

    report = UserReport(
        reporter_user_id=current_user.id if current_user else None,
        report_type=payload.report_type,
        target_organisation_id=payload.target_organisation_id,
        target_listing_id=payload.target_listing_id,
        district=payload.district,
        subject=payload.subject.strip(),
        details=payload.details.strip(),
        suggested_payload=payload.suggested_payload,
        status="Open",
    )
    db.add(report)
    db.commit()
    return {"id": report.id, "status": report.status, "message": "Thank you. Your submission has been queued for administrator review."}
