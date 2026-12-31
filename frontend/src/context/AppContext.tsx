import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { apiRequest, getToken, setToken } from '../services/api';
import { DistrictCoverage, User, UserLocation } from '../types';
import { Lang, TRANSLATIONS } from '../utils/i18n';

interface AppContextType {
  user: User | null;
  authLoading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (data: any) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: string) => string;
  districts: DistrictCoverage[];
  location: UserLocation | null;
  locationModalOpen: boolean;
  setLocationModalOpen: (v: boolean) => void;
  geoError: string | null;
  detectLocation: () => Promise<void>;
  setManualLocation: (loc: UserLocation) => void;
  unreadCount: number;
  refreshNotifications: () => Promise<void>;
}

const AppContext = createContext<AppContextType>(null as any);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [lang, setLangState] = useState<Lang>(() => (localStorage.getItem('foodrescue_lang') as Lang) || 'en');
  const [districts, setDistricts] = useState<DistrictCoverage[]>([]);
  const [location, setLocation] = useState<UserLocation | null>(() => {
    try {
      const saved = localStorage.getItem('foodrescue_location');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [locationModalOpen, setLocationModalOpen] = useState(false);
  const [geoError, setGeoError] = useState<string | null>(null);
  const [unreadCount, setUnreadCount] = useState(0);

  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem('foodrescue_lang', l);
  };

  const t = useCallback((key: string) => TRANSLATIONS[lang]?.[key] || TRANSLATIONS.en[key] || key, [lang]);

  const refreshDistricts = useCallback(async () => {
    try {
      const data = await apiRequest('/api/locations/districts');
      setDistricts(data.districts || []);
    } catch {
      // ignore initial offline error
    }
  }, []);

  const refreshNotifications = useCallback(async () => {
    if (!getToken()) {
      setUnreadCount(0);
      return;
    }
    try {
      const data = await apiRequest('/api/notifications');
      setUnreadCount(data.unread_count || 0);
    } catch {
      // ignore
    }
  }, []);

  const refreshUser = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setAuthLoading(false);
      return;
    }
    try {
      const u = await apiRequest<User>('/api/auth/me');
      setUser(u);
      if (u.preferred_language === 'ta' || u.preferred_language === 'en') {
        setLangState(u.preferred_language);
      }
      await refreshNotifications();
    } catch {
      setToken(null);
      setUser(null);
    } finally {
      setAuthLoading(false);
    }
  }, [refreshNotifications]);

  useEffect(() => {
    refreshDistricts();
    refreshUser();
  }, [refreshDistricts, refreshUser]);

  const login = async (email: string, password: string) => {
    const res = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setToken(res.access_token);
    setUser(res.user);
    await refreshNotifications();
    return res.user;
  };

  const register = async (data: any) => {
    const res = await apiRequest('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setUnreadCount(0);
  };

  const setManualLocation = (loc: UserLocation) => {
    setLocation(loc);
    setGeoError(null);
    localStorage.setItem('foodrescue_location', JSON.stringify(loc));
  };

  const detectLocation = async () => {
    setGeoError(null);
    if (!navigator.geolocation) {
      setGeoError('Geolocation is not supported by your browser. Please select a district or enter a PIN code manually.');
      setLocationModalOpen(true);
      return;
    }
    return new Promise<void>((resolve) => {
      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          const { latitude, longitude } = pos.coords;
          try {
            const rev = await apiRequest<UserLocation>('/api/locations/reverse-geocode', {
              method: 'POST',
              body: JSON.stringify({ latitude, longitude }),
            });
            setManualLocation(rev);
          } catch {
            setManualLocation({
              latitude,
              longitude,
              district: 'Tamil Nadu',
              display_name: `Coordinates (${latitude.toFixed(4)}, ${longitude.toFixed(4)})`,
              source: 'browser_gps',
            });
          }
          resolve();
        },
        (err) => {
          setGeoError(
            err.code === 1
              ? 'Location permission denied. You can continue seamlessly by selecting your district, taluk, town, or PIN code.'
              : 'Could not detect your GPS location. Please choose a location manually.'
          );
          setLocationModalOpen(true);
          resolve();
        },
        { enableHighAccuracy: true, timeout: 10000 }
      );
    });
  };

  return (
    <AppContext.Provider
      value={{
        user,
        authLoading,
        login,
        register,
        logout,
        refreshUser,
        lang,
        setLang,
        t,
        districts,
        location,
        locationModalOpen,
        setLocationModalOpen,
        geoError,
        detectLocation,
        setManualLocation,
        unreadCount,
        refreshNotifications,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => useContext(AppContext);
