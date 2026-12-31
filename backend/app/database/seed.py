from datetime import datetime, timedelta, timezone
import random
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.geospatial.tn_districts import TAMIL_NADU_DISTRICTS
from app.models.all_models import (
    DistrictDirectoryCoverage,
    DonorProfile,
    FoodSurplusHistory,
    OrganisationContact,
    OrganisationFoodPreference,
    OrganisationProfile,
    OrganisationSource,
    User,
    Volunteer,
)
from app.ai.surplus_model import train_and_evaluate


def recalculate_district_coverage(db: Session):
    """Recompute accurate coverage counts for all 38 Tamil Nadu districts from real DB records."""
    orgs = (
        db.query(OrganisationProfile)
        .filter(OrganisationProfile.verification_status != "Rejected")
        .all()
    )
    by_dist = {}
    for o in orgs:
        by_dist.setdefault(o.district.lower(), []).append(o)

    coverages = db.query(DistrictDirectoryCoverage).all()
    now = datetime.now(timezone.utc)
    for cov in coverages:
        list_o = by_dist.get(cov.district.lower(), [])
        total = len(list_o)
        verified = sum(1 for o in list_o if o.verification_status == "Verified")
        pending = sum(
            1
            for o in list_o
            if o.verification_status in ("Pending Verification", "Official Source", "Publicly Listed")
        )
        cooked = sum(
            1
            for o in list_o
            if o.food_preferences and o.food_preferences.accepts_cooked_food is True
        )
        packaged = sum(
            1
            for o in list_o
            if o.food_preferences and o.food_preferences.accepts_packaged_food is True
        )
        phones = sum(
            1
            for o in list_o
            if any(c.phone_primary for c in o.contacts)
        )
        missing = sum(
            1
            for o in list_o
            if (not o.contacts or not any(c.phone_primary for c in o.contacts))
            or o.latitude is None
            or o.longitude is None
            or not (o.food_preferences and o.food_preferences.acceptance_confirmed)
        )

        cov.total_discovered = total
        cov.verified_count = verified
        cov.pending_count = pending
        cov.accepts_cooked_count = cooked
        cov.accepts_packaged_count = packaged
        cov.confirmed_phone_count = phones
        cov.missing_info_count = missing
        if total >= 4 and phones >= 3:
            cov.coverage_level = "adequate"
        elif total >= 2:
            cov.coverage_level = "moderate"
        elif total == 1:
            cov.coverage_level = "low"
        else:
            cov.coverage_level = "none"
        cov.last_updated_at = now
    db.commit()


