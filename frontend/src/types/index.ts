export type UserRole = 'donor' | 'organisation' | 'volunteer' | 'admin';

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone?: string | null;
  role: UserRole;
  preferred_language: 'en' | 'ta';
  district?: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at?: string | null;
  donor_profile?: {
    donor_type: string;
    business_name?: string | null;
    district?: string | null;
  };
  volunteer_profile?: {
    id: number;
    vehicle_type: string;
    availability_hours?: string | null;
    is_available: boolean;
    completed_deliveries: number;
    district?: string | null;
  };
}

export interface DistrictCoverage {
  district: string;
  district_ta: string;
  hq_lat: number;
  hq_lng: number;
  pin_prefixes: string[];
  taluks: string[];
  official_portal?: string | null;
  total_discovered: number;
  verified_count: number;
  pending_count: number;
  accepts_cooked_count: number;
  accepts_packaged_count: number;
  confirmed_phone_count: number;
  missing_info_count: number;
  coverage_level: 'adequate' | 'moderate' | 'low' | 'none';
  last_updated_at?: string | null;
}

export interface UserLocation {
  latitude: number;
  longitude: number;
  district: string;
  district_ta?: string;
  town?: string;
  locality?: string;
  pin_code?: string;
  display_name: string;
  source: string;
}

export interface Organisation {
  id: number;
  name: string;
  name_ta?: string | null;
  legal_name?: string | null;
  category: string;
  description?: string | null;
  registration_number?: string | null;
  full_address: string;
  district: string;
  taluk?: string | null;
  city?: string | null;
  pin_code?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  coordinates_verified: boolean;
  geocode_note?: string | null;
  website?: string | null;
  beneficiaries_count?: number | null;
  receiving_capacity_kg?: number | null;
  receiving_capacity_meals?: number | null;
  collection_timings: string;
  pickup_preference: string;
  availability_status: string;
  verification_status: string;
  data_confidence: string;
  source_url?: string | null;
  source_label?: string | null;
  is_demo_data: boolean;
  is_duplicate_flagged: boolean;
  last_verified_at?: string | null;
  last_contact_confirmed_at?: string | null;
  distance_km?: number | null;
  match_score?: number;
  score_breakdown?: {
    geographic_suitability: number;
    food_category_acceptance: number;
    capacity_compatibility: number;
    collection_availability: number;
    dietary_compatibility: number;
    verified_completeness: number;
  };
  match_reasons?: string[];
  contact: {
    contact_person?: string | null;
    designation?: string | null;
    phone_primary?: string | null;
    phone_alt?: string | null;
    email?: string | null;
    whatsapp_verified: boolean;
    whatsapp_number?: string | null;
    is_phone_confirmed: boolean;
  };
  food_preferences: {
    acceptance_confirmed: boolean;
    accepts_cooked_food?: boolean | null;
    accepts_packaged_food?: boolean | null;
    accepts_dry_groceries?: boolean | null;
    accepts_bakery?: boolean | null;
    accepts_fruits_vegetables?: boolean | null;
    accepted_categories: string[];
    dietary_preferences: string[];
    max_quantity_kg?: number | null;
    special_notes?: string | null;
  };
  verification_logs?: Array<{
    previous_status?: string | null;
    new_status: string;
    reason?: string | null;
    created_at?: string | null;
  }>;
}

export interface SafetyAssessment {
  id?: number;
  status: string;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  hours_since_preparation?: number | null;
  reasons: string[];
  missing_information: string[];
  potential_risks: string[];
  recommended_action: string;
  image_analysis_summary: {
    analyzed: boolean;
    status: string;
    visual_concern?: boolean;
    flags: string[];
    metrics?: Record<string, number>;
    disclaimer: string;
  };
  rule_checks: Array<{ rule: string; result: string; detail: string }>;
  confidence_note: string;
  requires_human_review: boolean;
  assessed_at: string;
}

export interface FoodListing {
  id: number;
  donor_id: number;
  donor_name?: string | null;
  donor_business_name?: string | null;
  donor_type?: string | null;
  title: string;
  category: string;
  description: string;
  quantity: number;
  quantity_unit: string;
  estimated_kg?: number | null;
  servings_estimate?: number | null;
  dietary_type: string;
  prepared_at?: string | null;
  expiry_or_use_by?: string | null;
  storage_method?: string | null;
  storage_temp_c?: number | null;
  packaging_type?: string | null;
  allergens?: string | null;
  handling_info?: string | null;
  pickup_address: string;
  district: string;
  taluk?: string | null;
  pin_code?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  available_from?: string | null;
  collection_deadline?: string | null;
  donor_contact_name?: string | null;
  donor_contact_phone?: string | null;
  special_instructions?: string | null;
  is_emergency: boolean;
  status: string;
  created_at?: string | null;
  images: Array<{ id: number; file_name: string; file_url: string }>;
  matched_organisation?: {
    id: number;
    name: string;
    district: string;
    category: string;
    verification_status: string;
    offer_status: string;
    distance_km?: number | null;
    match_score?: number | null;
  } | null;
  pickup_summary?: {
    status: string;
    scheduled_time?: string | null;
    confirmed_at?: string | null;
    photo_url?: string | null;
    recipient_remarks?: string | null;
    quantity_received_kg?: number | null;
    meals_served_estimate?: number | null;
  } | null;
  latest_assessment?: SafetyAssessment | null;
  latest_safety_review?: {
    id: number;
    decision: string;
    notes?: string | null;
    reviewed_at?: string | null;
  } | null;
  offers_count: number;
}

export const FOOD_CATEGORIES = [
  'Cooked rice',
  'Cooked meals',
  'Chapati and roti',
  'Idli and dosa',
  'Bakery products',
  'Fruits',
  'Vegetables',
  'Packaged food',
  'Dry groceries',
  'Milk products',
  'Snacks',
  'Catering surplus',
  'Other',
];

export const ORG_CATEGORIES = [
  'Orphanage',
  "Children's Home",
  'Old-Age Home',
  'Charitable Trust',
  'Registered NGO',
  'Food Bank',
  'Community Kitchen',
  'Homeless Shelter',
  'Destitute Home',
  'Disability Support Home',
  'Community Welfare Organisation',
  'Other',
];

export const STORAGE_METHODS = [
  'Hot-held',
  'Refrigerated',
  'Room temperature',
  'Frozen',
  'Sealed packaged',
  'Unknown',
];
