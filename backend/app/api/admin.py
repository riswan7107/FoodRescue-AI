from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_roles
from app.database.seed import recalculate_district_coverage
from app.database.session import get_db
from app.directory.importer import ingest_organisation_rows, parse_csv_bytes, parse_json_bytes
from app.directory.matching_engine import _serialize_org
from app.models.all_models import (
    AuditLog,
    FoodListing,
    OrganisationProfile,
    OrganisationVerification,
    OrganisationVerificationLog,
    User,
    UserReport,
)
from app.notifications.service import notify_user
from app.schemas import AdminReportUpdateRequest, AdminUserUpdateRequest, AdminVerifyOrgRequest
from app.services.audit import log_audit

router = APIRouter(prefix="/api/admin", tags=["Administrator Panel"])

VALID_VERIFICATION_STATUSES = {
    "Verified",
    "Official Source",
    "Publicly Listed",
    "Pending Verification",
    "Contact Unavailable",
    "Temporarily Inactive",
    "Rejected",
}


@router.get("/users")
def list_users(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "phone": u.phone,
                "role": u.role,
                "district": u.district,
                "is_active": u.is_active,
                "is_verified": u.is_verified,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ]
    }


@router.put("/users/{user_id}")
def update_user_status(
    user_id: int,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.is_verified is not None:
        user.is_verified = payload.is_verified
    log_audit(
        db,
        actor_user_id=admin.id,
        actor_email=admin.email,
        action="ADMIN_UPDATE_USER",
        entity_type="user",
        entity_id=user.id,
        details={"is_active": user.is_active, "is_verified": user.is_verified},
    )
    db.commit()
    return {"id": user.id, "is_active": user.is_active, "is_verified": user.is_verified}


@router.get("/organisations")
def list_all_orgs_admin(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    orgs = (
        db.query(OrganisationProfile)
        .options(
            joinedload(OrganisationProfile.contacts),
            joinedload(OrganisationProfile.food_preferences),
        )
        .order_by(OrganisationProfile.is_duplicate_flagged.desc(), OrganisationProfile.created_at.desc())
        .all()
    )
    return {"organisations": [_serialize_org(o) for o in orgs]}


@router.post("/organisations/{org_id}/verify")
def verify_organisation(
    org_id: int,
    payload: AdminVerifyOrgRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if payload.status not in VALID_VERIFICATION_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Choose from {sorted(VALID_VERIFICATION_STATUSES)}")
    org = (
        db.query(OrganisationProfile)
        .options(joinedload(OrganisationProfile.contacts), joinedload(OrganisationProfile.food_preferences))
        .filter_by(id=org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found.")

    prev = org.verification_status
    now = datetime.now(timezone.utc)
    org.verification_status = payload.status
    if payload.status == "Verified":
        org.last_verified_at = now
        org.data_confidence = "high"
        org.is_duplicate_flagged = False
    if payload.is_phone_confirmed is not None and org.contacts:
        org.contacts[0].is_phone_confirmed = payload.is_phone_confirmed
        if payload.is_phone_confirmed:
            org.contacts[0].last_confirmed_at = now
            org.last_contact_confirmed_at = now
    if payload.acceptance_confirmed is not None and org.food_preferences:
        org.food_preferences.acceptance_confirmed = payload.acceptance_confirmed

    db.add(
        OrganisationVerification(
            organisation_id=org.id,
            reviewer_id=admin.id,
            status=payload.status,
            evidence_summary=payload.evidence_summary,
            notes=payload.notes,
        )
    )
    db.add(
        OrganisationVerificationLog(
            organisation_id=org.id,
            actor_user_id=admin.id,
            previous_status=prev,
            new_status=payload.status,
            reason=payload.notes or payload.evidence_summary or "Administrator verification update",
        )
    )
    if org.owner_user_id:
        notify_user(
            db,
            user_id=org.owner_user_id,
            title="Organisation Verification Updated",
            message=f"'{org.name}' status changed from '{prev}' to '{payload.status}'.",
            notification_type="verification",
            link="/organisation-dashboard",
        )

    log_audit(
        db,
        actor_user_id=admin.id,
        actor_email=admin.email,
        action="ADMIN_VERIFY_ORG",
        entity_type="organisation",
        entity_id=org.id,
        details={"previous": prev, "new": payload.status, "evidence": payload.evidence_summary},
    )
    db.commit()
    recalculate_district_coverage(db)
    return _serialize_org(org)


@router.post("/import-organisations")
async def import_organisations_file(
    source_name: str = Form("Admin Uploaded Directory"),
    source_type: str = Form("csv_import"),
    source_url: str = Form(""),
    file: UploadFile = File(...),
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    content = await file.read()
    fname = (file.filename or "").lower()
    try:
        if fname.endswith(".csv"):
            rows = parse_csv_bytes(content)
        elif fname.endswith(".json"):
            rows = parse_json_bytes(content)
        else:
            raise HTTPException(status_code=400, detail="Only .csv and .json directory files are supported.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {str(e)}")

    result = ingest_organisation_rows(
        db,
        rows,
        source_name=source_name.strip() or "Admin Uploaded Directory",
        source_type=source_type,
        default_source_url=source_url,
    )
    log_audit(
        db,
        actor_user_id=admin.id,
        actor_email=admin.email,
        action="ADMIN_IMPORT_ORGS",
        entity_type="organisation_source",
        entity_id=source_name,
        details=result,
    )
    db.commit()
    recalculate_district_coverage(db)
    return result


@router.get("/flagged-listings")
def list_flagged_listings(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    listings = (
        db.query(FoodListing)
        .options(joinedload(FoodListing.assessments))
        .filter(FoodListing.status.in_(["Pending Human Review", "Expired", "Rejected"]))
        .order_by(FoodListing.created_at.desc())
        .all()
    )
    out = []
    for l in listings:
        latest = sorted(l.assessments, key=lambda x: x.assessed_at or datetime.min, reverse=True)[0] if l.assessments else None
        out.append(
            {
                "id": l.id,
                "title": l.title,
                "category": l.category,
                "district": l.district,
                "quantity": l.quantity,
                "quantity_unit": l.quantity_unit,
                "status": l.status,
                "assessment_status": latest.status if latest else "Not assessed",
                "risk_level": latest.risk_level if latest else "medium",
                "potential_risks": latest.potential_risks if latest else [],
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
        )
    return {"listings": out}


@router.get("/reports")
def list_user_reports(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    items = db.query(UserReport).order_by(UserReport.created_at.desc()).all()
    return {
        "reports": [
            {
                "id": r.id,
                "report_type": r.report_type,
                "district": r.district,
                "subject": r.subject,
                "details": r.details,
                "suggested_payload": r.suggested_payload,
                "status": r.status,
                "admin_notes": r.admin_notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in items
        ]
    }


@router.put("/reports/{report_id}")
def update_user_report(
    report_id: int,
    payload: AdminReportUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    r = db.query(UserReport).filter_by(id=report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found.")
    r.status = payload.status
    r.admin_notes = payload.admin_notes
    log_audit(
        db,
        actor_user_id=admin.id,
        actor_email=admin.email,
        action="ADMIN_UPDATE_REPORT",
        entity_type="user_report",
        entity_id=r.id,
        details={"status": r.status},
    )
    db.commit()
    return {"id": r.id, "status": r.status}


@router.get("/audit-logs")
def list_audit_logs(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return {
        "logs": [
            {
                "id": l.id,
                "actor_email": l.actor_email,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details": l.details,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ]
    }


@router.post("/refresh-coverage")
def refresh_coverage(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    recalculate_district_coverage(db)
    return {"ok": True, "message": "District directory coverage counts recalculated across all 38 districts."}
