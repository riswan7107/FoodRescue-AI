import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { MainLayout } from './layouts/MainLayout';
import { HomePage } from './pages/HomePage';
import { LoginPage, SignupPage } from './pages/AuthPages';
import { FindOrgsPage } from './pages/FindOrgsPage';
import { OrgDetailPage } from './pages/OrgDetailPage';
import { DonateFoodPage } from './pages/DonateFoodPage';
import { QualityCheckPage } from './pages/QualityCheckPage';
import { MyDonationsPage } from './pages/MyDonationsPage';
import { DonationReportsPage } from './pages/DonationReportsPage';
import { MapExplorerPage } from './pages/MapExplorerPage';
import { DistrictCoveragePage } from './pages/DistrictCoveragePage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { RegisterOrgPage, OrgDashboardPage, VolunteerDashboardPage } from './pages/RoleDashboards';
import { AdminPage } from './pages/AdminPage';
import { ProfilePage, NotificationsPage } from './pages/ProfileAndNotifications';

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <MainLayout>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/find-organisations" element={<FindOrgsPage />} />
            <Route path="/organisations/:id" element={<OrgDetailPage />} />
            <Route path="/donate" element={<DonateFoodPage />} />
            <Route path="/quality-check" element={<QualityCheckPage />} />
            <Route path="/my-donations" element={<MyDonationsPage />} />
            <Route path="/reports" element={<DonationReportsPage />} />
            <Route path="/map" element={<MapExplorerPage />} />
            <Route path="/district-coverage" element={<DistrictCoveragePage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/register-organisation" element={<RegisterOrgPage />} />
            <Route path="/organisation-dashboard" element={<OrgDashboardPage />} />
            <Route path="/volunteer-dashboard" element={<VolunteerDashboardPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </MainLayout>
      </BrowserRouter>
    </AppProvider>
  );
}
