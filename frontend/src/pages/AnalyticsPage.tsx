import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { Download, Printer, Sparkles, Loader2, Info } from 'lucide-react';
import { apiRequest, apiUrl } from '../services/api';
import { FOOD_CATEGORIES } from '../types';

const COLORS = ['#16A34A', '#2563EB', '#F59E0B', '#0D9488', '#6366F1', '#EC4899'];

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [predForm, setPredForm] = useState({
    day_of_week: 5,
    event_type: 'Wedding',
    food_category: 'Cooked meals',
    prepared_kg: 150,
    customer_count: 350,
  });
  const [predResult, setPredResult] = useState<any>(null);
  const [predicting, setPredicting] = useState(false);

  useEffect(() => {
    apiRequest('/api/analytics/overview').then(setData).catch(() => {});
    apiRequest('/api/ai/surplus/metrics').then((r) => setMetrics(r.metrics)).catch(() => {});
  }, []);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setPredicting(true);
    try {
      const r = await apiRequest('/api/ai/surplus/predict', {
        method: 'POST',
        body: JSON.stringify({
          ...predForm,
          day_of_week: Number(predForm.day_of_week),
          prepared_kg: Number(predForm.prepared_kg),
          customer_count: Number(predForm.customer_count),
        }),
      });
      setPredResult(r);
    } finally {
      setPredicting(false);
    }
  };

  if (!data) {
    return (
      <div className="py-20 flex items-center justify-center gap-2 text-[#64748B]">
        <Loader2 className="w-5 h-5 animate-spin text-[#16A34A]" /> Loading analytics...
      </div>
    );
  }

  const s = data.summary;
  const topDistricts = [...(data.district_stats || [])]
    .sort((a, b) => b.organisations - a.organisations)
    .slice(0, 10);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B24]">Food Rescue Analytics & AI Prediction</h1>
          <p className="text-sm text-[#64748B]">{data.data_integrity_note}</p>
        </div>
        <div className="flex gap-2 no-print">
          <a
            href={apiUrl('/api/analytics/export/csv')}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-[#E2E8F0] bg-white hover:bg-slate-50 text-xs font-semibold"
          >
            <Download className="w-4 h-4" /> Export CSV
          </a>
          <button
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#172B24] text-white text-xs font-semibold"
          >
            <Printer className="w-4 h-4" /> Print / PDF Report
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Food Rescued (Completed)', value: `${s.food_rescued_kg} kg`, sub: `${s.completed_collections} confirmed collections` },
          { label: 'Active Listings', value: `${s.total_food_listings}`, sub: `${s.pending_collections} pending · ${s.expired_listings} expired` },
          { label: 'Organisations Listed', value: `${s.total_organisations}`, sub: `${s.verified_organisations} verified · ${s.pending_organisations} pending` },
          { label: 'Contact Info Rate', value: `${s.contact_verified_rate_pct}%`, sub: `${s.orgs_accepting_cooked} confirmed cooked food` },
        ].map((k) => (
          <div key={k.label} className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5">
            <div className="text-xs font-medium text-[#64748B]">{k.label}</div>
            <div className="text-2xl font-extrabold text-[#172B24] mt-1">{k.value}</div>
            <div className="text-[11px] text-[#64748B] mt-1">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#172B24]">Top Districts by Listed Organisations</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topDistricts} margin={{ left: -16, bottom: 24 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="district" tick={{ fontSize: 10 }} angle={-25} textAnchor="end" interval={0} />
                <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="organisations" fill="#16A34A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#172B24]">Organisation Category Breakdown</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.org_category_distribution || []}
                  dataKey="count"
                  nameKey="category"
                  outerRadius={88}
                  label={({ category, percent }) => `${category} ${(percent * 100).toFixed(0)}%`}
                >
                  {(data.org_category_distribution || []).map((_: any, i: number) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* AI Food Surplus Prediction (Random Forest Regression) */}
      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-[#172B24] flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-[#16A34A]" /> AI Food Surplus Prediction (Random Forest Regression)
            </h2>
            <p className="text-xs text-[#64748B] mt-0.5">
              Forecast leftover quantities before events or daily service to prevent overproduction.
            </p>
          </div>
          {metrics?.trained && (
            <div className="flex flex-wrap gap-2 text-[11px]">
              <span className="px-2.5 py-1 rounded-lg bg-[#DCFCE7] text-[#15803D] font-bold">
                MAE: {metrics.mae_kg} kg
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-blue-50 text-[#2563EB] font-bold">
                RMSE: {metrics.rmse_kg} kg
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-[#172B24] font-bold">
                R²: {metrics.r2_score}
              </span>
            </div>
          )}
        </div>

        {metrics?.data_note && (
          <div className="flex items-start gap-2 p-3 rounded-xl bg-blue-50 border border-blue-200 text-xs text-[#1E3A8A]">
            <Info className="w-4 h-4 shrink-0 mt-0.5 text-[#2563EB]" />
            <span>
              <strong>Model Data Provenance:</strong> {metrics.data_note} (Evaluated on held-out 20% split: {metrics.test_records} test / {metrics.train_records} train records).
            </span>
          </div>
        )}

        <form onSubmit={handlePredict} className="grid sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          <div>
            <label className="block text-xs font-semibold mb-1">Day of Week</label>
            <select
              value={predForm.day_of_week}
              onChange={(e) => setPredForm({ ...predForm, day_of_week: Number(e.target.value) })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white"
            >
              {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((d, i) => (
                <option key={d} value={i}>{d}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Event Type</label>
            <select
              value={predForm.event_type}
              onChange={(e) => setPredForm({ ...predForm, event_type: e.target.value })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white"
            >
              {['Regular Day', 'Weekend', 'Wedding', 'Festival', 'Corporate', 'College Event'].map((ev) => (
                <option key={ev}>{ev}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Category</label>
            <select
              value={predForm.food_category}
              onChange={(e) => setPredForm({ ...predForm, food_category: e.target.value })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0] bg-white"
            >
              {FOOD_CATEGORIES.slice(0, 6).map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Prepared (kg)</label>
            <input
              type="number"
              min="1"
              value={predForm.prepared_kg}
              onChange={(e) => setPredForm({ ...predForm, prepared_kg: Number(e.target.value) })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Guests / Customers</label>
            <input
              type="number"
              min="1"
              value={predForm.customer_count}
              onChange={(e) => setPredForm({ ...predForm, customer_count: Number(e.target.value) })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-[#E2E8F0]"
            />
          </div>
          <button
            type="submit"
            disabled={predicting}
            className="py-2.5 px-4 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold flex items-center justify-center gap-1.5"
          >
            {predicting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            Predict Surplus
          </button>
        </form>

        {predResult && (
          <div className="p-4 rounded-2xl bg-[#F0FDF4] border border-[#BBF7D0] grid md:grid-cols-3 gap-4 items-center">
            <div>
              <div className="text-xs text-[#166534] font-medium">Predicted Surplus Quantity</div>
              <div className="text-3xl font-extrabold text-[#15803D]">
                {predResult.predicted_surplus_kg} kg
              </div>
              <div className="text-xs text-[#166534]">
                ~{predResult.predicted_surplus_pct}% of prepared · ~{predResult.estimated_meals_at_risk} meals at risk
              </div>
            </div>
            <div className="md:col-span-2 space-y-1 text-xs text-[#166534]">
              <div className="font-bold">Overproduction Reduction Recommendations:</div>
              {predResult.recommendations.map((r: string, i: number) => (
                <div key={i}>• {r}</div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
