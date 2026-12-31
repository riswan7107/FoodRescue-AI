import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PlusCircle, Search, XCircle, Sparkles, Loader2, CheckCircle2, KeyRound } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { FoodListing } from '../types';
import { LifecycleBadge, SafetyBadge } from '../components/StatusBadge';

export const MyDonationsPage: React.FC = () => {
  const { user } = useApp();
  const [listings, setListings] = useState<FoodListing[]>([]);
  const [offers, setOffers] = useState<any[]>([]);
  const [pickups, setPickups] = useState<any[]>([]);
  const [recs, setRecs] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [l, o, p, r] = await Promise.all([
        apiRequest('/api/listings/my'),
        apiRequest('/api/offers/sent'),
        apiRequest('/api/pickups'),
        apiRequest('/api/ai/donor-recommendations'),
      ]);
      setListings(l.listings || []);
      setOffers(o.offers || []);
      setPickups(p.pickups || []);
      setRecs(r);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user) loadAll();
  }, [user]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center space-y-3">
        <div className="font-bold text-[#172B24]">Please log in to view your donations</div>
        <Link to="/login" className="inline-block px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
          Log In
        </Link>
      </div>
    );
  }

  const handleCancel = async (id: number) => {
    if (!confirm('Cancel this surplus food listing?')) return;
    await apiRequest(`/api/listings/${id}/cancel`, { method: 'POST' });
    loadAll();
  };

  const handleApproveReview = async (id: number) => {
    try {
      await apiRequest(`/api/listings/${id}/safety-review`, {
        method: 'POST',
        body: JSON.stringify({ decision: 'approved_for_matching', notes: 'Donor human check confirmed.' }),
      });
      loadAll();
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">My Donations & Tracking</h1>
          <p className="text-sm text-[#64748B]">Track every listing from Draft to Confirmed Collection.</p>
        </div>
        <Link to="/donate" className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-sm font-semibold">
          <PlusCircle className="w-4 h-4" /> New Donation
        </Link>
      </div>

      {recs?.tips && (
        <div className="bg-[#F0FDF4] rounded-2xl border border-[#BBF7D0] p-4 space-y-1.5">
          <div className="text-xs font-bold text-[#15803D] flex items-center gap-1.5">
            <Sparkles className="w-4 h-4" /> Smart Donor Recommendations
          </div>
          {recs.tips.map((tip: string, i: number) => (
            <div key={i} className="text-xs text-[#166534]">• {tip}</div>
          ))}
        </div>
      )}

      {loading ? (
        <div className="py-16 flex items-center justify-center gap-2 text-[#64748B]">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading donations...
        </div>
      ) : listings.length === 0 ? (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center space-y-3">
          <div className="font-bold text-[#172B24]">No food listings yet</div>
          <Link to="/donate" className="inline-block px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
            Report Surplus Food
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {listings.map((l) => {
            const pickup = pickups.find((p) => p.listing_id === l.id);
            const listingOffers = offers.filter((o) => o.listing_id === l.id);
            const blocked =
              l.latest_assessment?.status?.includes('Expired') ||
              l.latest_assessment?.status?.includes('High Concern');
            return (
              <div key={l.id} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <LifecycleBadge status={l.status} />
                      {l.is_emergency && (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-red-100 text-[#DC2626]">
                          EMERGENCY
                        </span>
                      )}
                      {l.latest_assessment && <SafetyBadge status={l.latest_assessment.status} />}
                    </div>
                    <h3 className="text-base font-bold text-[#172B24]">{l.title}</h3>
                    <p className="text-xs text-[#64748B]">
                      {l.category} · {l.quantity} {l.quantity_unit} (~{l.estimated_kg} kg) · {l.district} · {l.dietary_type}
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {l.status === 'Pending Human Review' && !blocked && (
                      <button
                        onClick={() => handleApproveReview(l.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#16A34A] text-white text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Confirm Human Check
                      </button>
                    )}
                    {!['Expired', 'Cancelled', 'Completed', 'Rejected'].includes(l.status) && (
                      <Link
                        to={`/find-organisations?listing_id=${l.id}&district=${encodeURIComponent(l.district)}`}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-[#16A34A] text-[#16A34A] text-xs font-semibold hover:bg-[#DCFCE7]"
                      >
                        <Search className="w-3.5 h-3.5" /> Match Orgs
                      </Link>
                    )}
                    {!['Collected', 'Delivered', 'Completed', 'Cancelled'].includes(l.status) && (
                      <button
                        onClick={() => handleCancel(l.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-[#E2E8F0] text-[#DC2626] hover:bg-red-50 text-xs font-medium"
                      >
                        <XCircle className="w-3.5 h-3.5" /> Cancel
                      </button>
                    )}
                  </div>
                </div>

                {listingOffers.length > 0 && (
                  <div className="pt-2 border-t border-[#E2E8F0] space-y-1">
                    <div className="text-[11px] font-bold text-[#64748B]">Offers Sent:</div>
                    {listingOffers.map((o) => (
                      <div key={o.id} className="text-xs flex flex-wrap items-center justify-between gap-2 bg-[#F8FAFC] px-3 py-2 rounded-lg">
                        <span className="font-medium text-[#172B24]">{o.organisation?.name}</span>
                        <span className="font-semibold text-[#2563EB]">{o.status}</span>
                      </div>
                    ))}
                  </div>
                )}

                {pickup && (
                  <div className="p-3 rounded-xl bg-blue-50 border border-blue-200 text-xs flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 text-[#1E3A8A] font-medium">
                      <KeyRound className="w-4 h-4 text-[#2563EB]" />
                      Pickup Status: <strong>{pickup.status}</strong>
                    </div>
                    {pickup.confirmation_code && (
                      <span className="px-2.5 py-1 rounded-lg bg-white border border-blue-200 font-mono font-bold text-[#2563EB]">
                        Code: {pickup.confirmation_code}
                      </span>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
