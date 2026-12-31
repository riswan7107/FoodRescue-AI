from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.ai.safety_rules import run_safety_screening
from app.core.config import UPLOAD_DIR, settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.geospatial.tn_districts import resolve_district
from app.models.all_models import (
    FoodImage,
    FoodListing,
    FoodOffer,
    FoodQualityAssessment,
    FoodSafetyReview,
    PickupAssignment,
    User,
)
from app.notifications.service import notify_user
from app.schemas import FoodListingCreateRequest, HumanSafetyReviewRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/api/listings", tags=["Food Listings & Safety Screening"])

UNIT_TO_KG = {
    "kg": 1.0,
    "kilograms": 1.0,
    "litres": 1.0,
    "meal boxes": 0.4,
    "portions": 0.35,
}


def _serialize_listing(listing: FoodListing, include_donor_public: bool = True) -> dict:
    latest_assessment = (
        sorted(listing.assessments, key=lambda x: x.assessed_at or datetime.min, reverse=True)[0]
        if listing.assessments
        else None
    )
    latest_review = (
        sorted(listing.safety_reviews, key=lambda x: x.reviewed_at or datetime.min, reverse=True)[0]
        if listing.safety_reviews
        else None
    )
    active_offer = None
    if listing.offers:
        accepted = [o for o in listing.offers if o.status == "Accepted"]
        pool = accepted if accepted else sorted(listing.offers, key=lambda x: x.created_at or datetime.min, reverse=True)
        active_offer = pool[0] if pool else None

    pickup_summary = None
    if listing.pickup_assignments:
        pa = sorted(listing.pickup_assignments, key=lambda x: x.created_at or datetime.min, reverse=True)[0]
        conf = pa.confirmation
        pickup_summary = {
            "status": pa.status,
            "scheduled_time": pa.scheduled_time.isoformat() if pa.scheduled_time else None,
            "confirmed_at": conf.confirmed_at.isoformat() if (conf and conf.confirmed_at) else None,
            "photo_url": conf.photo_url if conf else None,
            "recipient_remarks": conf.recipient_remarks if conf else None,
            "quantity_received_kg": conf.quantity_received_kg if conf else None,
            "meals_served_estimate": conf.meals_served_estimate if conf else None,
        }

    donor = listing.donor
    donor_prof = donor.donor_profile if donor else None

    return {
        "id": listing.id,
        "donor_id": listing.donor_id,
        "donor_name": (donor.full_name if (include_donor_public and donor) else None),
        "donor_business_name": (donor_prof.business_name if (include_donor_public and donor_prof) else None),
        "donor_type": (donor_prof.donor_type if (include_donor_public and donor_prof) else None),
        "title": listing.title,
        "category": listing.category,
        "description": listing.description,
        "quantity": listing.quantity,
        "quantity_unit": listing.quantity_unit,
        "estimated_kg": listing.estimated_kg,
        "servings_estimate": listing.servings_estimate,
        "dietary_type": listing.dietary_type,
        "prepared_at": listing.prepared_at.isoformat() if listing.prepared_at else None,
        "expiry_or_use_by": listing.expiry_or_use_by.isoformat() if listing.expiry_or_use_by else None,
        "storage_method": listing.storage_method,
        "storage_temp_c": listing.storage_temp_c,
        "packaging_type": listing.packaging_type,
        "allergens": listing.allergens,
        "handling_info": listing.handling_info,
        "pickup_address": listing.pickup_address,
        "district": listing.district,
        "taluk": listing.taluk,
        "pin_code": listing.pin_code,
        "latitude": listing.latitude,
        "longitude": listing.longitude,
        "available_from": listing.available_from.isoformat() if listing.available_from else None,
        "collection_deadline": listing.collection_deadline.isoformat() if listing.collection_deadline else None,
        "donor_contact_name": listing.donor_contact_name,
        "donor_contact_phone": listing.donor_contact_phone,
        "special_instructions": listing.special_instructions,
        "is_emergency": listing.is_emergency,
        "status": listing.status,
        "created_at": listing.created_at.isoformat() if listing.created_at else None,
        "images": [
            {"id": img.id, "file_name": img.file_name, "file_url": img.file_url}
            for img in listing.images
        ],
        "matched_organisation": {
            "id": active_offer.organisation.id,
            "name": active_offer.organisation.name,
            "district": active_offer.organisation.district,
            "category": active_offer.organisation.category,
            "verification_status": active_offer.organisation.verification_status,
            "offer_status": active_offer.status,
            "distance_km": active_offer.distance_km,
            "match_score": active_offer.match_score,
        }
        if (active_offer and active_offer.organisation)
        else None,
        "pickup_summary": pickup_summary,
        "latest_assessment": {
            "id": latest_assessment.id,
            "status": latest_assessment.status,
            "risk_level": latest_assessment.risk_level,
            "hours_since_preparation": latest_assessment.hours_since_preparation,
            "reasons": latest_assessment.reasons,
            "missing_information": latest_assessment.missing_information,
            "potential_risks": latest_assessment.potential_risks,
            "recommended_action": latest_assessment.recommended_action,
            "image_analysis_summary": latest_assessment.image_analysis_summary,
            "rule_checks": latest_assessment.rule_checks,
            "confidence_note": latest_assessment.confidence_note,
            "requires_human_review": latest_assessment.requires_human_review,
            "assessed_at": latest_assessment.assessed_at.isoformat() if latest_assessment.assessed_at else None,
        }
        if latest_assessment
        else None,
        "latest_safety_review": {
            "id": latest_review.id,
            "decision": latest_review.decision,
            "checklist": latest_review.checklist,
            "notes": latest_review.notes,
            "reviewed_at": latest_review.reviewed_at.isoformat() if latest_review.reviewed_at else None,
        }
        if latest_review
        else None,
        "offers_count": len(listing.offers),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_listing(
    payload: FoodListingCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resolved = resolve_district(payload.district)
    if not resolved:
        raise HTTPException(status_code=400, detail="Please select a valid Tamil Nadu district.")

    est_kg = payload.estimated_kg
    if est_kg is None:
        factor = UNIT_TO_KG.get(payload.quantity_unit.lower(), 1.0)
        est_kg = round(payload.quantity * factor, 2)

    listing = FoodListing(
        donor_id=current_user.id,
        title=payload.title.strip(),
        category=payload.category,
        description=payload.description.strip(),
        quantity=payload.quantity,
        quantity_unit=payload.quantity_unit,
        estimated_kg=est_kg,
        servings_estimate=payload.servings_estimate or int(round(est_kg * 3)),
        dietary_type=payload.dietary_type,
        prepared_at=payload.prepared_at,
        expiry_or_use_by=payload.expiry_or_use_by,
        storage_method=payload.storage_method,
        storage_temp_c=payload.storage_temp_c,
        packaging_type=payload.packaging_type,
        allergens=payload.allergens,
        handling_info=payload.handling_info,
        pickup_address=payload.pickup_address.strip(),
        district=resolved["name"],
        taluk=payload.taluk,
        pin_code=payload.pin_code,
        latitude=payload.latitude if payload.latitude is not None else resolved["hq_lat"],
        longitude=payload.longitude if payload.longitude is not None else resolved["hq_lng"],
        available_from=payload.available_from or datetime.now(timezone.utc),
        collection_deadline=payload.collection_deadline,
        donor_contact_name=payload.donor_contact_name or current_user.full_name,
        donor_contact_phone=payload.donor_contact_phone or current_user.phone,
        special_instructions=payload.special_instructions,
        is_emergency=payload.is_emergency,
        status="Draft" if payload.save_as_draft else "AI Screening",
    )
    db.add(listing)
    db.flush()

    if not payload.save_as_draft:
        result = run_safety_screening(
            category=listing.category,
            description=listing.description,
            prepared_at=listing.prepared_at,
            expiry_or_use_by=listing.expiry_or_use_by,
            storage_method=listing.storage_method,
            storage_temp_c=listing.storage_temp_c,
            packaging_type=listing.packaging_type,
            handling_info=listing.handling_info,
            image_path=None,
        )
        assessment = FoodQualityAssessment(
            listing_id=listing.id,
            assessed_by_user_id=current_user.id,
            status=result["status"],
            risk_level=result["risk_level"],
            hours_since_preparation=result["hours_since_preparation"],
            reasons=result["reasons"],
            missing_information=result["missing_information"],
            potential_risks=result["potential_risks"],
            recommended_action=result["recommended_action"],
            image_analysis_summary=result["image_analysis_summary"],
            rule_checks=result["rule_checks"],
            confidence_note=result["confidence_note"],
            requires_human_review=True,
        )
        db.add(assessment)

        if result["status"] == "Expired / Outside Permitted Time Limits":
            listing.status = "Expired"
        elif result["status"] == "High Concern – Do Not Redistribute":
            listing.status = "Pending Human Review"
        else:
            listing.status = "Pending Human Review"

        log_audit(
            db,
            actor_user_id=current_user.id,
            actor_email=current_user.email,
            action="LISTING_SUBMITTED",
            entity_type="food_listing",
            entity_id=listing.id,
            details={"status": listing.status, "assessment": result["status"], "district": listing.district},
        )
    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


@router.get("/my")
def get_my_listings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(FoodListing)
        .options(
            joinedload(FoodListing.images),
            joinedload(FoodListing.assessments),
            joinedload(FoodListing.safety_reviews),
            joinedload(FoodListing.offers),
        )
        .filter(FoodListing.donor_id == current_user.id)
        .order_by(FoodListing.created_at.desc())
        .all()
    )
    return {"listings": [_serialize_listing(l) for l in items]}


@router.get("")
def list_public_listings(
    district: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=100),
    db: Session = Depends(get_db),
):
    q = (
        db.query(FoodListing)
        .options(
            joinedload(FoodListing.donor).joinedload(User.donor_profile),
            joinedload(FoodListing.images),
            joinedload(FoodListing.assessments),
            joinedload(FoodListing.safety_reviews),
            joinedload(FoodListing.offers).joinedload(FoodOffer.organisation),
            joinedload(FoodListing.pickup_assignments).joinedload(PickupAssignment.confirmation),
        )
        .filter(FoodListing.status != "Draft")
    )
    if district and district != "All":
        q = q.filter(FoodListing.district.ilike(district))
    if status_filter and status_filter != "All":
        q = q.filter(FoodListing.status == status_filter)
    items = q.order_by(FoodListing.created_at.desc()).limit(limit).all()
    return {"listings": [_serialize_listing(l) for l in items]}


