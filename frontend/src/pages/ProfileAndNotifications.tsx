import React, { useEffect, useState } from 'react';
import { Bell, CheckCircle2, User as UserIcon, Info } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';

export const ProfilePage: React.FC = () => {
  const { user, refreshUser, districts, lang, setLang } = useApp();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    district: user?.district || 'Chennai',
    preferred_language: lang,
  });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name,
        phone: user.phone || '',
        district: user.district || 'Chennai',
        preferred_language: user.preferred_language || lang,
      });
    }
  }, [user, lang]);

  if (!user) {
    return (
      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-12 text-center text-sm text-[#64748B]">
        Please log in to manage your profile settings.
      </div>
    );
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest('/api/auth/me', { method: 'PUT', body: JSON.stringify(form) });
    setLang(form.preferred_language as 'en' | 'ta');
    await refreshUser();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-xl mx-auto space-y-5">
      <div className="flex items-center gap-3">
        <div className="w-11 h-11 rounded-2xl bg-[#DCFCE7] text-[#16A34A] flex items-center justify-center">
          <UserIcon className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-xl font-extrabold text-[#172B24]">Profile & Settings</h1>
          <p className="text-xs text-[#64748B]">{user.email} · Role: <strong className="uppercase">{user.role}</strong></p>
        </div>
      </div>

      <form onSubmit={handleSave} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
        {saved && (
          <div className="p-3 rounded-xl bg-[#DCFCE7] text-[#15803D] text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" /> Profile updated successfully.
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold mb-1">Full Name</label>
          <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1">Phone</label>
          <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0]" />
        </div>
        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Default District</label>
            <select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white">
              {districts.map((d) => <option key={d.district} value={d.district}>{d.district}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Interface Language</label>
            <select value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value as 'en' | 'ta' })} className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white">
              <option value="en">English</option>
              <option value="ta">தமிழ் (Tamil)</option>
            </select>
          </div>
        </div>
        <button type="submit" className="px-5 py-2.5 rounded-xl bg-[#16A34A] text-white text-sm font-semibold">
          Save Settings
        </button>
      </form>
    </div>
  );
};

export const NotificationsPage: React.FC = () => {
  const { user, refreshNotifications } = useApp();
  const [items, setItems] = useState<any[]>([]);
  const [channels, setChannels] = useState<any>(null);

  const load = async () => {
    const d = await apiRequest('/api/notifications');
    setItems(d.notifications || []);
    setChannels(d.channels || null);
    refreshNotifications();
  };

  useEffect(() => {
    if (user) load();
  }, [user]);

  const markAll = async () => {
    await apiRequest('/api/notifications/read-all', { method: 'POST' });
    load();
  };

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-extrabold text-[#172B24] flex items-center gap-2">
          <Bell className="w-5 h-5 text-[#16A34A]" /> Notification Centre
        </h1>
        <button onClick={markAll} className="text-xs font-semibold text-[#16A34A] hover:underline">
          Mark all as read
        </button>
      </div>

      {channels && (
        <div className="bg-blue-50/70 rounded-2xl border border-blue-200 p-4 text-xs space-y-1.5">
          <div className="font-bold text-[#2563EB] flex items-center gap-1.5"><Info className="w-4 h-4" /> Delivery Channel Configuration Status</div>
          <div className="grid sm:grid-cols-2 gap-1.5 text-[#1E3A8A]">
            {Object.entries(channels).map(([k, v]: any) => (
              <div key={k}>
                <strong className="uppercase">{k}:</strong>{' '}
                {v.configured ? <span className="text-[#15803D]">Configured</span> : <span className="text-amber-700">{v.provider}</span>}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2.5">
        {items.length === 0 ? (
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-10 text-center text-xs text-[#64748B]">
            You have no notifications yet.
          </div>
        ) : (
          items.map((n) => (
            <div key={n.id} className={`bg-white rounded-2xl border p-4 text-xs ${n.is_read ? 'border-[#E2E8F0]' : 'border-[#86EFAC] bg-[#F0FDF4]/60'}`}>
              <div className="font-bold text-[#172B24]">{n.title}</div>
              <div className="text-[#475569] mt-0.5">{n.message}</div>
              <div className="text-[10px] text-[#64748B] mt-1">{n.created_at ? new Date(n.created_at).toLocaleString() : ''}</div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
