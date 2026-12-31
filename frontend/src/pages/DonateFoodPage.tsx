import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, ShieldCheck, Loader2, MapPin, AlertTriangle, CheckCircle2, Save } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { FOOD_CATEGORIES, STORAGE_METHODS, SafetyAssessment } from '../types';
import { SafetyBadge } from '../components/StatusBadge';

export const DonateFoodPage: React.FC = () => {
  const { user, districts, location, detectLocation } = useApp();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    title: '',
    category: 'Cooked meals',
    description: '',
    quantity: '10',
    quantity_unit: 'kg',
    servings_estimate: '',
    dietary_type: 'vegetarian',
    prepared_at: '',
    expiry_or_use_by: '',
    storage_method: 'Hot-held',
    storage_temp_c: '',
    packaging_type: 'Sealed food-grade containers',
    allergens: '',
    handling_info: '',
    pickup_address: location?.display_name || '',
    district: location?.district || 'Chennai',
    taluk: '',
    pin_code: location?.pin_code || '',
    collection_deadline: '',
    donor_contact_name: user?.full_name || '',
    donor_contact_phone: user?.phone || '',
    special_instructions: '',
    is_emergency: false,
  });

  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [resultListing, setResultListing] = useState<any>(null);
  const [assessment, setAssessment] = useState<SafetyAssessment | null>(null);

  if (!user) {
    return (
      <div className="max-w-lg mx-auto py-16 text-center space-y-4 bg-white rounded-2xl border border-[#E2E8F0] p-8 shadow-card">
        <ShieldCheck className="w-10 h-10 text-[#16A34A] mx-auto" />
        <h1 className="text-xl font-bold text-[#172B24]">Sign in to Report Surplus Food</h1>
        <p className="text-sm text-[#64748B]">
          Account verification keeps food safety records and donation tracking accountable.
        </p>
        <div className="flex justify-center gap-3">
          <button onClick={() => navigate('/login')} className="px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
            Log In
          </button>
          <button onClick={() => navigate('/signup')} className="px-5 py-2.5 rounded-xl border border-[#E2E8F0] text-sm font-semibold text-[#172B24]">
            Sign Up
          </button>
        </div>
      </div>
    );
  }

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setImageFile(f);
    setImagePreview(URL.createObjectURL(f));
  };

  const submitListing = async (saveAsDraft: boolean) => {
    setError('');
    setSubmitting(true);
    try {
      const distObj = districts.find((d) => d.district === form.district);
      const payload = {
        ...form,
        quantity: Number(form.quantity),
        servings_estimate: form.servings_estimate ? Number(form.servings_estimate) : null,
        storage_temp_c: form.storage_temp_c ? Number(form.storage_temp_c) : null,
        prepared_at: form.prepared_at ? new Date(form.prepared_at).toISOString() : null,
        expiry_or_use_by: form.expiry_or_use_by ? new Date(form.expiry_or_use_by).toISOString() : null,
        collection_deadline: form.collection_deadline ? new Date(form.collection_deadline).toISOString() : null,
        latitude: location?.district === form.district ? location.latitude : distObj?.hq_lat || null,
        longitude: location?.district === form.district ? location.longitude : distObj?.hq_lng || null,
        save_as_draft: saveAsDraft,
      };
      const created = await apiRequest('/api/listings', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      let latestA: SafetyAssessment | null = created.latest_assessment || null;

      if (imageFile) {
        const fd = new FormData();
        fd.append('file', imageFile);
        const imgRes = await apiRequest(`/api/listings/${created.id}/image`, {
          method: 'POST',
          body: fd,
        });
        latestA = imgRes.assessment;
      }

      setResultListing(created);
      setAssessment(latestA);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmHumanReview = async () => {
    if (!resultListing) return;
    try {
      await apiRequest(`/api/listings/${resultListing.id}/safety-review`, {
        method: 'POST',
        body: JSON.stringify({
          decision: 'approved_for_matching',
          checklist: { odour_checked: true, clean_container: true, human_verified: true },
          notes: 'Donor confirmed preliminary visual, odour, and handling checks.',
        }),
      });
      navigate(`/find-organisations?listing_id=${resultListing.id}&district=${encodeURIComponent(resultListing.district)}`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (resultListing && assessment) {
    const blocked =
      assessment.status.includes('Expired') || assessment.status.includes('High Concern');
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-xs font-semibold text-[#64748B] uppercase tracking-wider">AI Quality & Safety Screening Result</div>
              <h1 className="text-2xl font-extrabold text-[#172B24] mt-1">{resultListing.title}</h1>
            </div>
            <SafetyBadge status={assessment.status} />
          </div>

          <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-sm text-[#172B24]">
            <strong>Recommended Action:</strong> {assessment.recommended_action}
          </div>

          {assessment.missing_information?.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 space-y-1">
              <div className="font-bold flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" /> Missing Information</div>
              {assessment.missing_information.map((m, i) => <div key={i}>• {m}</div>)}
            </div>
          )}

          {assessment.potential_risks?.length > 0 && (
            <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs text-[#991B1B] space-y-1">
              <div className="font-bold">Potential Risks Flagged</div>
              {assessment.potential_risks.map((m, i) => <div key={i}>• {m}</div>)}
            </div>
          )}

          <div className="space-y-2">
            <div className="text-xs font-bold text-[#172B24]">Rule Check Breakdown</div>
            <div className="grid sm:grid-cols-2 gap-2">
              {assessment.rule_checks.map((rc, i) => (
                <div key={i} className="p-3 rounded-xl border border-[#E2E8F0] text-xs flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold text-[#172B24]">{rc.rule}</div>
                    <div className="text-[#64748B] mt-0.5">{rc.detail}</div>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded font-bold text-[10px] shrink-0 ${
                      rc.result === 'PASS'
                        ? 'bg-[#DCFCE7] text-[#15803D]'
                        : rc.result === 'FAIL'
                        ? 'bg-red-100 text-[#DC2626]'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {rc.result}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <p className="text-[11px] text-[#64748B] italic border-t border-[#E2E8F0] pt-3">
            {assessment.confidence_note} {assessment.image_analysis_summary?.disclaimer}
          </p>

          {error && <div className="p-3 rounded-xl bg-red-50 text-[#DC2626] text-xs">{error}</div>}

          <div className="flex flex-wrap gap-3">
            {!blocked && (
              <button
                onClick={handleConfirmHumanReview}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-sm font-semibold"
              >
                <CheckCircle2 className="w-4 h-4" /> Confirm Human Check & Find Organisations
              </button>
            )}
            <button
              onClick={() => navigate('/my-donations')}
              className="px-5 py-2.5 rounded-xl border border-[#E2E8F0] hover:bg-slate-50 text-sm font-semibold text-[#172B24]"
            >
              View in My Donations
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B24]">Report Surplus Food</h1>
        <p className="text-sm text-[#64748B]">
          Complete preparation, storage, and photo details for transparent AI-assisted safety screening and Tamil Nadu matching.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitListing(false);
        }}
        className="space-y-6"
      >
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-[#DC2626] font-medium">
            {error}
          </div>
        )}

        {/* Food Details */}
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
          <h2 className="text-base font-bold text-[#172B24]">1. Food Information</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Name *</label>
              <input
                required
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Fresh Vegetable Biryani Trays"
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none focus:border-[#16A34A]"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Category *</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                {FOOD_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Description *</label>
            <textarea
              required
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe the dishes, preparation source, and visible condition..."
              className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] outline-none focus:border-[#16A34A]"
            />
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Quantity *</label>
              <input
                type="number"
                step="0.5"
                min="0.5"
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Unit *</label>
              <select
                value={form.quantity_unit}
                onChange={(e) => setForm({ ...form, quantity_unit: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                <option value="kg">Kilograms (kg)</option>
                <option value="litres">Litres</option>
                <option value="meal boxes">Meal Boxes</option>
                <option value="portions">Portions</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Est. People Served</label>
              <input
                type="number"
                value={form.servings_estimate}
                onChange={(e) => setForm({ ...form, servings_estimate: e.target.value })}
                placeholder="Auto if blank"
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Dietary Type *</label>
              <select
                value={form.dietary_type}
                onChange={(e) => setForm({ ...form, dietary_type: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                <option value="vegetarian">Vegetarian</option>
                <option value="non-vegetarian">Non-Vegetarian</option>
                <option value="vegan">Vegan</option>
                <option value="other">Other</option>
              </select>
            </div>
          </div>

          {/* Photo Upload */}
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Photograph (JPEG/PNG/WebP, max 8 MB)</label>
            <div className="flex items-center gap-4">
              <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-dashed border-[#16A34A] bg-[#F0FDF4] text-[#15803D] text-xs font-semibold hover:bg-[#DCFCE7] transition">
                <Upload className="w-4 h-4" />
                {imageFile ? 'Change Photo' : 'Upload Food Photo'}
                <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={handleImageChange} />
              </label>
              {imagePreview && (
                <img src={imagePreview} alt="Preview" className="w-16 h-16 rounded-xl object-cover border border-[#E2E8F0]" />
              )}
            </div>
          </div>
        </div>

        {/* Storage & Safety Details */}
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
          <h2 className="text-base font-bold text-[#172B24]">2. Preparation Time, Storage & Handling</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Prepared Date & Time</label>
              <input
                type="datetime-local"
                value={form.prepared_at}
                onChange={(e) => setForm({ ...form, prepared_at: e.target.value })}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Use-By / Expiry (if any)</label>
              <input
                type="datetime-local"
                value={form.expiry_or_use_by}
                onChange={(e) => setForm({ ...form, expiry_or_use_by: e.target.value })}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Storage Method</label>
              <select
                value={form.storage_method}
                onChange={(e) => setForm({ ...form, storage_method: e.target.value })}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                {STORAGE_METHODS.map((m) => <option key={m}>{m}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Storage Temp (°C)</label>
              <input
                type="number"
                step="0.5"
                value={form.storage_temp_c}
                onChange={(e) => setForm({ ...form, storage_temp_c: e.target.value })}
                placeholder="e.g., 65 or 4"
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Packaging Condition / Type</label>
              <input
                value={form.packaging_type}
                onChange={(e) => setForm({ ...form, packaging_type: e.target.value })}
                placeholder="e.g., Sealed food-grade containers, Foil trays"
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Allergens / Ingredients (if known)</label>
              <input
                value={form.allergens}
                onChange={(e) => setForm({ ...form, allergens: e.target.value })}
                placeholder="e.g., Dairy, Nuts, Gluten, None known"
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Handling Information</label>
            <input
              value={form.handling_info}
              onChange={(e) => setForm({ ...form, handling_info: e.target.value })}
              placeholder="e.g., Covered continuously in clean kitchen vessel, untouched by guests."
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
            />
          </div>
        </div>

        {/* Pickup Location */}
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-[#172B24]">3. Pickup Location & Timing</h2>
            <button
              type="button"
              onClick={detectLocation}
              className="text-xs font-semibold text-[#16A34A] inline-flex items-center gap-1 hover:underline"
            >
              <MapPin className="w-3.5 h-3.5" /> Detect Current Location
            </button>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">District *</label>
              <select
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                {districts.map((d) => (
                  <option key={d.district} value={d.district}>{d.district} ({d.district_ta})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Taluk / Town</label>
              <input
                value={form.taluk}
                onChange={(e) => setForm({ ...form, taluk: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">PIN Code</label>
              <input
                value={form.pin_code}
                onChange={(e) => setForm({ ...form, pin_code: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Full Pickup Address *</label>
            <input
              required
              value={form.pickup_address}
              onChange={(e) => setForm({ ...form, pickup_address: e.target.value })}
              placeholder="Street, landmark, locality..."
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
            />
          </div>

          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Collection Deadline</label>
              <input
                type="datetime-local"
                value={form.collection_deadline}
                onChange={(e) => setForm({ ...form, collection_deadline: e.target.value })}
                className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Contact Name</label>
              <input
                value={form.donor_contact_name}
                onChange={(e) => setForm({ ...form, donor_contact_name: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Contact Phone</label>
              <input
                value={form.donor_contact_phone}
                onChange={(e) => setForm({ ...form, donor_contact_phone: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <label className="flex items-center gap-2.5 p-3 rounded-xl bg-orange-50/70 border border-orange-200 text-xs font-semibold text-orange-900 cursor-pointer">
            <input
              type="checkbox"
              checked={form.is_emergency}
              onChange={(e) => setForm({ ...form, is_emergency: e.target.checked })}
              className="rounded accent-[#F59E0B]"
            />
            Mark as Emergency Food Rescue (urgent collection needed — widens matching search)
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm shadow-sm transition disabled:opacity-60"
          >
            {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
            Submit & Run AI Safety Screening
          </button>
          <button
            type="button"
            disabled={submitting}
            onClick={() => submitListing(true)}
            className="inline-flex items-center gap-2 px-5 py-3 rounded-xl border border-[#E2E8F0] bg-white hover:bg-slate-50 text-[#172B24] font-semibold text-sm"
          >
            <Save className="w-4 h-4" /> Save as Draft
          </button>
        </div>
      </form>
    </div>
  );
};
