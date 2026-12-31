from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.all_models import AuditLog


def log_audit(
    db: Session,
    *,
    actor_user_id: Optional[int],
    actor_email: Optional[str],
    action: str,
    entity_type: str,
    entity_id: Optional[Any] = None,
    details: Optional[Dict[str, Any]] = None,
):
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details or {},
    )
    db.add(entry)
    db.flush()
    return entry
