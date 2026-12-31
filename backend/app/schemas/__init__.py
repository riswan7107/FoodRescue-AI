from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# --- Auth & Users ---
class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=200)
    phone: Optional[str] = None
    role: str = Field(default="donor")  # donor | organisation | volunteer
    district: Optional[str] = None
    preferred_language: str = Field(default="en")
    # Optional role extras
    donor_type: Optional[str] = "Individual"
    business_name: Optional[str] = None
    vehicle_type: Optional[str] = "Two-wheeler"

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str):
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return v

    @field_validator("role")
    @classmethod
    def check_role(cls, v: str):
        if v not in ("donor", "organisation", "volunteer"):
            raise ValueError("Role must be donor, organisation, or volunteer.")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    district: Optional[str] = None
    preferred_language: Optional[str] = None
    donor_type: Optional[str] = None
    business_name: Optional[str] = None
    vehicle_type: Optional[str] = None
    availability_hours: Optional[str] = None
    is_available: Optional[bool] = None


# --- Locations ---
class ForwardGeocodeRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)


class ReverseGeocodeRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


# --- Organisations ---
class OrgMatchRequest(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    district: Optional[str] = None
    radius_km: Optional[float] = 10.0
    search_all_tn: bool = False
    auto_expand: bool = True
    food_category: Optional[str] = None
    quantity_kg: Optional[float] = None
    dietary_type: Optional[str] = None
    org_category: Optional[str] = None
    verification_status: Optional[str] = None
    query: Optional[str] = None
    emergency: bool = False
    limit: int = 50


class OrganisationRegisterRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=300)
    name_ta: Optional[str] = None
    legal_name: Optional[str] = None
    category: str = Field(..., min_length=2)
    description: Optional[str] = None
    registration_number: Optional[str] = None
    full_address: str = Field(..., min_length=5)
    district: str
    taluk: Optional[str] = None
    city: Optional[str] = None
    pin_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_person: Optional[str] = None
    designation: Optional[str] = None
    phone_primary: Optional[str] = None
    phone_alt: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    whatsapp_number: Optional[str] = None
    beneficiaries_count: Optional[int] = None
    receiving_capacity_kg: Optional[float] = None
    receiving_capacity_meals: Optional[int] = None
    collection_timings: Optional[str] = None
    pickup_preference: str = "To be confirmed"
    accepts_cooked_food: Optional[bool] = None
    accepts_packaged_food: Optional[bool] = None
    accepts_dry_groceries: Optional[bool] = None
    accepts_bakery: Optional[bool] = None
    accepts_fruits_vegetables: Optional[bool] = None
    accepted_categories: List[str] = Field(default_factory=list)
    dietary_preferences: List[str] = Field(default_factory=list)
    special_notes: Optional[str] = None


class OrganisationUpdateRequest(BaseModel):
    description: Optional[str] = None
    full_address: Optional[str] = None
    collection_timings: Optional[str] = None
    pickup_preference: Optional[str] = None
    availability_status: Optional[str] = None
    receiving_capacity_kg: Optional[float] = None
    receiving_capacity_meals: Optional[int] = None
    beneficiaries_count: Optional[int] = None
    phone_primary: Optional[str] = None
    phone_alt: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    acceptance_confirmed: Optional[bool] = None
    accepts_cooked_food: Optional[bool] = None
    accepts_packaged_food: Optional[bool] = None
    accepts_dry_groceries: Optional[bool] = None
    accepts_bakery: Optional[bool] = None
    accepts_fruits_vegetables: Optional[bool] = None
    accepted_categories: Optional[List[str]] = None
    dietary_preferences: Optional[List[str]] = None
    special_notes: Optional[str] = None


class UserReportCreateRequest(BaseModel):
    report_type: str  # missing_organisation | complaint | suspicious_listing | data_correction
    target_organisation_id: Optional[int] = None
    target_listing_id: Optional[int] = None
    district: Optional[str] = None
    subject: str = Field(..., min_length=3, max_length=250)
    details: str = Field(..., min_length=5)
    suggested_payload: Optional[Dict[str, Any]] = None


# --- Food Listings & AI ---
class FoodListingCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=250)
    category: str
    description: str = Field(..., min_length=5)
    quantity: float = Field(..., gt=0)
    quantity_unit: str = "kg"
    estimated_kg: Optional[float] = None
    servings_estimate: Optional[int] = None
    dietary_type: str = "vegetarian"
    prepared_at: Optional[datetime] = None
    expiry_or_use_by: Optional[datetime] = None
    storage_method: Optional[str] = None
    storage_temp_c: Optional[float] = None
    packaging_type: Optional[str] = None
    allergens: Optional[str] = None
    handling_info: Optional[str] = None
    pickup_address: str = Field(..., min_length=5)
    district: str
    taluk: Optional[str] = None
    pin_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    available_from: Optional[datetime] = None
    collection_deadline: Optional[datetime] = None
    donor_contact_name: Optional[str] = None
    donor_contact_phone: Optional[str] = None
    special_instructions: Optional[str] = None
    is_emergency: bool = False
    save_as_draft: bool = False


class HumanSafetyReviewRequest(BaseModel):
    decision: str  # approved_for_matching | rejected | needs_info
    checklist: Dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = None


class StandaloneSafetyScreenRequest(BaseModel):
    category: str
    description: str = ""
    prepared_at: Optional[datetime] = None
    expiry_or_use_by: Optional[datetime] = None
    storage_method: Optional[str] = None
    storage_temp_c: Optional[float] = None
    packaging_type: Optional[str] = None
    handling_info: Optional[str] = None


class SurplusPredictRequest(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6)
    event_type: str
    food_category: str
    prepared_kg: float = Field(..., gt=0)
    customer_count: int = Field(..., gt=0)


class SurplusHistoryAddRequest(BaseModel):
    record_date: str
    day_of_week: int = Field(..., ge=0, le=6)
    event_type: str
    food_category: str
    prepared_kg: float = Field(..., gt=0)
    customer_count: int = Field(..., gt=0)
    leftover_kg: float = Field(..., ge=0)


# --- Offers & Pickups ---
class CreateOfferRequest(BaseModel):
    listing_id: int
    organisation_id: int
    match_score: Optional[float] = None
    distance_km: Optional[float] = None
    match_reasons: List[str] = Field(default_factory=list)
    message: Optional[str] = None


class RespondOfferRequest(BaseModel):
    action: str  # accept | reject
    response_note: Optional[str] = None
    scheduled_time: Optional[datetime] = None


class PickupStatusUpdateRequest(BaseModel):
    status: str  # En Route | Collected | Delivered | Completed | Cancelled
    confirmation_code: Optional[str] = None
    recipient_remarks: Optional[str] = None
    quantity_received_kg: Optional[float] = None
    meals_served_estimate: Optional[int] = None


# --- Admin ---
class AdminVerifyOrgRequest(BaseModel):
    status: str  # Verified | Official Source | Publicly Listed | Pending Verification | Contact Unavailable | Temporarily Inactive | Rejected
    evidence_summary: Optional[str] = None
    notes: Optional[str] = None
    is_phone_confirmed: Optional[bool] = None
    acceptance_confirmed: Optional[bool] = None


class AdminUserUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None


class AdminReportUpdateRequest(BaseModel):
    status: str  # Open | Reviewing | Resolved | Dismissed
    admin_notes: Optional[str] = None
