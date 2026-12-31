import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Home,
  Search,
  PlusCircle,
  ShieldCheck,
  Package,
  Map,
  MapPinned,
  BarChart3,
  User,
  Settings,
  Building2,
  Truck,
  Bell,
  Menu,
  X,
  MapPin,
  Globe,
  LogOut,
  Leaf,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { LocationModal } from '../components/LocationModal';

export const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout, lang, setLang, t, location, setLocationModalOpen, unreadCount } = useApp();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const navItems = [
    { to: '/', label: t('nav_home'), icon: Home },
    { to: '/reports', label: lang === 'ta' ? 'தான அறிக்கைகள்' : 'Donation Reports', icon: Package },
    { to: '/find-organisations', label: t('nav_find'), icon: Search },
    { to: '/donate', label: t('nav_donate'), icon: PlusCircle },
    { to: '/quality-check', label: t('nav_quality'), icon: ShieldCheck },
    { to: '/my-donations', label: t('nav_donations'), icon: Package },
    { to: '/map', label: t('nav_map'), icon: Map },
    { to: '/district-coverage', label: t('nav_coverage'), icon: MapPinned },
    { to: '/analytics', label: t('nav_analytics'), icon: BarChart3 },
  ];

  const roleItems = [];
  if (user?.role === 'organisation' || user?.role === 'admin') {
    roleItems.push({ to: '/organisation-dashboard', label: t('nav_org_dash'), icon: Building2 });
  }
  if (user?.role === 'volunteer' || user?.role === 'admin') {
    roleItems.push({ to: '/volunteer-dashboard', label: t('nav_vol_dash'), icon: Truck });
  }
  if (user?.role === 'admin') {
    roleItems.push({ to: '/admin', label: t('nav_admin'), icon: Settings });
  }

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-white border-r border-[#E2E8F0]">
      <div className="p-5 border-b border-[#E2E8F0]">
        <Link to="/" onClick={() => setSidebarOpen(false)} className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-[#16A34A] flex items-center justify-center text-white shadow-sm">
            <Leaf className="w-5 h-5" />
          </div>
          <div>
            <div className="font-extrabold text-[#172B24] tracking-tight leading-none text-base">
              FoodRescue <span className="text-[#16A34A]">AI</span>
            </div>
            <div className="text-[10px] font-medium text-[#64748B] mt-1">Tamil Nadu Network</div>
          </div>
        </Link>
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition ${
                isActive
                  ? 'bg-[#DCFCE7] text-[#15803D] font-semibold'
                  : 'text-[#475569] hover:bg-slate-100 hover:text-[#172B24]'
              }`
            }
          >
            <item.icon className="w-4 h-4 shrink-0" />
            <span>{item.label}</span>
          </NavLink>
        ))}

        {roleItems.length > 0 && (
          <div className="pt-4 mt-3 border-t border-[#E2E8F0] space-y-1">
            <div className="px-3 text-[10px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
              Workspace
            </div>
            {roleItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition ${
                    isActive
                      ? 'bg-[#DCFCE7] text-[#15803D] font-semibold'
                      : 'text-[#475569] hover:bg-slate-100 hover:text-[#172B24]'
                  }`
                }
              >
                <item.icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            ))}
          </div>
        )}

        <div className="pt-4 mt-3 border-t border-[#E2E8F0] space-y-1">
          <NavLink
            to="/register-organisation"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium transition ${
                isActive ? 'bg-[#DCFCE7] text-[#15803D]' : 'text-[#64748B] hover:bg-slate-100'
              }`
            }
          >
            <Building2 className="w-4 h-4 shrink-0" />
            <span>Register an Organisation</span>
          </NavLink>
          <NavLink
            to="/profile"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition ${
                isActive
                  ? 'bg-[#DCFCE7] text-[#15803D] font-semibold'
                  : 'text-[#475569] hover:bg-slate-100 hover:text-[#172B24]'
              }`
            }
          >
            <User className="w-4 h-4 shrink-0" />
            <span>{t('nav_profile')}</span>
          </NavLink>
        </div>
      </nav>

      <div className="p-3 border-t border-[#E2E8F0]">
        {user ? (
          <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="text-xs font-bold text-[#172B24] truncate">{user.full_name}</div>
                <div className="text-[10px] font-semibold uppercase tracking-wide text-[#16A34A]">{user.role}</div>
              </div>
              <button
                onClick={() => {
                  logout();
                  navigate('/');
                }}
                title={t('btn_logout')}
                className="p-1.5 rounded-lg text-[#64748B] hover:text-[#DC2626] hover:bg-red-50 transition"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            <Link
              to="/login"
              onClick={() => setSidebarOpen(false)}
              className="w-full py-2 text-center rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold transition"
            >
              {t('btn_login')}
            </Link>
            <Link
              to="/signup"
              onClick={() => setSidebarOpen(false)}
              className="w-full py-2 text-center rounded-xl border border-[#E2E8F0] hover:bg-slate-50 text-[#172B24] text-xs font-semibold transition"
            >
              {t('btn_signup')}
            </Link>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8FAFC]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setSidebarOpen(false)} />
          <div className="relative w-72 max-w-[85vw] h-full shadow-2xl">
            <button
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 p-1.5 rounded-lg bg-slate-100 text-[#172B24] z-10"
            >
              <X className="w-4 h-4" />
            </button>
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur border-b border-[#E2E8F0] px-4 lg:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-[#172B24] hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <button
              onClick={() => setLocationModalOpen(true)}
              className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#F8FAFC] hover:bg-[#DCFCE7] border border-[#E2E8F0] hover:border-[#86EFAC] text-xs font-medium text-[#172B24] transition max-w-[260px] sm:max-w-sm"
            >
              <MapPin className="w-3.5 h-3.5 text-[#16A34A] shrink-0" />
              <span className="truncate">
                {location ? `${location.town || location.district}, TN` : 'Select TN Location'}
              </span>
            </button>
          </div>

          <div className="flex items-center gap-2">
            {/* Language Switcher EN / TA */}
            <button
              onClick={() => setLang(lang === 'en' ? 'ta' : 'en')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-xs font-semibold text-[#172B24] transition"
              title="Switch English / Tamil"
            >
              <Globe className="w-3.5 h-3.5 text-[#2563EB]" />
              {lang === 'en' ? 'தமிழ்' : 'English'}
            </button>

            {user && (
              <Link
                to="/notifications"
                className="relative p-2 rounded-lg border border-[#E2E8F0] hover:bg-slate-50 text-[#475569] transition"
                title="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#DC2626] text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </Link>
            )}

            <Link
              to="/donate"
              className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#16A34A] hover:bg-[#15803D] text-white text-xs font-semibold transition shadow-sm"
            >
              <PlusCircle className="w-3.5 h-3.5" />
              {t('btn_donate')}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">{children}</main>

        <footer className="border-t border-[#E2E8F0] bg-white px-6 py-4 text-xs text-[#64748B] flex flex-col sm:flex-row items-center justify-between gap-2 no-print">
          <div>
            <strong className="text-[#172B24]">FoodRescue AI</strong> — Tamil Nadu Intelligent Food Rescue Platform.
            All directory sources carry provenance; AI screening assists human review and never certifies food safe.
          </div>
          <div className="flex items-center gap-4">
            <Link to="/district-coverage" className="hover:text-[#16A34A]">38 Districts</Link>
            <Link to="/quality-check" className="hover:text-[#16A34A]">Safety Rules</Link>
            <Link to="/register-organisation" className="hover:text-[#16A34A]">Register NGO</Link>
          </div>
        </footer>
      </div>

      <LocationModal />
    </div>
  );
};
