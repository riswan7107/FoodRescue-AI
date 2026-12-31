from datetime import datetime, timezone
import random
import string
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.all_models import (
    FoodListing,
    FoodOffer,
    OrganisationProfile,
    PickupAssignment,
    User,
)
from app.notifications.service import notify_user
from app.schemas import CreateOfferRequest, RespondOfferRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/api/offers", tags=["Food Offers & Acceptance"])


def _gen_code() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def _serialize_offer(o: FoodOffer) -> dict:
    return {
        "id": o.id,
        "listing_id": o.listing_id,
        "organisation_id": o.organisation_id,
        "donor_id": o.donor_id,
        "match_score": o.match_score,
        "distance_km": o.distance_km,
        "match_reasons": o.match_reasons or [],
        "message": o.message,
        "status": o.status,
        "response_note": o.response_note,
        "responded_at": o.responded_at.isoformat() if o.responded_at else None,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "listing": {
            "id": o.listing.id,
            "title": o.listing.title,
            "category": o.listing.category,
            "quantity": o.listing.quantity,
            "quantity_unit": o.listing.quantity_unit,
            "estimated_kg": o.listing.estimated_kg,
            "dietary_type": o.listing.dietary_type,
            "district": o.listing.district,
            "pickup_address": o.listing.pickup_address,
            "status": o.listing.status,
            "is_emergency": o.listing.is_emergency,
            "collection_deadline": o.listing.collection_deadline.isoformat() if o.listing.collection_deadline else None,
        }
        if o.listing
        else None,
        "organisation": {
            "id": o.organisation.id,
            "name": o.organisation.name,
            "category": o.organisation.category,
            "district": o.organisation.district,
            "verification_status": o.organisation.verification_status,
        }
        if o.organisation
        else None,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def send_food_offer(
    payload: CreateOfferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(FoodListing)
        .options(joinedload(FoodListing.assessments))
        .filter(FoodListing.id == payload.listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    if listing.donor_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the listing donor can send offers.")
    if listing.status in ("Expired", "Cancelled", "Rejected", "Completed"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot send offers for a listing with status '{listing.status}'.",
        )
    latest_a = (
        sorted(listing.assessments, key=lambda x: x.assessed_at or datetime.min, reverse=True)[0]
        if listing.assessments
        else None
    )
    if latest_a and latest_a.status in (
        "Expired / Outside Permitted Time Limits",
        "High Concern – Do Not Redistribute",
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Safety block: Listing assessed as '{latest_a.status}'. Resolve or discard before offering.",
        )

    org = db.query(OrganisationProfile).filter(OrganisationProfile.id == payload.organisation_id).first()
    if not org or org.verification_status == "Rejected":
        raise HTTPException(status_code=404, detail="Receiving organisation not found.")

    dup = (
        db.query(FoodOffer)
        .filter(
            FoodOffer.listing_id == listing.id,
            FoodOffer.organisation_id == org.id,
            FoodOffer.status.in_(["Offer Sent", "Accepted"]),
        )
        .first()
    )
    if dup:
        raise HTTPException(status_code=409, detail="An active offer has already been sent to this organisation.")

    offer = FoodOffer(
        listing_id=listing.id,
        organisation_id=org.id,
        donor_id=current_user.id,
        match_score=payload.match_score,
        distance_km=payload.distance_km,
        match_reasons=payload.match_reasons,
        message=payload.message,
        status="Offer Sent",
    )
    db.add(offer)
    listing.status = "Offer Sent"

    if org.owner_user_id:
        notify_user(
            db,
            user_id=org.owner_user_id,
            title="New Surplus Food Offer",
            message=f"{current_user.full_name} offered '{listing.title}' ({listing.quantity} {listing.quantity_unit}) from {listing.district}.",
            notification_type="offer",
            link="/organisation-dashboard",
        )

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action="OFFER_SENT",
        entity_type="food_offer",
        entity_id=listing.id,
        details={"organisation_id": org.id, "organisation_name": org.name},
    )
    db.commit()
    db.refresh(offer)
    return _serialize_offer(offer)


@router.get("/sent")
def list_sent_offers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    offers = (
        db.query(FoodOffer)
        .options(joinedload(FoodOffer.listing), joinedload(FoodOffer.organisation))
        .filter(FoodOffer.donor_id == current_user.id)
        .order_by(FoodOffer.created_at.desc())
        .all()
    )
    return {"offers": [_serialize_offer(o) for o in offers]}


@router.get("/incoming")
def list_incoming_offers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(FoodOffer)
        .options(joinedload(FoodOffer.listing), joinedload(FoodOffer.organisation))
    )
    if current_user.role != "admin":
        org_ids = [
            o.id
            for o in db.query(OrganisationProfile.id)
            .filter(OrganisationProfile.owner_user_id == current_user.id)
            .all()
        ]
        if not org_ids:
            return {"offers": []}
        q = q.filter(FoodOffer.organisation_id.in_(org_ids))
    offers = q.order_by(FoodOffer.created_at.desc()).all()
    return {"offers": [_serialize_offer(o) for o in offers]}


@router.post("/{offer_id}/respond")
def respond_to_offer(
    offer_id: int,
    payload: RespondOfferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    offer = (
        db.query(FoodOffer)
        .options(joinedload(FoodOffer.listing), joinedload(FoodOffer.organisation))
        .filter(FoodOffer.id == offer_id)
        .first()
    )
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")
    if current_user.role != "admin" and offer.organisation.owner_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the receiving organisation or admin can respond.")
    if offer.status != "Offer Sent":
        raise HTTPException(status_code=400, detail=f"Offer is already '{offer.status}'.")

    now = datetime.now(timezone.utc)
    offer.responded_by_user_id = current_user.id
    offer.responded_at = now
    offer.response_note = payload.response_note

    assignment_data = None
    if payload.action == "accept":
        offer.status = "Accepted"
        offer.listing.status = "Pickup Scheduled"
        code = _gen_code()
        assignment = PickupAssignment(
            listing_id=offer.listing_id,
            offer_id=offer.id,
            organisation_id=offer.organisation_id,
            status="Pickup Scheduled",
            scheduled_time=payload.scheduled_time,
            confirmation_code=code,
            notes=payload.response_note,
        )
        db.add(assignment)
        db.flush()
        assignment_data = {
            "id": assignment.id,
            "confirmation_code": code,
            "status": assignment.status,
        }
        notify_user(
            db,
            user_id=offer.donor_id,
            title="Food Offer Accepted",
            message=f"{offer.organisation.name} accepted '{offer.listing.title}'. Collection code: {code}.",
            notification_type="offer_accepted",
            link="/my-donations",
        )
    elif payload.action == "reject":
        offer.status = "Rejected"
        offer.listing.status = "Rejected"
        notify_user(
            db,
            user_id=offer.donor_id,
            title="Food Offer Declined",
            message=f"{offer.organisation.name} declined '{offer.listing.title}'. You can match another nearby organisation.",
            notification_type="offer_rejected",
            link="/find-organisations",
        )
    else:
        raise HTTPException(status_code=400, detail="action must be 'accept' or 'reject'.")

    log_audit(
        db,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        action=f"OFFER_{payload.action.upper()}",
        entity_type="food_offer",
        entity_id=offer.id,
        details={"listing_id": offer.listing_id, "org_id": offer.organisation_id},
    )
    db.commit()
    return {"offer": _serialize_offer(offer), "pickup_assignment": assignment_data}
