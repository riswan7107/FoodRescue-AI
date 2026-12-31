import React, { useState } from 'react';
import { ShieldCheck, Upload, Loader2, AlertTriangle, CheckCircle2, Eye } from 'lucide-react';
import { apiRequest } from '../services/api';
import { FOOD_CATEGORIES, STORAGE_METHODS, SafetyAssessment } from '../types';
import { SafetyBadge } from '../components/StatusBadge';

export const QualityCheckPage: React.FC = () => {
  const [form, setForm] = useState({
    category: 'Cooked meals',
    description: '',
    prepared_at: '',
    expiry_or_use_by: '',
    storage_method: 'Hot-held',
    storage_temp_c: '',
    packaging_type: 'Sealed food-grade containers',
    handling_info: '',
  });
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SafetyAssessment | null>(null);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const fd = new FormData();
      fd.append('category', form.category);
      fd.append('description', form.description);
      if (form.prepared_at) fd.append('prepared_at', new Date(form.prepared_at).toISOString());
      if (form.expiry_or_use_by) fd.append('expiry_or_use_by', new Date(form.expiry_or_use_by).toISOString());
      fd.append('storage_method', form.storage_method);
      if (form.storage_temp_c) fd.append('storage_temp_c', form.storage_temp_c);
      fd.append('packaging_type', form.packaging_type);
      fd.append('handling_info', form.handling_info);
      if (imageFile) fd.append('image', imageFile);

      const res = await apiRequest<SafetyAssessment>('/api/ai/screen', {
        method: 'POST',
        body: fd,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B24]">AI Food Quality & Safety Screening</h1>
        <p className="text-sm text-[#64748B]">
          Preliminary computer-vision visual check + deterministic FSSAI-aligned time/temperature rules. Human review is always required.
        </p>
      </div>

      <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0 mt-0.5" />
        <div>
          <strong>Important Food Safety Notice:</strong> This tool assists preliminary screening only. It{' '}
          <strong>never certifies food as definitely safe or edible</strong> and cannot detect bacteria, pathogens, toxins, or spoilage odour from a photograph.
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="lg:col-span-6 bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
          <h2 className="text-base font-bold text-[#172B24]">Screening Inputs</h2>
          {error && <div className="p-3 rounded-xl bg-red-50 text-[#DC2626] text-xs">{error}</div>}

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Category *</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white outline-none"
            >
              {FOOD_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Description & Condition Notes</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="e.g., Freshly cooked sambar rice, covered in steel vessel..."
              className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Prepared Date & Time</label>
              <input
                type="datetime-local"
                value={form.prepared_at}
                onChange={(e) => setForm({ ...form, prepared_at: e.target.value })}
                className="w-full px-2.5 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Use-By / Expiry Date</label>
              <input
                type="datetime-local"
                value={form.expiry_or_use_by}
                onChange={(e) => setForm({ ...form, expiry_or_use_by: e.target.value })}
                className="w-full px-2.5 py-2 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Storage Method</label>
              <select
                value={form.storage_method}
                onChange={(e) => setForm({ ...form, storage_method: e.target.value })}
                className="w-full px-3 py-2.5 text-xs rounded-xl border border-[#E2E8F0] bg-white outline-none"
              >
                {STORAGE_METHODS.map((m) => <option key={m}>{m}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Storage Temp (°C)</label>
              <input
                type="number"
                step="0.5"
                value={form.storage_temp_c}
                onChange={(e) => setForm({ ...form, storage_temp_c: e.target.value })}
                placeholder="e.g. 65 or 4"
                className="w-full px-3 py-2.5 text-xs rounded-xl border border-[#E2E8F0] outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Packaging Condition</label>
            <input
              value={form.packaging_type}
              onChange={(e) => setForm({ ...form, packaging_type: e.target.value })}
              className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Handling Details</label>
            <input
              value={form.handling_info}
              onChange={(e) => setForm({ ...form, handling_info: e.target.value })}
              placeholder="e.g., Covered continuously, untouched"
              className="w-full px-3 py-2 text-sm rounded-xl border border-[#E2E8F0] outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#172B24] mb-1">Food Photograph (OpenCV visual check)</label>
            <div className="flex items-center gap-3">
              <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-dashed border-[#16A34A] bg-[#F0FDF4] text-[#15803D] text-xs font-semibold hover:bg-[#DCFCE7]">
                <Upload className="w-4 h-4" />
                {imageFile ? imageFile.name : 'Choose Image'}
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) {
                      setImageFile(f);
                      setPreview(URL.createObjectURL(f));
                    }
                  }}
                />
              </label>
              {preview && <img src={preview} alt="preview" className="w-12 h-12 rounded-lg object-cover border" />}
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm flex items-center justify-center gap-2"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
            Run Quality & Safety Assessment
          </button>
        </form>

        <div className="lg:col-span-6 space-y-4">
          {!result ? (
            <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-10 text-center space-y-3">
              <Eye className="w-10 h-10 text-slate-300 mx-auto" />
              <div className="font-bold text-[#172B24]">Awaiting Assessment</div>
              <p className="text-xs text-[#64748B]">
                Fill in food details and optionally upload a photo to generate a transparent, rule-based food safety report.
              </p>
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-[#64748B]">Assessment Result</span>
                <SafetyBadge status={result.status} />
              </div>

              <div className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs text-[#172B24]">
                <strong>Recommended Action:</strong> {result.recommended_action}
              </div>

              {result.hours_since_preparation != null && (
                <div className="text-xs text-[#475569]">
                  Time elapsed since preparation: <strong>{result.hours_since_preparation} hrs</strong>
                </div>
              )}

              {result.missing_information?.length > 0 && (
                <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 space-y-1">
                  <div className="font-bold">Missing Information</div>
                  {result.missing_information.map((m, i) => <div key={i}>• {m}</div>)}
                </div>
              )}

              {result.potential_risks?.length > 0 && (
                <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-[#991B1B] space-y-1">
                  <div className="font-bold">Potential Risks</div>
                  {result.potential_risks.map((m, i) => <div key={i}>• {m}</div>)}
                </div>
              )}

              <div className="space-y-1.5">
                <div className="text-xs font-bold text-[#172B24]">Rule Engine Checks</div>
                {result.rule_checks.map((rc, i) => (
                  <div key={i} className="flex items-start justify-between gap-2 p-2.5 rounded-lg border border-[#E2E8F0] text-xs">
                    <div>
                      <span className="font-semibold text-[#172B24]">{rc.rule}:</span>{' '}
                      <span className="text-[#64748B]">{rc.detail}</span>
                    </div>
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-bold shrink-0 ${
                        rc.result === 'PASS' ? 'bg-[#DCFCE7] text-[#15803D]' : rc.result === 'FAIL' ? 'bg-red-100 text-[#DC2626]' : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {rc.result}
                    </span>
                  </div>
                ))}
              </div>

              {result.image_analysis_summary?.analyzed && result.image_analysis_summary.metrics && (
                <div className="p-3 rounded-xl bg-slate-50 border border-[#E2E8F0] text-[11px] space-y-1">
                  <div className="font-bold text-[#172B24] flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#16A34A]" /> OpenCV Visual Screening Metrics
                  </div>
                  <div className="grid grid-cols-2 gap-1 text-[#475569]">
                    <span>Resolution: {result.image_analysis_summary.metrics.width}×{result.image_analysis_summary.metrics.height}px</span>
                    <span>Sharpness: {result.image_analysis_summary.metrics.sharpness_laplacian}</span>
                    <span>Brightness: {result.image_analysis_summary.metrics.mean_brightness}/255</span>
                    <span>Blue-green tint: {result.image_analysis_summary.metrics.blue_green_patch_pct}%</span>
                  </div>
                </div>
              )}

              <p className="text-[11px] text-[#64748B] italic pt-2 border-t border-[#E2E8F0]">
                {result.confidence_note}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
