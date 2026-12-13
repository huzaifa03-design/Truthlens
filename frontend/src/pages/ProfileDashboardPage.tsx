import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, CheckCircle2, Flag, History, Shield, Trash2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import api from '../services/api';
import { useApp } from '../context/AppContext';

export const ProfileDashboardPage: React.FC = () => {
  const { user, logout } = useApp();
  const [dashboard, setDashboard] = useState<any>(null);
  const [fbSubject, setFbSubject] = useState('');
  const [fbMessage, setFbMessage] = useState('');
  const [fbSent, setFbSent] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    api.get('/dashboard').then((r) => setDashboard(r.data)).catch(() => {});
  }, [user]);

  const handleFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/feedback', {
      category: 'general',
      subject: fbSubject,
      message: fbMessage,
    });
    setFbSubject('');
    setFbMessage('');
    setFbSent('Feedback submitted! Thank you.');
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm('Are you sure you want to permanently delete your TruthLens account and personal history?')) {
      return;
    }
    await api.delete('/auth/account');
    logout();
    navigate('/');
  };

  if (!user) {
    return (
      <div className="max-w-lg mx-auto truthlens-card bg-white dark:bg-[#172033] rounded-3xl shadow-card border border-slate-200 dark:border-slate-700/80 p-8 text-center space-y-4">
        <Shield className="w-12 h-12 text-[#6366F1] mx-auto" />
        <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">Guest Mode Active</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Sign in or register to view your saved detection history, download verified PDF reports, and manage community scam reports.
        </p>
        <Link to="/auth" className="inline-block px-6 py-3 rounded-xl bg-[#6366F1] hover:bg-[#4F46E5] text-white font-bold text-sm">
          Sign In / Register
        </Link>
      </div>
    );
  }

  const stats = dashboard?.actual_stats || {};
  const chartData =
    Array.isArray(stats.by_modality) && stats.by_modality.length > 0
      ? stats.by_modality.map((m: any) => ({ label: String(m.modality).toUpperCase(), count: m.count }))
      : [
          { label: 'Total Analyses', count: stats.total_analyses ?? 0 },
          { label: 'High Risk', count: stats.high_risk_detected ?? 0 },
          { label: 'Reports', count: stats.community_reports ?? 0 },
        ];

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
            {user.full_name}&apos;s TruthLens Profile
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {user.email} · Role: {user.role.toUpperCase()}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/history" className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold inline-flex items-center gap-1.5">
            <History className="w-4 h-4 text-[#06B6D4]" /> Analysis History
          </Link>
          <Link to="/report-scam" className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold inline-flex items-center gap-1.5">
            <Flag className="w-4 h-4 text-amber-500" /> Report Scam
          </Link>
          {user.role === 'admin' && (
            <Link to="/admin" className="px-4 py-2 rounded-xl bg-[#6366F1] text-white text-xs font-bold">
              Open Admin Dashboard
            </Link>
          )}
        </div>
      </div>

      {/* Analysis Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2 text-slate-900 dark:text-white">
            <Activity className="w-5 h-5 text-[#6366F1]" />
            Personal Scan Summary
          </h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400 block">Total Analyses</span>
              <strong className="text-xl text-slate-900 dark:text-white">{stats.total_analyses ?? 0}</strong>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400 block">High Risk Flags</span>
              <strong className="text-xl text-red-500">{stats.high_risk_detected ?? 0}</strong>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400 block">Scam Reports Filed</span>
              <strong className="text-xl text-[#06B6D4]">{stats.community_reports ?? 0}</strong>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400 block">Language / Mode</span>
              <strong className="text-sm uppercase text-slate-900 dark:text-white">
                {user.preferences?.language || 'en'}
              </strong>
            </div>
          </div>
        </div>

        <div className="lg:col-span-7 truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">Detection Breakdown</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Feedback & Account Deletion */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <form onSubmit={handleFeedback} className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
          <h3 className="font-bold flex items-center gap-2 text-slate-900 dark:text-white">
            <CheckCircle2 className="w-5 h-5 text-[#6366F1]" />
            Send Feedback to TruthLens Team
          </h3>
          {fbSent && <p className="text-xs font-bold text-green-500">{fbSent}</p>}
          <input
            type="text"
            required
            value={fbSubject}
            onChange={(e) => setFbSubject(e.target.value)}
            placeholder="Subject"
            className="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
          />
          <textarea
            rows={3}
            required
            value={fbMessage}
            onChange={(e) => setFbMessage(e.target.value)}
            placeholder="Share false positive feedback, bug reports, or feature requests..."
            className="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-[#6366F1] hover:bg-[#4F46E5] text-white text-xs font-bold">
            Submit Feedback
          </button>
        </form>

        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-red-200 dark:border-red-900 p-6 flex flex-col justify-between space-y-4">
          <div>
            <h3 className="font-bold text-red-600 dark:text-red-400 flex items-center gap-2">
              <Trash2 className="w-5 h-5" />
              Account Privacy &amp; Deletion
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5">
              Deleting your account permanently removes your profile, personal detection history, and AI assistant conversations from TruthLens.
            </p>
          </div>
          <button
            type="button"
            onClick={handleDeleteAccount}
            className="self-start px-4 py-2.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold"
          >
            Delete My Account
          </button>
        </div>
      </div>
    </div>
  );
};
