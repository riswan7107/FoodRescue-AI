import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import {
  Search,
  MapPin,
  AlertTriangle,
  Zap,
  Loader2,
  X,
  CheckCircle2,
  Info,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { FOOD_CATEGORIES, FoodListing, ORG_CATEGORIES, Organisation } from '../types';
import { OrgCard } from '../components/OrgCard';

export const FindOrgsPage: React.FC = () => {
  const { location, setLocationModalOpen, districts, user, t } = useApp();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const initialDistrict = searchParams.get('district') || location?.district || 'All';
  const initialListingId = searchParams.get('listing_id');

  const [query, setQuery] = useState('');
  const [district, setDistrict] = useState(initialDistrict);
  const [orgCategory, setOrgCategory] = useState('All');
  const [foodCategory, setFoodCategory] = useState('');
  const [verificationStatus, setVerificationStatus] = useState('All');
  const [radiusKm, setRadiusKm] = useState<string>('25');
  const [emergency, setEmergency] = useState(false);

  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<Organisation[]>([]);
  const [expansionMsg, setExpansionMsg] = useState<string | null>(null);
  const [disclaimer, setDisclaimer] = useState<string>('');

  // Send offer modal state
  const [offerOrg, setOfferOrg] = useState<Organisation | null>(null);
  const [myListings, setMyListings] = useState<FoodListing[]>([]);
  const [selectedListingId, setSelectedListingId] = useState<string>(initialListingId || '');
  const [offerMessage, setOfferMessage] = useState('');
  const [offerFeedback, setOfferFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const runMatch = useCallback(async () => {
    setLoading(true);
    setExpansionMsg(null);
    try {
      const searchAll = radiusKm === 'all' && district === 'All';
      const useCoords = location != null && radiusKm !== 'all' && district === (location.district || 'All');
      const res = await apiRequest('/api/organisations/match', {
        method: 'POST',
        body: JSON.stringify({
          latitude: useCoords ? location?.latitude : district !== 'All' ? districts.find((d) => d.district === district)?.hq_lat : location?.latitude,
          longitude: useCoords ? location?.longitude : district !== 'All' ? districts.find((d) => d.district === district)?.hq_lng : location?.longitude,
          district: district === 'All' ? null : district,
          radius_km: radiusKm === 'all' ? null : Number(radiusKm),
          search_all_tn: searchAll || radiusKm === 'all',
          auto_expand: true,
          food_category: foodCategory || null,
          org_category: orgCategory === 'All' ? null : orgCategory,
          verification_status: verificationStatus === 'All' ? null : verificationStatus,
          query: query || null,
          emergency,
          limit: 60,
        }),
      });
      setResults(res.results || []);
      setExpansionMsg(res.expansion_message || null);
      setDisclaimer(res.disclaimer || '');
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [location, district, radiusKm, foodCategory, orgCategory, verificationStatus, query, emergency, districts]);

  useEffect(() => {
    runMatch();
  }, [runMatch]);

  const openOfferModal = async (org: Organisation) => {
    if (!user) {
      navigate('/login');
      return;
    }
    setOfferOrg(org);
    setOfferFeedback(null);
    try {
      const data = await apiRequest('/api/listings/my');
      const eligible = (data.listings || []).filter(
        (l: FoodListing) => !['Expired', 'Cancelled', 'Rejected', 'Completed'].includes(l.status)
      );
      setMyListings(eligible);
      if (eligible.length > 0 && !selectedListingId) {
        setSelectedListingId(String(eligible[0].id));
      }
    } catch {
      setMyListings([]);
    }
  };

  const handleSendOffer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!offerOrg || !selectedListingId) return;
    setOfferFeedback(null);
    try {
      await apiRequest('/api/offers', {
        method: 'POST',
        body: JSON.stringify({
          listing_id: Number(selectedListingId),
          organisation_id: offerOrg.id,
          match_score: offerOrg.match_score,
          distance_km: offerOrg.distance_km,
          match_reasons: offerOrg.match_reasons || [],
          message: offerMessage,
        }),
      });
      setOfferFeedback({ type: 'ok', text: `Food offer sent to ${offerOrg.name}! Track status in My Donations.` });
    } catch (err: any) {
      setOfferFeedback({ type: 'err', text: err.message });
    }
  };

  const activeDistrictObj = districts.find((d) => d.district === district);
  const lowCoverage = activeDistrictObj && activeDistrictObj.total_discovered <= 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Find & Match Receiving Organisations</h1>
          <p className="text-sm text-[#64748B]">
            Transparent weighted geospatial matching across all 38 Tamil Nadu districts.
          </p>
        </div>

        <button
          onClick={() => setEmergency((v) => !v)}
          className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold border transition ${
            emergency
              ? 'bg-[#DC2626] border-[#DC2626] text-white shadow-sm'
              : 'bg-white border-orange-300 text-orange-700 hover:bg-orange-50'
          }`}
        >
          <Zap className="w-4 h-4" />
          {t('emergency_mode')}: {emergency ? 'ON' : 'OFF'}
        </button>
      </div>

      {/* Filters Card */}
      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-5 relative">
            <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-3" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t('search_placeholder')}
              className="w-full pl-9 pr-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
            />
          </div>
          <div className="md:col-span-3">
            <select
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              <option value="All">All 38 TN Districts</option>
              {districts.map((d) => (
                <option key={d.district} value={d.district}>
                  {d.district} ({d.district_ta}) [{d.total_discovered}]
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-2">
            <select
              value={radiusKm}
              onChange={(e) => setRadiusKm(e.target.value)}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              <option value="2">Within 2 km</option>
              <option value="5">Within 5 km</option>
              <option value="10">Within 10 km</option>
              <option value="25">Within 25 km</option>
              <option value="50">Within 50 km</option>
              <option value="100">Within 100 km</option>
              <option value="all">All Tamil Nadu</option>
            </select>
          </div>
          <div className="md:col-span-2">
            <button
              onClick={() => setLocationModalOpen(true)}
              className="w-full py-2.5 px-3 rounded-xl border border-[#E2E8F0] hover:border-[#16A34A] text-xs font-semibold text-[#172B24] flex items-center justify-center gap-1.5"
            >
              <MapPin className="w-3.5 h-3.5 text-[#16A34A]" /> Set Point
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select
            value={orgCategory}
            onChange={(e) => setOrgCategory(e.target.value)}
            className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] outline-none"
          >
            <option value="All">All Organisation Types</option>
            {ORG_CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
          <select
            value={foodCategory}
            onChange={(e) => setFoodCategory(e.target.value)}
            className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] outline-none"
          >
            <option value="">Any Food Category</option>
            {FOOD_CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
          <select
            value={verificationStatus}
            onChange={(e) => setVerificationStatus(e.target.value)}
            className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] outline-none"
          >
            <option value="All">All Verification Statuses</option>
            {['Verified', 'Official Source', 'Publicly Listed', 'Pending Verification', 'Contact Unavailable'].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Low Coverage Intelligence Alert */}
      {lowCoverage && (
        <div className="flex items-start gap-3 p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs">
          <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0 mt-0.5" />
          <div>
            <strong>{t('coverage_alert')}</strong> ({activeDistrictObj.district} currently has {activeDistrictObj.total_discovered} organisation(s) listed).
          </div>
        </div>
      )}

      {/* Auto Radius Expansion Notice */}
      {expansionMsg && (
        <div className="flex items-start gap-2.5 p-3.5 rounded-2xl bg-blue-50 border border-blue-200 text-[#2563EB] text-xs font-medium">
          <Info className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{expansionMsg}</span>
        </div>
      )}

      {/* Results Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#64748B]">
        <div>
          Showing <strong className="text-[#172B24]">{results.length}</strong> ranked organisations
          {disclaimer && <span className="ml-2 hidden sm:inline">· {disclaimer}</span>}
        </div>
        <div className="text-[11px]">
          Weights: Geo 25% · Food 25% · Capacity 20% · Avail 15% · Diet 10% · Verified 5%
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-[#64748B] gap-2">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Finding suitable organisations...
        </div>
      ) : results.length === 0 ? (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center space-y-2">
          <Search className="w-8 h-8 text-slate-300 mx-auto" />
          <div className="font-bold text-[#172B24]">No matching organisations found</div>
          <p className="text-xs text-[#64748B]">Try clearing filters or selecting “All Tamil Nadu”.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {results.map((org) => (
            <OrgCard key={org.id} org={org} showScore onSendOffer={openOfferModal} />
          ))}
        </div>
      )}

      {/* Send Food Offer Modal */}
      {offerOrg && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-elevated w-full max-w-md overflow-hidden">
            <div className="flex items-center justify-between px-5 py-4 border-b border-[#E2E8F0]">
              <h3 className="font-bold text-[#172B24] text-sm">Send Food Offer</h3>
              <button onClick={() => setOfferOrg(null)} className="p-1 text-[#64748B] hover:bg-slate-100 rounded-lg">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleSendOffer} className="p-5 space-y-4">
              <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs">
                <div className="font-bold text-[#172B24]">{offerOrg.name}</div>
                <div className="text-[#64748B]">{offerOrg.district} · Match {offerOrg.match_score?.toFixed(0)}/100</div>
              </div>

              {myListings.length === 0 ? (
                <div className="text-xs text-[#64748B] space-y-2">
                  <p>You don't have an eligible active food listing yet.</p>
                  <button
                    type="button"
                    onClick={() => navigate('/donate')}
                    className="px-4 py-2 rounded-xl bg-[#16A34A] text-white font-semibold"
                  >
                    Create Food Listing First
                  </button>
                </div>
              ) : (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-[#172B24] mb-1">Select Food Listing</label>
                    <select
                      value={selectedListingId}
                      onChange={(e) => setSelectedListingId(e.target.value)}
                      className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
                    >
                      {myListings.map((l) => (
                        <option key={l.id} value={l.id}>
                          {l.title} ({l.quantity} {l.quantity_unit}) — {l.status}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-[#172B24] mb-1">Message / Pickup Notes</label>
                    <textarea
                      rows={3}
                      value={offerMessage}
                      onChange={(e) => setOfferMessage(e.target.value)}
                      placeholder="Confirm packaging, ready time, or contact instructions..."
                      className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] outline-none"
                    />
                  </div>
                  {offerFeedback && (
                    <div
                      className={`p-3 rounded-xl text-xs flex items-start gap-2 ${
                        offerFeedback.type === 'ok'
                          ? 'bg-[#DCFCE7] text-[#15803D]'
                          : 'bg-red-50 text-[#DC2626]'
                      }`}
                    >
                      {offerFeedback.type === 'ok' && <CheckCircle2 className="w-4 h-4 shrink-0" />}
                      <span>{offerFeedback.text}</span>
                    </div>
                  )}
                  <button
                    type="submit"
                    className="w-full py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm transition"
                  >
                    Send Offer Now
                  </button>
                </>
              )}
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
