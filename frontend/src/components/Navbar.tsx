import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Accessibility,
  AlertTriangle,
  BookOpen,
  Download,
  Grid,
  History,
  Home,
  Lightbulb,
  LogIn,
  LogOut,
  MessageSquare,
  Moon,
  PhoneCall,
  Scale,
  Settings,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sun,
  User as UserIcon,
  UserCheck,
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
        ? 'bg-[#5636B8] text-white shadow-sm'
        : 'text-slate-700 dark:text-slate-200 hover:bg-[#5636B8]/10 hover:text-[#5636B8] dark:hover:text-[#A892F0]'
    }`;

  const mobileTabClass = ({ isActive }: { isActive: boolean }) =>
    `flex flex-col items-center justify-center gap-0.5 py-1.5 px-2 rounded-xl text-[11px] font-semibold transition-colors ${
      isActive
        ? 'text-[#5636B8] dark:text-[#A892F0]'
        : 'text-slate-500 dark:text-slate-400'
    }`;

  const pageTitles: Record<string, string> = {
    '/': locale.nav.home,
    '/scam-checker': locale.nav.scamChecker,
    '/tutorials': locale.nav.tutorials,
    '/quizzes': locale.nav.quizzes,
    '/laws': locale.nav.cyberLaws,
    '/ai-assistant': locale.nav.aiAssistant,
    '/tips': locale.nav.dailyTips,
    '/emergency': locale.nav.emergencyHelp,
    '/senior-mode': locale.nav.seniorMode,
    '/history': locale.nav.history,
    '/profile': locale.nav.profile,
    '/settings': locale.nav.settings,
    '/admin': locale.nav.admin,
    '/privacy': 'Privacy & Disclaimer',
    '/auth': 'Account',
  };

  return (
    <>
      {/* Desktop Left App Rail */}
      <aside
        aria-label="App Sidebar Navigation"
        className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 lg:left-0 bg-white dark:bg-[#141629] border-r border-purple-100 dark:border-slate-800 z-40"
      >
        {/* Brand Header */}
        <Link to="/" className="h-16 px-5 flex items-center gap-3 border-b border-purple-100 dark:border-slate-800 shrink-0">
          <div className="w-10 h-10 rounded-2xl bg-[#5636B8] flex items-center justify-center text-white shadow-sm">
            <Shield className="w-6 h-6" />
          </div>
          <div className="min-w-0">
            <span className="text-lg font-extrabold tracking-tight text-[#5636B8] dark:text-white block leading-tight">
              SafeNet App
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400 truncate block">
              {locale.tagline}
            </span>
          </div>
        </Link>

        {/* Scrollable Nav Links */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          <p className="px-3 pb-1 text-[10px] uppercase tracking-wider font-bold text-slate-400">
            Core Tools
          </p>
          <NavLink to="/" className={sidebarLinkClass}>
            <Home className="w-4 h-4 shrink-0" />
            {locale.nav.home}
          </NavLink>
          <NavLink to="/scam-checker" className={sidebarLinkClass}>
            <ShieldAlert className="w-4 h-4 shrink-0" />
            {locale.nav.scamChecker}
          </NavLink>
          {!prefs.senior_mode && (
            <>
              <NavLink to="/tutorials" className={sidebarLinkClass}>
                <BookOpen className="w-4 h-4 shrink-0" />
                {locale.nav.tutorials}
              </NavLink>
              <NavLink to="/quizzes" className={sidebarLinkClass}>
                <UserCheck className="w-4 h-4 shrink-0" />
                {locale.nav.quizzes}
              </NavLink>
              <NavLink to="/laws" className={sidebarLinkClass}>
                <Scale className="w-4 h-4 shrink-0" />
                {locale.nav.cyberLaws}
              </NavLink>
            </>
          )}
          <NavLink to="/ai-assistant" className={sidebarLinkClass}>
            <MessageSquare className="w-4 h-4 shrink-0" />
            {locale.nav.aiAssistant}
          </NavLink>

          <p className="px-3 pt-4 pb-1 text-[10px] uppercase tracking-wider font-bold text-slate-400">
            {locale.nav.more}
          </p>
          <NavLink to="/tips" className={sidebarLinkClass}>
            <Lightbulb className="w-4 h-4 shrink-0" />
            {locale.nav.dailyTips}
          </NavLink>
          <NavLink to="/senior-mode" className={sidebarLinkClass}>
            <Accessibility className="w-4 h-4 shrink-0" />
            {locale.nav.seniorMode}
          </NavLink>
          <NavLink to="/history" className={sidebarLinkClass}>
            <History className="w-4 h-4 shrink-0" />
            {locale.nav.history}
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
            Privacy &amp; Info
          </NavLink>
          {user?.role === 'admin' && (
            <NavLink to="/admin" className={sidebarLinkClass}>
              <Shield className="w-4 h-4 shrink-0" />
              {locale.nav.admin}
            </NavLink>
          )}
        </nav>

        {/* Bottom SOS & Install App Card */}
        <div className="p-3 border-t border-purple-100 dark:border-slate-800 space-y-2 shrink-0">
          {installPrompt && (
            <button
              type="button"
              onClick={triggerInstall}
              className="w-full py-2 px-3 rounded-xl bg-purple-100 dark:bg-purple-900/40 text-[#5636B8] dark:text-purple-200 text-xs font-bold flex items-center justify-center gap-1.5 hover:bg-purple-200"
            >
              <Download className="w-3.5 h-3.5" />
              Install App
            </button>
          )}
          <Link
            to="/emergency"
            className="w-full py-2.5 px-3 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold flex items-center justify-center gap-2 shadow-sm"
          >
            <PhoneCall className="w-4 h-4" />
            Emergency 1930 SOS
          </Link>
        </div>
      </aside>

      {/* Top App Window Bar */}
      <header className="sticky top-0 z-30 lg:pl-64 bg-white/95 dark:bg-[#141629]/95 backdrop-blur border-b border-purple-100 dark:border-slate-800">
        <div className="h-14 px-4 sm:px-6 flex items-center justify-between gap-3">
          {/* Mobile Brand / Desktop Current View */}
          <div className="flex items-center gap-2.5 min-w-0">
            <Link to="/" className="lg:hidden flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-[#5636B8] flex items-center justify-center text-white">
                <Shield className="w-4 h-4" />
              </div>
              <span className="font-extrabold text-[#5636B8] dark:text-white">SafeNet</span>
            </Link>
            <span className="hidden lg:inline-block font-bold text-slate-800 dark:text-white text-sm truncate">
              {pageTitles[location.pathname] || 'SafeNet'}
            </span>
          </div>

          {/* Right App Utility Controls */}
          <div className="flex items-center gap-2">
            <Link
              to="/emergency"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-xs font-bold border border-red-200 dark:border-red-900"
            >
              <AlertTriangle className="w-3.5 h-3.5" />
              1930 Help
            </Link>

            {installPrompt && (
              <button
                type="button"
                onClick={triggerInstall}
                className="lg:hidden inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-[#5636B8] text-white text-xs font-bold"
              >
                <Download className="w-3.5 h-3.5" />
                Install
              </button>
            )}

            <select
              aria-label="Language"
              value={prefs.language}
              onChange={(e) => updatePrefs({ language: e.target.value as LanguageCode })}
              className="text-xs font-semibold rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-2 py-1.5 text-slate-700 dark:text-slate-200"
            >
              <option value="en">EN</option>
              <option value="hi">हिं</option>
              <option value="kn">ಕನ್ನಡ</option>
            </select>

            <button
              type="button"
              onClick={() => updatePrefs({ senior_mode: !prefs.senior_mode })}
              title="Toggle Senior Citizen Mode"
              className={`p-2 rounded-xl border transition-colors ${
                prefs.senior_mode
                  ? 'bg-[#5636B8] text-white border-[#5636B8]'
                  : 'border-purple-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-purple-50 dark:hover:bg-slate-800'
              }`}
            >
              <Accessibility className="w-4 h-4" />
            </button>

            <button
              type="button"
              onClick={() => updatePrefs({ dark_mode: !prefs.dark_mode })}
              title="Toggle Light/Dark Mode"
              className="p-2 rounded-xl border border-purple-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-purple-50 dark:hover:bg-slate-800"
            >
              {prefs.dark_mode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
            </button>

            {isGuest ? (
              <Link
                to="/auth"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white text-xs font-semibold"
              >
                <LogIn className="w-3.5 h-3.5" />
                Sign In
              </Link>
            ) : (
              <div className="flex items-center gap-1.5">
                <Link
                  to="/profile"
                  className="px-2.5 py-1.5 rounded-xl bg-purple-50 dark:bg-slate-800 text-xs font-semibold text-[#5636B8] dark:text-purple-300"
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
                  className="p-2 rounded-xl border border-purple-200 dark:border-slate-700 hover:bg-red-50 hover:text-red-600"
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
        className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 dark:bg-[#141629]/95 backdrop-blur border-t border-purple-100 dark:border-slate-800 px-2 py-1 grid grid-cols-5 items-center"
      >
        <NavLink to="/" className={mobileTabClass}>
          <Home className="w-5 h-5" />
          <span>{locale.nav.home}</span>
        </NavLink>
        <NavLink to="/scam-checker" className={mobileTabClass}>
          <ShieldAlert className="w-5 h-5" />
          <span>Scan</span>
        </NavLink>
        <NavLink to="/tutorials" className={mobileTabClass}>
          <BookOpen className="w-5 h-5" />
          <span>Learn</span>
        </NavLink>
        <NavLink to="/ai-assistant" className={mobileTabClass}>
          <MessageSquare className="w-5 h-5" />
          <span>AI Help</span>
        </NavLink>
        <button
          type="button"
          onClick={() => setMoreSheetOpen(true)}
          className="flex flex-col items-center justify-center gap-0.5 py-1.5 px-2 rounded-xl text-[11px] font-semibold text-slate-600 dark:text-slate-300"
        >
          <Grid className="w-5 h-5" />
          <span>{locale.nav.more}</span>
        </button>
      </nav>

      {/* Mobile "More" Bottom Sheet Drawer */}
      {moreSheetOpen && (
        <div className="lg:hidden fixed inset-0 z-50 bg-black/50 flex items-end" onClick={() => setMoreSheetOpen(false)}>
          <div
            className="w-full bg-white dark:bg-[#17192E] rounded-t-3xl p-5 space-y-4 max-h-[82vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h2 className="font-extrabold text-base">All SafeNet App Tools</h2>
              <button type="button" onClick={() => setMoreSheetOpen(false)} className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2.5 text-xs font-semibold">
              {[
                ['/quizzes', locale.nav.quizzes, UserCheck],
                ['/laws', locale.nav.cyberLaws, Scale],
                ['/tips', locale.nav.dailyTips, Lightbulb],
                ['/emergency', locale.nav.emergencyHelp, PhoneCall],
                ['/senior-mode', locale.nav.seniorMode, Accessibility],
                ['/history', locale.nav.history, History],
                ['/profile', locale.nav.profile, UserIcon],
                ['/settings', locale.nav.settings, Settings],
                ['/privacy', 'Privacy & Info', ShieldCheck],
              ].map(([to, label, Icon]: any) => (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setMoreSheetOpen(false)}
                  className="flex items-center gap-2.5 p-3.5 rounded-2xl bg-[#F8F7FF] dark:bg-slate-800 border border-purple-100 dark:border-slate-700"
                >
                  <Icon className="w-4 h-4 text-[#5636B8]" />
                  <span>{label}</span>
                </Link>
              ))}
              {user?.role === 'admin' && (
                <Link
                  to="/admin"
                  onClick={() => setMoreSheetOpen(false)}
                  className="flex items-center gap-2.5 p-3.5 rounded-2xl bg-purple-100 dark:bg-purple-900/40 text-[#5636B8] dark:text-purple-200 col-span-2"
                >
                  <Shield className="w-4 h-4" />
                  <span>{locale.nav.admin}</span>
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
