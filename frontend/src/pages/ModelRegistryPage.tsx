import React, { useEffect, useState } from 'react';
import { CheckCircle2, Cpu, Database, FileWarning, RefreshCw } from 'lucide-react';
import api from '../services/api';
import type { ModelStatusEntry } from '../types';

const STATUS_BADGE: Record<string, string> = {
  Ready: 'bg-green-500/15 text-green-500 border border-green-500/30',
  'Rule-based fallback': 'bg-amber-500/15 text-amber-500 border border-amber-500/30',
  'Checkpoint missing': 'bg-slate-500/15 text-slate-400 border border-slate-500/30',
  'Dataset unavailable': 'bg-slate-500/15 text-slate-400 border border-slate-500/30',
  'Training required': 'bg-amber-500/15 text-amber-500 border border-amber-500/30',
};

export const ModelRegistryPage: React.FC = () => {
  const [models, setModels] = useState<ModelStatusEntry[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchRegistry = async () => {
    setLoading(true);
    setError('');
    try {
      const [statusRes, metricsRes] = await Promise.all([
        api.get<{ models: ModelStatusEntry[] }>('/models/status'),
        api.get<{ reports: any[] }>('/models/metrics'),
      ]);
      setModels(statusRes.data.models || []);
      setReports(metricsRes.data.reports || []);
    } catch {
      setError('Unable to load ML model registry from backend.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRegistry();
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] text-xs font-bold mb-2">
            <Cpu className="w-3.5 h-3.5" />
            AI Transparency & Evaluation Registry
          </div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">
            Model Availability & Genuine Metrics
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Real-time checkpoint availability and held-out test metrics from TruthLens ML pipelines. Unavailable checkpoints explicitly return Inconclusive or labelled fallback instead of fabricated scores.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchRegistry}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold hover:border-[#6366F1]"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Registry
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-500">
          {error}
        </div>
      )}

      {/* Registered Models */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {models.map((m) => {
          const badge = STATUS_BADGE[m.inference_availability] || STATUS_BADGE['Checkpoint missing'];
          const metrics = m.metrics && Object.keys(m.metrics).length ? m.metrics : null;
          return (
            <div
              key={m.id}
              className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80 space-y-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#6366F1] dark:text-[#06B6D4]">
                    {m.modality} Pipeline • v{m.model_version}
                  </span>
                  <h2 className="text-lg font-bold text-slate-900 dark:text-white">{m.model_name}</h2>
                </div>
                <span className={`px-2.5 py-1 rounded-lg text-xs font-bold ${badge}`}>
                  {m.inference_availability}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-[#080D19] p-3 rounded-xl border border-slate-200 dark:border-slate-800">
                <div>
                  <span className="text-slate-400 block">Dataset</span>
                  <strong className="break-words">{m.dataset_used}</strong>
                </div>
                <div>
                  <span className="text-slate-400 block">Checkpoint</span>
                  <strong>{m.checkpoint_availability}</strong>
                </div>
                <div>
                  <span className="text-slate-400 block">Training Status</span>
                  <strong>{m.training_status}</strong>
                </div>
                <div>
                  <span className="text-slate-400 block">Languages</span>
                  <strong>{m.supported_languages?.join(', ') || 'en'}</strong>
                </div>
              </div>

              {metrics ? (
                <div className="grid grid-cols-3 sm:grid-cols-5 gap-2 pt-1">
                  {metrics.accuracy != null && (
                    <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 text-center">
                      <span className="text-[10px] uppercase text-slate-400 block">Accuracy</span>
                      <span className="text-xs font-extrabold">{(metrics.accuracy * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  {metrics.precision != null && (
                    <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 text-center">
                      <span className="text-[10px] uppercase text-slate-400 block">Precision</span>
                      <span className="text-xs font-extrabold">{(metrics.precision * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  {metrics.recall != null && (
                    <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 text-center">
                      <span className="text-[10px] uppercase text-slate-400 block">Recall</span>
                      <span className="text-xs font-extrabold">{(metrics.recall * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  {metrics.f1_score != null && (
                    <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 text-center">
                      <span className="text-[10px] uppercase text-slate-400 block">F1 Score</span>
                      <span className="text-xs font-extrabold">{(metrics.f1_score * 100).toFixed(1)}%</span>
                    </div>
                  )}
                  {metrics.inference_time_ms != null && (
                    <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 text-center">
                      <span className="text-[10px] uppercase text-slate-400 block">Latency</span>
                      <span className="text-xs font-extrabold">{metrics.inference_time_ms} ms</span>
                    </div>
                  )}
                </div>
              ) : (
                <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 pt-1">
                  <FileWarning className="w-4 h-4 text-amber-500 shrink-0" />
                  <span>{m.evaluation_status} — no fabricated accuracy values displayed.</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Detailed Evaluation Reports */}
      <div className="bg-white dark:bg-[#172033] rounded-2xl p-6 border border-slate-200 dark:border-slate-700/80 space-y-4">
        <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Database className="w-5 h-5 text-[#06B6D4]" />
          Saved Held-Out Evaluation Reports (`backend/ml/evaluation/*.json`)
        </h2>

        {reports.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-400">
            No evaluation JSON reports found yet. Run the training scripts in `backend/ml/training/` to generate verified metrics.
          </p>
        ) : (
          <div className="space-y-4">
            {reports.map((rep, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    <span className="font-bold text-sm text-slate-900 dark:text-white">
                      {rep.model_name || rep.file}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500">
                    Dataset: {rep.dataset || 'Held-out split'} • Selected: {rep.selected_model || rep.status || 'Trained'}
                  </span>
                </div>

                {rep.model_comparison && (Array.isArray(rep.model_comparison) ? rep.model_comparison.length > 0 : Object.keys(rep.model_comparison).length > 0) && (
                  <div className="overflow-x-auto pt-2">
                    <table className="w-full text-xs text-left">
                      <thead>
                        <tr className="text-slate-400 border-b border-slate-200 dark:border-slate-800">
                          <th className="py-1.5 pr-4">Candidate</th>
                          <th className="py-1.5 pr-4">Accuracy</th>
                          <th className="py-1.5 pr-4">Precision</th>
                          <th className="py-1.5 pr-4">Recall</th>
                          <th className="py-1.5 pr-4">F1</th>
                          <th className="py-1.5 pr-4">ROC-AUC</th>
                          <th className="py-1.5 pr-4">FPR / FNR</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                        {(Array.isArray(rep.model_comparison)
                          ? rep.model_comparison
                          : Object.entries(rep.model_comparison).map(([candidate, vals]: [string, any]) => ({
                              candidate,
                              ...vals,
                            }))
                        ).map((row: any, rIdx: number) => (
                          <tr key={rIdx}>
                            <td className="py-1.5 pr-4 font-bold">{row.candidate}</td>
                            <td className="py-1.5 pr-4">{(row.accuracy * 100).toFixed(2)}%</td>
                            <td className="py-1.5 pr-4">{(row.precision * 100).toFixed(2)}%</td>
                            <td className="py-1.5 pr-4">{(row.recall * 100).toFixed(2)}%</td>
                            <td className="py-1.5 pr-4">{(row.f1_score * 100).toFixed(2)}%</td>
                            <td className="py-1.5 pr-4">
                              {row.roc_auc != null ? row.roc_auc.toFixed(3) : 'N/A'}
                            </td>
                            <td className="py-1.5 pr-4">
                              {row.false_positive_rate != null
                                ? `${(row.false_positive_rate * 100).toFixed(1)}% / ${(row.false_negative_rate * 100).toFixed(1)}%`
                                : 'N/A'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
