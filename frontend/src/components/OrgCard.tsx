import React from 'react';
import { Link } from 'react-router-dom';
import {
  Phone,
  Globe,
  MapPin,
  Navigation,
  Clock,
  ExternalLink,
  Send,
  Mail,
  AlertCircle,
  CheckCircle2,
  Info,
  MessageCircle,
} from 'lucide-react';
import { Organisation } from '../types';
import { VerificationBadge } from './StatusBadge';

interface Props {
  org: Organisation;
  onSendOffer?: (org: Organisation) => void;
  showScore?: boolean;
}

export const OrgCard: React.FC<Props> = ({ org, onSendOffer, showScore = false }) => {
  const phone = org.contact?.phone_primary;
  const waVerified = org.contact?.whatsapp_verified && org.contact?.whatsapp_number;
  const mapsUrl =
    org.latitude != null && org.longitude != null
      ? `https://www.google.com/maps/dir/?api=1&destination=${org.latitude},${org.longitude}`
      : org.full_address && org.full_address !== 'Not publicly available'
      ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(org.full_address)}`
      : null;

  return (
    <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card hover:shadow-elevated transition-shadow p-5 flex flex-col justify-between gap-4">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <VerificationBadge status={org.verification_status} />
              <span className="text-xs font-medium text-[#64748B] bg-slate-100 px-2 py-0.5 rounded-md">
                {org.category}
              </span>
              {org.distance_km != null && (
                <span className="text-xs font-semibold text-[#2563EB] bg-blue-50 px-2 py-0.5 rounded-md">
                  {org.distance_km.toFixed(1)} km away
                </span>
              )}
            </div>
            <Link
              to={`/organisations/${org.id}`}
              className="text-base font-bold text-[#172B24] hover:text-[#16A34A] transition line-clamp-2"
            >
              {org.name}
            </Link>
            {org.name_ta && <p className="text-xs text-[#64748B] mt-0.5">{org.name_ta}</p>}
          </div>

          {showScore && org.match_score != null && (
            <div className="shrink-0 text-center bg-[#DCFCE7] border border-[#86EFAC] rounded-xl px-3 py-1.5">
              <div className="text-lg font-extrabold text-[#15803D] leading-tight">
                {Math.round(org.match_score)}
                <span className="text-xs font-semibold">/100</span>
              </div>
              <div className="text-[10px] font-medium text-[#166534] uppercase tracking-wide">Match</div>
            </div>
          )}
        </div>

        <div className="space-y-1.5 text-xs text-[#475569]">
          <div className="flex items-start gap-2">
            <MapPin className="w-3.5 h-3.5 text-[#16A34A] shrink-0 mt-0.5" />
            <span>
              {org.full_address !== 'Not publicly available' ? org.full_address : `${org.district}, Tamil Nadu (Street address not publicly available)`}
            </span>
          </div>

          {org.geocode_note && (
            <div className="flex items-start gap-1.5 text-[11px] text-amber-700 bg-amber-50/70 px-2.5 py-1 rounded-lg">
              <Info className="w-3 h-3 mt-0.5 shrink-0" />
              <span>{org.geocode_note}</span>
            </div>
          )}

          <div className="flex items-center gap-2">
            <Phone className="w-3.5 h-3.5 text-[#64748B] shrink-0" />
            {phone ? (
              <span className="font-medium text-[#172B24]">{phone}</span>
            ) : (
              <span className="italic text-orange-700">Contact number unavailable</span>
            )}
          </div>

          {org.contact?.email && (
            <div className="flex items-center gap-2">
              <Mail className="w-3.5 h-3.5 text-[#64748B] shrink-0" />
              <span className="truncate">{org.contact.email}</span>
            </div>
          )}

          <div className="flex items-center gap-2">
            <Clock className="w-3.5 h-3.5 text-[#64748B] shrink-0" />
            <span>{org.collection_timings}</span>
          </div>
        </div>

        {/* Food Acceptance Honesty Banner */}
        <div
          className={`flex items-start gap-2 px-3 py-2 rounded-xl text-xs border ${
            org.food_preferences?.acceptance_confirmed
              ? 'bg-[#F0FDF4] border-[#BBF7D0] text-[#166534]'
              : 'bg-slate-50 border-[#E2E8F0] text-[#475569]'
          }`}
        >
          {org.food_preferences?.acceptance_confirmed ? (
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#16A34A]" />
          ) : (
            <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#F59E0B]" />
          )}
          <div>
            {org.food_preferences?.acceptance_confirmed ? (
              <span>
                <strong>Acceptance confirmed:</strong>{' '}
                {org.food_preferences.accepts_cooked_food ? 'Cooked food' : ''}
                {org.food_preferences.accepts_cooked_food && org.food_preferences.accepts_packaged_food ? ' · ' : ''}
                {org.food_preferences.accepts_packaged_food ? 'Packaged / Dry' : ''}
                {org.receiving_capacity_meals ? ` · Cap ~${org.receiving_capacity_meals} meals` : ''}
              </span>
            ) : (
              <span>Food acceptance policy unconfirmed — call to confirm before dispatching cooked or surplus food.</span>
            )}
          </div>
        </div>

        {showScore && org.match_reasons && org.match_reasons.length > 0 && (
          <div className="text-[11px] text-[#64748B] space-y-0.5 border-t border-dashed border-[#E2E8F0] pt-2">
            <div className="font-semibold text-[#172B24] mb-1">Why recommended:</div>
            {org.match_reasons.slice(0, 3).map((r, i) => (
              <div key={i}>• {r}</div>
            ))}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B] pt-1">
          <span>Source: {org.source_label || 'Directory record'}</span>
          {org.source_url && (
            <a
              href={org.source_url}
              target="_blank"
              rel="noreferrer"
              className="text-[#2563EB] hover:underline inline-flex items-center gap-0.5"
            >
              Source <ExternalLink className="w-3 h-3" />
            </a>
          )}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-2 pt-3 border-t border-[#E2E8F0]">
        {phone ? (
          <a
            href={`tel:${phone.replace(/\s+/g, '')}`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold transition"
          >
            <Phone className="w-3.5 h-3.5" /> Call
          </a>
        ) : null}

        {waVerified && (
          <a
            href={`https://wa.me/${org.contact.whatsapp_number!.replace(/\D/g, '')}`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold transition"
          >
            <MessageCircle className="w-3.5 h-3.5" /> WhatsApp
          </a>
        )}

        {onSendOffer && (
          <button
            onClick={() => onSendOffer(org)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#172B24] hover:bg-[#254338] text-white text-xs font-semibold transition"
          >
            <Send className="w-3.5 h-3.5" /> Send Offer
          </button>
        )}

        {mapsUrl && (
          <a
            href={mapsUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-[#172B24] text-xs font-medium transition"
          >
            <Navigation className="w-3.5 h-3.5" /> Directions
          </a>
        )}

        {org.website && (
          <a
            href={org.website}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-[#2563EB] text-xs font-medium transition"
          >
            <Globe className="w-3.5 h-3.5" /> Website
          </a>
        )}

        <Link
          to={`/organisations/${org.id}`}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-[#64748B] text-xs font-medium ml-auto transition"
        >
          Profile
        </Link>
      </div>
    </div>
  );
};
