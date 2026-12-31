from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.database.session import get_db
from app.models.all_models import DonorProfile, User, Volunteer
from app.schemas import LoginRequest, ProfileUpdateRequest, RegisterRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user: User) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "district": user.district,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if user.donor_profile:
        data["donor_profile"] = {
            "donor_type": user.donor_profile.donor_type,
            "business_name": user.donor_profile.business_name,
            "district": user.donor_profile.district,
        }
    if user.volunteer_profile:
        data["volunteer_profile"] = {
            "id": user.volunteer_profile.id,
            "vehicle_type": user.volunteer_profile.vehicle_type,
            "availability_hours": user.volunteer_profile.availability_hours,
            "is_available": user.volunteer_profile.is_available,
            "completed_deliveries": user.volunteer_profile.completed_deliveries,
            "district": user.volunteer_profile.district,
        }
    return data


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role=payload.role,
        district=payload.district,
        preferred_language=payload.preferred_language,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    if payload.role == "donor":
        db.add(
            DonorProfile(
                user_id=user.id,
                donor_type=payload.donor_type or "Individual",
                business_name=payload.business_name,
                district=payload.district,
            )
        )
    elif payload.role == "volunteer":
        db.add(
            Volunteer(
                user_id=user.id,
                district=payload.district,
                vehicle_type=payload.vehicle_type or "Two-wheeler",
                is_available=True,
            )
        )

    log_audit(
        db,
        actor_user_id=user.id,
        actor_email=user.email,
        action="USER_REGISTERED",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role, "district": user.district},
    )
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended by an administrator.",
        )
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/me")
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.district is not None:
        current_user.district = payload.district
    if payload.preferred_language in ("en", "ta"):
        current_user.preferred_language = payload.preferred_language

    if current_user.role == "donor" and current_user.donor_profile:
        if payload.donor_type is not None:
            current_user.donor_profile.donor_type = payload.donor_type
        if payload.business_name is not None:
            current_user.donor_profile.business_name = payload.business_name
        if payload.district is not None:
            current_user.donor_profile.district = payload.district

    if current_user.role == "volunteer" and current_user.volunteer_profile:
        if payload.vehicle_type is not None:
            current_user.volunteer_profile.vehicle_type = payload.vehicle_type
        if payload.availability_hours is not None:
            current_user.volunteer_profile.availability_hours = payload.availability_hours
        if payload.is_available is not None:
            current_user.volunteer_profile.is_available = payload.is_available
        if payload.district is not None:
            current_user.volunteer_profile.district = payload.district

    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.get("/demo-accounts")
def get_demo_accounts():
    """Returns clearly labelled demo test accounts for platform evaluation."""
    return {
        "note": "Demonstration test accounts for exploring each role locally.",
        "accounts": [
            {"role": "donor", "email": "donor@foodrescue.local", "password": "Donor@123", "label": "Food Donor (Chennai)"},
            {"role": "organisation", "email": "org@foodrescue.local", "password": "Org@123", "label": "Receiving Organisation"},
            {"role": "volunteer", "email": "volunteer@foodrescue.local", "password": "Volunteer@123", "label": "Volunteer / Delivery"},
            {"role": "admin", "email": "admin@foodrescue.local", "password": "Admin@123", "label": "Administrator"},
        ],
    }
