import React, { useState } from 'react';
import { MapPin, Navigation, Search, X, AlertCircle, Loader2 } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { apiRequest } from '../services/api';

export const LocationModal: React.FC = () => {
  const {
    locationModalOpen,
    setLocationModalOpen,
    districts,
    detectLocation,
    setManualLocation,
    geoError,
    lang,
  } = useApp();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState('');
  const [selectedTaluk, setSelectedTaluk] = useState('');
  const [searching, setSearching] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  if (!locationModalOpen) return null;

  const activeDistrictObj = districts.find((d) => d.district === selectedDistrict);

  const handleGeocodeSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setSearching(true);
    setMsg(null);
    try {
      const res = await apiRequest('/api/locations/forward-geocode', {
        method: 'POST',
        body: JSON.stringify({ query: searchQuery }),
      });
      if (res.found) {
        setManualLocation({
          latitude: res.latitude,
          longitude: res.longitude,
          district: res.district,
          district_ta: res.district_ta,
          town: res.town,
          pin_code: res.pin_code,
          display_name: res.display_name,
          source: res.source,
        });
        setLocationModalOpen(false);
      } else {
        setMsg(res.message || 'Location not found. Try selecting a district below.');
      }
    } catch (err: any) {
      setMsg(err.message);
    } finally {
      setSearching(false);
    }
  };

  const handleSelectDistrict = () => {
    if (!activeDistrictObj) return;
    setManualLocation({
      latitude: activeDistrictObj.hq_lat,
      longitude: activeDistrictObj.hq_lng,
      district: activeDistrictObj.district,
      district_ta: activeDistrictObj.district_ta,
      town: selectedTaluk || activeDistrictObj.district,
      display_name: selectedTaluk
        ? `${selectedTaluk}, ${activeDistrictObj.district}, Tamil Nadu`
        : `${activeDistrictObj.district} (${activeDistrictObj.district_ta}), Tamil Nadu`,
      source: 'tn_district_selection',
    });
    setLocationModalOpen(false);
  };

  const handleAutoDetect = async () => {
    await detectLocation();
    setLocationModalOpen(false);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl border border-[#E2E8F0] shadow-elevated w-full max-w-lg overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#E2E8F0] bg-[#F8FAFC]">
          <div className="flex items-center gap-2.5">
            <div className="p-2 bg-[#DCFCE7] text-[#16A34A] rounded-lg">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#172B24]">
                {lang === 'ta' ? 'உங்கள் இருப்பிடத்தைத் தேர்ந்தெடுக்கவும்' : 'Select Your Tamil Nadu Location'}
              </h2>
              <p className="text-xs text-[#64748B]">All 38 districts, taluks, towns & PIN codes supported</p>
            </div>
          </div>
          <button
            onClick={() => setLocationModalOpen(false)}
            className="p-1.5 rounded-lg text-[#64748B] hover:bg-slate-200/70"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-5">
          {geoError && (
            <div className="flex items-start gap-2.5 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs">
              <AlertCircle className="w-4 h-4 mt-0.5 shrink-0 text-amber-600" />
              <span>{geoError}</span>
            </div>
          )}

          <button
            onClick={handleAutoDetect}
            className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white font-semibold text-sm transition"
          >
            <Navigation className="w-4 h-4" />
            {lang === 'ta' ? 'GPS மூலம் இருப்பிடத்தை தானாகக் கண்டறி' : 'Use My Current Location (Browser GPS)'}
          </button>

          <div className="relative flex items-center">
            <div className="flex-grow border-t border-[#E2E8F0]" />
            <span className="shrink mx-3 text-xs font-medium text-[#64748B]">OR SELECT MANUALLY</span>
            <div className="flex-grow border-t border-[#E2E8F0]" />
          </div>

          <form onSubmit={handleGeocodeSearch} className="space-y-2">
            <label className="block text-xs font-semibold text-[#172B24]">
              Search by Address, Town, PIN Code or Tamil Name
            </label>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-3" />
                <input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="e.g., T. Nagar, 641045, கரூர், Hosur..."
                  className="w-full pl-9 pr-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A]"
                />
              </div>
              <button
                type="submit"
                disabled={searching}
                className="px-4 py-2.5 rounded-xl bg-[#172B24] text-white text-sm font-medium hover:bg-[#244036] disabled:opacity-50 flex items-center gap-1.5"
              >
                {searching ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Search'}
              </button>
            </div>
            {msg && <p className="text-xs text-[#DC2626]">{msg}</p>}
          </form>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">District (All 38)</label>
              <select
                value={selectedDistrict}
                onChange={(e) => {
                  setSelectedDistrict(e.target.value);
                  setSelectedTaluk('');
                }}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A]"
              >
                <option value="">Select District...</option>
                {districts.map((d) => (
                  <option key={d.district} value={d.district}>
                    {d.district} ({d.district_ta})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B24] mb-1">Taluk / Town (Optional)</label>
              <select
                value={selectedTaluk}
                onChange={(e) => setSelectedTaluk(e.target.value)}
                disabled={!activeDistrictObj}
                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[#E2E8F0] bg-white disabled:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A]"
              >
                <option value="">All / District HQ</option>
                {(activeDistrictObj?.taluks || []).map((tk) => (
                  <option key={tk} value={tk}>
                    {tk}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            onClick={handleSelectDistrict}
            disabled={!selectedDistrict}
            className="w-full py-2.5 px-4 rounded-xl border border-[#16A34A] text-[#16A34A] hover:bg-[#DCFCE7] disabled:opacity-40 font-semibold text-sm transition"
          >
            Set Selected District
          </button>
        </div>
      </div>
    </div>
  );
};
