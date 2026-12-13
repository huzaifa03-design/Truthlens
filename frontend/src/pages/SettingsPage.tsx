import React, { useState } from 'react';
import { Settings } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { LanguageCode } from '../types';

export const SettingsPage: React.FC = () => {
  const { user, prefs, updatePrefs, refreshUser } = useApp();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [savedMsg, setSavedMsg] = useState('');

  const saveName = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user || !fullName.trim()) return;
    await api.put('/auth/profile', { full_name: fullName.trim() });
    await refreshUser();
    setSavedMsg('Profile updated.');
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-extrabold flex items-center gap-2">
        <Settings className="w-6 h-6 text-[#6366F1]" />
        Settings &amp; Accessibility Preferences
      </h1>

      {user && (
        <form onSubmit={saveName} className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
          <h2 className="font-bold">Profile Details</h2>
          {savedMsg && <p className="text-xs font-bold text-green-500">{savedMsg}</p>}
          <div className="flex gap-2">
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
            />
            <button type="submit" className="px-4 py-2.5 rounded-xl bg-[#6366F1] text-white text-sm font-bold">
              Save
            </button>
          </div>
        </form>
      )}

      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-4">
        <h2 className="font-bold">Display, Language &amp; Privacy</h2>
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium">Preferred Language</span>
          <select
            value={prefs.language}
            onChange={(e) => updatePrefs({ language: e.target.value as LanguageCode })}
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
          >
            <option value="en">English</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="kn">Kannada (ಕನ್ನಡ)</option>
          </select>
        </div>

        {[
          ['senior_mode', 'Senior Citizen Accessibility Mode (Large Text & Simplified Nav)'],
          ['dark_mode', 'Dark Mode'],
          ['high_contrast', 'High Contrast Borders & Text'],
          ['voice_enabled', 'Enable Voice Narration Helper'],
          ['external_ai_consent', 'Allow External AI / Reputation APIs When Configured'],
        ].map(([key, label]) => (
          <label key={key} className="flex items-center justify-between gap-4 text-sm cursor-pointer">
            <span>{label}</span>
            <input
              type="checkbox"
              checked={Boolean((prefs as any)[key])}
              onChange={(e) => updatePrefs({ [key]: e.target.checked })}
              className="w-4 h-4 accent-[#6366F1]"
            />
          </label>
        ))}
      </div>
    </div>
  );
};
