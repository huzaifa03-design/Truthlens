import React, { createContext, useContext, useEffect, useState } from 'react';
import api from '../services/api';
import type { DetectionResult, LanguageCode, User, UserPreferences } from '../types';
import enLocale from '../locales/en.json';
import hiLocale from '../locales/hi.json';
import knLocale from '../locales/kn.json';

const LOCALES: Record<LanguageCode, typeof enLocale> = {
  en: enLocale,
  hi: hiLocale,
  kn: knLocale,
};

const DEFAULT_PREFS: UserPreferences = {
  language: 'en',
  senior_mode: false,
  dark_mode: true, // TruthLens default dark cybersecurity theme (#080D19)
  high_contrast: false,
  voice_enabled: false,
  notifications_enabled: false,
  external_ai_consent: false,
};

interface AppContextValue {
  user: User | null;
  loadingAuth: boolean;
  isGuest: boolean;
  guestAccessGranted: boolean;
  enterGuestMode: () => void;
  prefs: UserPreferences;
  locale: typeof enLocale;
  pendingChatContext: DetectionResult | null;
  setPendingChatContext: (ctx: DetectionResult | null) => void;
  pendingReportContext: DetectionResult | null;
  setPendingReportContext: (ctx: DetectionResult | null) => void;
  login: (email: string, password: string) => Promise<User>;
  register: (fullName: string, email: string, password: string) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  updatePrefs: (patch: Partial<UserPreferences>) => Promise<void>;
  speakText: (text: string) => void;
  stopSpeech: () => void;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loadingAuth, setLoadingAuth] = useState(true);
  const [guestAccessGranted, setGuestAccessGranted] = useState<boolean>(() => {
    try {
      return typeof window !== 'undefined' && sessionStorage.getItem('truthlens_guest_active') === '1';
    } catch {
      return false;
    }
  });
  const [pendingChatContext, setPendingChatContext] = useState<DetectionResult | null>(null);
  const [pendingReportContext, setPendingReportContext] = useState<DetectionResult | null>(null);
  const [prefs, setPrefs] = useState<UserPreferences>(() => {
    try {
      const saved = localStorage.getItem('truthlens_prefs');
      return saved ? { ...DEFAULT_PREFS, ...JSON.parse(saved) } : DEFAULT_PREFS;
    } catch {
      return DEFAULT_PREFS;
    }
  });

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('dark', prefs.dark_mode);
    root.classList.toggle('senior-mode', prefs.senior_mode);
    root.classList.toggle('high-contrast', prefs.high_contrast || prefs.senior_mode);
    localStorage.setItem('truthlens_prefs', JSON.stringify(prefs));
  }, [prefs]);

  const refreshUser = async () => {
    const token = localStorage.getItem('safenet_token');
    if (!token) {
      setUser(null);
      setLoadingAuth(false);
      return;
    }
    try {
      const res = await api.get<User>('/auth/me');
      setUser(res.data);
    } catch {
      localStorage.removeItem('safenet_token');
      setUser(null);
    } finally {
      setLoadingAuth(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    localStorage.setItem('safenet_token', res.data.access_token);
    setUser(res.data.user);
    return res.data.user as User;
  };

  const register = async (fullName: string, email: string, password: string) => {
    const res = await api.post('/auth/register', {
      full_name: fullName,
      email,
      password,
      language: prefs.language,
    });
    localStorage.setItem('safenet_token', res.data.access_token);
    setUser(res.data.user);
    return res.data.user as User;
  };

  const enterGuestMode = () => {
    try {
      sessionStorage.setItem('truthlens_guest_active', '1');
    } catch {}
    setGuestAccessGranted(true);
  };

  const logout = () => {
    localStorage.removeItem('safenet_token');
    try {
      sessionStorage.removeItem('truthlens_guest_active');
    } catch {}
    setUser(null);
    setGuestAccessGranted(false);
  };

  const updatePrefs = async (patch: Partial<UserPreferences>) => {
    const next = { ...prefs, ...patch };
    setPrefs(next);
    if (localStorage.getItem('safenet_token')) {
      try {
        const res = await api.put<User>('/auth/preferences', next);
        setUser(res.data);
      } catch {}
    }
  };

  const speakText = (text: string) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      const langMap: Record<LanguageCode, string> = {
        en: 'en-IN',
        hi: 'hi-IN',
        kn: 'kn-IN',
      };
      utter.lang = langMap[prefs.language] || 'en-IN';
      utter.rate = prefs.senior_mode ? 0.9 : 1.0;
      window.speechSynthesis.speak(utter);
    } catch {}
  };

  const stopSpeech = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  return (
    <AppContext.Provider
      value={{
        user,
        loadingAuth,
        isGuest: !user,
        guestAccessGranted,
        enterGuestMode,
        prefs,
        locale: LOCALES[prefs.language] || enLocale,
        pendingChatContext,
        setPendingChatContext,
        pendingReportContext,
        setPendingReportContext,
        login,
        register,
        logout,
        refreshUser,
        updatePrefs,
        speakText,
        stopSpeech,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
