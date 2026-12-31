"""
Idempotent showcase seeding script for example FoodRescue AI donors and
surplus food donation reports WITH generated photographs.

All showcase donor accounts are clearly labelled as "(Demo Donor)" so
production/real records remain transparently distinguishable.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy.orm import Session

from app.ai.safety_rules import run_safety_screening
from app.core.config import UPLOAD_DIR
from app.core.security import hash_password
from app.models.all_models import (
    CollectionConfirmation,
    DonorProfile,
    FoodImage,
    FoodListing,
    FoodOffer,
    FoodQualityAssessment,
    FoodSafetyReview,
    OrganisationProfile,
    PickupAssignment,
    User,
    Volunteer,
)

DEMO_DONORS = [
    {
        "email": "annapoorna.demo@foodrescue.local",
        "full_name": "Karthik Sundaram (Demo Donor)",
        "phone": None,
        "district": "Coimbatore",
        "city": "Ramanathapuram",
        "donor_type": "Restaurant",
        "business_name": "Sri Annapoorna Kitchen (Demo Donor)",
        "address": "Ramanathapuram Main Road, Coimbatore",
        "lat": 10.9985,
        "lng": 76.9912,
    },
    {
        "email": "madrasspice.demo@foodrescue.local",
        "full_name": "Priya Narayanan (Demo Donor)",
        "phone": None,
        "district": "Chennai",
        "city": "Royapettah",
        "donor_type": "Catering Service",
        "business_name": "Madras Spice Catering (Demo Donor)",
        "address": "Bharati Salai, Royapettah, Chennai",
        "lat": 13.0551,
        "lng": 80.2632,
    },
    {
        "email": "kovaitiffin.demo@foodrescue.local",
        "full_name": "Senthil Kumar (Demo Donor)",
        "phone": None,
        "district": "Coimbatore",
        "city": "Gandhipuram",
        "donor_type": "Marriage Hall",
        "business_name": "Kovai Morning Tiffin Hall (Demo Donor)",
        "address": "100 Feet Road, Gandhipuram, Coimbatore",
        "lat": 11.0183,
        "lng": 76.9685,
    },
    {
        "email": "cauveryhostel.demo@foodrescue.local",
        "full_name": "Anitha Rajan (Demo Donor)",
        "phone": None,
        "district": "Tiruchirappalli",
        "city": "Puthur",
        "donor_type": "Hostel",
        "business_name": "Cauvery Hostel Mess (Demo Donor)",
        "address": "Puthur High Road, Tiruchirappalli",
        "lat": 10.8124,
        "lng": 78.6838,
    },
    {
        "email": "marinabakery.demo@foodrescue.local",
        "full_name": "Arun Prakash (Demo Donor)",
        "phone": None,
        "district": "Chennai",
        "city": "Adyar",
        "donor_type": "Bakery",
        "business_name": "Marina Fresh Bakery (Demo Donor)",
        "address": "LB Road, Adyar, Chennai",
        "lat": 13.0063,
        "lng": 80.2574,
    },
    {
        "email": "kongucanteen.demo@foodrescue.local",
        "full_name": "Deepa Venkat (Demo Donor)",
        "phone": None,
        "district": "Karur",
        "city": "Vengamedu",
        "donor_type": "College Canteen",
        "business_name": "Kongu Campus Canteen (Demo Donor)",
        "address": "Vengamedu, Karur",
        "lat": 10.9682,
        "lng": 78.0811,
    },
]


def seed_showcase_donations(db: Session):
    now = datetime.now(timezone.utc)
    img_dir = UPLOAD_DIR / "food_images"
    conf_dir = UPLOAD_DIR / "confirmations"

    # 1. Seed clearly labelled Demo Donors
    donor_users = {}
    for d in DEMO_DONORS:
        u = db.query(User).filter_by(email=d["email"]).first()
        if not u:
            u = User(
                email=d["email"],
                password_hash=hash_password("DemoDonor@123"),
                full_name=d["full_name"],
                phone=d["phone"],
                role="donor",
                district=d["district"],
                is_active=True,
                is_verified=True,
            )
            db.add(u)
            db.flush()
            db.add(
                DonorProfile(
                    user_id=u.id,
                    donor_type=d["donor_type"],
                    business_name=d["business_name"],
                    address=d["address"],
                    district=d["district"],
                    city=d["city"],
                    latitude=d["lat"],
                    longitude=d["lng"],
                )
            )
        donor_users[d["email"]] = u
    db.commit()

    volunteer = db.query(Volunteer).first()
    admin = db.query(User).filter_by(role="admin").first()

    def find_org(substr: str):
        return db.query(OrganisationProfile).filter(OrganisationProfile.name.ilike(f"%{substr}%")).first()

    # 2. Seed 6 rich donation reports across lifecycle stages
    reports = [
        {
            "donor_email": "annapoorna.demo@foodrescue.local",
            "title": "Fresh Vegetable Biryani Trays (Demo Report)",
            "category": "Cooked rice",
            "description": "Clean commercial stainless-steel catering trays of fresh vegetarian biryani topped with mint, untouched after corporate lunch event.",
            "quantity": 25.0,
            "quantity_unit": "kg",
            "estimated_kg": 25.0,
            "servings_estimate": 75,
            "dietary_type": "vegetarian",
            "prep_offset_min": -45,
            "storage_method": "Hot-held",
            "storage_temp_c": 66.0,
            "packaging_type": "Sealed food-grade stainless trays",
            "handling_info": "Kept hot and covered continuously with food-grade lids; untouched by guests.",
            "pickup_address": "Ramanathapuram Main Road, Coimbatore",
            "district": "Coimbatore",
            "lat": 10.9985,
            "lng": 76.9912,
            "status": "Completed",
            "org_match": "No Food Waste – Coimbatore",
            "offer_status": "Accepted",
            "match_score": 96.5,
            "distance_km": 0.4,
            "image_file": "demo_veg_biryani.jpg",
            "confirm_photo": "demo_handoff_confirm.jpg",
            "confirm_code": "FR4829",
            "remarks": "All 25 kg received hot in sealed stainless trays. Distributed cleanly.",
            "is_emergency": False,
        },
        {
            "donor_email": "madrasspice.demo@foodrescue.local",
            "title": "Sambar Sadham & Curd Rice Packs (Demo Report)",
            "category": "Cooked meals",
            "description": "Hygienically packed sealed food-grade containers of freshly prepared sambar sadham and chilled curd rice from afternoon catering surplus.",
            "quantity": 18.0,
            "quantity_unit": "kg",
            "estimated_kg": 18.0,
            "servings_estimate": 54,
            "dietary_type": "vegetarian",
            "prep_offset_min": -50,
            "storage_method": "Hot-held",
            "storage_temp_c": 64.0,
            "packaging_type": "Sealed food-grade containers",
            "handling_info": "Packed cleanly directly from kitchen vessels before serving.",
            "pickup_address": "Bharati Salai, Royapettah, Chennai",
            "district": "Chennai",
            "lat": 13.0551,
            "lng": 80.2632,
            "status": "Delivered",
            "org_match": "Chennai Food Bank",
            "offer_status": "Accepted",
            "match_score": 94.0,
            "distance_km": 0.3,
            "image_file": "demo_sambar_sadham.jpg",
            "confirm_photo": "demo_handoff_confirm.jpg",
            "confirm_code": "FR7192",
            "remarks": "Delivered to Royapettah collection point; awaiting final recipient tally.",
            "is_emergency": False,
        },
        {
            "donor_email": "kovaitiffin.demo@foodrescue.local",
            "title": "Steamed Idli & Medu Vada Boxes (Demo Report)",
            "category": "Idli and dosa",
            "description": "40 clean catering boxes packed with fluffy steamed idlis, crispy medu vadas, and sealed chutney cups after morning wedding breakfast.",
            "quantity": 40.0,
            "quantity_unit": "meal boxes",
            "estimated_kg": 16.0,
            "servings_estimate": 40,
            "dietary_type": "vegetarian",
            "prep_offset_min": -35,
            "storage_method": "Hot-held",
            "storage_temp_c": 63.0,
            "packaging_type": "Sealed meal boxes",
            "handling_info": "Fresh batch held covered in kitchen warmer; urgent morning pickup requested.",
            "pickup_address": "100 Feet Road, Gandhipuram, Coimbatore",
            "district": "Coimbatore",
            "lat": 11.0183,
            "lng": 76.9685,
            "status": "Pickup Scheduled",
            "org_match": "No Food Waste – Coimbatore",
            "offer_status": "Accepted",
            "match_score": 92.5,
            "distance_km": 3.4,
            "image_file": "demo_idli_vada.jpg",
            "confirm_photo": None,
            "confirm_code": "FR3056",
            "remarks": None,
            "is_emergency": True,
        },
        {
            "donor_email": "cauveryhostel.demo@foodrescue.local",
            "title": "Warm Chapati & Veg Kurma Packs (Demo Report)",
            "category": "Chapati and roti",
            "description": "Neatly folded whole wheat chapatis stacked in foil-lined food-grade trays alongside covered vegetable kurma container.",
            "quantity": 35.0,
            "quantity_unit": "portions",
            "estimated_kg": 12.25,
            "servings_estimate": 35,
            "dietary_type": "vegetarian",
            "prep_offset_min": -40,
            "storage_method": "Hot-held",
            "storage_temp_c": 62.0,
            "packaging_type": "Foil-lined food-grade trays",
            "handling_info": "Covered inside insulated hot-box; collected by volunteer en route to Puthur.",
            "pickup_address": "Puthur High Road, Tiruchirappalli",
            "district": "Tiruchirappalli",
            "lat": 10.8124,
            "lng": 78.6838,
            "status": "Collected",
            "org_match": "Holy Cross Service Society",
            "offer_status": "Accepted",
            "match_score": 81.0,
            "distance_km": 0.4,
            "image_file": "demo_chapati_kurma.jpg",
            "confirm_photo": None,
            "confirm_code": "FR8417",
            "remarks": None,
            "is_emergency": False,
        },
        {
            "donor_email": "marinabakery.demo@foodrescue.local",
            "title": "Surplus Whole Wheat Bread & Buns (Demo Report)",
            "category": "Bakery products",
            "description": "Freshly baked whole wheat loaves, soft dinner rolls, and plain buns arranged inside clear sealed food-grade crates at closing time.",
            "quantity": 10.0,
            "quantity_unit": "kg",
            "estimated_kg": 10.0,
            "servings_estimate": 30,
            "dietary_type": "vegetarian",
            "prep_offset_min": -180,
            "storage_method": "Sealed packaged",
            "storage_temp_c": 24.0,
            "packaging_type": "Clear sealed food-grade crates",
            "handling_info": "Same-day bakery production, individually wrapped and untouched.",
            "pickup_address": "LB Road, Adyar, Chennai",
            "district": "Chennai",
            "lat": 13.0063,
            "lng": 80.2574,
            "status": "Offer Sent",
            "org_match": "No Food Waste – Chennai",
            "offer_status": "Offer Sent",
            "match_score": 88.0,
            "distance_km": 8.1,
            "image_file": "demo_bakery_breads.jpg",
            "confirm_photo": None,
            "confirm_code": None,
            "remarks": None,
            "is_emergency": False,
        },
        {
            "donor_email": "kongucanteen.demo@foodrescue.local",
            "title": "Fresh Bananas, Apples & Oranges Crates (Demo Report)",
            "category": "Fruits",
            "description": "Sorted clean fresh fruit crates leftover from college symposium welcome counter, ready for verification and local donation.",
            "quantity": 15.0,
            "quantity_unit": "kg",
            "estimated_kg": 15.0,
            "servings_estimate": 45,
            "dietary_type": "vegan",
            "prep_offset_min": -60,
            "storage_method": "Room temperature",
            "storage_temp_c": 25.0,
            "packaging_type": "Clean ventilated produce crates",
            "handling_info": "Whole unpeeled fresh fruits inspected and washed cleanly.",
            "pickup_address": "Vengamedu, Karur",
            "district": "Karur",
            "lat": 10.9682,
            "lng": 78.0811,
            "status": "Pending Human Review",
            "org_match": None,
            "offer_status": None,
            "match_score": None,
            "distance_km": None,
            "image_file": "demo_fruits_produce.jpg",
            "confirm_photo": None,
            "confirm_code": None,
            "remarks": None,
            "is_emergency": False,
        },
    ]

    created_count = 0
    for r in reports:
        if db.query(FoodListing).filter_by(title=r["title"]).first():
            continue

        donor = donor_users[r["donor_email"]]
        prep_dt = now + timedelta(minutes=r["prep_offset_min"])
        deadline_dt = now + timedelta(hours=2)

        listing = FoodListing(
            donor_id=donor.id,
            title=r["title"],
            category=r["category"],
            description=r["description"],
            quantity=r["quantity"],
            quantity_unit=r["quantity_unit"],
            estimated_kg=r["estimated_kg"],
            servings_estimate=r["servings_estimate"],
            dietary_type=r["dietary_type"],
            prepared_at=prep_dt,
            storage_method=r["storage_method"],
            storage_temp_c=r["storage_temp_c"],
            packaging_type=r["packaging_type"],
            handling_info=r["handling_info"],
            pickup_address=r["pickup_address"],
            district=r["district"],
            latitude=r["lat"],
            longitude=r["lng"],
            available_from=now - timedelta(minutes=20),
            collection_deadline=deadline_dt,
            donor_contact_name=donor.full_name,
            is_emergency=r["is_emergency"],
            status=r["status"],
        )
        db.add(listing)
        db.flush()

        # Attach photo if present on disk
        img_path = img_dir / r["image_file"]
        actual_img_path = str(img_path) if img_path.exists() else None
        if actual_img_path:
            db.add(
                FoodImage(
                    listing_id=listing.id,
                    file_name=r["image_file"],
                    file_url=f"/uploads/food_images/{r['image_file']}",
                    file_path=actual_img_path,
                    mime_type="image/jpeg",
                    size_bytes=img_path.stat().st_size,
                )
            )

        # Run genuine OpenCV + FSSAI safety screening!
        scr = run_safety_screening(
            category=listing.category,
            description=listing.description,
            prepared_at=listing.prepared_at,
            storage_method=listing.storage_method,
            storage_temp_c=listing.storage_temp_c,
            packaging_type=listing.packaging_type,
            handling_info=listing.handling_info,
            image_path=actual_img_path,
        )
        a_obj = FoodQualityAssessment(
            listing_id=listing.id,
            assessed_by_user_id=donor.id,
            status=scr["status"],
            risk_level=scr["risk_level"],
            hours_since_preparation=scr["hours_since_preparation"],
            reasons=scr["reasons"],
            missing_information=scr["missing_information"],
            potential_risks=scr["potential_risks"],
            recommended_action=scr["recommended_action"],
            image_analysis_summary=scr["image_analysis_summary"],
            rule_checks=scr["rule_checks"],
            confidence_note=scr["confidence_note"],
            requires_human_review=True,
        )
        db.add(a_obj)
        db.flush()

        # Human safety review for matched/completed items
        if r["status"] != "Pending Human Review":
            db.add(
                FoodSafetyReview(
                    listing_id=listing.id,
                    assessment_id=a_obj.id,
                    reviewer_id=admin.id if admin else donor.id,
                    decision="approved_for_matching",
                    checklist={"odour_checked": True, "clean_container": True, "human_verified": True},
                    notes="Demo showcase human check completed before dispatch.",
                )
            )

        # Attach offer & pickup assignment
        if r["org_match"]:
            org = find_org(r["org_match"])
            if org:
                offer = FoodOffer(
                    listing_id=listing.id,
                    organisation_id=org.id,
                    donor_id=donor.id,
                    match_score=r["match_score"],
                    distance_km=r["distance_km"],
                    match_reasons=[
                        f"Located {r['distance_km']} km from donor pickup.",
                        "Matches category and dietary requirements.",
                    ],
                    message=f"Demo showcase donation from {donor.donor_profile.business_name}.",
                    status=r["offer_status"],
                    responded_at=now - timedelta(minutes=15) if r["offer_status"] == "Accepted" else None,
                )
                db.add(offer)
                db.flush()

                if r["offer_status"] == "Accepted" and r["confirm_code"]:
                    pa = PickupAssignment(
                        listing_id=listing.id,
                        offer_id=offer.id,
                        volunteer_id=volunteer.id if (volunteer and r["status"] in ("Collected", "Delivered", "Completed")) else None,
                        organisation_id=org.id,
                        status=r["status"],
                        scheduled_time=now + timedelta(minutes=30) if r["status"] == "Pickup Scheduled" else now - timedelta(minutes=10),
                        confirmation_code=r["confirm_code"],
                        notes="Demo showcase pickup tracking record.",
                    )
                    db.add(pa)
                    db.flush()

                    if r["confirm_photo"] and (conf_dir / r["confirm_photo"]).exists():
                        db.add(
                            CollectionConfirmation(
                                assignment_id=pa.id,
                                confirmed_by_user_id=volunteer.user_id if volunteer else donor.id,
                                confirmation_code_used=r["confirm_code"],
                                photo_url=f"/uploads/confirmations/{r['confirm_photo']}",
                                recipient_remarks=r["remarks"],
                                quantity_received_kg=r["estimated_kg"],
                                meals_served_estimate=r["servings_estimate"],
                                confirmed_at=now - timedelta(minutes=5),
                            )
                        )
        created_count += 1

    db.commit()
    return {"demo_donors": len(donor_users), "new_reports_created": created_count}
