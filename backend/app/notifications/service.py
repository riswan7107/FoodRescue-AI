from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.all_models import Notification


def get_channel_status() -> Dict[str, Any]:
    """Honestly report which notification channels are configured vs unconfigured."""
    email_ok = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)
    sms_ok = bool(settings.SMS_PROVIDER_KEY)
    wa_ok = bool(settings.WHATSAPP_BUSINESS_TOKEN)
    return {
        "in_app": {"configured": True, "provider": "FoodRescue AI Database"},
        "email": {
            "configured": email_ok,
            "provider": f"SMTP ({settings.SMTP_HOST})" if email_ok else "Not configured (set SMTP_HOST, SMTP_USER, SMTP_PASSWORD)",
        },
        "sms": {
            "configured": sms_ok,
            "provider": "Authorised SMS Gateway" if sms_ok else "Not configured (set SMS_PROVIDER_KEY)",
        },
        "whatsapp": {
            "configured": wa_ok,
            "provider": "WhatsApp Business API" if wa_ok else "Not configured (set WHATSAPP_BUSINESS_TOKEN)",
        },
    }


def notify_user(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "info",
    link: Optional[str] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        channel="in_app",
        delivery_status="delivered",
        link=link,
    )
    db.add(notif)
    db.flush()
    return notif
