from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow():
    return datetime.now(timezone.utc)


# 1. users
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    role = Column(String(40), nullable=False, default="donor", index=True)  # donor | organisation | volunteer | admin
    preferred_language = Column(String(10), default="en")  # en | ta
    district = Column(String(100), nullable=True, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    donor_profile = relationship("DonorProfile", back_populates="user", uselist=False)
    volunteer_profile = relationship("Volunteer", back_populates="user", uselist=False)
    organisations = relationship("OrganisationProfile", back_populates="owner")
    food_listings = relationship("FoodListing", back_populates="donor")
    notifications = relationship("Notification", back_populates="user")


# 2. donor_profiles
class DonorProfile(Base):
    __tablename__ = "donor_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    donor_type = Column(String(80), nullable=False, default="Individual")  # Restaurant, Hotel, Marriage Hall, etc.
    business_name = Column(String(250), nullable=True)
    fssai_license = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    district = Column(String(100), nullable=True, index=True)
    taluk = Column(String(100), nullable=True)
    city = Column(String(120), nullable=True)
    pin_code = Column(String(15), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="donor_profile")


# 18. organisation_sources (defined before OrganisationProfile for FK)
class OrganisationSource(Base):
    __tablename__ = "organisation_sources"

    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(250), nullable=False, unique=True)
    source_type = Column(String(80), nullable=False)  # government | fssai | ngo_darpan | official_website | self_registration | public_directory | csv_import
    base_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    trust_level = Column(String(40), default="official")  # official | verified_registry | public | community
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    organisations = relationship("OrganisationProfile", back_populates="source")


# 3. organisation_profiles
class OrganisationProfile(Base):
    __tablename__ = "organisation_profiles"
    __table_args__ = (
        Index("ix_org_district_status", "district", "verification_status"),
        Index("ix_org_coords", "latitude", "longitude"),
    )

    id = Column(Integer, primary_key=True, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_id = Column(Integer, ForeignKey("organisation_sources.id", ondelete="SET NULL"), nullable=True)

    name = Column(String(300), nullable=False, index=True)
    name_ta = Column(String(300), nullable=True)
    legal_name = Column(String(300), nullable=True)
    category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    registration_number = Column(String(150), nullable=True)

    full_address = Column(Text, nullable=True)
    district = Column(String(100), nullable=False, index=True)
    taluk = Column(String(120), nullable=True)
    city = Column(String(120), nullable=True)
    pin_code = Column(String(15), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    coordinates_verified = Column(Boolean, default=False)
    geocode_note = Column(String(255), nullable=True)

    website = Column(String(500), nullable=True)
    beneficiaries_count = Column(Integer, nullable=True)
    receiving_capacity_kg = Column(Float, nullable=True)
    receiving_capacity_meals = Column(Integer, nullable=True)
    collection_timings = Column(String(255), nullable=True)
    pickup_preference = Column(String(80), default="To be confirmed")  # Pickup | Drop-off | Both | To be confirmed
    availability_status = Column(String(60), default="unconfirmed")  # available | limited | unavailable | unconfirmed

    # Verification status labels per Section 6
    # Verified | Official Source | Publicly Listed | Pending Verification | Contact Unavailable | Temporarily Inactive | Rejected
    verification_status = Column(String(60), nullable=False, default="Pending Verification", index=True)
    data_confidence = Column(String(40), default="medium")  # high | medium | low
    source_url = Column(String(500), nullable=True)
    source_label = Column(String(250), nullable=True)
    is_demo_data = Column(Boolean, default=False)
    is_duplicate_flagged = Column(Boolean, default=False)
    duplicate_of_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="SET NULL"), nullable=True)

    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    last_contact_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="organisations")
    source = relationship("OrganisationSource", back_populates="organisations")
    contacts = relationship("OrganisationContact", back_populates="organisation", cascade="all, delete-orphan")
    food_preferences = relationship("OrganisationFoodPreference", back_populates="organisation", uselist=False, cascade="all, delete-orphan")
    documents = relationship("OrganisationDocument", back_populates="organisation", cascade="all, delete-orphan")
    verifications = relationship("OrganisationVerification", back_populates="organisation", cascade="all, delete-orphan")
    verification_logs = relationship("OrganisationVerificationLog", back_populates="organisation", cascade="all, delete-orphan")
    food_offers = relationship("FoodOffer", back_populates="organisation")


