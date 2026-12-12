import React, { useEffect, useState } from 'react';
import { BarChart3, Shield, Trash2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import api from '../services/api';
import { useApp } from '../context/AppContext';

export const AdminDashboardPage: React.FC = () => {
  const { user } = useApp();
  const [stats, setStats] = useState<any>(null);
  const [evals, setEvals] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [newAlertTitle, setNewAlertTitle] = useState('');
  const [newAlertSummary, setNewAlertSummary] = useState('');

  const loadAdmin = () => {
    if (user?.role !== 'admin') return;
    api.get('/admin/stats').then((r) => setStats(r.data)).catch(() => {});
    api.get('/admin/evaluations').then((r) => setEvals(r.data.reports || [])).catch(() => {});
    api.get('/admin/feedback').then((r) => setFeedback(r.data)).catch(() => {});
    api.get('/alerts').then((r) => setAlerts(r.data)).catch(() => {});
  };

  useEffect(() => {
    loadAdmin();
  }, [user]);

  if (!user || user.role !== 'admin') {
    return (
      <div className="max-w-lg mx-auto safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-8 text-center border border-red-200">
        <Shield className="w-10 h-10 text-red-600 mx-auto mb-2" />
        <h1 className="text-xl font-bold">Administrator Access Required</h1>
        <p className="text-sm text-slate-500 mt-1">Sign in with an administrator account to access SafeNet analytics and content management.</p>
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
      safety_action: 'Verify via official portals and report fraud on 1930.',
      source_name: 'SafeNet Admin Advisory',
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

  const resolveFeedback = async (id: number) => {
    await api.put(`/admin/feedback/${id}`, { status: 'resolved' });
    loadAdmin();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl sm:text-3xl font-extrabold flex items-center gap-2.5">
        <BarChart3 className="w-7 h-7 text-[#5636B8]" />
        Admin Analytics & Content Management
      </h1>

      {/* Anonymized Aggregate Stats */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
          {[
            ['Total Scans', stats.total_scans],
            ['Registered Users', stats.total_users],
            ['Tutorials', stats.total_tutorials],
            ['Quiz Questions', stats.total_quiz_questions],
            ['Safety Tips', stats.total_tips],
          ].map(([label, val]) => (
            <div key={String(label)} className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-4 shadow-card border border-purple-100 dark:border-slate-800">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="text-2xl font-extrabold text-[#5636B8] dark:text-white mt-1">{val}</p>
            </div>
          ))}
        </div>
      )}

      {/* Charts */}
      {stats?.by_modality?.length > 0 && (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-6 shadow-card border border-purple-100 dark:border-slate-800">
          <h2 className="font-bold mb-4">Anonymized Detections by Modality</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.by_modality}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="modality" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#5636B8" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Genuine ML Evaluation Reports */}
      <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-6 shadow-card border border-purple-100 dark:border-slate-800 space-y-4">
        <h2 className="font-bold text-lg">ML Model Evaluation Reports (Actual Saved Metrics)</h2>
        {evals.length === 0 ? (
          <p className="text-sm text-slate-500">
            No evaluation JSON files found yet. Run the Python training scripts in <code>backend/ml/training/</code> to generate genuine evaluation metrics.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {evals.map((ev) => (
              <div key={ev.filename} className="p-4 rounded-xl bg-[#F8F7FF] dark:bg-slate-800 space-y-2 text-xs">
                <p className="font-bold text-sm text-[#5636B8] dark:text-purple-300">{ev.model_name}</p>
                <p className="text-slate-500">Dataset: {ev.dataset_source}</p>
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <div>Accuracy: <strong>{(ev.accuracy * 100).toFixed(2)}%</strong></div>
                  <div>Precision: <strong>{(ev.precision * 100).toFixed(2)}%</strong></div>
                  <div>Recall: <strong>{(ev.recall * 100).toFixed(2)}%</strong></div>
                  <div>F1-Score: <strong>{(ev.f1_score * 100).toFixed(2)}%</strong></div>
                  <div>Avg Inference: <strong>{ev.avg_inference_time_ms} ms</strong></div>
                  <div>Test Samples: <strong>{ev.test_samples}</strong></div>
                </div>
                <p className="font-mono text-[11px]">Confusion Matrix: {JSON.stringify(ev.confusion_matrix)}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Manage Scam Awareness Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-6 shadow-card border border-purple-100 dark:border-slate-800 space-y-4">
          <h2 className="font-bold">Manage Scam Awareness Alerts</h2>
          <form onSubmit={addAlert} className="space-y-2">
            <input
              type="text"
              required
              value={newAlertTitle}
              onChange={(e) => setNewAlertTitle(e.target.value)}
              placeholder="Alert Title"
              className="w-full px-3 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
            />
            <textarea
              rows={2}
              required
              value={newAlertSummary}
              onChange={(e) => setNewAlertSummary(e.target.value)}
              placeholder="Alert Summary"
              className="w-full px-3 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-xl bg-[#5636B8] text-white text-xs font-bold">
              Publish Alert
            </button>
          </form>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {alerts.map((a) => (
              <div key={a.id} className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800 flex justify-between items-center text-xs gap-2">
                <span className="font-semibold truncate">{a.title}</span>
                <button type="button" onClick={() => deleteAlert(a.id)} className="text-red-600 p-1">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Review User Feedback */}
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-6 shadow-card border border-purple-100 dark:border-slate-800 space-y-3">
          <h2 className="font-bold">User Feedback Queue ({feedback.length})</h2>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {feedback.length === 0 ? (
              <p className="text-xs text-slate-500">No feedback items yet.</p>
            ) : (
              feedback.map((f) => (
                <div key={f.id} className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800 text-xs space-y-1">
                  <div className="flex justify-between">
                    <strong>{f.subject}</strong>
                    <span className="uppercase font-bold text-[#5636B8]">{f.status}</span>
                  </div>
                  <p className="text-slate-600 dark:text-slate-300">{f.message}</p>
                  {f.status !== 'resolved' && (
                    <button
                      type="button"
                      onClick={() => resolveFeedback(f.id)}
                      className="text-green-600 font-bold hover:underline"
                    >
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
