import React, { useEffect, useState } from 'react';
import { Bell, Bookmark, Lightbulb, Share2 } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { SafetyTip } from '../types';

export const DailyTipsPage: React.FC = () => {
  const { user, prefs, updatePrefs } = useApp();
  const [tips, setTips] = useState<SafetyTip[]>([]);
  const [dailyTip, setDailyTip] = useState<SafetyTip | null>(null);
  const [category, setCategory] = useState('all');
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);

  const loadTips = () => {
    api.get<SafetyTip>('/tips/daily').then((r) => setDailyTip(r.data)).catch(() => {});
    api
      .get<SafetyTip[]>('/tips', { params: { category, bookmarked_only: bookmarkedOnly } })
      .then((r) => setTips(r.data))
      .catch(() => {});
  };

  useEffect(() => {
    loadTips();
  }, [category, bookmarkedOnly, user]);

  const toggleBookmark = async (tipId: number) => {
    if (!user) {
      alert('Please sign in to bookmark safety tips.');
      return;
    }
    await api.post(`/tips/${tipId}/bookmark`).catch(() => {});
    loadTips();
  };

  const shareTip = async (tip: SafetyTip) => {
    const shareText = `SafeNet Cyber Safety Tip — ${tip.title}: ${tip.content} (${tip.action_step})`;
    if (navigator.share) {
      await navigator.share({ title: tip.title, text: shareText }).catch(() => {});
    } else if (navigator.clipboard) {
      await navigator.clipboard.writeText(shareText);
      alert('Safety tip copied to clipboard!');
    }
  };

  const enableBrowserNotifications = async () => {
    if (!('Notification' in window)) {
      alert('Browser notifications are not supported on this device.');
      return;
    }
    const perm = await Notification.requestPermission();
    if (perm === 'granted') {
      await updatePrefs({ notifications_enabled: true });
      if (dailyTip) {
        new Notification(`SafeNet Daily Tip: ${dailyTip.title}`, { body: dailyTip.content });
      }
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
            <Lightbulb className="w-7 h-7 text-amber-500" />
            Daily Cybersecurity Safety Tips
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            50+ practical habits to stay alert against digital payment, phishing, OTP, and impersonation scams.
          </p>
        </div>

        <button
          type="button"
          onClick={enableBrowserNotifications}
          className="px-4 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-xs font-semibold inline-flex items-center gap-1.5"
        >
          <Bell className="w-4 h-4 text-[#5636B8]" />
          {prefs.notifications_enabled ? 'Daily Notifications Enabled' : 'Enable Tip Notifications'}
        </button>
      </div>

      {/* Featured Daily Tip */}
      {dailyTip && (
        <div className="safenet-card bg-[#5636B8] text-white rounded-2xl p-6 shadow-card space-y-2">
          <span className="text-xs uppercase font-bold tracking-wider text-purple-200">
            Today&apos;s Featured Tip · {dailyTip.category}
          </span>
          <h2 className="text-xl font-extrabold">{dailyTip.title}</h2>
          <p className="text-sm text-purple-100">{dailyTip.content}</p>
          <p className="text-xs font-semibold bg-white/15 inline-block px-3 py-1.5 rounded-xl mt-2">
            Action Step: {dailyTip.action_step}
          </p>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
        >
          {[
            'all',
            'OTP & Banking',
            'UPI & Payments',
            'Phishing & Links',
            'Impersonation & Digital Arrest',
            'Device & App Safety',
            'Passwords & 2FA',
            'Job & Investment',
            'Social Media & Privacy',
            'Senior & Family Safety',
          ].map((c) => (
            <option key={c} value={c}>
              {c === 'all' ? 'All Categories' : c}
            </option>
          ))}
        </select>

        {user && (
          <label className="flex items-center gap-2 text-sm font-medium">
            <input
              type="checkbox"
              checked={bookmarkedOnly}
              onChange={(e) => setBookmarkedOnly(e.target.checked)}
            />
            Bookmarked Only
          </label>
        )}
      </div>

      {/* Tips Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {tips.map((tip) => (
          <div
            key={tip.id}
            className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-5 flex flex-col justify-between space-y-3"
          >
            <div>
              <span className="text-[11px] font-bold text-[#5636B8] dark:text-purple-300 uppercase">
                #{tip.day_order} · {tip.category}
              </span>
              <h3 className="font-bold text-slate-900 dark:text-white mt-1">{tip.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5 leading-relaxed">{tip.content}</p>
              <p className="text-xs font-semibold text-green-700 dark:text-green-400 mt-2">
                ✓ {tip.action_step}
              </p>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2 border-t border-purple-50 dark:border-slate-800">
              <button
                type="button"
                onClick={() => toggleBookmark(tip.id)}
                className={`p-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1 ${
                  tip.is_bookmarked
                    ? 'bg-[#5636B8] text-white'
                    : 'bg-purple-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                }`}
              >
                <Bookmark className="w-3.5 h-3.5" />
                {tip.is_bookmarked ? 'Saved' : 'Save'}
              </button>
              <button
                type="button"
                onClick={() => shareTip(tip)}
                className="p-2 rounded-xl bg-purple-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-semibold inline-flex items-center gap-1"
              >
                <Share2 className="w-3.5 h-3.5" />
                Share
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
