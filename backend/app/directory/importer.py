"""
Structured CSV / JSON organisation ingestion module with provenance tracking,
district validation, and duplicate flagging.
"""

import csv
import io
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.models.all_models import (
    OrganisationContact,
    OrganisationFoodPreference,
    OrganisationProfile,
    OrganisationSource,
)
from app.geospatial.tn_districts import resolve_district
from app.directory.dedup import find_potential_duplicates


def _bool_or_none(val) -> Any:
    if val is None or str(val).strip() == "":
        return None
    s = str(val).strip().lower()
    if s in ("true", "yes", "1", "y"):
        return True
    if s in ("false", "no", "0", "n"):
        return False
    return None


def _float_or_none(val):
    try:
        if val is None or str(val).strip() == "":
            return None
        return float(val)
    except ValueError:
        return None


def ingest_organisation_rows(
    db: Session,
    rows: List[Dict[str, Any]],
    source_name: str = "Admin CSV/JSON Import",
    source_type: str = "csv_import",
    default_source_url: str = "",
) -> Dict[str, Any]:
    src = db.query(OrganisationSource).filter(OrganisationSource.source_name == source_name).first()
    if not src:
        src = OrganisationSource(
            source_name=source_name,
            source_type=source_type,
            base_url=default_source_url or None,
            trust_level="public",
            last_checked_at=datetime.now(timezone.utc),
        )
        db.add(src)
        db.flush()

    created = 0
    flagged_duplicates = 0
    skipped = 0
    errors: List[str] = []

    for idx, row in enumerate(rows, start=1):
        name = (row.get("name") or "").strip()
        raw_district = (row.get("district") or "").strip()
        if not name or not raw_district:
            skipped += 1
            errors.append(f"Row {idx}: missing required 'name' or 'district'.")
            continue

        resolved_dist = resolve_district(raw_district)
        district_name = resolved_dist["name"] if resolved_dist else raw_district

        lat = _float_or_none(row.get("latitude"))
        lng = _float_or_none(row.get("longitude"))
        phone = (row.get("phone") or row.get("phone_primary") or "").strip() or None

        dups = find_potential_duplicates(
            db,
            name=name,
            district=district_name,
            phone=phone,
            latitude=lat,
            longitude=lng,
        )

        status = (row.get("verification_status") or "").strip()
        if not status:
            status = "Pending Verification" if phone else "Contact Unavailable"
        # Enforce honesty: imports cannot auto-grant "Verified" without admin review
        if status == "Verified":
            status = "Official Source" if row.get("source_url") else "Publicly Listed"

        org = OrganisationProfile(
            source_id=src.id,
            name=name,
            name_ta=(row.get("name_ta") or "").strip() or None,
            category=(row.get("category") or "Registered NGO").strip(),
            full_address=(row.get("address") or row.get("full_address") or "").strip() or None,
            district=district_name,
            taluk=(row.get("taluk") or "").strip() or None,
            city=(row.get("city") or "").strip() or None,
            pin_code=(row.get("pin_code") or "").strip() or None,
            latitude=lat,
            longitude=lng,
            coordinates_verified=bool(lat is not None and lng is not None),
            geocode_note=None if (lat is not None and lng is not None) else "Coordinates unavailable — excluded from precise distance ranking",
            website=(row.get("website") or "").strip() or None,
            collection_timings=(row.get("collection_timings") or "").strip() or None,
            verification_status=status,
            data_confidence="medium" if row.get("source_url") else "low",
            source_url=(row.get("source_url") or default_source_url or "").strip() or None,
            source_label=source_name,
            is_duplicate_flagged=bool(dups),
            duplicate_of_id=dups[0]["id"] if dups else None,
            last_verified_at=None,
        )
        db.add(org)
        db.flush()

        contact = OrganisationContact(
            organisation_id=org.id,
            contact_person=(row.get("contact_person") or "").strip() or None,
            phone_primary=phone,
            email=(row.get("email") or "").strip() or None,
            is_publicly_listed=True,
            is_phone_confirmed=False,
        )
        db.add(contact)

        accepts_cooked = _bool_or_none(row.get("accepts_cooked_food"))
        accepts_packaged = _bool_or_none(row.get("accepts_packaged_food"))
        pref = OrganisationFoodPreference(
            organisation_id=org.id,
            acceptance_confirmed=False,  # Always needs explicit confirmation after import
            accepts_cooked_food=accepts_cooked,
            accepts_packaged_food=accepts_packaged,
            accepts_dry_groceries=_bool_or_none(row.get("accepts_dry_groceries")),
            accepted_categories=[],
            dietary_preferences=[],
            max_quantity_kg=_float_or_none(row.get("receiving_capacity_kg")),
        )
        db.add(pref)

        created += 1
        if dups:
            flagged_duplicates += 1

    src.last_checked_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "source_name": source_name,
        "created": created,
        "flagged_duplicates": flagged_duplicates,
        "skipped": skipped,
        "errors": errors[:20],
    }


def parse_csv_bytes(content: bytes) -> List[Dict[str, Any]]:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    return [dict(r) for r in reader]


def parse_json_bytes(content: bytes) -> List[Dict[str, Any]]:
    data = json.loads(content.decode("utf-8-sig", errors="replace"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "organisations" in data:
        return data["organisations"]
    raise ValueError("JSON must be a list of organisation objects or {'organisations': [...]}.")
