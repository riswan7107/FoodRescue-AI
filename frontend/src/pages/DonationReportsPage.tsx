import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  MapPin,
  Users,
  Building2,
  CheckCircle2,
  Clock,
  Utensils,
  Filter,
  Loader2,
  Info,
  ArrowRight,
  Image as ImageIcon,
  ShieldCheck,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest, assetUrl } from '../services/api';
import { FoodListing } from '../types';
import { LifecycleBadge, SafetyBadge, VerificationBadge } from '../components/StatusBadge';

export const DonationReportsPage: React.FC = () => {
  const { districts } = useApp();
  const [tab, setTab] = useState<'reports' | 'donors'>('reports');
  const [listings, setListings] = useState<FoodListing[]>([]);
  const [donors, setDonors] = useState<any[]>([]);
  const [districtFilter, setDistrictFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams({ limit: '50' });
      if (districtFilter !== 'All') qs.set('district', districtFilter);
      if (statusFilter !== 'All') qs.set('status', statusFilter);

      const [lRes, dRes] = await Promise.all([
        apiRequest(`/api/listings?${qs.toString()}`),
        apiRequest('/api/listings/donors'),
      ]);
      setListings(lRes.listings || []);
      setDonors(dRes.donors || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [districtFilter, statusFilter]);

  const completedCount = listings.filter((l) => l.status === 'Completed').length;
  const activeCount = listings.filter((l) =>
    ['Offer Sent', 'Accepted', 'Pickup Scheduled', 'Collected', 'Delivered', 'Pending Human Review'].includes(l.status)
  ).length;
  const totalMeals = listings.reduce((acc, l) => acc + (l.servings_estimate || 0), 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Live Donation Reports & Participating Donors</h1>
          <p className="text-sm text-[#64748B]">
            Real-time feed of surplus food donations with photographs, safety screening checks, receiving organisations, and participating Tamil Nadu donors.
          </p>
        </div>
        <Link
          to="/donate"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold shadow-sm"
        >
          + Report Surplus Food
        </Link>
      </div>

      {/* Transparency Banner */}
      <div className="flex items-start gap-2.5 p-3.5 rounded-2xl bg-blue-50 border border-blue-200 text-xs text-[#1E3A8A]">
        <Info className="w-4 h-4 shrink-0 mt-0.5 text-[#2563EB]" />
        <span>
          <strong>Demonstration Showcase Note:</strong> Sample donor profiles and donation reports marked <em>(Demo Donor)</em> are illustrative records with generated food photographs demonstrating the end-to-end Tamil Nadu food rescue lifecycle. Receiving organisations shown are real publicly documented Tamil Nadu organisations from our provenance-tracked directory.
        </span>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Total Donation Reports</div>
          <div className="text-2xl font-extrabold text-[#172B24] mt-1">{listings.length}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Active / In-Progress</div>
          <div className="text-2xl font-extrabold text-[#2563EB] mt-1">{activeCount}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Completed Rescues</div>
          <div className="text-2xl font-extrabold text-[#16A34A] mt-1">{completedCount}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Participating Donors</div>
          <div className="text-2xl font-extrabold text-[#172B24] mt-1">{donors.length}</div>
          <div className="text-[11px] text-[#64748B]">~{totalMeals} est. servings across reports</div>
        </div>
      </div>

      {/* Tabs + Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            onClick={() => setTab('reports')}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition inline-flex items-center gap-1.5 ${
              tab === 'reports'
                ? 'bg-[#DCFCE7] border-[#16A34A] text-[#15803D]'
                : 'bg-white border-[#E2E8F0] text-[#475569] hover:bg-slate-50'
            }`}
          >
            <Utensils className="w-3.5 h-3.5" /> Donation Reports ({listings.length})
          </button>
          <button
            onClick={() => setTab('donors')}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition inline-flex items-center gap-1.5 ${
              tab === 'donors'
                ? 'bg-[#DCFCE7] border-[#16A34A] text-[#15803D]'
                : 'bg-white border-[#E2E8F0] text-[#475569] hover:bg-slate-50'
            }`}
          >
            <Users className="w-3.5 h-3.5" /> Donors Directory ({donors.length})
          </button>
        </div>

        {tab === 'reports' && (
          <div className="flex flex-wrap items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-[#64748B]" />
            <select
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              <option value="All">All Districts</option>
              {districts.map((d) => (
                <option key={d.district} value={d.district}>
                  {d.district}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              <option value="All">All Statuses</option>
              {['Completed', 'Delivered', 'Collected', 'Pickup Scheduled', 'Offer Sent', 'Pending Human Review', 'Ready for Organisation Matching'].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {loading ? (
        <div className="py-16 flex items-center justify-center gap-2 text-[#64748B]">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading reports...
        </div>
      ) : tab === 'reports' ? (
        listings.length === 0 ? (
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center text-sm text-[#64748B]">
            No donation reports match the current filters.
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
            {listings.map((item) => {
              const photo = assetUrl(item.images?.[0]?.file_url);
              const confirmPhoto = assetUrl(item.pickup_summary?.photo_url);
              return (
                <div
                  key={item.id}
                  className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card hover:shadow-elevated transition-shadow overflow-hidden flex flex-col"
                >
                  {/* Food Photo */}
                  <div className="relative h-48 bg-slate-100 overflow-hidden">
                    {photo ? (
                      <img
                        src={photo}
                        alt={item.title}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex flex-col items-center justify-center text-slate-400 text-xs gap-1">
                        <ImageIcon className="w-8 h-8" />
                        No photo uploaded
                      </div>
                    )}
                    <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
                      <LifecycleBadge status={item.status} />
                    </div>
                    {item.is_emergency && (
                      <span className="absolute top-3 right-3 px-2 py-0.5 rounded-full bg-[#DC2626] text-white text-[10px] font-bold">
                        URGENT
                      </span>
                    )}
                    <div className="absolute bottom-2 right-2 px-2.5 py-1 rounded-lg bg-slate-900/70 backdrop-blur-sm text-white text-[11px] font-semibold">
                      {item.quantity} {item.quantity_unit} · ~{item.servings_estimate || 0} meals
                    </div>
                  </div>

                  {/* Report Details */}
                  <div className="p-5 flex-1 flex flex-col justify-between gap-3">
                    <div className="space-y-2.5">
                      <div>
                        <div className="text-[11px] font-semibold text-[#16A34A] uppercase tracking-wide">
                          {item.category} · {item.dietary_type}
                        </div>
                        <h3 className="text-base font-bold text-[#172B24] leading-snug mt-0.5">
                          {item.title}
                        </h3>
                        <p className="text-xs text-[#64748B] line-clamp-2 mt-1">{item.description}</p>
                      </div>

                      {/* Donor Box */}
                      <div className="p-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs space-y-0.5">
                        <div className="flex items-center gap-1.5 font-semibold text-[#172B24]">
                          <Users className="w-3.5 h-3.5 text-[#16A34A] shrink-0" />
                          <span>{item.donor_business_name || item.donor_name || 'Verified Donor'}</span>
                        </div>
                        <div className="text-[11px] text-[#64748B] flex items-center gap-1.5">
                          <MapPin className="w-3 h-3 shrink-0" />
                          {item.pickup_address} ({item.district})
                        </div>
                      </div>

                      {/* Receiving Org Link */}
                      {item.matched_organisation ? (
                        <Link
                          to={`/organisations/${item.matched_organisation.id}`}
                          className="block p-2.5 rounded-xl bg-[#F0FDF4] border border-[#BBF7D0] hover:bg-[#DCFCE7] transition text-xs space-y-0.5"
                        >
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-bold text-[#15803D] inline-flex items-center gap-1">
                              <Building2 className="w-3.5 h-3.5 shrink-0" />
                              {item.matched_organisation.offer_status === 'Accepted'
                                ? 'Donated to / Accepted by:'
                                : 'Offered to:'}
                            </span>
                            <ArrowRight className="w-3.5 h-3.5 text-[#15803D]" />
                          </div>
                          <div className="font-semibold text-[#172B24] truncate">
                            {item.matched_organisation.name}
                          </div>
                          <div className="flex items-center gap-2 text-[10px] text-[#166534]">
                            <span>{item.matched_organisation.district}</span>
                            {item.matched_organisation.match_score != null && (
                              <span>· Match {Math.round(item.matched_organisation.match_score)}/100</span>
                            )}
                          </div>
                        </Link>
                      ) : (
                        <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-[11px] text-amber-800 flex items-center gap-1.5">
                          <Clock className="w-3.5 h-3.5 shrink-0" />
                          Awaiting organisation matching / human check
                        </div>
                      )}

                      {item.latest_assessment && (
                        <div>
                          <SafetyBadge status={item.latest_assessment.status} />
                        </div>
                      )}

                      {/* Collection Handoff Proof */}
                      {confirmPhoto && (
                        <div className="pt-2 border-t border-[#E2E8F0] flex items-center gap-2.5">
                          <a
                            href={confirmPhoto}
                            target="_blank"
                            rel="noreferrer"
                            className="shrink-0"
                          >
                            <img
                              src={confirmPhoto}
                              alt="Collection confirmation"
                              className="w-12 h-12 rounded-lg object-cover border border-[#86EFAC]"
                            />
                          </a>
                          <div className="text-[11px] text-[#475569] min-w-0">
                            <div className="font-bold text-[#15803D] flex items-center gap-1">
                              <CheckCircle2 className="w-3.5 h-3.5" /> Collection Confirmed
                            </div>
                            <div className="truncate">{item.pickup_summary.recipient_remarks || 'Verified handoff recorded'}</div>
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="pt-3 border-t border-[#E2E8F0] flex items-center justify-between text-[11px] text-[#64748B]">
                      <span>Storage: {item.storage_method || 'Not specified'}</span>
                      {photo && (
                        <a
                          href={photo}
                          target="_blank"
                          rel="noreferrer"
                          className="text-[#2563EB] font-semibold hover:underline"
                        >
                          Full Photo ↗
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )
      ) : (
        /* Donors Directory Tab */
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {donors.map((d) => (
            <div
              key={d.id}
              className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="inline-block px-2 py-0.5 rounded-md bg-[#DCFCE7] text-[#15803D] text-[10px] font-bold uppercase tracking-wide mb-1">
                    {d.donor_type}
                  </span>
                  <h3 className="font-bold text-[#172B24] text-base">
                    {d.business_name || d.full_name}
                  </h3>
                  <div className="text-xs text-[#64748B]">{d.full_name}</div>
                </div>
                {d.is_verified && (
                  <span title="Verified Donor" className="shrink-0">
                    <ShieldCheck className="w-5 h-5 text-[#16A34A]" />
                  </span>
                )}
              </div>

              <div className="flex items-center gap-1.5 text-xs text-[#475569]">
                <MapPin className="w-3.5 h-3.5 text-[#16A34A]" />
                <span>{d.city ? `${d.city}, ${d.district}` : d.district}, Tamil Nadu</span>
              </div>

              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#E2E8F0] text-center">
                <div className="p-2 rounded-xl bg-[#F8FAFC]">
                  <div className="text-sm font-extrabold text-[#172B24]">{d.total_reports}</div>
                  <div className="text-[10px] text-[#64748B]">Reports</div>
                </div>
                <div className="p-2 rounded-xl bg-[#F0FDF4]">
                  <div className="text-sm font-extrabold text-[#15803D]">{d.completed_reports}</div>
                  <div className="text-[10px] text-[#166534]">Rescued</div>
                </div>
                <div className="p-2 rounded-xl bg-blue-50">
                  <div className="text-sm font-extrabold text-[#2563EB]">{d.total_kg_offered} kg</div>
                  <div className="text-[10px] text-[#1E3A8A]">Offered</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
