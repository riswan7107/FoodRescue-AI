from datetime import datetime, timezone
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.core.config import UPLOAD_DIR, settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.all_models import (
    CollectionConfirmation,
    OrganisationProfile,
    PickupAssignment,
    User,
    Volunteer,
)
from app.notifications.service import notify_user
from app.schemas import PickupStatusUpdateRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/api/pickups", tags=["Pickups & Volunteer Deliveries"])


def _serialize_assignment(a: PickupAssignment, db: Session, include_code: bool = True) -> dict:
    org = db.query(OrganisationProfile).filter(OrganisationProfile.id == a.organisation_id).first()
    conf = a.confirmation
    return {
        "id": a.id,
        "listing_id": a.listing_id,
        "offer_id": a.offer_id,
        "volunteer_id": a.volunteer_id,
        "organisation_id": a.organisation_id,
        "status": a.status,
        "scheduled_time": a.scheduled_time.isoformat() if a.scheduled_time else None,
        "confirmation_code": a.confirmation_code if include_code else None,
        "notes": a.notes,
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
        "listing": {
            "id": a.listing.id,
            "title": a.listing.title,
            "category": a.listing.category,
            "quantity": a.listing.quantity,
            "quantity_unit": a.listing.quantity_unit,
            "estimated_kg": a.listing.estimated_kg,
            "servings_estimate": a.listing.servings_estimate,
            "pickup_address": a.listing.pickup_address,
            "district": a.listing.district,
            "latitude": a.listing.latitude,
            "longitude": a.listing.longitude,
            "is_emergency": a.listing.is_emergency,
        }
        if a.listing
        else None,
        "organisation": {
            "id": org.id,
            "name": org.name,
            "full_address": org.full_address or "Not publicly available",
            "district": org.district,
            "latitude": org.latitude,
            "longitude": org.longitude,
        }
        if org
        else None,
        "confirmation": {
            "confirmed_at": conf.confirmed_at.isoformat() if conf.confirmed_at else None,
            "recipient_remarks": conf.recipient_remarks,
            "quantity_received_kg": conf.quantity_received_kg,
            "meals_served_estimate": conf.meals_served_estimate,
            "photo_url": conf.photo_url,
        }
        if conf
        else None,
    }


@router.get("")
def list_pickups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PickupAssignment).options(
        joinedload(PickupAssignment.listing),
        joinedload(PickupAssignment.confirmation),
    )
    items = q.order_by(PickupAssignment.created_at.desc()).all()

    filtered = []
    for a in items:
        if current_user.role == "admin":
            filtered.append(_serialize_assignment(a, db, include_code=True))
        elif current_user.role == "donor" and a.listing and a.listing.donor_id == current_user.id:
            filtered.append(_serialize_assignment(a, db, include_code=True))
        elif current_user.role == "organisation":
            org = db.query(OrganisationProfile).filter(OrganisationProfile.id == a.organisation_id).first()
            if org and org.owner_user_id == current_user.id:
                filtered.append(_serialize_assignment(a, db, include_code=True))
        elif current_user.role == "volunteer":
            vol = current_user.volunteer_profile
            is_mine = vol and a.volunteer_id == vol.id
            is_open = a.volunteer_id is None and a.status == "Pickup Scheduled"
            if is_mine or is_open:
                filtered.append(_serialize_assignment(a, db, include_code=is_mine))

    return {"pickups": filtered}


