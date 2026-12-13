import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import { MainLayout } from './layouts/MainLayout';
import { HomePage } from './pages/HomePage';
import { ScamCheckerPage } from './pages/ScamCheckerPage';
import { DeepfakeDetectorPage } from './pages/DeepfakeDetectorPage';
import { ThreatIntelligencePage } from './pages/ThreatIntelligencePage';
import { ReportScamPage } from './pages/ReportScamPage';
import { ModelRegistryPage } from './pages/ModelRegistryPage';
import { CyberLawsPage } from './pages/CyberLawsPage';
import { AIAssistantPage } from './pages/AIAssistantPage';
import { EmergencyHelpPage } from './pages/EmergencyHelpPage';
import { SeniorModePage } from './pages/SeniorModePage';
import { DetectionHistoryPage } from './pages/DetectionHistoryPage';
import { ProfileDashboardPage } from './pages/ProfileDashboardPage';
import { SettingsPage } from './pages/SettingsPage';
import { AuthPage } from './pages/AuthPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { PrivacyPolicyPage } from './pages/PrivacyPolicyPage';

const RequireEntry: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loadingAuth, guestAccessGranted } = useApp();
  if (loadingAuth) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center text-sm text-slate-400">
        Verifying TruthLens session...
      </div>
    );
  }
  if (!user && !guestAccessGranted) {
    return <Navigate to="/auth" replace />;
  }
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <MainLayout>
    <Routes>
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/emergency" element={<EmergencyHelpPage />} />
      <Route path="/laws" element={<CyberLawsPage />} />
      <Route path="/privacy" element={<PrivacyPolicyPage />} />

      <Route path="/" element={<RequireEntry><HomePage /></RequireEntry>} />
      <Route path="/scam-checker" element={<RequireEntry><ScamCheckerPage /></RequireEntry>} />
      <Route path="/deepfake-detector" element={<RequireEntry><DeepfakeDetectorPage /></RequireEntry>} />
      <Route path="/threat-intelligence" element={<RequireEntry><ThreatIntelligencePage /></RequireEntry>} />
      <Route path="/report-scam" element={<RequireEntry><ReportScamPage /></RequireEntry>} />
      <Route path="/models" element={<RequireEntry><ModelRegistryPage /></RequireEntry>} />
      <Route path="/ai-assistant" element={<RequireEntry><AIAssistantPage /></RequireEntry>} />
      <Route path="/senior-mode" element={<RequireEntry><SeniorModePage /></RequireEntry>} />
      <Route path="/history" element={<RequireEntry><DetectionHistoryPage /></RequireEntry>} />
      <Route path="/profile" element={<RequireEntry><ProfileDashboardPage /></RequireEntry>} />
      <Route path="/settings" element={<RequireEntry><SettingsPage /></RequireEntry>} />
      <Route path="/admin" element={<RequireEntry><AdminDashboardPage /></RequireEntry>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </MainLayout>
);

export function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AppProvider>
  );
}

export default App;