@router.get("/donors")
def list_public_donors(db: Session = Depends(get_db)):
    """Return participating donor accounts with completed/active donation counts (no personal emails/passwords)."""
    donors = (
        db.query(User)
        .options(joinedload(User.donor_profile), joinedload(User.food_listings))
        .filter(User.role == "donor", User.is_active == True)
        .order_by(User.created_at.desc())
        .all()
    )
    result = []
    for u in donors:
        pub_listings = [l for l in u.food_listings if l.status != "Draft"]
        completed = [l for l in pub_listings if l.status == "Completed"]
        total_kg = round(sum(l.estimated_kg or 0.0 for l in pub_listings), 1)
        rescued_kg = round(sum(l.estimated_kg or 0.0 for l in completed), 1)
        prof = u.donor_profile
        result.append(
            {
                "id": u.id,
                "full_name": u.full_name,
                "business_name": prof.business_name if prof else None,
                "donor_type": prof.donor_type if prof else "Individual",
                "district": (prof.district if (prof and prof.district) else u.district) or "Tamil Nadu",
                "city": prof.city if prof else None,
                "total_reports": len(pub_listings),
                "completed_reports": len(completed),
                "total_kg_offered": total_kg,
                "rescued_kg_confirmed": rescued_kg,
                "is_verified": u.is_verified,
            }
        )
    return {"total": len(result), "donors": result}