@router.post("/{assignment_id}/claim")
def claim_pickup(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in ("volunteer", "admin"):
        raise HTTPException(status_code=403, detail="Only registered volunteers can claim pickups.")
    vol = current_user.volunteer_profile
    if not vol:
        vol = Volunteer(user_id=current_user.id, district=current_user.district, is_available=True)
        db.add(vol)
        db.flush()

    a = db.query(PickupAssignment).options(joinedload(PickupAssignment.listing)).filter_by(id=assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Pickup assignment not found.")
    if a.volunteer_id is not None:
        raise HTTPException(status_code=409, detail="This pickup task has already been claimed.")

    a.volunteer_id = vol.id
    notify_user(
        db,
        user_id=a.listing.donor_id,
        title="Volunteer Assigned for Pickup",
        message=f"Volunteer {current_user.full_name} accepted pickup for '{a.listing.title}'.",
        notification_type="pickup",
        link="/my-donations",
    )
    db.commit()
    return _serialize_assignment(a, db, include_code=False)


@router.post("/{assignment_id}/status")
def update_pickup_status(
    assignment_id: int,
    payload: PickupStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed = {"En Route", "Collected", "Delivered", "Completed", "Cancelled"}
    if payload.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(allowed)}")

    a = db.query(PickupAssignment).options(joinedload(PickupAssignment.listing), joinedload(PickupAssignment.confirmation)).filter_by(id=assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Pickup assignment not found.")

    org = db.query(OrganisationProfile).filter_by(id=a.organisation_id).first()
    vol = current_user.volunteer_profile
    authorised = (
        current_user.role == "admin"
        or (a.listing and a.listing.donor_id == current_user.id)
        or (org and org.owner_user_id == current_user.id)
        or (vol and a.volunteer_id == vol.id)
    )
    if not authorised:
        raise HTTPException(status_code=403, detail="Not authorised to update this pickup.")

    if payload.status == "Completed":
        if payload.confirmation_code and a.confirmation_code and payload.confirmation_code.strip().upper() != a.confirmation_code.upper():
            raise HTTPException(status_code=400, detail="Invalid confirmation code.")
        if not a.confirmation:
            conf = CollectionConfirmation(
                assignment_id=a.id,
                confirmed_by_user_id=current_user.id,
                confirmation_code_used=payload.confirmation_code or a.confirmation_code,
                recipient_remarks=payload.recipient_remarks,
                quantity_received_kg=payload.quantity_received_kg or (a.listing.estimated_kg if a.listing else None),
                meals_served_estimate=payload.meals_served_estimate or (a.listing.servings_estimate if a.listing else None),
                confirmed_at=datetime.now(timezone.utc),
            )
            db.add(conf)
        if a.volunteer_id:
            v_obj = db.query(Volunteer).filter_by(id=a.volunteer_id).first()
            if v_obj:
                v_obj.completed_deliveries = (v_obj.completed_deliveries or 0) + 1

    a.status = payload.status
    if a.listing and payload.status in ("Collected", "Delivered", "Completed", "Cancelled"):
        a.listing.status = payload.status

    if a.listing:
        notify_user(
            db,
            user_id=a.listing.donor_id,
            title=f"Donation Status: {payload.status}",
            message=f"'{a.listing.title}' has been marked as {payload.status}.",
            notification_type="pickup_update",
            link="/my-donations",
        )

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action="PICKUP_STATUS_UPDATED",
        entity_type="pickup_assignment",
        entity_id=a.id,
        details={"new_status": payload.status},
    )
    db.commit()
    db.refresh(a)
    return _serialize_assignment(a, db, include_code=True)


@router.post("/{assignment_id}/confirm-photo")
async def upload_confirmation_photo(
    assignment_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = db.query(PickupAssignment).options(joinedload(PickupAssignment.confirmation)).filter_by(id=assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Pickup assignment not found.")
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WebP images are permitted.")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    ext = Path(file.filename or "confirm.jpg").suffix.lower() or ".jpg"
    safe_name = f"confirm_{assignment_id}_{uuid.uuid4().hex[:8]}{ext}"
    dest = UPLOAD_DIR / "confirmations" / safe_name
    dest.write_bytes(content)

    url = f"/uploads/confirmations/{safe_name}"
    if a.confirmation:
        a.confirmation.photo_url = url
    else:
        db.add(
            CollectionConfirmation(
                assignment_id=a.id,
                confirmed_by_user_id=current_user.id,
                photo_url=url,
            )
        )
    db.commit()
    return {"photo_url": url}
