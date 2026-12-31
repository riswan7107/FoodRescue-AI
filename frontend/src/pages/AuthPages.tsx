import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Leaf, Loader2, ShieldCheck, Info } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';

const FALLBACK_DEMOS = [
  { role: 'admin', email: 'admin@foodrescue.local', password: 'Admin@123', label: 'Administrator' },
  { role: 'organisation', email: 'org@foodrescue.local', password: 'Org@123', label: 'Receiving Organisation' },
  { role: 'donor', email: 'donor@foodrescue.local', password: 'Donor@123', label: 'Food Donor (Chennai)' },
  { role: 'volunteer', email: 'volunteer@foodrescue.local', password: 'Volunteer@123', label: 'Volunteer / Delivery' },
];

export const LoginPage: React.FC = () => {
  const { login, t } = useApp();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [demos, setDemos] = useState<any[]>(FALLBACK_DEMOS);

  useEffect(() => {
    apiRequest('/api/auth/demo-accounts')
      .then((d) => {
        if (d.accounts?.length) setDemos(d.accounts);
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const u = await login(email, password);
      if (u.role === 'admin') navigate('/admin');
      else if (u.role === 'organisation') navigate('/organisation-dashboard');
      else if (u.role === 'volunteer') navigate('/volunteer-dashboard');
      else navigate('/my-donations');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-8 space-y-6">
      <div className="text-center space-y-2">
        <div className="w-12 h-12 rounded-2xl bg-[#16A34A] text-white flex items-center justify-center mx-auto shadow-sm">
          <Leaf className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-extrabold text-[#172B24]">{t('btn_login')} to FoodRescue AI</h1>
        <p className="text-sm text-[#64748B]">Coordinate surplus food rescue across Tamil Nadu.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-[#DC2626] font-medium">
            {error}
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold text-[#172B24] mb-1">Email Address</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A]"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-[#172B24] mb-1">Password</label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter password"
            className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A]"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm flex items-center justify-center gap-2 transition disabled:opacity-60"
        >
          {loading && <Loader2 className="w-4 h-4 animate-spin" />}
          {t('btn_login')}
        </button>
        <p className="text-xs text-center text-[#64748B]">
          New to FoodRescue AI?{' '}
          <Link to="/signup" className="text-[#16A34A] font-semibold hover:underline">
            Create an account
          </Link>
        </p>
      </form>

      {demos.length > 0 && (
        <div className="bg-blue-50/70 rounded-2xl border border-blue-200 p-4 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-bold text-[#2563EB]">
            <Info className="w-4 h-4" />
            Demonstration Accounts (Local Evaluation)
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {demos.map((a) => (
              <button
                key={a.role}
                type="button"
                onClick={() => {
                  setEmail(a.email);
                  setPassword(a.password);
                }}
                className="text-left p-2.5 rounded-xl bg-white border border-blue-100 hover:border-[#2563EB] transition"
              >
                <div className="text-xs font-bold text-[#172B24] capitalize">{a.role}</div>
                <div className="text-[10px] text-[#64748B] truncate">{a.email}</div>
                <div className="text-[10px] font-mono text-[#2563EB] mt-0.5">Pass: {a.password}</div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export const SignupPage: React.FC = () => {
  const { register, districts, t } = useApp();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    role: 'donor',
    district: 'Chennai',
    donor_type: 'Restaurant',
    business_name: '',
    vehicle_type: 'Two-wheeler',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const u = await register(form);
      if (u.role === 'organisation') navigate('/register-organisation');
      else if (u.role === 'volunteer') navigate('/volunteer-dashboard');
      else navigate('/donate');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-lg mx-auto py-6 space-y-6">
      <div className="text-center space-y-1">
        <div className="w-12 h-12 rounded-2xl bg-[#16A34A] text-white flex items-center justify-center mx-auto shadow-sm">
          <ShieldCheck className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-extrabold text-[#172B24]">Create Your Account</h1>
        <p className="text-sm text-[#64748B]">Join Tamil Nadu’s responsible food rescue network.</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-[#DC2626] font-medium">
            {error}
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-[#172B24] mb-1.5">Select Your Role</label>
          <div className="grid grid-cols-3 gap-2">
            {[
              { id: 'donor', label: 'Food Donor' },
              { id: 'organisation', label: 'Receiving Org' },
              { id: 'volunteer', label: 'Volunteer' },
            ].map((r) => (
              <button
                key={r.id}
                type="button"
                onClick={() => setForm({ ...form, role: r.id })}
                className={`py-2.5 px-2 rounded-xl text-xs font-semibold border transition ${
                  form.role === r.id
                    ? 'bg-[#DCFCE7] border-[#16A34A] text-[#15803D]'
                    : 'bg-[#F8FAFC] border-[#E2E8F0] text-[#475569] hover:bg-slate-100'
                }`}
              >
                {r.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Full Name *</label>
            <input
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Phone Number</label>
            <input
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91 ..."
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Email Address *</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Password (min 6) *</label>
            <input
              type="password"
              required
              minLength={6}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#172B24] mb-1">Tamil Nadu District</label>
          <select
            value={form.district}
            onChange={(e) => setForm({ ...form, district: e.target.value })}
            className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] outline-none"
          >
            {districts.map((d) => (
              <option key={d.district} value={d.district}>
                {d.district} ({d.district_ta})
              </option>
            ))}
          </select>
        </div>

        {form.role === 'donor' && (
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Donor Type</label>
              <select
                value={form.donor_type}
                onChange={(e) => setForm({ ...form, donor_type: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                {['Individual', 'Restaurant', 'Hotel', 'Marriage Hall', 'Catering Service', 'College Canteen', 'Hostel', 'Bakery', 'Supermarket', 'Event Organiser'].map((dt) => (
                  <option key={dt}>{dt}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Business / Venue Name</label>
              <input
                value={form.business_name}
                onChange={(e) => setForm({ ...form, business_name: e.target.value })}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>
        )}

        {form.role === 'volunteer' && (
          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Pickup Vehicle Type</label>
            <select
              value={form.vehicle_type}
              onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              {['Walking', 'Bicycle', 'Two-wheeler', 'Car', 'Van'].map((vt) => (
                <option key={vt}>{vt}</option>
              ))}
            </select>
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm flex items-center justify-center gap-2 transition"
        >
          {loading && <Loader2 className="w-4 h-4 animate-spin" />}
          {t('btn_signup')}
        </button>

        <p className="text-xs text-center text-[#64748B]">
          Already registered?{' '}
          <Link to="/login" className="text-[#16A34A] font-semibold hover:underline">
            {t('btn_login')}
          </Link>
        </p>
      </form>
    </div>
  );
};
