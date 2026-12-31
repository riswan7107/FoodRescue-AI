"""
Configurable Rule-Based Food Safety Screening Engine for FoodRescue AI.

Returns one of the 6 exact statuses defined in Section 5:
1. "Information Complete – Pending Human Review"
2. "Potentially Suitable for Further Verification"
3. "High Concern – Do Not Redistribute"
4. "Expired / Outside Permitted Time Limits"
5. "Insufficient Information"
6. "Manual Inspection Required"

Never labels food as "definitely safe" or certifies food as edible.
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from app.core.config import settings
from app.ai.image_analyzer import analyze_food_image

COOKED_CATEGORIES = {
    "Cooked rice",
    "Cooked meals",
    "Chapati and roti",
    "Idli and dosa",
    "Catering surplus",
}

PERISHABLE_DAIRY = {"Milk products"}
BAKERY_CATEGORIES = {"Bakery products", "Snacks"}
PACKAGED_DRY = {"Packaged food", "Dry groceries"}
FRESH_PRODUCE = {"Fruits", "Vegetables"}

HIGH_RISK_KEYWORDS = [
    "spoiled",
    "smell",
    "sour",
    "foul",
    "mould",
    "mold",
    "fungus",
    "insect",
    "dirty",
    "left overnight outside",
    "fermented",
    "slimy",
    "expired",
    "rotten",
    "stale",
    "unwashed",
    "floor",
    "contaminated",
]


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def run_safety_screening(
    *,
    category: str,
    description: str = "",
    prepared_at: Optional[datetime] = None,
    expiry_or_use_by: Optional[datetime] = None,
    storage_method: Optional[str] = None,
    storage_temp_c: Optional[float] = None,
    packaging_type: Optional[str] = None,
    handling_info: Optional[str] = None,
    image_path: Optional[str] = None,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = _ensure_utc(now_utc) or datetime.now(timezone.utc)
    prep = _ensure_utc(prepared_at)
    expiry = _ensure_utc(expiry_or_use_by)

    reasons: List[str] = []
    missing_info: List[str] = []
    potential_risks: List[str] = []
    rule_checks: List[Dict[str, str]] = []

    is_expired = False
    high_concern = False
    manual_inspection = False

    # 1. Image visual screening
    img_result = analyze_food_image(image_path)
    if not img_result.get("analyzed"):
        missing_info.append("Food photograph missing or could not be analysed.")
        rule_checks.append({"rule": "Image Verification", "result": "MISSING", "detail": "No valid food photograph supplied."})
    else:
        if img_result.get("visual_concern"):
            manual_inspection = True
            potential_risks.extend(img_result.get("flags", []))
            rule_checks.append({"rule": "Image Visual Screening", "result": "FLAGGED", "detail": "Unusual colour/surface region flagged for manual review."})
        elif img_result.get("flags"):
            rule_checks.append({"rule": "Image Visual Screening", "result": "WARNING", "detail": "; ".join(img_result.get("flags", []))})
        else:
            rule_checks.append({"rule": "Image Visual Screening", "result": "PASS", "detail": "No obvious visible anomalies detected (not a pathogen/safety test)."})

    # 2. Keyword risk scan on description & handling notes
    combined_text = f"{description} {handling_info or ''}".lower()
    matched_keywords = [kw for kw in HIGH_RISK_KEYWORDS if kw in combined_text]
    if matched_keywords:
        high_concern = True
        potential_risks.append(
            f"Description/handling notes contain high-concern terms: {', '.join(matched_keywords)}."
        )
        reasons.append("Reported condition suggests potential spoilage, contamination, or unsafe handling.")
        rule_checks.append({"rule": "Condition Text Scan", "result": "FAIL", "detail": f"Flagged terms: {', '.join(matched_keywords)}"})

    # 3. Expiry / Use-By check
    if expiry is not None:
        if expiry < now:
            is_expired = True
            hours_over = (now - expiry).total_seconds() / 3600.0
            reasons.append(f"Use-by / expiry time passed {hours_over:.1f} hours ago.")
            potential_risks.append("Distributing expired food violates FSSAI surplus food safety principles.")
            rule_checks.append({"rule": "Expiry / Use-By Check", "result": "FAIL", "detail": f"Expired {hours_over:.1f} hrs ago"})
        else:
            hours_left = (expiry - now).total_seconds() / 3600.0
            rule_checks.append({"rule": "Expiry / Use-By Check", "result": "PASS", "detail": f"{hours_left:.1f} hrs remaining before use-by"})
    elif category in PACKAGED_DRY:
        missing_info.append("Expiry / best-before date is required for packaged food or dry groceries.")
        rule_checks.append({"rule": "Expiry / Use-By Check", "result": "MISSING", "detail": "Best-before/expiry date not provided."})

    # 4. Elapsed time since preparation & storage rule checks
    hours_since_prep: Optional[float] = None
    if prep is not None:
        hours_since_prep = round((now - prep).total_seconds() / 3600.0, 2)
        if hours_since_prep < -0.5:
            missing_info.append("Preparation timestamp appears to be in the future; please verify.")
            rule_checks.append({"rule": "Preparation Timestamp", "result": "WARNING", "detail": "Timestamp is in the future."})
    elif category in COOKED_CATEGORIES or category in PERISHABLE_DAIRY:
        missing_info.append("Preparation date and time are required for cooked meals and dairy products.")
        rule_checks.append({"rule": "Preparation Timestamp", "result": "MISSING", "detail": "Missing preparation timestamp."})

    storage_clean = (storage_method or "").strip().lower()
    if not storage_clean or storage_clean == "unknown":
        if category in COOKED_CATEGORIES or category in PERISHABLE_DAIRY:
            missing_info.append("Current storage method is missing (e.g., hot-held, refrigerated, room temperature).")
            potential_risks.append("Without storage details, time-temperature safety cannot be evaluated.")
            rule_checks.append({"rule": "Storage Method", "result": "MISSING", "detail": "Storage method not specified."})

    # Packaging check
    pkg_clean = (packaging_type or "").strip().lower()
    if not pkg_clean:
        missing_info.append("Packaging condition/type is not specified.")
        rule_checks.append({"rule": "Packaging Condition", "result": "MISSING", "detail": "Packaging type not provided."})
    elif "damage" in pkg_clean or "torn" in pkg_clean or "broken" in pkg_clean or "open" in pkg_clean:
        manual_inspection = True
        potential_risks.append(f"Packaging reported as '{packaging_type}' — risk of physical contamination or temperature exposure.")
        rule_checks.append({"rule": "Packaging Condition", "result": "FLAGGED", "detail": f"Reported: {packaging_type}"})
    else:
        rule_checks.append({"rule": "Packaging Condition", "result": "PASS", "detail": f"Reported: {packaging_type}"})

    if not handling_info or len(handling_info.strip()) < 5:
        if category in COOKED_CATEGORIES or category in PERISHABLE_DAIRY:
            missing_info.append("Food handling details (covered/untouched/served status) are missing.")

    # 5. Category-specific time & temperature rules (FSSAI-aligned configurable limits)
    if category in COOKED_CATEGORIES and hours_since_prep is not None and hours_since_prep >= 0:
        if "hot" in storage_clean:
            max_h = settings.SAFETY_COOKED_HOT_HELD_MAX_HOURS
            if hours_since_prep > max_h:
                is_expired = True
                reasons.append(f"Hot-held cooked food exceeds configured limit ({hours_since_prep:.1f} hrs > {max_h:.1f} hrs).")
                rule_checks.append({"rule": "Cooked Hot-Held Limit", "result": "FAIL", "detail": f"{hours_since_prep:.1f}h > {max_h:.1f}h"})
            else:
                rule_checks.append({"rule": "Cooked Hot-Held Limit", "result": "PASS", "detail": f"{hours_since_prep:.1f}h / {max_h:.1f}h"})
            if storage_temp_c is not None and storage_temp_c < settings.SAFETY_HOT_TEMP_MIN_C:
                high_concern = True
                potential_risks.append(
                    f"Hot-held food temperature ({storage_temp_c}°C) is below safe holding minimum ({settings.SAFETY_HOT_TEMP_MIN_C}°C — temperature danger zone)."
                )
                rule_checks.append({"rule": "Hot-Holding Temperature", "result": "FAIL", "detail": f"{storage_temp_c}°C < {settings.SAFETY_HOT_TEMP_MIN_C}°C"})
            elif storage_temp_c is None:
                missing_info.append("Holding temperature (°C) not provided for hot-held cooked food.")
        elif "refrigerat" in storage_clean or "chilled" in storage_clean or "cold" in storage_clean:
            max_h = settings.SAFETY_COOKED_REFRIGERATED_MAX_HOURS
            if hours_since_prep > max_h:
                is_expired = True
                reasons.append(f"Refrigerated cooked food exceeds configured limit ({hours_since_prep:.1f} hrs > {max_h:.1f} hrs).")
                rule_checks.append({"rule": "Refrigerated Cooked Limit", "result": "FAIL", "detail": f"{hours_since_prep:.1f}h > {max_h:.1f}h"})
            else:
                rule_checks.append({"rule": "Refrigerated Cooked Limit", "result": "PASS", "detail": f"{hours_since_prep:.1f}h / {max_h:.1f}h"})
            if storage_temp_c is not None and storage_temp_c > settings.SAFETY_COLD_TEMP_MAX_C:
                high_concern = True
                potential_risks.append(
                    f"Refrigerated temperature ({storage_temp_c}°C) exceeds safe cold threshold ({settings.SAFETY_COLD_TEMP_MAX_C}°C)."
                )
                rule_checks.append({"rule": "Cold-Holding Temperature", "result": "FAIL", "detail": f"{storage_temp_c}°C > {settings.SAFETY_COLD_TEMP_MAX_C}°C"})
            elif storage_temp_c is None:
                missing_info.append("Storage temperature (°C) not provided for refrigerated cooked food.")
        elif "frozen" in storage_clean:
            if storage_temp_c is not None and storage_temp_c > -12.0:
                manual_inspection = True
                potential_risks.append(f"Frozen food temperature ({storage_temp_c}°C) is warmer than recommended deep-freeze range.")
            rule_checks.append({"rule": "Frozen Storage Check", "result": "PASS" if not manual_inspection else "FLAGGED", "detail": f"{hours_since_prep:.1f}h since prep"})
        else:
            # Ambient / room temperature
            max_h = settings.SAFETY_COOKED_AMBIENT_MAX_HOURS
            warn_h = settings.SAFETY_COOKED_AMBIENT_WARN_HOURS
            if hours_since_prep > max_h:
                is_expired = True
                reasons.append(
                    f"Cooked food kept at ambient/room temperature exceeds the configured {max_h:.1f}-hour limit ({hours_since_prep:.1f} hrs elapsed)."
                )
                potential_risks.append("Rapid bacterial growth risk in temperature danger zone (5°C–60°C).")
                rule_checks.append({"rule": "Cooked Ambient Time Limit", "result": "FAIL", "detail": f"{hours_since_prep:.1f}h > {max_h:.1f}h"})
            elif hours_since_prep > warn_h:
                manual_inspection = True
                potential_risks.append(
                    f"Approaching configured ambient holding limit ({hours_since_prep:.1f} / {max_h:.1f} hrs). Urgent collection and inspection needed."
                )
                rule_checks.append({"rule": "Cooked Ambient Time Limit", "result": "WARNING", "detail": f"{hours_since_prep:.1f}h / {max_h:.1f}h"})
            else:
                rule_checks.append({"rule": "Cooked Ambient Time Limit", "result": "PASS", "detail": f"{hours_since_prep:.1f}h / {max_h:.1f}h"})

    elif category in PERISHABLE_DAIRY and hours_since_prep is not None and hours_since_prep >= 0:
        if "refrigerat" not in storage_clean and "cold" not in storage_clean and "frozen" not in storage_clean:
            if hours_since_prep > settings.SAFETY_DAIRY_AMBIENT_MAX_HOURS:
                is_expired = True
                reasons.append(f"Dairy product held without refrigeration exceeds {settings.SAFETY_DAIRY_AMBIENT_MAX_HOURS:.1f} hrs.")
                rule_checks.append({"rule": "Dairy Ambient Limit", "result": "FAIL", "detail": f"{hours_since_prep:.1f}h > {settings.SAFETY_DAIRY_AMBIENT_MAX_HOURS:.1f}h"})
        else:
            rule_checks.append({"rule": "Dairy Cold Storage", "result": "PASS", "detail": f"Stored: {storage_method}"})

    elif category in BAKERY_CATEGORIES and hours_since_prep is not None and hours_since_prep >= 0:
        if hours_since_prep > settings.SAFETY_BAKERY_AMBIENT_MAX_HOURS:
            manual_inspection = True
            potential_risks.append(f"Bakery item is {hours_since_prep:.1f} hrs old; check freshness and cream/dairy fillings.")
            rule_checks.append({"rule": "Bakery Freshness Limit", "result": "WARNING", "detail": f"{hours_since_prep:.1f}h"})

    # 6. Determine final status (exact 6 statuses from Section 5)
    if is_expired:
        status = "Expired / Outside Permitted Time Limits"
        risk_level = "critical"
        action = "Do NOT redistribute for human consumption. Divert responsibly to authorised composting/bio-energy if applicable."
    elif high_concern:
        status = "High Concern – Do Not Redistribute"
        risk_level = "critical"
        action = "Hold donation immediately and do NOT redistribute. A food safety reviewer must inspect or reject this listing."
    elif manual_inspection:
        status = "Manual Inspection Required"
        risk_level = "high"
        action = "Do not dispatch until a trained volunteer or receiving organisation inspects odour, temperature, texture, and packaging in person."
    elif len(missing_info) >= 2 or (category in COOKED_CATEGORIES and (prep is None or not storage_clean or storage_clean == "unknown")):
        status = "Insufficient Information"
        risk_level = "medium"
        action = "Complete all missing preparation time, storage method, temperature, and handling details before human review."
        reasons.append("Critical food-handling or storage fields are missing for rule-based evaluation.")
    elif missing_info:
        status = "Potentially Suitable for Further Verification"
        risk_level = "medium"
        action = "Provide remaining optional details (such as temperature/photo) and obtain human confirmation before dispatching."
        reasons.append("No critical rule violations found, but some verification details remain incomplete.")
    else:
        status = "Information Complete – Pending Human Review"
        risk_level = "low"
        action = "All required information is complete with no flagged rule violations. Human confirmation is still required before acceptance and consumption."
        reasons.append("Required time, storage, and packaging fields satisfy configured preliminary guidelines.")

    return {
        "status": status,
        "risk_level": risk_level,
        "hours_since_preparation": hours_since_prep,
        "reasons": reasons,
        "missing_information": missing_info,
        "potential_risks": potential_risks,
        "recommended_action": action,
        "image_analysis_summary": img_result,
        "rule_checks": rule_checks,
        "confidence_note": (
            "Rule-based screening uses deterministic FSSAI-aligned configurable limits and OpenCV visual checks. "
            "No probabilistic 'safety confidence %' is claimed because visual AI cannot verify microbiological safety."
        ),
        "requires_human_review": True,
        "assessed_at": now.isoformat(),
    }
