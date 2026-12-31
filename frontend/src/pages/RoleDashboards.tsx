import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Building2, Truck, CheckCircle2, XCircle, Loader2, KeyRound, AlertTriangle } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { FOOD_CATEGORIES, ORG_CATEGORIES } from '../types';
import { LifecycleBadge, VerificationBadge } from '../components/StatusBadge';

export const RegisterOrgPage: React.FC = () => {
  const { user, districts } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: '',
    name_ta: '',
    category: 'Charitable Trust',
    registration_number: '',
    full_address: '',
    district: 'Chennai',
    taluk: '',
    city: '',
    pin_code: '',
    contact_person: '',
    phone_primary: '',
    email: '',
    website: '',
    receiving_capacity_kg: '',
    receiving_capacity_meals: '',
    collection_timings: '',
    pickup_preference: 'Both',
    accepts_cooked_food: false,
    accepts_packaged_food: true,
    accepts_dry_groceries: true,
    dietary_preferences: ['vegetarian'],
  });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-8 sm:p-10 text-center space-y-4 max-w-lg mx-auto">
        <Building2 className="w-10 h-10 text-[#16A34A] mx-auto" />
        <h1 className="text-xl font-bold text-[#172B24]">Sign in to Register Your Organisation</h1>
        <p className="text-xs text-[#64748B] leading-relaxed">
          1. Log in with the demo organisation account (<code>org@foodrescue.local</code> / <code>Org@123</code>) or create your own account.<br />
          2. Return to this page to submit your organisation details, district, and food acceptance preferences.<br />
          3. An administrator verifies the record before assigning a Verified badge.
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-1">
          <Link to="/login" className="px-5 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-sm font-semibold">
            Log In
          </Link>
          <Link to="/signup" className="px-5 py-2.5 rounded-xl border border-[#E2E8F0] hover:bg-slate-50 text-[#172B24] text-sm font-semibold">
            Create New Account
          </Link>
        </div>
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await apiRequest('/api/organisations/register', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          receiving_capacity_kg: form.receiving_capacity_kg ? Number(form.receiving_capacity_kg) : null,
          receiving_capacity_meals: form.receiving_capacity_meals ? Number(form.receiving_capacity_meals) : null,
          accepted_categories: form.accepts_cooked_food ? ['Cooked meals', 'Cooked rice', 'Packaged food', 'Dry groceries'] : ['Packaged food', 'Dry groceries'],
        }),
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-8 text-center space-y-4">
        <CheckCircle2 className="w-12 h-12 text-[#16A34A] mx-auto" />
        <h1 className="text-xl font-bold text-[#172B24]">Registration Submitted!</h1>
        <p className="text-sm text-[#64748B]">{result.message}</p>
        {result.potential_duplicates?.length > 0 && (
          <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 text-left">
            <div className="font-bold flex items-center gap-1"><AlertTriangle className="w-4 h-4" /> Possible Duplicate Flagged</div>
            {result.potential_duplicates.map((d: any) => (
              <div key={d.id}>• Similar to: {d.name} ({d.district}) — {d.reasons.join(', ')}</div>
            ))}
          </div>
        )}
        <button onClick={() => navigate('/organisation-dashboard')} className="px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
          Go to Organisation Hub
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B24]">Register a Receiving Organisation</h1>
        <p className="text-sm text-[#64748B]">
          Administrator verification is required before receiving a Verified badge. Explicitly specify which food categories you accept.
        </p>
      </div>
      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
        {error && <div className="p-3 rounded-xl bg-red-50 text-[#DC2626] text-xs">{error}</div>}
        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Organisation Name (English) *</label>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Name in Tamil (Optional)</label>
            <input value={form.name_ta} onChange={(e) => setForm({ ...form, name_ta: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
        </div>
        <div className="grid sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Category *</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white">
              {ORG_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">District *</label>
            <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white">
              {districts.map((d) => <option key={d.district} value={d.district}>{d.district}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Registration No.</label>
            <input value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Full Postal Address *</label>
          <input required value={form.full_address} onChange={(e) => setForm({ ...form, full_address: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
        </div>
        <div className="grid sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Primary Phone</label>
            <input value={form.phone_primary} onChange={(e) => setForm({ ...form, phone_primary: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Official Email</label>
            <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Official Website</label>
            <input value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} placeholder="https://..." className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
        </div>
        <div className="grid sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Capacity (kg/day)</label>
            <input type="number" value={form.receiving_capacity_kg} onChange={(e) => setForm({ ...form, receiving_capacity_kg: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Capacity (meals)</label>
            <input type="number" value={form.receiving_capacity_meals} onChange={(e) => setForm({ ...form, receiving_capacity_meals: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Collection Timings</label>
            <input value={form.collection_timings} onChange={(e) => setForm({ ...form, collection_timings: e.target.value })} placeholder="e.g., 9 AM – 8 PM" className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2 text-xs">
          <div className="font-bold text-[#172B24]">Explicit Food Acceptance Confirmation</div>
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.accepts_cooked_food} onChange={(e) => setForm({ ...form, accepts_cooked_food: e.target.checked })} className="accent-[#16A34A]" />
            We accept freshly cooked surplus food (subject to human safety check).
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.accepts_packaged_food} onChange={(e) => setForm({ ...form, accepts_packaged_food: e.target.checked })} className="accent-[#16A34A]" />
            We accept sealed packaged food.
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.accepts_dry_groceries} onChange={(e) => setForm({ ...form, accepts_dry_groceries: e.target.checked })} className="accent-[#16A34A]" />
            We accept dry groceries & grains.
          </label>
        </div>
        <button type="submit" disabled={submitting} className="px-6 py-3 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm flex items-center gap-2">
          {submitting && <Loader2 className="w-4 h-4 animate-spin" />} Submit Organisation for Verification
        </button>
      </form>
    </div>
  );
};

export const OrgDashboardPage: React.FC = () => {
  const { user } = useApp();
  const [orgs, setOrgs] = useState<any[]>([]);
  const [offers, setOffers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [o1, o2] = await Promise.all([
        apiRequest('/api/organisations/my/owned'),
        apiRequest('/api/offers/incoming'),
      ]);
      setOrgs(o1.organisations || []);
      setOffers(o2.offers || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user) load();
  }, [user]);

  const respond = async (id: number, action: 'accept' | 'reject') => {
    await apiRequest(`/api/offers/${id}/respond`, {
      method: 'POST',
      body: JSON.stringify({ action, response_note: action === 'accept' ? 'Accepted for collection.' : 'Capacity full currently.' }),
    });
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Organisation Hub</h1>
          <p className="text-sm text-[#64748B]">Manage your organisation profiles and respond to incoming food offers.</p>
        </div>
        <Link to="/register-organisation" className="px-4 py-2.5 rounded-xl bg-[#16A34A] text-white text-xs font-semibold">
          + Register Organisation
        </Link>
      </div>

      {loading ? (
        <div className="py-12 flex items-center justify-center gap-2 text-[#64748B]">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading...
        </div>
      ) : (
        <>
          <div className="grid md:grid-cols-2 gap-4">
            {orgs.map((o) => (
              <div key={o.id} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-2">
                <VerificationBadge status={o.verification_status} />
                <div className="font-bold text-[#172B24]">{o.name}</div>
                <div className="text-xs text-[#64748B]">{o.category} · {o.district}</div>
                <div className="text-xs text-[#475569]">Availability: <strong>{o.availability_status}</strong></div>
              </div>
            ))}
          </div>

          <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
            <h2 className="text-base font-bold text-[#172B24]">Incoming Food Offers ({offers.length})</h2>
            {offers.length === 0 ? (
              <p className="text-xs text-[#64748B]">No incoming food offers yet.</p>
            ) : (
              <div className="space-y-3">
                {offers.map((off) => (
                  <div key={off.id} className="p-4 rounded-xl border border-[#E2E8F0] flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <LifecycleBadge status={off.status} />
                        {off.match_score != null && (
                          <span className="text-[11px] font-bold text-[#15803D] bg-[#DCFCE7] px-2 py-0.5 rounded">
                            Match {Math.round(off.match_score)}/100
                          </span>
                        )}
                      </div>
                      <div className="font-bold text-sm text-[#172B24]">{off.listing?.title}</div>
                      <div className="text-xs text-[#64748B]">
                        {off.listing?.quantity} {off.listing?.quantity_unit} · {off.listing?.district} · {off.listing?.dietary_type}
                      </div>
                      {off.message && <div className="text-xs text-[#475569] mt-1">“{off.message}”</div>}
                    </div>
                    {off.status === 'Offer Sent' && (
                      <div className="flex gap-2">
                        <button onClick={() => respond(off.id, 'accept')} className="inline-flex items-center gap-1 px-3 py-2 rounded-lg bg-[#16A34A] text-white text-xs font-semibold">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Accept
                        </button>
                        <button onClick={() => respond(off.id, 'reject')} className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-red-200 text-[#DC2626] hover:bg-red-50 text-xs font-semibold">
                          <XCircle className="w-3.5 h-3.5" /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export const VolunteerDashboardPage: React.FC = () => {
  const { user } = useApp();
  const [pickups, setPickups] = useState<any[]>([]);
  const [codes, setCodes] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const d = await apiRequest('/api/pickups');
      setPickups(d.pickups || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user) load();
  }, [user]);

  const claim = async (id: number) => {
    await apiRequest(`/api/pickups/${id}/claim`, { method: 'POST' });
    load();
  };

  const updateStatus = async (id: number, status: string) => {
    try {
      await apiRequest(`/api/pickups/${id}/status`, {
        method: 'POST',
        body: JSON.stringify({ status, confirmation_code: codes[id] || undefined }),
      });
      load();
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B24] flex items-center gap-2">
          <Truck className="w-6 h-6 text-[#16A34A]" /> Volunteer / Pickup Hub
        </h1>
        <p className="text-sm text-[#64748B]">Claim nearby food pickups and confirm delivery with the collection code.</p>
      </div>

      {loading ? (
        <div className="py-12 flex items-center justify-center gap-2 text-[#64748B]">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading pickup tasks...
        </div>
      ) : pickups.length === 0 ? (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center text-sm text-[#64748B]">
          No open or assigned pickup tasks available right now.
        </div>
      ) : (
        <div className="space-y-4">
          {pickups.map((p) => (
            <div key={p.id} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <LifecycleBadge status={p.status} />
                  <h3 className="font-bold text-[#172B24] mt-1">{p.listing?.title}</h3>
                  <div className="text-xs text-[#64748B]">
                    Pickup: {p.listing?.pickup_address} ({p.listing?.district}) → Drop-off: {p.organisation?.name}
                  </div>
                </div>
                {!p.volunteer_id && p.status === 'Pickup Scheduled' && (
                  <button onClick={() => claim(p.id)} className="px-4 py-2 rounded-xl bg-[#16A34A] text-white text-xs font-semibold">
                    Accept Pickup Task
                  </button>
                )}
              </div>

              {p.volunteer_id && !['Completed', 'Cancelled'].includes(p.status) && (
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#E2E8F0]">
                  <button onClick={() => updateStatus(p.id, 'Collected')} className="px-3 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold">
                    Mark Collected
                  </button>
                  <button onClick={() => updateStatus(p.id, 'Delivered')} className="px-3 py-1.5 rounded-lg bg-[#2563EB] text-white text-xs font-semibold">
                    Mark Delivered
                  </button>
                  <div className="flex items-center gap-1.5 ml-auto">
                    <KeyRound className="w-3.5 h-3.5 text-[#64748B]" />
                    <input
                      placeholder="6-char Code"
                      value={codes[p.id] || ''}
                      onChange={(e) => setCodes({ ...codes, [p.id]: e.target.value })}
                      className="w-28 px-2.5 py-1.5 text-xs rounded-lg border border-[#E2E8F0] uppercase font-mono"
                    />
                    <button onClick={() => updateStatus(p.id, 'Completed')} className="px-3 py-1.5 rounded-lg bg-[#16A34A] text-white text-xs font-semibold">
                      Confirm Complete
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
