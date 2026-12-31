import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  ExternalLink,
  Download,
  AlertTriangle,
  Plus,
  CheckCircle2,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest, apiUrl } from '../services/api';

export const DistrictCoveragePage: React.FC = () => {
  const { districts } = useApp();
  const [search, setSearch] = useState('');
  const [filterLevel, setFilterLevel] = useState('all');
  const [suggestOpen, setSuggestOpen] = useState(false);
  const [suggestForm, setSuggestForm] = useState({ district: 'Ariyalur', subject: '', details: '' });
  const [suggestSent, setSuggestSent] = useState(false);

  const filtered = districts.filter((d) => {
    const q = search.trim().toLowerCase();
    const matchQ =
      !q ||
      d.district.toLowerCase().includes(q) ||
      d.district_ta.includes(search.trim()) ||
      (d.pin_prefixes || []).some((p) => p.includes(q));
    const matchL = filterLevel === 'all' || d.coverage_level === filterLevel;
    return matchQ && matchL;
  });

  const withData = districts.filter((d) => d.total_discovered > 0).length;
  const totalOrgs = districts.reduce((s, d) => s + d.total_discovered, 0);
  const totalNoPhone = districts.reduce((s, d) => s + (d.total_discovered - d.confirmed_phone_count), 0);

  const submitSuggestion = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/api/organisations/reports', {
      method: 'POST',
      body: JSON.stringify({
        report_type: 'missing_organisation',
        district: suggestForm.district,
        subject: suggestForm.subject,
        details: suggestForm.details,
      }),
    });
    setSuggestSent(true);
    setSuggestOpen(false);
    setSuggestForm({ district: 'Ariyalur', subject: '', details: '' });
  };

  const levelBadge = (level: string) => {
    const m: Record<string, string> = {
      adequate: 'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC]',
      moderate: 'bg-blue-50 text-[#2563EB] border-blue-200',
      low: 'bg-amber-50 text-amber-800 border-amber-200',
      none: 'bg-red-50 text-[#DC2626] border-red-200',
    };
    const labels: Record<string, string> = {
      adequate: 'Adequate',
      moderate: 'Moderate',
      low: 'Limited',
      none: 'Needs Data',
    };
    return (
      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${m[level] || m.none}`}>
        {labels[level] || level}
      </span>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Tamil Nadu 38-District Coverage Dashboard</h1>
          <p className="text-sm text-[#64748B]">
            Transparent tracking of verified records, missing contacts, and districts needing outreach.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setSuggestOpen(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold"
          >
            <Plus className="w-4 h-4" /> Suggest Missing Org
          </button>
          <a
            href={apiUrl('/api/analytics/export/csv')}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-[#E2E8F0] bg-white hover:bg-slate-50 text-xs font-semibold text-[#172B24]"
          >
            <Download className="w-4 h-4" /> Export CSV
          </a>
        </div>
      </div>

      {suggestSent && (
        <div className="p-3 rounded-xl bg-[#DCFCE7] text-[#15803D] text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> Thank you! Your missing organisation suggestion has been queued for admin verification.
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Total Districts</div>
          <div className="text-2xl font-extrabold text-[#172B24] mt-1">38</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Districts with Active Records</div>
          <div className="text-2xl font-extrabold text-[#16A34A] mt-1">{withData} / 38</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Total Directory Entries</div>
          <div className="text-2xl font-extrabold text-[#2563EB] mt-1">{totalOrgs}</div>
        </div>
        <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 shadow-card">
          <div className="text-xs text-[#64748B] font-medium">Missing Phone Numbers</div>
          <div className="text-2xl font-extrabold text-[#F59E0B] mt-1">{totalNoPhone}</div>
        </div>
      </div>

      <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0 mt-0.5" />
        <span>
          FoodRescue AI never claims complete coverage across Tamil Nadu without verified records. Districts marked
          <strong> Needs Data</strong> link directly to their official <code>.nic.in</code> portal for ongoing ingestion and community nominations.
        </span>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-3" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by English name, தமிழ் name, or PIN prefix..."
            className="w-full pl-9 pr-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
          />
        </div>
        <select
          value={filterLevel}
          onChange={(e) => setFilterLevel(e.target.value)}
          className="px-3 py-2.5 text-xs rounded-xl border border-[#E2E8F0] bg-white outline-none"
        >
          <option value="all">All Coverage Levels</option>
          <option value="adequate">Adequate</option>
          <option value="moderate">Moderate</option>
          <option value="low">Limited</option>
          <option value="none">Needs Data (0)</option>
        </select>
      </div>

      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[#64748B] uppercase tracking-wider text-[10px]">
            <tr>
              <th className="py-3 px-4">District (EN / தமிழ்)</th>
              <th className="py-3 px-3">PIN Prefix</th>
              <th className="py-3 px-3 text-center">Listed</th>
              <th className="py-3 px-3 text-center">Verified</th>
              <th className="py-3 px-3 text-center">Cooked OK</th>
              <th className="py-3 px-3 text-center">With Phone</th>
              <th className="py-3 px-3">Coverage</th>
              <th className="py-3 px-4 text-right">Official Portal</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E8F0]">
            {filtered.map((d) => (
              <tr key={d.district} className="hover:bg-[#F8FAFC]">
                <td className="py-3 px-4">
                  <Link
                    to={`/find-organisations?district=${encodeURIComponent(d.district)}`}
                    className="font-bold text-[#172B24] hover:text-[#16A34A]"
                  >
                    {d.district}
                  </Link>
                  <div className="text-[11px] text-[#64748B]">{d.district_ta}</div>
                </td>
                <td className="py-3 px-3 text-[#64748B]">{(d.pin_prefixes || []).join(', ')}</td>
                <td className="py-3 px-3 text-center font-bold">{d.total_discovered}</td>
                <td className="py-3 px-3 text-center text-[#16A34A] font-semibold">{d.verified_count}</td>
                <td className="py-3 px-3 text-center">{d.accepts_cooked_count}</td>
                <td className="py-3 px-3 text-center">{d.confirmed_phone_count}</td>
                <td className="py-3 px-3">{levelBadge(d.coverage_level)}</td>
                <td className="py-3 px-4 text-right">
                  {d.official_portal && (
                    <a
                      href={d.official_portal}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[#2563EB] hover:underline inline-flex items-center gap-1"
                    >
                      .nic.in <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Suggest Missing Org Modal */}
      {suggestOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
          <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-elevated w-full max-w-md overflow-hidden">
            <div className="flex items-center justify-between px-5 py-4 border-b border-[#E2E8F0]">
              <h3 className="font-bold text-[#172B24] text-sm">Suggest a Missing Tamil Nadu Organisation</h3>
              <button onClick={() => setSuggestOpen(false)} className="p-1 rounded-lg hover:bg-slate-100">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={submitSuggestion} className="p-5 space-y-3">
              <div>
                <label className="block text-xs font-semibold mb-1">District</label>
                <select
                  value={suggestForm.district}
                  onChange={(e) => setSuggestForm({ ...suggestForm, district: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] bg-white"
                >
                  {districts.map((d) => <option key={d.district} value={d.district}>{d.district}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Organisation Name *</label>
                <input
                  required
                  value={suggestForm.subject}
                  onChange={(e) => setSuggestForm({ ...suggestForm, subject: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0]"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Address, Official Website / Public Source URL *</label>
                <textarea
                  required
                  rows={3}
                  value={suggestForm.details}
                  onChange={(e) => setSuggestForm({ ...suggestForm, details: e.target.value })}
                  placeholder="Include public phone, address, or government registry link so admins can verify."
                  className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0]"
                />
              </div>
              <button type="submit" className="w-full py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
                Submit for Verification
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
