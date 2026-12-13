import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Accessibility,
  AlertTriangle,
  Cpu,
  Download,
  Flag,
  Grid,
  History,
  Home,
  LogIn,
  LogOut,
  MessageSquare,
  Moon,
  Network,
  PhoneCall,
  Scale,
  ScanEye,
  Settings,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sun,
  User as UserIcon,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import type { LanguageCode } from '../types';

export const Navbar: React.FC = () => {
  const { user, isGuest, prefs, locale, updatePrefs, logout } = useApp();
  const [moreSheetOpen, setMoreSheetOpen] = useState(false);
  const [installPrompt, setInstallPrompt] = useState<any>(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const handler = (e: any) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  const triggerInstall = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    await installPrompt.userChoice.catch(() => {});
    setInstallPrompt(null);
  };

  const sidebarLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all ${
      isActive
        ? 'bg-[#6366F1] text-white shadow-sm'
        : 'text-slate-700 dark:text-slate-200 hover:bg-[#6366F1]/10 hover:text-[#6366F1] dark:hover:text-[#06B6D4]'
    }`;

  const mobileTabClass = ({ isActive }: { isActive: boolean }) =>
    `flex flex-col items-center justify-center gap-0.5 py-1.5 px-2 rounded-xl text-[11px] font-semibold transition-colors ${
      isActive ? 'text-[#6366F1] dark:text-[#06B6D4]' : 'text-slate-500 dark:text-slate-400'
    }`;

  const pageTitles: Record<string, string> = {
    '/': locale.nav.home,
    '/scam-checker': locale.nav.scamChecker,
    '/deepfake-detector': locale.nav.deepfakeDetector,
    '/threat-intelligence': locale.nav.threatIntel,
    '/ai-assistant': locale.nav.aiAssistant,
    '/laws': locale.nav.cyberLaws,
    '/report-scam': locale.nav.reportScam,
    '/history': locale.nav.history,
    '/emergency': locale.nav.emergencyHelp,
    '/models': locale.nav.models,
    '/senior-mode': locale.nav.seniorMode,
    '/profile': locale.nav.profile,
    '/settings': locale.nav.settings,
    '/admin': locale.nav.admin,
    '/privacy': 'Privacy & AI Reliability',
    '/auth': 'Account',
  };

  return (
    <>
      {/* Desktop Left App Rail */}
      <aside
        aria-label="TruthLens Navigation"
        className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 lg:left-0 bg-white dark:bg-[#111827] border-r border-slate-200 dark:border-slate-800 z-40"
      >
        <Link to="/" className="h-16 px-5 flex items-center gap-3 border-b border-slate-200 dark:border-slate-800 shrink-0">
          <div className="w-10 h-10 rounded-2xl bg-[#080D19] border border-[#6366F1] flex items-center justify-center text-[#06B6D4] shadow-sm">
            <ScanEye className="w-6 h-6" />
          </div>
          <div className="min-w-0">
            <span className="text-lg font-extrabold tracking-tight text-slate-900 dark:text-white block leading-tight">
              TruthLens
            </span>
            <span className="text-[11px] text-[#6366F1] dark:text-[#06B6D4] truncate block font-medium">
              {locale.tagline}
            </span>
          </div>
        </Link>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          <p className="px-3 pb-1 text-[10px] uppercase tracking-wider font-bold text-slate-400">
            Detection &amp; Intelligence
          </p>
          <NavLink to="/" className={sidebarLinkClass}>
            <Home className="w-4 h-4 shrink-0" />
            {locale.nav.home}
          </NavLink>
          <NavLink to="/scam-checker" className={sidebarLinkClass}>
            <ShieldAlert className="w-4 h-4 shrink-0" />
            {locale.nav.scamChecker}
          </NavLink>
          <NavLink to="/deepfake-detector" className={sidebarLinkClass}>
            <ScanEye className="w-4 h-4 shrink-0" />
            {locale.nav.deepfakeDetector}
          </NavLink>
          <NavLink to="/threat-intelligence" className={sidebarLinkClass}>
            <Network className="w-4 h-4 shrink-0" />
            {locale.nav.threatIntel}
          </NavLink>
          <NavLink to="/ai-assistant" className={sidebarLinkClass}>
            <MessageSquare className="w-4 h-4 shrink-0" />
            {locale.nav.aiAssistant}
          </NavLink>

          <p className="px-3 pt-4 pb-1 text-[10px] uppercase tracking-wider font-bold text-slate-400">
            Trust, Law &amp; Reporting
          </p>
          <NavLink to="/laws" className={sidebarLinkClass}>
            <Scale className="w-4 h-4 shrink-0" />
            {locale.nav.cyberLaws}
          </NavLink>
          <NavLink to="/report-scam" className={sidebarLinkClass}>
            <Flag className="w-4 h-4 shrink-0" />
            {locale.nav.reportScam}
          </NavLink>
          <NavLink to="/history" className={sidebarLinkClass}>
            <History className="w-4 h-4 shrink-0" />
            {locale.nav.history}
          </NavLink>
          <NavLink to="/models" className={sidebarLinkClass}>
            <Cpu className="w-4 h-4 shrink-0" />
            {locale.nav.models}
          </NavLink>

          <p className="px-3 pt-4 pb-1 text-[10px] uppercase tracking-wider font-bold text-slate-400">
            Account &amp; Safety
          </p>
          <NavLink to="/senior-mode" className={sidebarLinkClass}>
            <Accessibility className="w-4 h-4 shrink-0" />
            {locale.nav.seniorMode}
          </NavLink>
          <NavLink to="/profile" className={sidebarLinkClass}>
            <UserIcon className="w-4 h-4 shrink-0" />
            {locale.nav.profile}
          </NavLink>
          <NavLink to="/settings" className={sidebarLinkClass}>
            <Settings className="w-4 h-4 shrink-0" />
            {locale.nav.settings}
          </NavLink>
          <NavLink to="/privacy" className={sidebarLinkClass}>
            <ShieldCheck className="w-4 h-4 shrink-0" />
            Privacy &amp; AI Info
          </NavLink>
          {user?.role === 'admin' && (
            <NavLink to="/admin" className={sidebarLinkClass}>
              <Shield className="w-4 h-4 shrink-0" />
              {locale.nav.admin}
            </NavLink>
          )}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2 shrink-0">
          {installPrompt && (
            <button
              type="button"
              onClick={triggerInstall}
              className="w-full py-2 px-3 rounded-xl bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] text-xs font-bold flex items-center justify-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Install TruthLens App
            </button>
          )}
          <Link
            to="/emergency"
            className="w-full py-2.5 px-3 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold flex items-center justify-center gap-2 shadow-sm"
          >
            <PhoneCall className="w-4 h-4" />
            {locale.nav.emergencyHelp} (1930)
          </Link>
        </div>
      </aside>

      {/* Top App Window Bar */}
      <header className="sticky top-0 z-30 lg:pl-64 bg-white/95 dark:bg-[#111827]/95 backdrop-blur border-b border-slate-200 dark:border-slate-800">
        <div className="h-14 px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <Link to="/" className="lg:hidden flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-[#080D19] border border-[#6366F1] flex items-center justify-center text-[#06B6D4]">
                <ScanEye className="w-4 h-4" />
              </div>
              <span className="font-extrabold text-slate-900 dark:text-white">TruthLens</span>
            </Link>
            <span className="hidden lg:inline-block font-bold text-slate-800 dark:text-white text-sm truncate">
              {pageTitles[location.pathname] || 'TruthLens'}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to="/emergency"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-bold border border-red-200 dark:border-red-900"
            >
              <AlertTriangle className="w-3.5 h-3.5" />
              1930 Help
            </Link>

            <select
              aria-label="Language"
              value={prefs.language}
              onChange={(e) => updatePrefs({ language: e.target.value as LanguageCode })}
              className="text-xs font-semibold rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#172033] px-2 py-1.5 text-slate-700 dark:text-slate-200"
            >
              <option value="en">EN</option>
              <option value="hi">हिं</option>
              <option value="kn">ಕನ್ನಡ</option>
            </select>

            <button
              type="button"
              onClick={() => updatePrefs({ senior_mode: !prefs.senior_mode })}
              title="Toggle Accessibility Mode"
              className={`p-2 rounded-xl border transition-colors ${
                prefs.senior_mode
                  ? 'bg-[#6366F1] text-white border-[#6366F1]'
                  : 'border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200'
              }`}
            >
              <Accessibility className="w-4 h-4" />
            </button>

            <button
              type="button"
              onClick={() => updatePrefs({ dark_mode: !prefs.dark_mode })}
              title="Toggle Light/Dark Mode"
              className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200"
            >
              {prefs.dark_mode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
            </button>

            {isGuest ? (
              <Link
                to="/auth"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#6366F1] hover:bg-indigo-600 text-white text-xs font-semibold"
              >
                <LogIn className="w-3.5 h-3.5" />
                Sign In
              </Link>
            ) : (
              <div className="flex items-center gap-1.5">
                <Link
                  to="/profile"
                  className="px-2.5 py-1.5 rounded-xl bg-indigo-50 dark:bg-[#172033] text-xs font-semibold text-[#6366F1] dark:text-[#06B6D4] border border-indigo-200 dark:border-slate-700"
                >
                  {user?.full_name.split(' ')[0]}
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    navigate('/');
                  }}
                  title="Logout"
                  className="p-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-red-50 hover:text-red-600"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Mobile Bottom App Tab Bar */}
      <nav
        aria-label="Mobile Bottom Navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 dark:bg-[#111827]/95 backdrop-blur border-t border-slate-200 dark:border-slate-800 px-2 py-1 grid grid-cols-5 items-center"
      >
        <NavLink to="/" className={mobileTabClass}>
          <Home className="w-5 h-5" />
          <span>{locale.nav.home}</span>
        </NavLink>
        <NavLink to="/scam-checker" className={mobileTabClass}>
          <ShieldAlert className="w-5 h-5" />
          <span>Scan</span>
        </NavLink>
        <NavLink to="/deepfake-detector" className={mobileTabClass}>
          <ScanEye className="w-5 h-5" />
          <span>Deepfake</span>
        </NavLink>
        <NavLink to="/threat-intelligence" className={mobileTabClass}>
          <Network className="w-5 h-5" />
          <span>Intel</span>
        </NavLink>
        <button
          type="button"
          onClick={() => setMoreSheetOpen(true)}
          className="flex flex-col items-center justify-center gap-0.5 py-1.5 px-2 rounded-xl text-[11px] font-semibold text-slate-600 dark:text-slate-300"
        >
          <Grid className="w-5 h-5" />
          <span>More</span>
        </button>
      </nav>

      {/* Mobile More Drawer */}
      {moreSheetOpen && (
        <div className="lg:hidden fixed inset-0 z-50 bg-black/60 flex items-end" onClick={() => setMoreSheetOpen(false)}>
          <div
            className="w-full bg-white dark:bg-[#172033] rounded-t-3xl p-5 space-y-4 max-h-[82vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h2 className="font-extrabold text-base">TruthLens Tools</h2>
              <button type="button" onClick={() => setMoreSheetOpen(false)} className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2.5 text-xs font-semibold">
              {[
                ['/ai-assistant', locale.nav.aiAssistant, MessageSquare],
                ['/laws', locale.nav.cyberLaws, Scale],
                ['/report-scam', locale.nav.reportScam, Flag],
                ['/history', locale.nav.history, History],
                ['/models', locale.nav.models, Cpu],
                ['/emergency', locale.nav.emergencyHelp, PhoneCall],
                ['/senior-mode', locale.nav.seniorMode, Accessibility],
                ['/profile', locale.nav.profile, UserIcon],
                ['/settings', locale.nav.settings, Settings],
                ['/privacy', 'Privacy & AI Info', ShieldCheck],
              ].map(([to, label, Icon]: any) => (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setMoreSheetOpen(false)}
                  className="flex items-center gap-2.5 p-3.5 rounded-2xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700"
                >
                  <Icon className="w-4 h-4 text-[#6366F1] dark:text-[#06B6D4]" />
                  <span>{label}</span>
                </Link>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