# Authentic publicly documented Tamil Nadu organisations (sourced from FSSAI IFSA,
# tn.gov.in, *.nic.in portals, diocese registries, and official organisation websites).
# Details not publicly confirmed are left as None ("Not publicly available").
AUTHENTIC_TN_ORGS = [
    # --- COIMBATORE ---
    {
        "name": "No Food Waste – Coimbatore Headquarters",
        "name_ta": "நோ ஃபுட் வேஸ்ட் – கோயம்புத்தூர் தலைமையகம்",
        "category": "Food Bank",
        "description": "Surplus food recovery NGO operating collection vans and Food & Beverage ATMs across Tamil Nadu.",
        "full_address": "No. 4, Kothari Layout, 1st Street, Ramanathapuram, Coimbatore – 641045",
        "district": "Coimbatore",
        "taluk": "Coimbatore South",
        "city": "Coimbatore",
        "pin_code": "641045",
        "latitude": 10.9968,
        "longitude": 76.9935,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Ramanathapuram, Coimbatore) — verify exact pickup gate by phone",
        "website": "https://nofoodwaste.org",
        "phone_primary": "+91 90877 90877",
        "email": "info@nofoodwaste.org",
        "contact_person": "Padmanaban Gopalan (IFSA listed contact)",
        "collection_timings": "Helpline-coordinated pickup (confirm current slot by phone)",
        "pickup_preference": "Both",
        "availability_status": "available",
        "verification_status": "Official Source",
        "source_name": "FSSAI Save Food Share Food (IFSA)",
        "source_url": "https://sharefood.eatrightindia.gov.in/",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": True,
        "accepts_dry_groceries": True,
        "accepts_bakery": True,
        "accepts_fruits_vegetables": True,
        "accepted_categories": ["Cooked rice", "Cooked meals", "Chapati and roti", "Idli and dosa", "Catering surplus", "Bakery products", "Packaged food", "Dry groceries", "Fruits", "Vegetables", "Snacks"],
        "dietary_preferences": ["vegetarian", "non-vegetarian", "vegan"],
        "receiving_capacity_kg": 250.0,
        "receiving_capacity_meals": 750,
    },
    {
        "name": "Food Bank India – Coimbatore Chapter",
        "name_ta": "ஃபுட் பேங்க் இந்தியா – கோயம்புத்தூர்",
        "category": "Food Bank",
        "description": "FSSAI IFSA-listed food recovery initiative coordinating surplus food redistribution.",
        "full_address": None,
        "district": "Coimbatore",
        "taluk": "Coimbatore North",
        "city": "Coimbatore",
        "pin_code": None,
        "latitude": None,
        "longitude": None,
        "coordinates_verified": False,
        "geocode_note": "Exact street address not publicly confirmed on IFSA list — excluded from precise radius ranking",
        "website": None,
        "phone_primary": "+91 90036 61122",
        "email": "snehamohandoss@gmail.com",
        "contact_person": "Ms. Sneha (IFSA listed contact)",
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "FSSAI Save Food Share Food (IFSA)",
        "source_url": "https://sharefood.eatrightindia.gov.in/",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": True,
        "accepts_dry_groceries": True,
        "accepted_categories": ["Cooked meals", "Cooked rice", "Packaged food", "Dry groceries"],
        "dietary_preferences": ["vegetarian", "vegan"],
    },
    {
        "name": "Nizhal Maiyam",
        "name_ta": "நிழல் மையம்",
        "category": "Community Kitchen",
        "description": "FSSAI IFSA-listed freshly cooked food recovery partner in Coimbatore.",
        "full_address": None,
        "district": "Coimbatore",
        "taluk": "Coimbatore South",
        "city": "Coimbatore",
        "pin_code": None,
        "latitude": None,
        "longitude": None,
        "coordinates_verified": False,
        "geocode_note": "Exact street address not publicly confirmed on IFSA list — excluded from precise radius ranking",
        "website": None,
        "phone_primary": "+91 98650 93251",
        "email": None,
        "contact_person": "Mr. Murugan (IFSA listed contact)",
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "FSSAI Save Food Share Food (IFSA)",
        "source_url": "https://sharefood.eatrightindia.gov.in/",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": ["Cooked meals", "Cooked rice", "Idli and dosa", "Chapati and roti"],
        "dietary_preferences": [],
    },
    {
        "name": "Shanti Ashram (Kovaipudur)",
        "name_ta": "சாந்தி ஆசிரமம் (கோவைப்புதூர்)",
        "category": "Charitable Trust",
        "description": "Community public health, child welfare, and social service institution in Kovaipudur, Coimbatore.",
        "full_address": "Shanti Ashram Road, P-Block, Kovaipudur, Coimbatore – 641028",
        "district": "Coimbatore",
        "taluk": "Madukkarai",
        "city": "Kovaipudur",
        "pin_code": "641028",
        "latitude": 10.9412,
        "longitude": 76.9355,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Kovaipudur) — confirm gate & acceptance policy by phone",
        "website": "https://www.icphhealth.org/",
        "phone_primary": "+91 422 2605550",
        "phone_alt": "+91 422 2605051",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.icphhealth.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "Sharanalayam – Kinathukadavu",
        "name_ta": "சரணாலயம் – கிணத்துக்கடவு",
        "category": "Children's Home",
        "description": "Charitable home supporting children and vulnerable residents in Coimbatore district.",
        "full_address": "221/2A1, Singarampalayam Pirivu, Coimbatore Main Road, Kinathukadavu, Coimbatore – 642109",
        "district": "Coimbatore",
        "taluk": "Kinathukadavu",
        "city": "Kinathukadavu",
        "pin_code": "642109",
        "latitude": 10.8224,
        "longitude": 77.0221,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Kinathukadavu) — confirm exact address by phone",
        "website": "https://www.sharanalayam.org/",
        "phone_primary": "+91 98422 54204",
        "phone_alt": "+91 94425 74204",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.sharanalayam.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- CHENNAI ---
    {
        "name": "Chennai Food Bank",
        "name_ta": "சென்னை ஃபுட் பேங்க்",
        "category": "Food Bank",
        "description": "Dedicated food bank coordinating food supplies and surplus meal redistribution in Chennai.",
        "full_address": "No. 202, 1st Floor, Bharati Salai, Opp. to Amir Mahal, Royapettah, Chennai – 600014",
        "district": "Chennai",
        "taluk": "Mylapore",
        "city": "Royapettah",
        "pin_code": "600014",
        "latitude": 13.0539,
        "longitude": 80.2647,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Bharati Salai, Royapettah) — verify exact entrance by phone",
        "website": "https://foodbankchennai.in/",
        "phone_primary": "+91 44 4212 8153",
        "phone_alt": "+91 98841 36759",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "Both",
        "availability_status": "available",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://foodbankchennai.in/",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": True,
        "accepts_dry_groceries": True,
        "accepts_bakery": True,
        "accepts_fruits_vegetables": True,
        "accepted_categories": ["Cooked rice", "Cooked meals", "Packaged food", "Dry groceries", "Bakery products", "Fruits", "Vegetables"],
        "dietary_preferences": ["vegetarian", "vegan"],
        "receiving_capacity_kg": 180.0,
        "receiving_capacity_meals": 500,
    },
    {
        "name": "No Food Waste – Chennai Chapter",
        "name_ta": "நோ ஃபுட் வேஸ்ட் – சென்னை",
        "category": "Food Bank",
        "description": "Active Chennai regional chapter collecting surplus food from weddings, events, and restaurants.",
        "full_address": "Medavakkam Main Road, Madipakkam, Chennai – 600091",
        "district": "Chennai",
        "taluk": "Sholinganallur",
        "city": "Madipakkam",
        "pin_code": "600091",
        "latitude": 12.9647,
        "longitude": 80.1961,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Madipakkam, Chennai) — call helpline for pickup dispatch",
        "website": "https://nofoodwastechennai.ngo",
        "phone_primary": "+91 90877 90877",
        "email": "info@nofoodwaste.org",
        "collection_timings": "Helpline-coordinated pickup (confirm slot by phone)",
        "pickup_preference": "Both",
        "availability_status": "available",
        "verification_status": "Official Source",
        "source_name": "FSSAI Save Food Share Food (IFSA)",
        "source_url": "https://nofoodwastechennai.ngo",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": True,
        "accepts_dry_groceries": True,
        "accepts_bakery": True,
        "accepts_fruits_vegetables": True,
        "accepted_categories": ["Cooked rice", "Cooked meals", "Chapati and roti", "Idli and dosa", "Catering surplus", "Bakery products", "Packaged food", "Dry groceries", "Snacks"],
        "dietary_preferences": ["vegetarian", "non-vegetarian", "vegan"],
        "receiving_capacity_kg": 300.0,
        "receiving_capacity_meals": 900,
    },
    {
        "name": "Udavum Karangal",
        "name_ta": "உதவும் கரங்கள்",
        "category": "Orphanage",
        "description": "Established social welfare organisation running children's homes, elderly care, and destitute support.",
        "full_address": "460, NSK Nagar, Arumbakkam, Chennai – 600106",
        "district": "Chennai",
        "taluk": "Aminjikarai",
        "city": "Arumbakkam",
        "pin_code": "600106",
        "latitude": 13.0722,
        "longitude": 80.2121,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (NSK Nagar, Arumbakkam) — confirm food acceptance policy before dispatch",
        "website": "https://www.myhelpinghands.org",
        "phone_primary": "+91 44 2621 6321",
        "phone_alt": "+91 44 2621 6421",
        "email": "udavumkarangal@gmail.com",
        "collection_timings": None,
        "pickup_preference": "Drop-off",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.myhelpinghands.org",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "The Banyan – Mogappair",
        "name_ta": "தி பேன்யன் – முகப்பேர்",
        "category": "Homeless Shelter",
        "description": "Mental health recovery and homeless care organisation serving vulnerable adults.",
        "full_address": "Plot No. 1020-22, 6th Main Road, Mogappair Eri Scheme, Mogappair, Chennai – 600037",
        "district": "Chennai",
        "taluk": "Ambattur",
        "city": "Mogappair",
        "pin_code": "600037",
        "latitude": 13.0846,
        "longitude": 80.1753,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Mogappair Eri Scheme) — confirm food donation policy by phone",
        "website": "https://thebanyan.org",
        "phone_primary": "+91 96771 21099",
        "email": "contact@thebanyan.org",
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://thebanyan.org",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "Sevalaya (Administrative Office)",
        "name_ta": "சேவாலயா",
        "category": "Registered NGO",
        "description": "Registered charity serving underprivileged children, destitute elders, and rural communities.",
        "full_address": "F-2, First Floor, 12, Pushkarani Apartment, Ananda Road, Alwarpet, Chennai – 600018",
        "district": "Chennai",
        "taluk": "Mylapore",
        "city": "Alwarpet",
        "pin_code": "600018",
        "latitude": 13.0338,
        "longitude": 80.2518,
        "coordinates_verified": False,
        "geocode_note": "Administrative office coordinates (Alwarpet) — confirm campus drop-off location & food acceptance",
        "website": "https://sevalaya.org/",
        "phone_primary": "+91 97109 07675",
        "phone_alt": "+91 99414 50444",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://sevalaya.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "Little Drops Public Charitable Trust",
        "name_ta": "லிட்டில் டிராப்ஸ் அறக்கட்டளை",
        "category": "Old-Age Home",
        "description": "Charitable trust caring for abandoned senior citizens and destitute persons.",
        "full_address": "No. 1, Kalluri Salai, Koluthuvanchery, Paraniputhur Post, Chennai – 600122",
        "district": "Chennai",
        "taluk": "Maduravoyal",
        "city": "Paraniputhur",
        "pin_code": "600122",
        "latitude": 13.0315,
        "longitude": 80.1325,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Paraniputhur) — confirm food acceptance policy by phone",
        "website": "https://littledrops.org.in/",
        "phone_primary": "+91 98840 80862",
        "phone_alt": "+91 91766 23342",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://littledrops.org.in/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- CHENGALPATTU ---
    {
        "name": "Good Life Centre – Tambaram West",
        "name_ta": "குட் லைஃப் சென்டர் – தாம்பரம்",
        "category": "Children's Home",
        "description": "Long-standing residential home for children and youth in Tambaram.",
        "full_address": "7-B, Loganathan Street, Near Vidya Theatre, Tambaram West, Chennai – 600045",
        "district": "Chengalpattu",
        "taluk": "Tambaram",
        "city": "Tambaram West",
        "pin_code": "600045",
        "latitude": 12.9249,
        "longitude": 80.1000,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Tambaram West) — confirm exact acceptance policy before visiting",
        "website": "https://goodlifecentre.org/",
        "phone_primary": "+91 44 2226 4151",
        "phone_alt": "+91 44 2226 4152",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "Drop-off",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://goodlifecentre.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- TIRUPPUR ---
    {
        "name": "Feed The Homeless and Hungry Food Bank",
        "name_ta": "வீடற்றோர் மற்றும் பசியால் வாடுவோர் உணவு வங்கி",
        "category": "Food Bank",
        "description": "FSSAI IFSA-listed food recovery partner in Tiruppur.",
        "full_address": None,
        "district": "Tiruppur",
        "taluk": "Tiruppur South",
        "city": "Tiruppur",
        "pin_code": None,
        "latitude": None,
        "longitude": None,
        "coordinates_verified": False,
        "geocode_note": "Exact street address not publicly confirmed on IFSA list — excluded from precise radius ranking",
        "website": None,
        "phone_primary": "+91 96009 64125",
        "email": "kaviforme@gmail.com",
        "contact_person": "Ms. Kavita (IFSA listed contact)",
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "FSSAI Save Food Share Food (IFSA)",
        "source_url": "https://sharefood.eatrightindia.gov.in/",
        "acceptance_confirmed": True,
        "accepts_cooked_food": True,
        "accepts_packaged_food": True,
        "accepts_dry_groceries": True,
        "accepted_categories": ["Cooked meals", "Cooked rice", "Packaged food", "Dry groceries"],
        "dietary_preferences": [],
    },
    {
        "name": "Sivasharmila Old Age Home (Integrated Complex)",
        "name_ta": "சிவசர்மிலா முதியோர் இல்லம்",
        "category": "Old-Age Home",
        "description": "Listed on the Tiruppur District official portal social welfare directory.",
        "full_address": "Thiruvalluvar Nagar, Near Govt. High School, Periyaiyapalayam, Thirumuruganpoondi, Avinashi, Tiruppur – 641654",
        "district": "Tiruppur",
        "taluk": "Avinashi",
        "city": "Avinashi",
        "pin_code": "641654",
        "latitude": 11.1670,
        "longitude": 77.3161,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Thirumuruganpoondi, Avinashi) — confirm acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 99945 56666",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "Tamil Nadu District Administration Portals",
        "source_url": "https://tiruppur.nic.in",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- MADURAI ---
    {
        "name": "Anbagam – Madurai",
        "name_ta": "அன்பகம் – மதுரை",
        "category": "Disability Support Home",
        "description": "Institution supporting differently abled children on Race Course Road, Madurai.",
        "full_address": "Race Course Road, Madurai – 625002",
        "district": "Madurai",
        "taluk": "Madurai North",
        "city": "Madurai",
        "pin_code": "625002",
        "latitude": 9.9389,
        "longitude": 78.1376,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Race Course Road, Madurai) — confirm food acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 452 253 9040",
        "phone_alt": "+91 94890 92707",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Publicly Available Directories",
        "source_url": None,
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- DINDIGUL ---
    {
        "name": "DHAN Karunai Illam Trust",
        "name_ta": "தன் கருணை இல்லம் அறக்கட்டளை",
        "category": "Children's Home",
        "description": "Children's home and educational support centre in Nilakottai, Dindigul district.",
        "full_address": "N. Pudupatti, Jean Watson Nagar, Nilakottai, Dindigul – 624208",
        "district": "Dindigul",
        "taluk": "Nilakottai",
        "city": "Nilakottai",
        "pin_code": "624208",
        "latitude": 10.1656,
        "longitude": 77.8548,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Nilakottai) — contact number not publicly verified",
        "website": "https://www.karunai-illam.org/",
        "phone_primary": None,
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Contact Unavailable",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.karunai-illam.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- TIRUCHIRAPPALLI ---
    {
        "name": "Holy Cross Service Society – Tiruchirappalli",
        "name_ta": "ஹோலி கிராஸ் சர்வீஸ் சொசைட்டி – திருச்சிராப்பள்ளி",
        "category": "Registered NGO",
        "description": "Community welfare and developmental organisation in Puthur, Tiruchirappalli.",
        "full_address": "Plot No. 3, Ettupattai Compound, Behind Govt. Hospital, Puthur, Tiruchirappalli – 620017",
        "district": "Tiruchirappalli",
        "taluk": "Tiruchirappalli West",
        "city": "Puthur",
        "pin_code": "620017",
        "latitude": 10.8154,
        "longitude": 78.6815,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Puthur, Trichy) — confirm food acceptance policy by phone",
        "website": "https://www.hcsstrichy.in/",
        "phone_primary": "+91 431 402 0620",
        "phone_alt": "+91 99524 06765",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.hcsstrichy.in/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "St. Mary's Home (Melapudur)",
        "name_ta": "செயின்ட் மேரிஸ் இல்லம் (மேலபுதூர்)",
        "category": "Children's Home",
        "description": "Institutional care home listed on the Tiruchirappalli Diocese social welfare registry.",
        "full_address": "Melapudur, Tiruchirappalli",
        "district": "Tiruchirappalli",
        "taluk": "Tiruchirappalli East",
        "city": "Melapudur",
        "pin_code": "620001",
        "latitude": 10.8055,
        "longitude": 78.6865,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Melapudur, Trichy) — confirm exact address & acceptance by phone",
        "website": None,
        "phone_primary": "+91 431 240 1631",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Publicly Available Directories",
        "source_url": "https://trichydiocese.org",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- SALEM ---
    {
        "name": "Don Bosco Anbu Illam – Salem",
        "name_ta": "டான் போஸ்கோ அன்பு இல்லம் – சேலம்",
        "category": "Children's Home",
        "description": "Social service society supporting children, youth, and marginalised communities in Salem.",
        "full_address": None,
        "district": "Salem",
        "taluk": "Salem",
        "city": "Salem",
        "pin_code": None,
        "latitude": 11.6643,
        "longitude": 78.1460,
        "coordinates_verified": False,
        "geocode_note": "District HQ reference only — confirm exact street address & phone via official website",
        "website": "https://dbaisalem.com",
        "phone_primary": None,
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Contact Unavailable",
        "source_name": "Official Organisation Websites",
        "source_url": "https://dbaisalem.com",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- ERODE ---
    {
        "name": "N.L. Karunai Illam – Erode",
        "name_ta": "என்.எல். கருணை இல்லம் – ஈரோடு",
        "category": "Old-Age Home",
        "description": "Old-age home listed in Government of Tamil Nadu senior citizen home records.",
        "full_address": "Near K.K. Nagar Arch, Chennimalai Road, Erode – 638009",
        "district": "Erode",
        "taluk": "Erode",
        "city": "Erode",
        "pin_code": "638009",
        "latitude": 11.3180,
        "longitude": 77.7050,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Chennimalai Road, Erode) — verify exact gate & food policy by phone",
        "website": None,
        "phone_primary": "+91 424 227 7508",
        "phone_alt": "+91 99946 36954",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "Tamil Nadu Social Welfare & Dept Records",
        "source_url": "https://www.tn.gov.in",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- VELLORE ---
    {
        "name": "Nirmal Hriday Old Age Home – Vellore",
        "name_ta": "நிர்மல் ஹிருதய் முதியோர் இல்லம் – வேலூர்",
        "category": "Old-Age Home",
        "description": "Senior citizen care home located in Shenbakkam, Vellore.",
        "full_address": "No. 9, Madha Koil Street, Shenbakkam, Vellore – 632008",
        "district": "Vellore",
        "taluk": "Vellore",
        "city": "Shenbakkam",
        "pin_code": "632008",
        "latitude": 12.9052,
        "longitude": 79.1045,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Shenbakkam, Vellore) — confirm food acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 416 229 0457",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Publicly Available Directories",
        "source_url": None,
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "Vallalar Mudhiyor Illam – Vellore",
        "name_ta": "வள்ளலார் முதியோர் இல்லம் – வேலூர்",
        "category": "Old-Age Home",
        "description": "Old-age home serving elderly residents in Velapadi, Vellore.",
        "full_address": "13, Vinayagam Salai, Servai Munusamy Nagar, Velapadi, Vellore – 632001",
        "district": "Vellore",
        "taluk": "Vellore",
        "city": "Velapadi",
        "pin_code": "632001",
        "latitude": 12.9065,
        "longitude": 79.1398,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Velapadi, Vellore) — confirm food acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 416 222 3560",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Publicly Available Directories",
        "source_url": None,
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- KARUR ---
    {
        "name": "Candle Trust – Kulithalai",
        "name_ta": "கேன்டில் அறக்கட்டளை – குளித்தலை",
        "category": "Orphanage",
        "description": "Registered children's home and charitable trust listed in the Karur district directory.",
        "full_address": "Peralamman Koil Street, Kulithalai, Karur – 639104",
        "district": "Karur",
        "taluk": "Kulithalai",
        "city": "Kulithalai",
        "pin_code": "639104",
        "latitude": 10.9333,
        "longitude": 78.4167,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Kulithalai, Karur) — confirm food acceptance policy by phone",
        "website": "https://www.candletrust.org",
        "phone_primary": "+91 90927 07226",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "Tamil Nadu District Administration Portals",
        "source_url": "https://karur.nic.in",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "CSI Shanthinilayam – Karur",
        "name_ta": "சி.எஸ்.ஐ. சாந்திநிலையம் – கரூர்",
        "category": "Destitute Home",
        "description": "Listed on the official Karur District administration NGO directory.",
        "full_address": "Vengamedu, Karur – 639006",
        "district": "Karur",
        "taluk": "Karur",
        "city": "Vengamedu",
        "pin_code": "639006",
        "latitude": 10.9718,
        "longitude": 78.0825,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Vengamedu, Karur) — confirm acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 98432 50123",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "Tamil Nadu District Administration Portals",
        "source_url": "https://karur.nic.in",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- TIRUNELVELI ---
    {
        "name": "Saranalayam – Tirunelveli",
        "name_ta": "சரணாலயம் – திருநெல்வேலி",
        "category": "Charitable Trust",
        "description": "Social welfare and care institution serving vulnerable persons in Tirunelveli.",
        "full_address": "Babuji Nagar, Balabagya Nagar South, Tirunelveli – 627001",
        "district": "Tirunelveli",
        "taluk": "Tirunelveli",
        "city": "Tirunelveli",
        "pin_code": "627001",
        "latitude": 8.7245,
        "longitude": 77.6970,
        "coordinates_verified": False,
        "geocode_note": "Locality-level coordinates (Tirunelveli) — confirm food acceptance policy by phone",
        "website": "https://www.saranalayam.org/",
        "phone_primary": "+91 75984 55444",
        "phone_alt": "+91 462 232 1169",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.saranalayam.org/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- KANNIYAKUMARI ---
    {
        "name": "Rojavanam Senior Citizens Care & Protection Centre",
        "name_ta": "ரோஜாவனம் முதியோர் பராமரிப்பு மையம்",
        "category": "Old-Age Home",
        "description": "Registered senior citizens care centre in Nagercoil, Kanniyakumari district.",
        "full_address": "No. 41, Vellalar Colony West, Nagercoil, Kanniyakumari – 629001",
        "district": "Kanniyakumari",
        "taluk": "Agastheeswaram",
        "city": "Nagercoil",
        "pin_code": "629001",
        "latitude": 8.1833,
        "longitude": 77.4119,
        "coordinates_verified": False,
        "geocode_note": "City-level coordinates (Nagercoil) — confirm gate & acceptance policy by phone",
        "website": "https://www.rojavanam.org",
        "phone_primary": "+91 4652 221 356",
        "phone_alt": "+91 94448 61356",
        "email": "rojavanam.trust123@gmail.com",
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.rojavanam.org",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    {
        "name": "Home for the Aged (Pilankalai)",
        "name_ta": "முதியோர் இல்லம் (பிலாங்காலை)",
        "category": "Old-Age Home",
        "description": "Listed under Government of Tamil Nadu state-grant old age homes.",
        "full_address": "Pilankalai, Mekkamandapam, Kanniyakumari – 629166",
        "district": "Kanniyakumari",
        "taluk": "Kalkulam",
        "city": "Mekkamandapam",
        "pin_code": "629166",
        "latitude": 8.2735,
        "longitude": 77.3112,
        "coordinates_verified": False,
        "geocode_note": "Town-level coordinates (Mekkamandapam) — confirm food acceptance policy by phone",
        "website": None,
        "phone_primary": "+91 4651 648 523",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Official Source",
        "source_name": "Tamil Nadu Social Welfare & Dept Records",
        "source_url": "https://www.tn.gov.in",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
    # --- CUDDALORE ---
    {
        "name": "Saranalayam Charitable & Educational Trust – Cuddalore",
        "name_ta": "சரணாலயம் அறக்கட்டளை – கடலூர்",
        "category": "Charitable Trust",
        "description": "Registered trust serving communities in Cuddalore district.",
        "full_address": "Collector Office, Room No. 307, Second Floor, Cuddalore – 607001",
        "district": "Cuddalore",
        "taluk": "Cuddalore",
        "city": "Cuddalore",
        "pin_code": "607001",
        "latitude": 11.7480,
        "longitude": 79.7714,
        "coordinates_verified": False,
        "geocode_note": "Area-level coordinates (Cuddalore Collectorate) — confirm operational receiving point by phone",
        "website": "https://www.saranalayamtrust.org.in/",
        "phone_primary": "+91 4142 230 107",
        "phone_alt": "+91 80563 35180",
        "email": None,
        "collection_timings": None,
        "pickup_preference": "To be confirmed",
        "availability_status": "unconfirmed",
        "verification_status": "Publicly Listed",
        "source_name": "Official Organisation Websites",
        "source_url": "https://www.saranalayamtrust.org.in/",
        "acceptance_confirmed": False,
        "accepts_cooked_food": None,
        "accepts_packaged_food": None,
        "accepts_dry_groceries": None,
        "accepted_categories": [],
        "dietary_preferences": [],
    },
]


def seed_database(db: Session):
    """Idempotently populate reference districts, sources, authentic TN orgs, demo accounts & demo ML history."""
    now = datetime.now(timezone.utc)

    # 1. All 38 Tamil Nadu districts
    for d in TAMIL_NADU_DISTRICTS:
        existing = db.query(DistrictDirectoryCoverage).filter_by(district=d["name"]).first()
        if not existing:
            db.add(
                DistrictDirectoryCoverage(
                    district=d["name"],
                    district_ta=d["name_ta"],
                    hq_lat=d["hq_lat"],
                    hq_lng=d["hq_lng"],
                    pin_prefixes=d["pin_prefixes"],
                    taluks=d["taluks"],
                    official_portal=d["official_portal"],
                )
            )
    db.commit()

    # 2. Provenance sources
    source_defs = [
        ("FSSAI Save Food Share Food (IFSA)", "fssai", "https://sharefood.eatrightindia.gov.in/", "Indian Food Sharing Alliance food recovery directory", "official"),
        ("Tamil Nadu Social Welfare & Dept Records", "government", "https://www.tn.gov.in", "Government of Tamil Nadu social welfare and state-grant home records", "official"),
        ("Tamil Nadu District Administration Portals", "government", "https://www.tn.gov.in/district-websites", "Official district collectorate .nic.in portals across 38 TN districts", "official"),
        ("NGO Darpan (NITI Aayog)", "ngo_darpan", "https://ngodarpan.gov.in", "Government of India voluntary sector portal", "verified_registry"),
        ("Official Organisation Websites", "official_website", None, "Details verified against the organisation's own public website", "public"),
        ("Publicly Available Directories", "public_directory", None, "Public welfare & diocese directories — requires direct phone confirmation", "public"),
        ("Organisation Self-Registration", "self_registration", None, "Submitted directly by the organisation via FoodRescue AI portal", "community"),
    ]
    source_map = {}
    for name, stype, url, desc, trust in source_defs:
        src = db.query(OrganisationSource).filter_by(source_name=name).first()
        if not src:
            src = OrganisationSource(
                source_name=name,
                source_type=stype,
                base_url=url,
                description=desc,
                trust_level=trust,
                last_checked_at=now,
            )
            db.add(src)
            db.flush()
        source_map[name] = src
    db.commit()

    # 3. Demo user accounts (clearly marked as demo accounts for all 4 roles)
    demo_users = [
        ("admin@foodrescue.local", "Admin@123", "FoodRescue TN Admin", "admin", "Chennai"),
        ("donor@foodrescue.local", "Donor@123", "Demo Restaurant Donor", "donor", "Chennai"),
        ("org@foodrescue.local", "Org@123", "Demo Receiving Org Coordinator", "organisation", "Coimbatore"),
        ("volunteer@foodrescue.local", "Volunteer@123", "Demo Pickup Volunteer", "volunteer", "Chennai"),
    ]
    user_map = {}
    for email, pwd, full_name, role, dist in demo_users:
        u = db.query(User).filter_by(email=email).first()
        if not u:
            u = User(
                email=email,
                password_hash=hash_password(pwd),
                full_name=full_name,
                role=role,
                district=dist,
                is_active=True,
                is_verified=True,
            )
            db.add(u)
            db.flush()
            if role == "donor":
                db.add(
                    DonorProfile(
                        user_id=u.id,
                        donor_type="Restaurant",
                        business_name="Demo Kitchen (Test Account)",
                        district="Chennai",
                        city="Chennai",
                        latitude=13.0604,
                        longitude=80.2496,
                    )
                )
            elif role == "volunteer":
                db.add(
                    Volunteer(
                        user_id=u.id,
                        district="Chennai",
                        vehicle_type="Two-wheeler",
                        availability_hours="09:00 AM – 09:00 PM",
                        is_available=True,
                        latitude=13.0604,
                        longitude=80.2496,
                    )
                )
        user_map[role] = u
    db.commit()

    # 4. Authentic Tamil Nadu Organisations (idempotent by name)
    for item in AUTHENTIC_TN_ORGS:
        existing = db.query(OrganisationProfile).filter_by(name=item["name"]).first()
        if existing:
            continue
        src = source_map.get(item["source_name"])
        org = OrganisationProfile(
            source_id=src.id if src else None,
            owner_user_id=user_map["organisation"].id if item["name"].startswith("No Food Waste – Coimbatore") else None,
            name=item["name"],
            name_ta=item.get("name_ta"),
            category=item["category"],
            description=item.get("description"),
            full_address=item.get("full_address"),
            district=item["district"],
            taluk=item.get("taluk"),
            city=item.get("city"),
            pin_code=item.get("pin_code"),
            latitude=item.get("latitude"),
            longitude=item.get("longitude"),
            coordinates_verified=item.get("coordinates_verified", False),
            geocode_note=item.get("geocode_note"),
            website=item.get("website"),
            receiving_capacity_kg=item.get("receiving_capacity_kg"),
            receiving_capacity_meals=item.get("receiving_capacity_meals"),
            collection_timings=item.get("collection_timings"),
            pickup_preference=item.get("pickup_preference", "To be confirmed"),
            availability_status=item.get("availability_status", "unconfirmed"),
            verification_status=item["verification_status"],
            data_confidence="medium" if item.get("source_url") else "low",
            source_url=item.get("source_url"),
            source_label=item["source_name"],
            is_demo_data=False,
            last_verified_at=None,
        )
        db.add(org)
        db.flush()

        db.add(
            OrganisationContact(
                organisation_id=org.id,
                contact_person=item.get("contact_person"),
                phone_primary=item.get("phone_primary"),
                phone_alt=item.get("phone_alt"),
                email=item.get("email"),
                whatsapp_verified=False,
                is_publicly_listed=True,
                is_phone_confirmed=False,
            )
        )
        db.add(
            OrganisationFoodPreference(
                organisation_id=org.id,
                acceptance_confirmed=item.get("acceptance_confirmed", False),
                accepts_cooked_food=item.get("accepts_cooked_food"),
                accepts_packaged_food=item.get("accepts_packaged_food"),
                accepts_dry_groceries=item.get("accepts_dry_groceries"),
                accepts_bakery=item.get("accepts_bakery"),
                accepts_fruits_vegetables=item.get("accepts_fruits_vegetables"),
                accepted_categories=item.get("accepted_categories", []),
                dietary_preferences=item.get("dietary_preferences", []),
                max_quantity_kg=item.get("receiving_capacity_kg"),
            )
        )
    db.commit()

    # 5. Clearly labelled demonstration dataset for ML Surplus Prediction (Random Forest)
    hist_count = db.query(FoodSurplusHistory).count()
    if hist_count == 0:
        rng = random.Random(2026)
        event_types = ["Regular Day", "Weekend", "Wedding", "Festival", "Corporate", "College Event"]
        cats = ["Cooked rice", "Cooked meals", "Idli and dosa", "Chapati and roti", "Catering surplus", "Bakery products"]
        base_date = datetime(2026, 7, 1)
        demo_rows = []
        for i in range(140):
            dt = base_date + timedelta(days=i % 120)
            dow = dt.weekday()
            ev = rng.choice(event_types)
            cat = rng.choice(cats)
            if ev in ("Wedding", "Festival"):
                cust = rng.randint(250, 900)
                prep = round(cust * rng.uniform(0.38, 0.52), 1)
                waste_ratio = rng.uniform(0.14, 0.28)
            elif ev == "Corporate":
                cust = rng.randint(80, 320)
                prep = round(cust * rng.uniform(0.32, 0.44), 1)
                waste_ratio = rng.uniform(0.08, 0.19)
            elif ev == "Weekend":
                cust = rng.randint(100, 360)
                prep = round(cust * rng.uniform(0.34, 0.46), 1)
                waste_ratio = rng.uniform(0.09, 0.21)
            elif ev == "College Event":
                cust = rng.randint(150, 500)
                prep = round(cust * rng.uniform(0.34, 0.45), 1)
                waste_ratio = rng.uniform(0.11, 0.24)
            else:
                cust = rng.randint(40, 180)
                prep = round(cust * rng.uniform(0.30, 0.40), 1)
                waste_ratio = rng.uniform(0.05, 0.15)
            leftover = round(max(1.0, prep * waste_ratio + rng.gauss(0, 1.2)), 1)
            leftover = min(leftover, prep * 0.45)
            rec = FoodSurplusHistory(
                record_date=dt.strftime("%Y-%m-%d"),
                day_of_week=dow,
                event_type=ev,
                food_category=cat,
                prepared_kg=prep,
                customer_count=cust,
                leftover_kg=round(leftover, 1),
                is_demo_data=True,
            )
            db.add(rec)
            demo_rows.append(
                {
                    "day_of_week": dow,
                    "event_type": ev,
                    "food_category": cat,
                    "prepared_kg": prep,
                    "customer_count": cust,
                    "leftover_kg": round(leftover, 1),
                    "is_demo_data": True,
                }
            )
        db.commit()
        train_and_evaluate(demo_rows)

    # 6. Compute real district coverage counts
    recalculate_district_coverage(db)

    # 7. Seed clearly labelled example demo donors & donation reports with photos
    try:
        from app.database.seed_showcase import seed_showcase_donations
        seed_showcase_donations(db)
    except Exception:
        pass