@router.get("/public/{listing_id}")
def get_public_listing_detail(listing_id: int, db: Session = Depends(get_db)):
    listing = (
        db.query(FoodListing)
        .options(
            joinedload(FoodListing.donor).joinedload(User.donor_profile),
            joinedload(FoodListing.images),
            joinedload(FoodListing.assessments),
            joinedload(FoodListing.safety_reviews),
            joinedload(FoodListing.offers).joinedload(FoodOffer.organisation),
            joinedload(FoodListing.pickup_assignments).joinedload(PickupAssignment.confirmation),
        )
        .filter(FoodListing.id == listing_id, FoodListing.status != "Draft")
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Donation report not found.")
    return _serialize_listing(listing)


@router.get("/{listing_id}")
def get_listing(
    listing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(FoodListing)
        .options(
            joinedload(FoodListing.donor).joinedload(User.donor_profile),
            joinedload(FoodListing.images),
            joinedload(FoodListing.assessments),
            joinedload(FoodListing.safety_reviews),
            joinedload(FoodListing.offers).joinedload(FoodOffer.organisation),
            joinedload(FoodListing.pickup_assignments).joinedload(PickupAssignment.confirmation),
        )
        .filter(FoodListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    return _serialize_listing(listing)


@router.post("/{listing_id}/image")
async def upload_listing_image(
    listing_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(FoodListing).filter(FoodListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    if listing.donor_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the donor or an admin can upload images.")
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WebP images are permitted.")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    ext = Path(file.filename or "food.jpg").suffix.lower() or ".jpg"
    safe_name = f"food_{listing_id}_{uuid.uuid4().hex[:10]}{ext}"
    dest = UPLOAD_DIR / "food_images" / safe_name
    dest.write_bytes(content)

    img = FoodImage(
        listing_id=listing_id,
        file_name=file.filename or safe_name,
        file_url=f"/uploads/food_images/{safe_name}",
        file_path=str(dest),
        mime_type=file.content_type,
        size_bytes=len(content),
    )
    db.add(img)
    db.commit()

    # Re-run AI safety screening with the newly uploaded photograph
    result = run_safety_screening(
        category=listing.category,
        description=listing.description,
        prepared_at=listing.prepared_at,
        expiry_or_use_by=listing.expiry_or_use_by,
        storage_method=listing.storage_method,
        storage_temp_c=listing.storage_temp_c,
        packaging_type=listing.packaging_type,
        handling_info=listing.handling_info,
        image_path=str(dest),
    )
    assessment = FoodQualityAssessment(
        listing_id=listing.id,
        assessed_by_user_id=current_user.id,
        status=result["status"],
        risk_level=result["risk_level"],
        hours_since_preparation=result["hours_since_preparation"],
        reasons=result["reasons"],
        missing_information=result["missing_information"],
        potential_risks=result["potential_risks"],
        recommended_action=result["recommended_action"],
        image_analysis_summary=result["image_analysis_summary"],
        rule_checks=result["rule_checks"],
        confidence_note=result["confidence_note"],
        requires_human_review=True,
    )
    db.add(assessment)
    if listing.status == "Draft":
        pass
    elif result["status"] == "Expired / Outside Permitted Time Limits":
        listing.status = "Expired"
    else:
        listing.status = "Pending Human Review"
    db.commit()
    db.refresh(listing)
    return {
        "image": {"id": img.id, "file_url": img.file_url, "file_name": img.file_name},
        "assessment": result,
    }


@router.post("/{listing_id}/screen")
def rerun_screening(
    listing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(FoodListing)
        .options(joinedload(FoodListing.images))
        .filter(FoodListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    img_path = listing.images[-1].file_path if listing.images else None
    result = run_safety_screening(
        category=listing.category,
        description=listing.description,
        prepared_at=listing.prepared_at,
        expiry_or_use_by=listing.expiry_or_use_by,
        storage_method=listing.storage_method,
        storage_temp_c=listing.storage_temp_c,
        packaging_type=listing.packaging_type,
        handling_info=listing.handling_info,
        image_path=img_path,
    )
    assessment = FoodQualityAssessment(
        listing_id=listing.id,
        assessed_by_user_id=current_user.id,
        status=result["status"],
        risk_level=result["risk_level"],
        hours_since_preparation=result["hours_since_preparation"],
        reasons=result["reasons"],
        missing_information=result["missing_information"],
        potential_risks=result["potential_risks"],
        recommended_action=result["recommended_action"],
        image_analysis_summary=result["image_analysis_summary"],
        rule_checks=result["rule_checks"],
        confidence_note=result["confidence_note"],
        requires_human_review=True,
    )
    db.add(assessment)
    if result["status"] == "Expired / Outside Permitted Time Limits":
        listing.status = "Expired"
    else:
        listing.status = "Pending Human Review"
    db.commit()
    return result


@router.post("/{listing_id}/safety-review")
def submit_human_safety_review(
    listing_id: int,
    payload: HumanSafetyReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(FoodListing)
        .options(joinedload(FoodListing.assessments))
        .filter(FoodListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    if current_user.id != listing.donor_id and current_user.role not in ("admin", "organisation"):
        raise HTTPException(status_code=403, detail="Not authorised to review this listing.")
    if payload.decision not in ("approved_for_matching", "rejected", "needs_info"):
        raise HTTPException(status_code=400, detail="Invalid review decision.")

    latest = (
        sorted(listing.assessments, key=lambda x: x.assessed_at or datetime.min, reverse=True)[0]
        if listing.assessments
        else None
    )
    # Enforce hard safety rule: Expired or High Concern food CANNOT be approved by donor self-review
    if payload.decision == "approved_for_matching" and latest:
        if latest.status == "Expired / Outside Permitted Time Limits":
            raise HTTPException(
                status_code=400,
                detail="Expired food cannot be approved for redistribution under configured FSSAI-aligned safety rules.",
            )
        if latest.status == "High Concern – Do Not Redistribute" and current_user.role != "admin":
            raise HTTPException(
                status_code=400,
                detail="High-concern food cannot be self-approved. It requires an administrator food-safety inspection.",
            )

    review = FoodSafetyReview(
        listing_id=listing.id,
        assessment_id=latest.id if latest else None,
        reviewer_id=current_user.id,
        decision=payload.decision,
        checklist=payload.checklist,
        notes=payload.notes,
    )
    db.add(review)

    if payload.decision == "approved_for_matching":
        listing.status = "Ready for Organisation Matching"
    elif payload.decision == "rejected":
        listing.status = "Rejected"
    else:
        listing.status = "Pending Human Review"

    notify_user(
        db,
        user_id=listing.donor_id,
        title="Food Safety Review Updated",
        message=f"Listing '{listing.title}' status is now '{listing.status}'.",
        notification_type="safety_review",
        link="/my-donations",
    )
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action="SAFETY_REVIEW",
        entity_type="food_listing",
        entity_id=listing.id,
        details={"decision": payload.decision, "new_status": listing.status},
    )
    db.commit()
    return {"listing_id": listing.id, "status": listing.status, "decision": payload.decision}


@router.post("/{listing_id}/cancel")
def cancel_listing(
    listing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(FoodListing).filter(FoodListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    if listing.donor_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the donor or admin can cancel this listing.")
    if listing.status in ("Collected", "Delivered", "Completed"):
        raise HTTPException(status_code=400, detail="Cannot cancel a donation that has already been collected.")
    listing.status = "Cancelled"
    for offer in listing.offers:
        if offer.status == "Offer Sent":
            offer.status = "Cancelled"
    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action="LISTING_CANCELLED",
        entity_type="food_listing",
        entity_id=listing.id,
    )
    db.commit()
    return {"id": listing.id, "status": listing.status}
