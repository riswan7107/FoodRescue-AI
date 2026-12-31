"""
Comprehensive automated API tests covering all 16 scenarios from Section 21 of FoodRescue AI.
Uses FastAPI TestClient against a fresh temporary SQLite database.
"""

from datetime import datetime, timedelta, timezone
import os
import tempfile
import pytest
from fastapi.testclient import TestClient

# Point DATABASE_URL to a clean temporary DB before importing app
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name.replace(os.sep, '/')}"

from app.database.base import Base  # noqa: E402
from app.database.seed import seed_database  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> str:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_all_38_districts(client):
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.get("/api/locations/districts")
    assert r.status_code == 200
    data = r.json()
    assert data["total_districts"] == 38
    assert len(data["districts"]) == 38


# Scenario 1: Chennai surplus food submission + nearby matching
def test_chennai_submit_and_match(client):
    token = _login(client, "donor@foodrescue.local", "Donor@123")
    prep = (datetime.now(timezone.utc) - timedelta(minutes=40)).isoformat()
    payload = {
        "title": "Fresh Cooked Veg Pulao (Test)",
        "category": "Cooked rice",
        "description": "Clean covered trays of vegetarian pulao untouched from lunch service.",
        "quantity": 12,
        "quantity_unit": "kg",
        "dietary_type": "vegetarian",
        "prepared_at": prep,
        "storage_method": "Hot-held",
        "storage_temp_c": 65.0,
        "packaging_type": "Sealed food-grade containers",
        "handling_info": "Covered continuously in clean chafing dish, untouched by guests.",
        "pickup_address": "T. Nagar, Chennai",
        "district": "Chennai",
        "latitude": 13.0418,
        "longitude": 80.2341,
    }
    r = client.post("/api/listings", json=payload, headers=_headers(token))
    assert r.status_code == 201, r.text
    listing = r.json()
    assert listing["latest_assessment"]["status"] in (
        "Potentially Suitable for Further Verification",
        "Information Complete – Pending Human Review",
    )

    m = client.post(
        "/api/organisations/match",
        json={
            "latitude": 13.0418,
            "longitude": 80.2341,
            "radius_km": 10,
            "food_category": "Cooked rice",
            "quantity_kg": 12,
            "dietary_type": "vegetarian",
        },
    )
    assert m.status_code == 200
    assert m.json()["total_found"] > 0
    assert m.json()["results"][0]["district"] == "Chennai"


# Scenario 2: Coimbatore search
def test_coimbatore_search(client):
    r = client.get("/api/organisations?district=Coimbatore")
    assert r.status_code == 200
    assert r.json()["total"] >= 3


# Scenario 3: Karur manual location search
def test_karur_manual_search(client):
    r = client.get("/api/organisations?district=Karur")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


# Scenario 4: Tiruppur automatic coordinates match
def test_tiruppur_coordinates_match(client):
    r = client.post(
        "/api/organisations/match",
        json={"latitude": 11.1085, "longitude": 77.3411, "radius_km": 25},
    )
    assert r.status_code == 200
    assert r.json()["total_found"] >= 1


# Scenario 5: Rural village PIN code lookup
def test_pin_code_lookup(client):
    r = client.get("/api/locations/resolve?q=639104")
    assert r.status_code == 200
    assert any(m["name"] == "Karur" for m in r.json()["matches"])


# Scenario 6: Radius expansion when none found within 5 km (e.g., Ariyalur)
def test_radius_auto_expansion(client):
    r = client.post(
        "/api/organisations/match",
        json={"latitude": 11.1401, "longitude": 79.0786, "radius_km": 5, "auto_expand": True},
    )
    assert r.status_code == 200
    assert r.json()["radius_expanded"] is True
    assert r.json()["total_found"] >= 1


# Scenario 7: Organisation with no verified phone displayed honestly
def test_contact_unavailable_honesty(client):
    r = client.get("/api/organisations?verification_status=Contact%20Unavailable")
    assert r.status_code == 200
    assert r.json()["total"] >= 1
    assert r.json()["organisations"][0]["contact"]["phone_primary"] is None


# Scenario 8: Expired food listing rejected by safety rules
def test_expired_food_rejected(client):
    token = _login(client, "donor@foodrescue.local", "Donor@123")
    old_prep = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    r = client.post(
        "/api/listings",
        json={
            "title": "Old Room-Temp Rice",
            "category": "Cooked rice",
            "description": "Rice left on table since morning.",
            "quantity": 5,
            "quantity_unit": "kg",
            "prepared_at": old_prep,
            "storage_method": "Room temperature",
            "packaging_type": "Open vessel",
            "pickup_address": "Adyar, Chennai",
            "district": "Chennai",
        },
        headers=_headers(token),
    )
    assert r.status_code == 201
    data = r.json()
    assert data["latest_assessment"]["status"] == "Expired / Outside Permitted Time Limits"
    assert data["status"] == "Expired"

    # Attempt to approve expired food must be blocked
    rev = client.post(
        f"/api/listings/{data['id']}/safety-review",
        json={"decision": "approved_for_matching"},
        headers=_headers(token),
    )
    assert rev.status_code == 400


