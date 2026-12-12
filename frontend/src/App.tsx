import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import { MainLayout } from './layouts/MainLayout';
import { HomePage } from './pages/HomePage';
import { ScamCheckerPage } from './pages/ScamCheckerPage';
import { TutorialsPage } from './pages/TutorialsPage';
import { QuizzesPage } from './pages/QuizzesPage';
import { CyberLawsPage } from './pages/CyberLawsPage';
import { AIAssistantPage } from './pages/AIAssistantPage';
import { DailyTipsPage } from './pages/DailyTipsPage';
import { EmergencyHelpPage } from './pages/EmergencyHelpPage';
import { SeniorModePage } from './pages/SeniorModePage';
import { DetectionHistoryPage } from './pages/DetectionHistoryPage';
import { ProfileDashboardPage } from './pages/ProfileDashboardPage';
import { SettingsPage } from './pages/SettingsPage';
import { AuthPage } from './pages/AuthPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { PrivacyPolicyPage } from './pages/PrivacyPolicyPage';

export const AppRoutes: React.FC = () => (
  <MainLayout>
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/scam-checker" element={<ScamCheckerPage />} />
      <Route path="/tutorials" element={<TutorialsPage />} />
      <Route path="/quizzes" element={<QuizzesPage />} />
      <Route path="/laws" element={<CyberLawsPage />} />
      <Route path="/ai-assistant" element={<AIAssistantPage />} />
      <Route path="/tips" element={<DailyTipsPage />} />
      <Route path="/emergency" element={<EmergencyHelpPage />} />
      <Route path="/senior-mode" element={<SeniorModePage />} />
      <Route path="/history" element={<DetectionHistoryPage />} />
      <Route path="/profile" element={<ProfileDashboardPage />} />
      <Route path="/settings" element={<SettingsPage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/admin" element={<AdminDashboardPage />} />
      <Route path="/privacy" element={<PrivacyPolicyPage />} />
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
