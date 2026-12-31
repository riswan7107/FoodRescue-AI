import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  MapPin,
  Search,
  PlusCircle,
  ShieldCheck,
  Navigation,
  Sparkles,
  CheckCircle2,
  Building2,
  AlertTriangle,
  ArrowRight,
  Users,
  Scale,
  MapPinned,
  Utensils,
} from 'lucide-react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import { useApp } from '../context/AppContext';
import { apiRequest, assetUrl } from '../services/api';
import { FoodListing, Organisation } from '../types';
import { OrgCard } from '../components/OrgCard';
import { LifecycleBadge } from '../components/StatusBadge';

export const HomePage: React.FC = () => {
  const { t, location, detectLocation, setLocationModalOpen, districts } = useApp();
  const [summary, setSummary] = useState<any>(null);
  const [orgs, setOrgs] = useState<Organisation[]>([]);
  const [recentReports, setRecentReports] = useState<FoodListing[]>([]);

  useEffect(() => {
    apiRequest('/api/analytics/overview').then((d) => setSummary(d.summary)).catch(() => {});
    apiRequest('/api/organisations?limit=60').then((d) => setOrgs(d.organisations || [])).catch(() => {});
    apiRequest('/api/listings?limit=6').then((d) => setRecentReports(d.listings || [])).catch(() => {});
  }, []);

  const mappedOrgs = orgs.filter((o) => o.latitude != null && o.longitude != null);
  const featured = orgs.slice(0, 3);

  const orgCategories = [
    'Food Banks',
    'Orphanages',
    "Children's Homes",
    'Old-Age Homes',
    'Charitable Trusts',
    'Community Kitchens',
    'Homeless Shelters',
    'Registered NGOs',
  ];

  return (
    <div className="space-y-12 pb-8">
      {/* Hero Section */}
      <section className="relative bg-white rounded-3xl border border-[#E2E8F0] shadow-card overflow-hidden">
        <div className="grid lg:grid-cols-12 gap-8 p-6 sm:p-10 lg:p-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#DCFCE7] text-[#15803D] text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              All 38 Tamil Nadu Districts Covered · AI + FSSAI-Aligned Rules
            </div>
            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#172B24] tracking-tight leading-[1.12]">
              {t('hero_title')}
            </h1>
            <p className="text-base sm:text-lg text-[#64748B] max-w-2xl leading-relaxed">
              {t('hero_subtitle')}
            </p>

            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                to="/donate"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm shadow-sm transition"
              >
                <PlusCircle className="w-4 h-4" />
                {t('btn_donate')}
              </Link>
              <Link
                to="/find-organisations"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-[#F8FAFC] hover:bg-[#DCFCE7] border border-[#E2E8F0] hover:border-[#86EFAC] text-[#172B24] font-semibold text-sm transition"
              >
                <Search className="w-4 h-4 text-[#16A34A]" />
                {t('btn_find')}
              </Link>
            </div>

            {/* Live Location Detection Bar */}
            <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-2.5 min-w-0">
                <MapPin className="w-5 h-5 text-[#16A34A] shrink-0 mt-0.5" />
                <div className="min-w-0">
                  <div className="text-xs font-bold text-[#172B24]">
                    {location ? `${location.town || location.district}, Tamil Nadu` : 'Detect or choose your location'}
                  </div>
                  <div className="text-[11px] text-[#64748B] truncate">
                    {location
                      ? `${location.display_name}`
                      : 'Allow GPS or pick any of the 38 TN districts, taluks, or PIN codes.'}
                  </div>
                </div>
              </div>
              <div className="flex gap-2 shrink-0">
                <button
                  onClick={detectLocation}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-[#E2E8F0] hover:border-[#16A34A] text-xs font-semibold text-[#172B24] transition"
                >
                  <Navigation className="w-3.5 h-3.5 text-[#16A34A]" />
                  {t('btn_detect_loc')}
                </button>
                <button
                  onClick={() => setLocationModalOpen(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#172B24] text-white text-xs font-semibold hover:bg-[#244036] transition"
                >
                  {t('btn_change_loc')}
                </button>
              </div>
            </div>
          </div>

          {/* Interactive Tamil Nadu Preview Map */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-[#E2E8F0] overflow-hidden shadow-sm h-[340px] sm:h-[380px] relative">
              <MapContainer center={[10.85, 78.65]} zoom={7} className="h-full w-full" scrollWheelZoom={false}>
                <TileLayer
                  attribution="&copy; OpenStreetMap contributors"
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                {mappedOrgs.map((org) => (
                  <CircleMarker
                    key={org.id}
                    center={[org.latitude!, org.longitude!]}
                    radius={7}
                    pathOptions={{
                      color: '#FFFFFF',
                      weight: 2,
                      fillColor:
                        org.verification_status === 'Verified'
                          ? '#16A34A'
                          : org.verification_status === 'Official Source'
                          ? '#2563EB'
                          : '#F59E0B',
                      fillOpacity: 0.9,
                    }}
                  >
                    <Popup>
                      <div className="text-xs">
                        <div className="font-bold text-[#172B24]">{org.name}</div>
                        <div className="text-[#64748B]">{org.category} · {org.district}</div>
                        <Link to={`/organisations/${org.id}`} className="text-[#16A34A] font-semibold mt-1 inline-block">
                          View details →
                        </Link>
                      </div>
                    </Popup>
                  </CircleMarker>
                ))}
              </MapContainer>
              <Link
                to="/map"
                className="absolute bottom-3 right-3 z-[400] px-3 py-1.5 rounded-lg bg-white/95 border border-[#E2E8F0] shadow text-xs font-semibold text-[#172B24] hover:text-[#16A34A]"
              >
                Open Full Map →
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Honest Live Database Statistics */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-bold text-[#172B24]">Live Platform Directory & Rescue Metrics</h2>
          <span className="text-xs text-[#64748B] bg-white border border-[#E2E8F0] px-3 py-1 rounded-full">
            Live database figures · Zero fabricated impact numbers
          </span>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              label: 'TN Districts Supported',
              value: summary ? `${summary.total_tn_districts}` : '38',
              sub: summary ? `${summary.districts_with_organisations} with active records` : 'Loading...',
              icon: MapPinned,
              color: 'text-[#16A34A] bg-[#DCFCE7]',
            },
            {
              label: 'Listed Organisations',
              value: summary ? `${summary.total_organisations}` : '—',
              sub: summary ? `${summary.official_source_organisations} official source · ${summary.verified_organisations} verified` : '',
              icon: Building2,
              color: 'text-[#2563EB] bg-blue-50',
            },
            {
              label: 'Food Rescued (Confirmed)',
              value: summary ? `${summary.food_rescued_kg} kg` : '—',
              sub: summary ? `${summary.completed_collections} completed collections` : '',
              icon: Scale,
              color: 'text-[#16A34A] bg-[#DCFCE7]',
            },
            {
              label: 'Estimated Meals Saved',
              value: summary ? `${summary.estimated_meals_rescued}` : '—',
              sub: 'Counted only after confirmation',
              icon: Utensils,
              color: 'text-amber-600 bg-amber-50',
            },
          ].map((stat) => (
            <div key={stat.label} className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-card">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center mb-3 ${stat.color}`}>
                <stat.icon className="w-5 h-5" />
              </div>
              <div className="text-2xl font-extrabold text-[#172B24]">{stat.value}</div>
              <div className="text-xs font-semibold text-[#172B24] mt-0.5">{stat.label}</div>
              <div className="text-[11px] text-[#64748B] mt-1">{stat.sub}</div>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="space-y-5">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-2xl font-bold text-[#172B24]">How FoodRescue AI Works</h2>
          <p className="text-sm text-[#64748B] mt-1">
            Responsible, rule-checked redistribution connecting Tamil Nadu kitchens with verified receivers.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { step: '01', title: 'Report Surplus Food', desc: 'Donors log food category, prep time, storage temperature, packaging, and upload a photo.' },
            { step: '02', title: 'AI + Rule Screening', desc: 'OpenCV visual check plus configurable FSSAI-aligned time & temperature rules flag concerns.' },
            { step: '03', title: 'Smart TN Matching', desc: 'Weighted Haversine ranking matches nearby eligible organisations and auto-expands radius if needed.' },
            { step: '04', title: 'Confirm & Track', desc: 'Organisation accepts, volunteer collects, and confirmation code records verified rescue impact.' },
          ].map((s) => (
            <div key={s.step} className="bg-white rounded-2xl border border-[#E2E8F0] p-5 shadow-card space-y-2">
              <div className="text-xs font-extrabold text-[#16A34A] bg-[#DCFCE7] inline-block px-2.5 py-1 rounded-lg">
                Step {s.step}
              </div>
              <h3 className="font-bold text-[#172B24]">{s.title}</h3>
              <p className="text-xs text-[#64748B] leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Recent Donation Reports Showcase (with photos) */}
      {recentReports.length > 0 && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-xl font-bold text-[#172B24]">Active & Completed Donation Reports</h2>
              <p className="text-xs text-[#64748B]">
                Example surplus food donations with photographs, donors, and linked receiving organisations (demo showcase records clearly labelled).
              </p>
            </div>
            <Link to="/reports" className="text-sm font-semibold text-[#16A34A] hover:underline flex items-center gap-1">
              View All Reports & Donors <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {recentReports.slice(0, 3).map((rep) => (
              <Link
                key={rep.id}
                to="/reports"
                className="group bg-white rounded-2xl border border-[#E2E8F0] shadow-card hover:shadow-elevated transition overflow-hidden flex flex-col"
              >
                <div className="relative h-44 bg-slate-100 overflow-hidden">
                  {rep.images?.[0]?.file_url && (
                    <img
                      src={assetUrl(rep.images[0].file_url)}
                      alt={rep.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                  )}
                  <div className="absolute top-3 left-3">
                    <LifecycleBadge status={rep.status} />
                  </div>
                  <div className="absolute bottom-2 right-2 px-2 py-0.5 rounded-md bg-slate-900/70 text-white text-[11px] font-semibold">
                    {rep.quantity} {rep.quantity_unit}
                  </div>
                </div>
                <div className="p-4 space-y-1.5">
                  <div className="text-[11px] font-semibold text-[#16A34A]">{rep.district} · {rep.category}</div>
                  <h3 className="font-bold text-[#172B24] text-sm line-clamp-1">{rep.title}</h3>
                  <div className="text-xs text-[#64748B] truncate">
                    Donor: <span className="font-medium text-[#172B24]">{rep.donor_business_name || rep.donor_name}</span>
                  </div>
                  {rep.matched_organisation && (
                    <div className="text-xs text-[#15803D] font-medium truncate">
                      → {rep.matched_organisation.name}
                    </div>
                  )}
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Featured Authentic Directory Organisations */}
      {featured.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold text-[#172B24]">Publicly Documented Tamil Nadu Organisations</h2>
              <p className="text-xs text-[#64748B]">Sourced from FSSAI IFSA, government portals, and official organisation websites.</p>
            </div>
            <Link to="/find-organisations" className="text-sm font-semibold text-[#16A34A] hover:underline flex items-center gap-1">
              View All <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {featured.map((org) => (
              <OrgCard key={org.id} org={org} />
            ))}
          </div>
        </section>
      )}

      {/* Categories & Safety Split */}
      <section className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-6 shadow-card space-y-4">
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-[#16A34A]" />
            <h2 className="text-lg font-bold text-[#172B24]">Eligible Organisation Categories</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {orgCategories.map((cat) => (
              <Link
                key={cat}
                to={`/find-organisations`}
                className="px-3.5 py-2 rounded-xl bg-[#F8FAFC] hover:bg-[#DCFCE7] border border-[#E2E8F0] hover:border-[#86EFAC] text-xs font-medium text-[#172B24] transition"
              >
                {cat}
              </Link>
            ))}
          </div>
          <p className="text-xs text-[#64748B] leading-relaxed">
            FoodRescue AI never assumes an orphanage or NGO accepts cooked food. Each organisation must explicitly confirm
            its accepted food categories and dietary preferences.
          </p>
          <Link to="/register-organisation" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#16A34A] hover:underline">
            Register your organisation on FoodRescue AI <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-6 shadow-card space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#16A34A]" />
            <h2 className="text-lg font-bold text-[#172B24]">Food Safety & AI Transparency</h2>
          </div>
          <ul className="space-y-2.5 text-xs text-[#475569]">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#16A34A] shrink-0 mt-0.5" />
              <span>AI image screening checks visible anomalies (sharpness, lighting, unusual colour patches) only.</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#16A34A] shrink-0 mt-0.5" />
              <span>Deterministic FSSAI-aligned time & temperature rules flag expired or danger-zone cooked food.</span>
            </li>
            <li className="flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0 mt-0.5" />
              <span>
                <strong>Never certifies food edible:</strong> photographs cannot detect bacteria, pathogens, or toxins.
                Human confirmation is always required prior to acceptance.
              </span>
            </li>
          </ul>
          <Link to="/quality-check" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#2563EB] hover:underline">
            Try the AI Food Quality Check <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </section>

      {/* Districts Quick Link Strip */}
      <section className="bg-white rounded-2xl border border-[#E2E8F0] p-6 shadow-card space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-bold text-[#172B24]">All 38 Tamil Nadu Districts</h2>
          <Link to="/district-coverage" className="text-xs font-semibold text-[#16A34A] hover:underline">
            Coverage Dashboard →
          </Link>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {districts.map((d) => (
            <Link
              key={d.district}
              to={`/find-organisations?district=${encodeURIComponent(d.district)}`}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition ${
                d.total_discovered > 0
                  ? 'bg-[#F0FDF4] border-[#BBF7D0] text-[#15803D] hover:bg-[#DCFCE7]'
                  : 'bg-[#F8FAFC] border-[#E2E8F0] text-[#64748B] hover:border-slate-300'
              }`}
              title={`${d.district_ta} · ${d.total_discovered} organisation(s) listed`}
            >
              {d.district} {d.total_discovered > 0 ? `(${d.total_discovered})` : ''}
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
};