# 4. organisation_documents (private — never exposed to normal users)
class OrganisationDocument(Base):
    __tablename__ = "organisation_documents"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    doc_type = Column(String(100), nullable=False)  # registration_cert | 12a_80g | fssai | id_proof | other
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_verified = Column(Boolean, default=False)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)

    organisation = relationship("OrganisationProfile", back_populates="documents")


# 5. organisation_verification
class OrganisationVerification(Base):
    __tablename__ = "organisation_verification"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(60), nullable=False)
    evidence_summary = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    verified_at = Column(DateTime(timezone=True), default=utcnow)

    organisation = relationship("OrganisationProfile", back_populates="verifications")


# 6. organisation_contacts
class OrganisationContact(Base):
    __tablename__ = "organisation_contacts"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    contact_person = Column(String(200), nullable=True)
    designation = Column(String(150), nullable=True)
    phone_primary = Column(String(80), nullable=True)
    phone_alt = Column(String(80), nullable=True)
    whatsapp_verified = Column(Boolean, default=False)
    whatsapp_number = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    is_publicly_listed = Column(Boolean, default=True)
    is_phone_confirmed = Column(Boolean, default=False)
    last_confirmed_at = Column(DateTime(timezone=True), nullable=True)

    organisation = relationship("OrganisationProfile", back_populates="contacts")


# 7. organisation_food_preferences
class OrganisationFoodPreference(Base):
    __tablename__ = "organisation_food_preferences"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), unique=True, nullable=False)
    acceptance_confirmed = Column(Boolean, default=False)  # True ONLY if explicitly confirmed by org/official food recovery source
    accepts_cooked_food = Column(Boolean, nullable=True)  # None = unknown/needs confirmation
    accepts_packaged_food = Column(Boolean, nullable=True)
    accepts_dry_groceries = Column(Boolean, nullable=True)
    accepts_bakery = Column(Boolean, nullable=True)
    accepts_fruits_vegetables = Column(Boolean, nullable=True)
    accepted_categories = Column(JSON, default=list)  # list of category strings
    dietary_preferences = Column(JSON, default=list)  # ["vegetarian", "vegan", "non_vegetarian"]
    max_quantity_kg = Column(Float, nullable=True)
    min_quantity_kg = Column(Float, nullable=True)
    special_notes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    organisation = relationship("OrganisationProfile", back_populates="food_preferences")