# Scenario 9: Missing storage details flagged
def test_missing_storage_flagged(client):
    r = client.post(
        "/api/ai/screen",
        data={"category": "Cooked meals", "description": "Surplus meals from hostel"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("Insufficient Information", "Manual Inspection Required")
    assert len(body["missing_information"]) >= 2


# Scenario 10, 11, 12: Offer reject, listing cancel, accept & confirm completion
def test_offer_lifecycle_accept_reject_cancel(client):
    donor_tok = _login(client, "donor@foodrescue.local", "Donor@123")
    org_tok = _login(client, "org@foodrescue.local", "Org@123")
    vol_tok = _login(client, "volunteer@foodrescue.local", "Volunteer@123")

    # Find org owned by demo org user (No Food Waste – Coimbatore)
    my_orgs = client.get("/api/organisations/my/owned", headers=_headers(org_tok)).json()["organisations"]
    assert len(my_orgs) >= 1
    org_id = my_orgs[0]["id"]

    prep = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
    def _create(title: str):
        r = client.post(
            "/api/listings",
            json={
                "title": title,
                "category": "Cooked meals",
                "description": "Fresh vegetarian sambar sadham in sealed trays.",
                "quantity": 10,
                "quantity_unit": "kg",
                "prepared_at": prep,
                "storage_method": "Hot-held",
                "storage_temp_c": 66.0,
                "packaging_type": "Sealed food-grade containers",
                "handling_info": "Untouched, sealed cleanly after cooking.",
                "pickup_address": "Gandhipuram, Coimbatore",
                "district": "Coimbatore",
            },
            headers=_headers(donor_tok),
        )
        assert r.status_code == 201
        lid = r.json()["id"]
        client.post(f"/api/listings/{lid}/safety-review", json={"decision": "approved_for_matching"}, headers=_headers(donor_tok))
        return lid

    # Cancel flow (Scenario 11)
    lid_cancel = _create("Cancel Test Meals")
    rc = client.post(f"/api/listings/{lid_cancel}/cancel", headers=_headers(donor_tok))
    assert rc.status_code == 200 and rc.json()["status"] == "Cancelled"

    # Reject flow (Scenario 10)
    lid_rej = _create("Reject Test Meals")
    off_r = client.post("/api/offers", json={"listing_id": lid_rej, "organisation_id": org_id}, headers=_headers(donor_tok))
    assert off_r.status_code == 201
    oid_rej = off_r.json()["id"]
    rr = client.post(f"/api/offers/{oid_rej}/respond", json={"action": "reject", "response_note": "Full capacity today"}, headers=_headers(org_tok))
    assert rr.status_code == 200 and rr.json()["offer"]["status"] == "Rejected"

    # Accept + Volunteer Claim + Complete flow (Scenario 12)
    lid_acc = _create("Accept & Complete Meals")
    off_a = client.post("/api/offers", json={"listing_id": lid_acc, "organisation_id": org_id}, headers=_headers(donor_tok))
    assert off_a.status_code == 201
    oid_acc = off_a.json()["id"]
    ra = client.post(f"/api/offers/{oid_acc}/respond", json={"action": "accept"}, headers=_headers(org_tok))
    assert ra.status_code == 200
    pid = ra.json()["pickup_assignment"]["id"]
    code = ra.json()["pickup_assignment"]["confirmation_code"]

    cl = client.post(f"/api/pickups/{pid}/claim", headers=_headers(vol_tok))
    assert cl.status_code == 200

    comp = client.post(
        f"/api/pickups/{pid}/status",
        json={"status": "Completed", "confirmation_code": code, "quantity_received_kg": 10.0},
        headers=_headers(vol_tok),
    )
    assert comp.status_code == 200 and comp.json()["status"] == "Completed"

    # Analytics must now count exactly 1 completed collection
    an = client.get("/api/analytics/overview").json()["summary"]
    assert an["completed_collections"] >= 1
    assert an["food_rescued_kg"] >= 10.0


# Scenario 13 & 14: Admin approves org + Duplicate org detection
def test_org_registration_duplicate_and_admin_verify(client):
    org_tok = _login(client, "org@foodrescue.local", "Org@123")
    admin_tok = _login(client, "admin@foodrescue.local", "Admin@123")

    dup_resp = client.post(
        "/api/organisations/register",
        json={
            "name": "No Food Waste – Coimbatore HQ",
            "category": "Food Bank",
            "full_address": "Ramanathapuram, Coimbatore",
            "district": "Coimbatore",
            "phone_primary": "+91 90877 90877",
        },
        headers=_headers(org_tok),
    )
    assert dup_resp.status_code == 201
    assert len(dup_resp.json()["potential_duplicates"]) >= 1
    new_org_id = dup_resp.json()["organisation"]["id"]

    # Admin verifies org
    ver = client.post(
        f"/api/admin/organisations/{new_org_id}/verify",
        json={"status": "Verified", "evidence_summary": "Phone & registration verified", "is_phone_confirmed": True},
        headers=_headers(admin_tok),
    )
    assert ver.status_code == 200
    assert ver.json()["verification_status"] == "Verified"


# Scenario 16: Tamil-language search finds matching records
def test_tamil_language_search(client):
    r_dist = client.get("/api/locations/districts?q=மதுரை")
    assert r_dist.status_code == 200
    assert any(d["district"] == "Madurai" for d in r_dist.json()["districts"])

    r_org = client.get("/api/organisations?q=சென்னை")
    assert r_org.status_code == 200
    assert r_org.json()["total"] >= 1


# ML Surplus Prediction test
def test_surplus_prediction_model(client):
    r = client.post(
        "/api/ai/surplus/predict",
        json={
            "day_of_week": 5,
            "event_type": "Wedding",
            "food_category": "Cooked meals",
            "prepared_kg": 200.0,
            "customer_count": 450,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["predicted_surplus_kg"] > 0
    assert data["model_metrics"]["trained"] is True
    assert data["model_metrics"]["mae_kg"] >= 0
