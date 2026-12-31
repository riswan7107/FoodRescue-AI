import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MapContainer, TileLayer, CircleMarker, Circle, Popup } from 'react-leaflet';
import { Navigation, Layers, Phone } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { ORG_CATEGORIES, Organisation } from '../types';
import { VerificationBadge } from '../components/StatusBadge';

export const MapExplorerPage: React.FC = () => {
  const { location, districts } = useApp();
  const [orgs, setOrgs] = useState<Organisation[]>([]);
  const [category, setCategory] = useState('All');
  const [status, setStatus] = useState('All');
  const [cookedOnly, setCookedOnly] = useState(false);
  const [showCoverageHeat, setShowCoverageHeat] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams({ has_coords: 'true', limit: '200' });
    if (category !== 'All') params.set('category', category);
    if (status !== 'All') params.set('verification_status', status);
    if (cookedOnly) params.set('accepts_cooked', 'true');
    apiRequest(`/api/organisations?${params.toString()}`)
      .then((d) => setOrgs(d.organisations || []))
      .catch(() => {});
  }, [category, status, cookedOnly]);

  const center: [number, number] = location ? [location.latitude, location.longitude] : [10.85, 78.65];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Tamil Nadu Interactive Map Explorer</h1>
          <p className="text-sm text-[#64748B]">
            Displays only geocoded records from our directory ({orgs.length} plotted). Ungeocoded organisations are excluded from fake pins.
          </p>
        </div>

        <button
          onClick={() => setShowCoverageHeat((v) => !v)}
          className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold border transition ${
            showCoverageHeat
              ? 'bg-[#DCFCE7] border-[#16A34A] text-[#15803D]'
              : 'bg-white border-[#E2E8F0] text-[#475569]'
          }`}
        >
          <Layers className="w-4 h-4" />
          {showCoverageHeat ? 'Hide' : 'Show'} District Coverage Heatmap
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-3 flex flex-wrap items-center gap-3">
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] outline-none"
        >
          <option value="All">All Organisation Types</option>
          {ORG_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>

        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] outline-none"
        >
          <option value="All">All Statuses</option>
          {['Verified', 'Official Source', 'Publicly Listed', 'Pending Verification', 'Contact Unavailable'].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>

        <label className="flex items-center gap-2 text-xs font-medium text-[#172B24] cursor-pointer px-2">
          <input
            type="checkbox"
            checked={cookedOnly}
            onChange={(e) => setCookedOnly(e.target.checked)}
            className="rounded accent-[#16A34A]"
          />
          Confirmed Cooked Food Acceptance Only
        </label>

        <div className="flex items-center gap-3 ml-auto text-[11px] text-[#64748B]">
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[#16A34A]" /> Verified</span>
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[#2563EB]" /> Official Source</span>
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-[#F59E0B]" /> Publicly Listed</span>
        </div>
      </div>

      {/* Full Map */}
      <div className="rounded-2xl border border-[#E2E8F0] shadow-card overflow-hidden h-[560px]">
        <MapContainer center={center} zoom={location ? 11 : 7} className="h-full w-full">
          <TileLayer
            attribution="&copy; OpenStreetMap contributors"
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {location && (
            <>
              <Circle
                center={[location.latitude, location.longitude]}
                radius={5000}
                pathOptions={{ color: '#16A34A', fillColor: '#16A34A', fillOpacity: 0.08, weight: 1.5 }}
              />
              <CircleMarker
                center={[location.latitude, location.longitude]}
                radius={8}
                pathOptions={{ color: '#FFFFFF', weight: 2, fillColor: '#172B24', fillOpacity: 1 }}
              >
                <Popup>
                  <div className="text-xs font-bold">Your Selected Location</div>
                  <div className="text-[11px]">{location.display_name}</div>
                </Popup>
              </CircleMarker>
            </>
          )}

          {showCoverageHeat &&
            districts.map((d) => (
              <Circle
                key={d.district}
                center={[d.hq_lat, d.hq_lng]}
                radius={d.total_discovered === 0 ? 18000 : d.total_discovered >= 4 ? 26000 : 20000}
                pathOptions={{
                  color: d.total_discovered === 0 ? '#DC2626' : d.total_discovered >= 4 ? '#16A34A' : '#F59E0B',
                  fillColor: d.total_discovered === 0 ? '#DC2626' : d.total_discovered >= 4 ? '#16A34A' : '#F59E0B',
                  fillOpacity: 0.14,
                  weight: 1,
                }}
              >
                <Popup>
                  <div className="text-xs">
                    <div className="font-bold">{d.district} ({d.district_ta})</div>
                    <div>Organisations listed: <strong>{d.total_discovered}</strong></div>
                    <div>Coverage: <strong>{d.coverage_level}</strong></div>
                  </div>
                </Popup>
              </Circle>
            ))}

          {orgs.map((org) => (
            <CircleMarker
              key={org.id}
              center={[org.latitude!, org.longitude!]}
              radius={8}
              pathOptions={{
                color: '#FFFFFF',
                weight: 2,
                fillColor:
                  org.verification_status === 'Verified'
                    ? '#16A34A'
                    : org.verification_status === 'Official Source'
                    ? '#2563EB'
                    : org.verification_status === 'Contact Unavailable'
                    ? '#DC2626'
                    : '#F59E0B',
                fillOpacity: 0.92,
              }}
            >
              <Popup>
                <div className="space-y-1.5 text-xs min-w-[200px]">
                  <VerificationBadge status={org.verification_status} />
                  <div className="font-bold text-[#172B24]">{org.name}</div>
                  <div className="text-[#64748B]">{org.category} · {org.district}</div>
                  {org.contact?.phone_primary ? (
                    <div className="flex items-center gap-1 text-[#172B24] font-medium">
                      <Phone className="w-3 h-3" /> {org.contact.phone_primary}
                    </div>
                  ) : (
                    <div className="italic text-orange-700">Contact number unavailable</div>
                  )}
                  <div className="flex gap-2 pt-1">
                    <Link to={`/organisations/${org.id}`} className="text-[#16A34A] font-semibold hover:underline">
                      Profile →
                    </Link>
                    <a
                      href={`https://www.google.com/maps/dir/?api=1&destination=${org.latitude},${org.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[#2563EB] font-semibold inline-flex items-center gap-0.5 hover:underline"
                    >
                      <Navigation className="w-3 h-3" /> Directions
                    </a>
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
};