# 8. food_listings
class FoodListing(Base):
    __tablename__ = "food_listings"
    __table_args__ = (
        Index("ix_listing_district_status", "district", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(250), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    quantity = Column(Float, nullable=False)
    quantity_unit = Column(String(40), nullable=False, default="kg")  # kg | litres | meal boxes | portions
    estimated_kg = Column(Float, nullable=True)
    servings_estimate = Column(Integer, nullable=True)
    dietary_type = Column(String(40), nullable=False, default="vegetarian")  # vegetarian | non-vegetarian | vegan | other

    prepared_at = Column(DateTime(timezone=True), nullable=True)
    expiry_or_use_by = Column(DateTime(timezone=True), nullable=True)
    storage_method = Column(String(120), nullable=True)  # Hot-held | Refrigerated | Room temperature | Frozen | Sealed packaged | Unknown
    storage_temp_c = Column(Float, nullable=True)
    packaging_type = Column(String(120), nullable=True)  # Sealed food-grade containers | Foil trays | Packed meal boxes | Original sealed pack | Open/Unsealed
    allergens = Column(String(300), nullable=True)
    handling_info = Column(Text, nullable=True)

    pickup_address = Column(Text, nullable=False)
    district = Column(String(100), nullable=False, index=True)
    taluk = Column(String(120), nullable=True)
    pin_code = Column(String(15), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    available_from = Column(DateTime(timezone=True), nullable=True)
    collection_deadline = Column(DateTime(timezone=True), nullable=True)
    donor_contact_name = Column(String(200), nullable=True)
    donor_contact_phone = Column(String(80), nullable=True)
    special_instructions = Column(Text, nullable=True)
    is_emergency = Column(Boolean, default=False)

    # Full 14-step donation lifecycle status per Section 9
    status = Column(String(60), nullable=False, default="Draft", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    donor = relationship("User", back_populates="food_listings")
    images = relationship("FoodImage", back_populates="listing", cascade="all, delete-orphan")
    assessments = relationship("FoodQualityAssessment", back_populates="listing", cascade="all, delete-orphan")
    safety_reviews = relationship("FoodSafetyReview", back_populates="listing", cascade="all, delete-orphan")
    offers = relationship("FoodOffer", back_populates="listing", cascade="all, delete-orphan")
    pickup_assignments = relationship("PickupAssignment", back_populates="listing", cascade="all, delete-orphan")


# 9. food_images
class FoodImage(Base):
    __tablename__ = "food_images"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_path = Column(String(500), nullable=False)
    mime_type = Column(String(80), nullable=True)
    size_bytes = Column(Integer, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)

    listing = relationship("FoodListing", back_populates="images")


# 10. food_quality_assessments
class FoodQualityAssessment(Base):
    __tablename__ = "food_quality_assessments"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=True)
    assessed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # One of the 6 exact statuses from Section 5
    status = Column(String(100), nullable=False, index=True)
    risk_level = Column(String(30), nullable=False, default="medium")  # low | medium | high | critical
    hours_since_preparation = Column(Float, nullable=True)
    reasons = Column(JSON, default=list)
    missing_information = Column(JSON, default=list)
    potential_risks = Column(JSON, default=list)
    recommended_action = Column(Text, nullable=False)
    image_analysis_summary = Column(JSON, default=dict)
    rule_checks = Column(JSON, default=list)
    confidence_note = Column(String(300), nullable=True)
    requires_human_review = Column(Boolean, default=True)
    assessed_at = Column(DateTime(timezone=True), default=utcnow)

    listing = relationship("FoodListing", back_populates="assessments")


# 11. food_safety_reviews (human confirmation required before acceptance)
class FoodSafetyReview(Base):
    __tablename__ = "food_safety_reviews"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=False)
    assessment_id = Column(Integer, ForeignKey("food_quality_assessments.id", ondelete="SET NULL"), nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = Column(String(50), nullable=False)  # approved_for_matching | rejected | needs_info
    checklist = Column(JSON, default=dict)
    notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), default=utcnow)

    listing = relationship("FoodListing", back_populates="safety_reviews")


# 12. food_offers
class FoodOffer(Base):
    __tablename__ = "food_offers"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    match_score = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    match_reasons = Column(JSON, default=list)
    message = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="Offer Sent", index=True)  # Offer Sent | Accepted | Rejected | Cancelled | Expired
    response_note = Column(Text, nullable=True)
    responded_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    responded_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    listing = relationship("FoodListing", back_populates="offers")
    organisation = relationship("OrganisationProfile", back_populates="food_offers")


# 13. donation_requests
class DonationRequest(Base):
    __tablename__ = "donation_requests"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    requested_categories = Column(JSON, default=list)
    quantity_needed_meals = Column(Integer, nullable=True)
    needed_by = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String(40), default="Open")
    created_at = Column(DateTime(timezone=True), default=utcnow)


# 16. volunteers (defined before PickupAssignment for FK)
class Volunteer(Base):
    __tablename__ = "volunteers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    district = Column(String(100), nullable=True, index=True)
    taluk = Column(String(120), nullable=True)
    vehicle_type = Column(String(60), default="Two-wheeler")  # Walking | Bicycle | Two-wheeler | Car | Van
    availability_hours = Column(String(150), nullable=True)
    is_available = Column(Boolean, default=True)
    completed_deliveries = Column(Integer, default=0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="volunteer_profile")
    assignments = relationship("PickupAssignment", back_populates="volunteer")


# 14. pickup_assignments
class PickupAssignment(Base):
    __tablename__ = "pickup_assignments"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=False)
    offer_id = Column(Integer, ForeignKey("food_offers.id", ondelete="SET NULL"), nullable=True)
    volunteer_id = Column(Integer, ForeignKey("volunteers.id", ondelete="SET NULL"), nullable=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default="Pickup Scheduled", index=True)  # Open | Pickup Scheduled | En Route | Collected | Delivered | Completed | Cancelled
    scheduled_time = Column(DateTime(timezone=True), nullable=True)
    confirmation_code = Column(String(20), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    listing = relationship("FoodListing", back_populates="pickup_assignments")
    volunteer = relationship("Volunteer", back_populates="assignments")
    confirmation = relationship("CollectionConfirmation", back_populates="assignment", uselist=False)


# 15. collection_confirmations
class CollectionConfirmation(Base):
    __tablename__ = "collection_confirmations"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("pickup_assignments.id", ondelete="CASCADE"), unique=True, nullable=False)
    confirmed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    confirmation_code_used = Column(String(20), nullable=True)
    photo_url = Column(String(500), nullable=True)
    recipient_remarks = Column(Text, nullable=True)
    quantity_received_kg = Column(Float, nullable=True)
    meals_served_estimate = Column(Integer, nullable=True)
    confirmed_at = Column(DateTime(timezone=True), default=utcnow)

    assignment = relationship("PickupAssignment", back_populates="confirmation")


