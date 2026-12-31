import React, { useEffect, useState } from 'react';
import { ShieldCheck, Upload, RefreshCw, Loader2, CheckCircle2, AlertTriangle } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';
import { VerificationBadge, LifecycleBadge } from '../components/StatusBadge';

export const AdminPage: React.FC = () => {
  const { user } = useApp();
  const [tab, setTab] = useState<'orgs' | 'users' | 'flagged' | 'import' | 'reports' | 'audit'>('orgs');
  const [orgs, setOrgs] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [flagged, setFlagged] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importSource, setImportSource] = useState('Tamil Nadu District Admin Import');
  const [importResult, setImportResult] = useState<any>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [o, u, f, r, a] = await Promise.all([
        apiRequest('/api/admin/organisations'),
        apiRequest('/api/admin/users'),
        apiRequest('/api/admin/flagged-listings'),
        apiRequest('/api/admin/reports'),
        apiRequest('/api/admin/audit-logs'),
      ]);
      setOrgs(o.organisations || []);
      setUsers(u.users || []);
      setFlagged(f.listings || []);
      setReports(r.reports || []);
      setLogs(a.logs || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.role === 'admin') loadAll();
  }, [user]);

  if (user?.role !== 'admin') {
    return (
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center text-sm text-[#DC2626] font-semibold">
        Administrator access required.
      </div>
    );
  }

  const verifyOrg = async (id: number, status: string) => {
    await apiRequest(`/api/admin/organisations/${id}/verify`, {
      method: 'POST',
      body: JSON.stringify({
        status,
        evidence_summary: `Admin marked as ${status}`,
        is_phone_confirmed: status === 'Verified',
      }),
    });
    loadAll();
  };

  const toggleUser = async (u: any) => {
    await apiRequest(`/api/admin/users/${u.id}`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: !u.is_active }),
    });
    loadAll();
  };

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;
    const fd = new FormData();
    fd.append('file', importFile);
    fd.append('source_name', importSource);
    const res = await apiRequest('/api/admin/import-organisations', { method: 'POST', body: fd });
    setImportResult(res);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24] flex items-center gap-2">
            <ShieldCheck className="w-6 h-6 text-[#16A34A]" /> Administrator Control Panel
          </h1>
          <p className="text-sm text-[#64748B]">Verify organisations, manage duplicates, import official CSV/JSON directories, and inspect audit trails.</p>
        </div>
        <button
          onClick={async () => {
            await apiRequest('/api/admin/refresh-coverage', { method: 'POST' });
            loadAll();
          }}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-[#E2E8F0] bg-white hover:bg-slate-50 text-xs font-semibold"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh 38-District Counts
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { id: 'orgs', label: `Organisations (${orgs.length})` },
          { id: 'users', label: `Users (${users.length})` },
          { id: 'flagged', label: `Safety Queue (${flagged.length})` },
          { id: 'import', label: 'CSV / JSON Import' },
          { id: 'reports', label: `Reports & Suggestions (${reports.length})` },
          { id: 'audit', label: `Audit Logs (${logs.length})` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id as any)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition ${
              tab === t.id ? 'bg-[#DCFCE7] border-[#16A34A] text-[#15803D]' : 'bg-white border-[#E2E8F0] text-[#475569]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 flex items-center justify-center gap-2 text-[#64748B]">
          <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading admin workspace...
        </div>
      ) : tab === 'orgs' ? (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[10px] uppercase text-[#64748B]">
              <tr>
                <th className="p-3">Organisation</th>
                <th className="p-3">District</th>
                <th className="p-3">Status</th>
                <th className="p-3">Phone</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {orgs.map((o) => (
                <tr key={o.id} className={o.is_duplicate_flagged ? 'bg-amber-50/50' : ''}>
                  <td className="p-3">
                    <div className="font-bold text-[#172B24]">{o.name}</div>
                    {o.is_duplicate_flagged && (
                      <span className="text-[10px] font-bold text-amber-800 inline-flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" /> Potential Duplicate
                      </span>
                    )}
                  </td>
                  <td className="p-3">{o.district}</td>
                  <td className="p-3"><VerificationBadge status={o.verification_status} /></td>
                  <td className="p-3">{o.contact?.phone_primary || <span className="italic text-[#64748B]">Unavailable</span>}</td>
                  <td className="p-3 text-right space-x-1.5">
                    <button onClick={() => verifyOrg(o.id, 'Verified')} className="px-2.5 py-1 rounded bg-[#16A34A] text-white font-semibold">Verify</button>
                    <button onClick={() => verifyOrg(o.id, 'Rejected')} className="px-2.5 py-1 rounded border border-red-200 text-[#DC2626] font-semibold">Reject</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : tab === 'users' ? (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[10px] uppercase text-[#64748B]">
              <tr><th className="p-3">Name</th><th className="p-3">Email</th><th className="p-3">Role</th><th className="p-3">Status</th><th className="p-3 text-right">Action</th></tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="p-3 font-semibold">{u.full_name}</td>
                  <td className="p-3 text-[#64748B]">{u.email}</td>
                  <td className="p-3 uppercase text-[10px] font-bold">{u.role}</td>
                  <td className="p-3">{u.is_active ? <span className="text-[#16A34A] font-semibold">Active</span> : <span className="text-[#DC2626] font-semibold">Suspended</span>}</td>
                  <td className="p-3 text-right">
                    {u.role !== 'admin' && (
                      <button onClick={() => toggleUser(u)} className="px-2.5 py-1 rounded border border-[#E2E8F0] hover:bg-slate-50 font-medium">
                        {u.is_active ? 'Suspend' : 'Reactivate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : tab === 'flagged' ? (
        <div className="space-y-3">
          {flagged.length === 0 ? (
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-8 text-center text-xs text-[#64748B]">No flagged food listings.</div>
          ) : (
            flagged.map((l) => (
              <div key={l.id} className="bg-white rounded-2xl border border-[#E2E8F0] p-4 flex flex-wrap justify-between gap-2 text-xs">
                <div>
                  <LifecycleBadge status={l.status} />
                  <div className="font-bold text-sm mt-1">{l.title}</div>
                  <div className="text-[#64748B]">{l.district} · {l.quantity} {l.quantity_unit} · Screening: {l.assessment_status}</div>
                </div>
              </div>
            ))
          )}
        </div>
      ) : tab === 'import' ? (
        <form onSubmit={handleImport} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 max-w-xl space-y-4">
          <h2 className="font-bold text-[#172B24] flex items-center gap-2"><Upload className="w-4 h-4 text-[#16A34A]" /> Bulk Directory Import (CSV / JSON)</h2>
          <p className="text-xs text-[#64748B]">
            Columns supported: <code>name, name_ta, category, district, taluk, address, pin_code, latitude, longitude, phone, email, website, source_url</code>.
            Imported rows never auto-grant a Verified badge until reviewed.
          </p>
          <input value={importSource} onChange={(e) => setImportSource(e.target.value)} className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0]" placeholder="Source name" />
          <input type="file" accept=".csv,.json" onChange={(e) => setImportFile(e.target.files?.[0] || null)} className="block text-xs" />
          <button type="submit" disabled={!importFile} className="px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-xs font-semibold disabled:opacity-50">
            Import Records
          </button>
          {importResult && (
            <div className="p-3 rounded-xl bg-[#DCFCE7] text-[#15803D] text-xs space-y-1">
              <div className="font-bold flex items-center gap-1"><CheckCircle2 className="w-4 h-4" /> Import Complete</div>
              <div>Created: {importResult.created} · Flagged duplicates: {importResult.flagged_duplicates} · Skipped: {importResult.skipped}</div>
            </div>
          )}
        </form>
      ) : tab === 'reports' ? (
        <div className="space-y-3">
          {reports.length === 0 ? (
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-8 text-center text-xs text-[#64748B]">No submitted reports or missing organisation suggestions yet.</div>
          ) : (
            reports.map((r) => (
              <div key={r.id} className="bg-white rounded-2xl border border-[#E2E8F0] p-4 text-xs space-y-1">
                <div className="font-bold text-[#172B24]">{r.subject} <span className="text-[10px] text-[#2563EB] uppercase ml-2">{r.report_type}</span></div>
                <div className="text-[#64748B]">{r.district} · {r.details}</div>
              </div>
            ))
          )}
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[10px] uppercase text-[#64748B]">
              <tr><th className="p-3">Action</th><th className="p-3">Actor</th><th className="p-3">Entity</th><th className="p-3">Time</th></tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="p-3 font-mono font-semibold text-[#172B24]">{l.action}</td>
                  <td className="p-3 text-[#64748B]">{l.actor_email}</td>
                  <td className="p-3">{l.entity_type} #{l.entity_id}</td>
                  <td className="p-3 text-[#64748B]">{l.created_at ? new Date(l.created_at).toLocaleString() : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
