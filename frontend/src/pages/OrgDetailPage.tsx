import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  MapPin,
  Phone,
  Mail,
  Globe,
  ExternalLink,
  Clock,
  Navigation,
  ShieldCheck,
  AlertCircle,
  ArrowLeft,
  Flag,
  CheckCircle2,
  Loader2,
} from 'lucide-react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import { apiRequest } from '../services/api';
import { Organisation } from '../types';
import { VerificationBadge } from '../components/StatusBadge';

export const OrgDetailPage: React.FC = () => {
  const { id } = useParams();
  const [org, setOrg] = useState<Organisation | null>(null);
  const [loading, setLoading] = useState(true);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportSubject, setReportSubject] = useState('');
  const [reportDetails, setReportDetails] = useState('');
  const [reportSent, setReportSent] = useState(false);

  useEffect(() => {
    apiRequest<Organisation>(`/api/organisations/${id}`)
      .then(setOrg)
      .catch(() => setOrg(null))
      .finally(() => setLoading(false));
  }, [id]);

  const handleReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!org) return;
    await apiRequest('/api/organisations/reports', {
      method: 'POST',
      body: JSON.stringify({
        report_type: 'data_correction',
        target_organisation_id: org.id,
        district: org.district,
        subject: reportSubject,
        details: reportDetails,
      }),
    });
    setReportSent(true);
    setReportOpen(false);
  };

  if (loading) {
    return (
      <div className="py-20 flex items-center justify-center text-[#64748B] gap-2">
        <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading organisation profile...
      </div>
    );
  }
  if (!org) {
    return (
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center space-y-3">
        <div className="font-bold text-[#172B24]">Organisation not found</div>
        <Link to="/find-organisations" className="text-sm text-[#16A34A] font-semibold">
          ← Back to Directory
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Link to="/find-organisations" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#64748B] hover:text-[#16A34A]">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Organisations
      </Link>

      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <VerificationBadge status={org.verification_status} />
              <span className="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 text-xs font-medium">
                {org.category}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#F8FAFC] border border-[#E2E8F0] text-[#64748B] text-xs font-medium">
                {org.district} District
              </span>
            </div>
            <h1 className="text-2xl font-extrabold text-[#172B24]">{org.name}</h1>
            {org.name_ta && <p className="text-sm text-[#64748B]">{org.name_ta}</p>}
            {org.description && <p className="text-sm text-[#475569] max-w-3xl pt-1">{org.description}</p>}
          </div>

          <div className="flex flex-wrap gap-2">
            {org.contact?.phone_primary && (
              <a
                href={`tel:${org.contact.phone_primary.replace(/\s+/g, '')}`}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold"
              >
                <Phone className="w-4 h-4" /> Call Organisation
              </a>
            )}
            {org.latitude != null && org.longitude != null && (
              <a
                href={`https://www.google.com/maps/dir/?api=1&destination=${org.latitude},${org.longitude}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-[#E2E8F0] hover:bg-slate-50 text-xs font-semibold text-[#172B24]"
              >
                <Navigation className="w-4 h-4 text-[#16A34A]" /> Get Directions
              </a>
            )}
            <button
              onClick={() => setReportOpen(!reportOpen)}
              className="inline-flex items-center gap-1.5 px-3 py-2.5 rounded-xl border border-[#E2E8F0] hover:bg-amber-50 text-xs font-medium text-[#64748B]"
            >
              <Flag className="w-3.5 h-3.5" /> Suggest Correction
            </button>
          </div>
        </div>

        {reportSent && (
          <div className="p-3 rounded-xl bg-[#DCFCE7] text-[#15803D] text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" /> Correction suggestion submitted for administrator review.
          </div>
        )}

        {reportOpen && (
          <form onSubmit={handleReport} className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-3">
            <div className="text-xs font-bold text-[#172B24]">Suggest Data Correction / Food Acceptance Update</div>
            <input
              required
              placeholder="Subject (e.g., Updated phone number or timings)"
              value={reportSubject}
              onChange={(e) => setReportSubject(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-lg border border-[#E2E8F0] bg-white outline-none"
            />
            <textarea
              required
              rows={2}
              placeholder="Provide updated verifiable details or official source link..."
              value={reportDetails}
              onChange={(e) => setReportDetails(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-lg border border-[#E2E8F0] bg-white outline-none"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-[#16A34A] text-white text-xs font-semibold">
              Submit Update
            </button>
          </form>
        )}
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Contact & Provenance */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
            <h2 className="text-base font-bold text-[#172B24] flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#16A34A]" /> Public Contact & Data Provenance
            </h2>
            <div className="grid sm:grid-cols-2 gap-4 text-xs">
              <div className="space-y-2.5">
                <div>
                  <div className="text-[#64748B] font-medium">Address</div>
                  <div className="text-[#172B24] font-semibold mt-0.5 flex items-start gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-[#16A34A] shrink-0 mt-0.5" />
                    {org.full_address}
                  </div>
                </div>
                <div>
                  <div className="text-[#64748B] font-medium">Primary Telephone</div>
                  <div className="text-[#172B24] font-semibold mt-0.5">
                    {org.contact?.phone_primary || 'Contact number unavailable'}
                  </div>
                </div>
                {org.contact?.phone_alt && (
                  <div>
                    <div className="text-[#64748B] font-medium">Alternative Telephone</div>
                    <div className="text-[#172B24] font-semibold mt-0.5">{org.contact.phone_alt}</div>
                  </div>
                )}
                <div>
                  <div className="text-[#64748B] font-medium">Email</div>
                  <div className="text-[#172B24] font-semibold mt-0.5 flex items-center gap-1.5">
                    <Mail className="w-3.5 h-3.5 text-[#64748B]" />
                    {org.contact?.email || 'Not publicly available'}
                  </div>
                </div>
              </div>

              <div className="space-y-2.5">
                <div>
                  <div className="text-[#64748B] font-medium">Website</div>
                  {org.website ? (
                    <a href={org.website} target="_blank" rel="noreferrer" className="text-[#2563EB] font-semibold hover:underline inline-flex items-center gap-1 mt-0.5">
                      <Globe className="w-3.5 h-3.5" /> {org.website}
                    </a>
                  ) : (
                    <div className="text-[#64748B] mt-0.5">Not publicly available</div>
                  )}
                </div>
                <div>
                  <div className="text-[#64748B] font-medium">Information Source</div>
                  <div className="text-[#172B24] font-semibold mt-0.5">
                    {org.source_label || 'Public directory'}
                    {org.source_url && (
                      <a href={org.source_url} target="_blank" rel="noreferrer" className="ml-2 text-[#2563EB] hover:underline inline-flex items-center gap-0.5">
                        View <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-[#64748B] font-medium">Collection Timings</div>
                  <div className="text-[#172B24] font-semibold mt-0.5 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-[#64748B]" />
                    {org.collection_timings}
                  </div>
                </div>
                <div>
                  <div className="text-[#64748B] font-medium">Last Admin Verification</div>
                  <div className="text-[#172B24] font-semibold mt-0.5">
                    {org.last_verified_at ? new Date(org.last_verified_at).toLocaleDateString() : 'Awaiting direct admin confirmation'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Food Acceptance Policy */}
          <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-3">
            <h2 className="text-base font-bold text-[#172B24]">Food Acceptance Policy</h2>
            {org.food_preferences?.acceptance_confirmed ? (
              <div className="space-y-3 text-xs">
                <div className="flex items-center gap-2 text-[#15803D] font-semibold bg-[#DCFCE7] px-3 py-2 rounded-xl">
                  <CheckCircle2 className="w-4 h-4" /> Acceptance profile confirmed from source/organisation.
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(org.food_preferences.accepted_categories || []).map((c) => (
                    <span key={c} className="px-2.5 py-1 rounded-lg bg-[#F0FDF4] border border-[#BBF7D0] text-[#15803D] font-medium">
                      {c}
                    </span>
                  ))}
                </div>
              </div>
            ) : (
              <div className="flex items-start gap-2.5 p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-[#F59E0B]" />
                <div>
                  <strong>Do not assume acceptance.</strong> This organisation has not yet confirmed whether it accepts cooked surplus food, packaged items, or dry groceries. Call first to verify.
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Location Map */}
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3">
          <h2 className="text-base font-bold text-[#172B24]">Map Location</h2>
          {org.latitude != null && org.longitude != null ? (
            <>
              <div className="h-64 rounded-xl overflow-hidden border border-[#E2E8F0]">
                <MapContainer center={[org.latitude, org.longitude]} zoom={13} className="h-full w-full">
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                  <Marker position={[org.latitude, org.longitude]}>
                    <Popup>{org.name}</Popup>
                  </Marker>
                </MapContainer>
              </div>
              {org.geocode_note && <p className="text-[11px] text-amber-700">{org.geocode_note}</p>}
            </>
          ) : (
            <div className="p-6 rounded-xl bg-[#F8FAFC] border border-dashed border-[#CBD5E1] text-center text-xs text-[#64748B]">
              Exact coordinates are not publicly confirmed. Excluded from precise radius mapping until verified.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