# 17. notifications
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(60), default="info")
    channel = Column(String(30), default="in_app")  # in_app | email | sms | whatsapp
    delivery_status = Column(String(40), default="delivered")  # delivered | not_configured | failed
    link = Column(String(300), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="notifications")


# 19. organisation_verification_logs
class OrganisationVerificationLog(Base):
    __tablename__ = "organisation_verification_logs"

    id = Column(Integer, primary_key=True, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="CASCADE"), nullable=False)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    previous_status = Column(String(60), nullable=True)
    new_status = Column(String(60), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    organisation = relationship("OrganisationProfile", back_populates="verification_logs")


# 20. district_directory_coverage
class DistrictDirectoryCoverage(Base):
    __tablename__ = "district_directory_coverage"

    id = Column(Integer, primary_key=True, index=True)
    district = Column(String(100), unique=True, nullable=False, index=True)
    district_ta = Column(String(120), nullable=False)
    hq_lat = Column(Float, nullable=False)
    hq_lng = Column(Float, nullable=False)
    pin_prefixes = Column(JSON, default=list)
    taluks = Column(JSON, default=list)
    official_portal = Column(String(300), nullable=True)
    total_discovered = Column(Integer, default=0)
    verified_count = Column(Integer, default=0)
    pending_count = Column(Integer, default=0)
    accepts_cooked_count = Column(Integer, default=0)
    accepts_packaged_count = Column(Integer, default=0)
    confirmed_phone_count = Column(Integer, default=0)
    missing_info_count = Column(Integer, default=0)
    coverage_level = Column(String(40), default="low")  # adequate | moderate | low | none
    last_updated_at = Column(DateTime(timezone=True), default=utcnow)


# 21. food_surplus_history
class FoodSurplusHistory(Base):
    __tablename__ = "food_surplus_history"

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    record_date = Column(String(20), nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0=Mon..6=Sun
    event_type = Column(String(80), nullable=False)  # Regular Day | Weekend | Wedding | Festival | Corporate | College Event
    food_category = Column(String(100), nullable=False)
    prepared_kg = Column(Float, nullable=False)
    customer_count = Column(Integer, nullable=False)
    leftover_kg = Column(Float, nullable=False)
    is_demo_data = Column(Boolean, default=True)  # Clearly distinguish generated demo records vs actual logs
    created_at = Column(DateTime(timezone=True), default=utcnow)


# 22. food_surplus_predictions
class FoodSurplusPrediction(Base):
    __tablename__ = "food_surplus_predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    day_of_week = Column(Integer, nullable=False)
    event_type = Column(String(80), nullable=False)
    food_category = Column(String(100), nullable=False)
    prepared_kg = Column(Float, nullable=False)
    customer_count = Column(Integer, nullable=False)
    predicted_surplus_kg = Column(Float, nullable=False)
    model_version = Column(String(60), default="rf-v1")
    mae_kg = Column(Float, nullable=True)
    r2_score = Column(Float, nullable=True)
    recommendations = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow)


# 23. user_reports (missing org suggestions, complaints, suspicious listings)
class UserReport(Base):
    __tablename__ = "user_reports"

    id = Column(Integer, primary_key=True, index=True)
    reporter_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    report_type = Column(String(60), nullable=False, index=True)  # missing_organisation | complaint | suspicious_listing | data_correction
    target_organisation_id = Column(Integer, ForeignKey("organisation_profiles.id", ondelete="SET NULL"), nullable=True)
    target_listing_id = Column(Integer, ForeignKey("food_listings.id", ondelete="SET NULL"), nullable=True)
    district = Column(String(100), nullable=True)
    subject = Column(String(250), nullable=False)
    details = Column(Text, nullable=False)
    suggested_payload = Column(JSON, nullable=True)
    status = Column(String(40), default="Open")  # Open | Reviewing | Resolved | Dismissed
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


# 24. audit_logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_email = Column(String(255), nullable=True)
    action = Column(String(120), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(String(60), nullable=True)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
