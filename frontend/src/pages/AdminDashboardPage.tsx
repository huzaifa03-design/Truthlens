import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BarChart3, CheckCircle2, Flag, Shield, Trash2, XCircle } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import api from '../services/api';
import { useApp } from '../context/AppContext';

export const AdminDashboardPage: React.FC = () => {
  const { user } = useApp();
  const [stats, setStats] = useState<any>(null);
  const [evals, setEvals] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [newAlertTitle, setNewAlertTitle] = useState('');
  const [newAlertSummary, setNewAlertSummary] = useState('');

  const loadAdmin = () => {
    if (user?.role !== 'admin') return;
    api.get('/admin/stats').then((r) => setStats(r.data)).catch(() => {});
    api.get('/admin/evaluations').then((r) => setEvals(r.data.reports || [])).catch(() => {});
    api.get('/admin/reports').then((r) => setReports(r.data || [])).catch(() => {});
    api.get('/admin/feedback').then((r) => setFeedback(r.data)).catch(() => {});
    api.get('/alerts').then((r) => setAlerts(r.data)).catch(() => {});
  };

  useEffect(() => {
    loadAdmin();
  }, [user]);

  if (!user || user.role !== 'admin') {
    return (
      <div className="max-w-lg mx-auto truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-8 text-center border border-red-300 dark:border-red-900">
        <Shield className="w-10 h-10 text-red-500 mx-auto mb-2" />
        <h1 className="text-xl font-bold">Administrator Access Required</h1>
        <p className="text-sm text-slate-500 mt-1">
          Sign in with an administrator account to access TruthLens threat analytics, report moderation, and alert management.
        </p>
      </div>
    );
  }

  const addAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/admin/alerts', {
      title: newAlertTitle,
      category: 'Public Advisory',
      severity: 'High',
      summary: newAlertSummary,
      safety_action: 'Verify via official portals and report financial fraud on 1930.',
      source_name: 'TruthLens Threat Desk',
      source_url: 'https://cybercrime.gov.in/',
      published_date: new Date().toISOString().slice(0, 10),
    });
    setNewAlertTitle('');
    setNewAlertSummary('');
    loadAdmin();
  };

  const deleteAlert = async (id: number) => {
    await api.delete(`/admin/alerts/${id}`);
    loadAdmin();
  };

  const moderateReport = async (id: number, moderation_status: string) => {
    await api.put(`/admin/reports/${id}/moderate`, { moderation_status });
    loadAdmin();
  };

  const resolveFeedback = async (id: number) => {
    await api.put(`/admin/feedback/${id}`, { status: 'resolved' });
    loadAdmin();
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl sm:text-3xl font-extrabold flex items-center gap-2.5 text-slate-900 dark:text-white">
          <BarChart3 className="w-7 h-7 text-[#6366F1]" />
          TruthLens Admin Analytics & Moderation
        </h1>
        <Link to="/models" className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold">
          Open ML Model Registry
        </Link>
      </div>

      {/* Anonymized Aggregate Stats */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            ['Total Scans', stats.total_scans ?? 0],
            ['Registered Users', stats.total_users ?? 0],
            ['Scam Reports', stats.total_reports ?? reports.length],
            ['Active Alerts', alerts.length],
          ].map(([label, val]) => (
            <div key={String(label)} className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-4 shadow-card border border-slate-200 dark:border-slate-700/80">
              <p className="text-xs text-slate-500 dark:text-slate-400">{label}</p>
              <p className="text-2xl font-extrabold text-[#6366F1] dark:text-white mt-1">{val}</p>
            </div>
          ))}
        </div>
      )}

      {/* Charts */}
      {stats?.by_modality?.length > 0 && (
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-6 shadow-card border border-slate-200 dark:border-slate-700/80">
          <h2 className="font-bold mb-4">Anonymized Detections by Modality</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.by_modality}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="modality" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Community Scam Report Moderation Queue */}
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-6 shadow-card border border-slate-200 dark:border-slate-700/80 space-y-4">
        <h2 className="font-bold text-lg flex items-center gap-2">
          <Flag className="w-5 h-5 text-amber-500" />
          Community Scam Report Moderation Queue ({reports.length})
        </h2>
        <div className="space-y-2.5 max-h-72 overflow-y-auto">
          {reports.map((rep) => (
            <div key={rep.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="space-y-1 max-w-2xl">
                <div className="flex items-center gap-2">
                  <span className="font-mono font-bold text-[#06B6D4]">{rep.report_uid}</span>
                  <span className="uppercase font-semibold">{rep.modality}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 font-bold">{rep.scam_category}</span>
                  <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-[#6366F1] font-bold">{rep.moderation_status}</span>
                </div>
                <p className="text-slate-600 dark:text-slate-300">{rep.masked_summary}</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => moderateReport(rep.id, 'verified')}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-green-600 text-white font-bold"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Verify
                </button>
                <button
                  type="button"
                  onClick={() => moderateReport(rep.id, 'rejected')}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-red-600 text-white font-bold"
                >
                  <XCircle className="w-3.5 h-3.5" /> Reject
                </button>
              </div>
            </div>
          ))}
          {reports.length === 0 && <p className="text-xs text-slate-500">No submitted reports in queue.</p>}
        </div>
      </div>

      {/* Genuine ML Evaluation Reports */}
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-6 shadow-card border border-slate-200 dark:border-slate-700/80 space-y-4">
        <h2 className="font-bold text-lg">ML Model Evaluation Reports (Actual Saved Metrics)</h2>
        {evals.length === 0 ? (
          <p className="text-sm text-slate-500">
            No evaluation JSON files found yet. Run the Python training scripts in <code>backend/ml/training/</code> to generate genuine evaluation metrics.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {evals.map((ev) => (
              <div key={ev.filename} className="p-4 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
                <p className="font-bold text-sm text-[#6366F1] dark:text-[#06B6D4]">{ev.model_name}</p>
                <p className="text-slate-500">Dataset: {ev.dataset_source || ev.dataset}</p>
                {ev.accuracy != null && (
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <div>Accuracy: <strong>{(ev.accuracy * 100).toFixed(2)}%</strong></div>
                    <div>Precision: <strong>{(ev.precision * 100).toFixed(2)}%</strong></div>
                    <div>Recall: <strong>{(ev.recall * 100).toFixed(2)}%</strong></div>
                    <div>F1-Score: <strong>{(ev.f1_score * 100).toFixed(2)}%</strong></div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Alerts & Feedback */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-6 shadow-card border border-slate-200 dark:border-slate-700/80 space-y-4">
          <h2 className="font-bold">Manage Scam Awareness Alerts</h2>
          <form onSubmit={addAlert} className="space-y-2">
            <input
              type="text"
              required
              value={newAlertTitle}
              onChange={(e) => setNewAlertTitle(e.target.value)}
              placeholder="Alert Title"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
            />
            <textarea
              rows={2}
              required
              value={newAlertSummary}
              onChange={(e) => setNewAlertSummary(e.target.value)}
              placeholder="Alert Summary"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-xl bg-[#6366F1] text-white text-xs font-bold">
              Publish Alert
            </button>
          </form>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {alerts.map((a) => (
              <div key={a.id} className="p-3 rounded-xl bg-slate-50 dark:bg-[#080D19] flex justify-between items-center text-xs gap-2">
                <span className="font-semibold truncate">{a.title}</span>
                <button type="button" onClick={() => deleteAlert(a.id)} className="text-red-500 p-1">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-6 shadow-card border border-slate-200 dark:border-slate-700/80 space-y-3">
          <h2 className="font-bold">User Feedback Queue ({feedback.length})</h2>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {feedback.length === 0 ? (
              <p className="text-xs text-slate-500">No feedback items yet.</p>
            ) : (
              feedback.map((f) => (
                <div key={f.id} className="p-3 rounded-xl bg-slate-50 dark:bg-[#080D19] text-xs space-y-1">
                  <div className="flex justify-between">
                    <strong>{f.subject}</strong>
                    <span className="uppercase font-bold text-[#6366F1]">{f.status}</span>
                  </div>
                  <p className="text-slate-600 dark:text-slate-300">{f.message}</p>
                  {f.status !== 'resolved' && (
                    <button type="button" onClick={() => resolveFeedback(f.id)} className="text-green-500 font-bold hover:underline">
                      Mark Resolved
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
