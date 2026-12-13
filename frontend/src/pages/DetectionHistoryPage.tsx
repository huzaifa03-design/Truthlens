import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, History, Trash2 } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { DetectionResult } from '../types';

export const DetectionHistoryPage: React.FC = () => {
  const { user } = useApp();
  const [records, setRecords] = useState<DetectionResult[]>([]);
  const [modality, setModality] = useState('all');

  const loadHistory = () => {
    if (!user) return;
    api
      .get<DetectionResult[]>('/detect/history', { params: { modality } })
      .then((r) => setRecords(r.data))
      .catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, [user, modality]);

  const handleDelete = async (id: number) => {
    await api.delete(`/detect/history/${id}`).catch(() => {});
    loadHistory();
  };

  if (!user) {
    return (
      <div className="max-w-lg mx-auto truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-8 text-center space-y-3 border border-slate-200 dark:border-slate-700/80">
        <History className="w-10 h-10 text-[#6366F1] mx-auto" />
        <h1 className="text-xl font-extrabold">Sign In to View Analysis History</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Guest scans are not stored to a personal profile. Sign in to inspect past dual-risk assessments and download PDF reports.
        </p>
        <Link to="/auth" className="inline-block px-5 py-2.5 rounded-xl bg-[#6366F1] text-white text-sm font-bold">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-extrabold flex items-center gap-2">
          <History className="w-6 h-6 text-[#6366F1]" />
          Analysis History
        </h1>
        <select
          value={modality}
          onChange={(e) => setModality(e.target.value)}
          className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-[#172033] text-sm"
        >
          <option value="all">All Modalities</option>
          <option value="url">URL</option>
          <option value="text">Text</option>
          <option value="image">Image</option>
          <option value="video">Video</option>
          <option value="audio">Audio</option>
          <option value="qr">QR Code</option>
        </select>
      </div>

      {records.length === 0 ? (
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl p-8 text-center text-sm text-slate-500">
          No detection history found for this filter.
        </div>
      ) : (
        <div className="space-y-3">
          {records.map((r) => (
            <div
              key={r.id}
              className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-5 flex flex-wrap items-center justify-between gap-4"
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  {r.analysis_uid && (
                    <span className="text-[11px] font-mono font-bold text-[#06B6D4]">{r.analysis_uid}</span>
                  )}
                  <span className="text-[11px] uppercase font-bold px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-[#6366F1] dark:text-[#06B6D4]">
                    {r.modality}
                  </span>
                  <span
                    className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                      (r.fraud_risk_level || r.risk_level) === 'High Risk'
                        ? 'bg-red-500/15 text-red-500'
                        : (r.fraud_risk_level || r.risk_level) === 'Suspicious'
                        ? 'bg-amber-500/15 text-amber-500'
                        : (r.fraud_risk_level || r.risk_level) === 'Low Risk'
                        ? 'bg-green-500/15 text-green-500'
                        : 'bg-slate-500/15 text-slate-400'
                    }`}
                  >
                    Fraud: {r.fraud_risk_level || r.risk_level}
                  </span>
                  {r.manipulation_risk_level && r.manipulation_risk_level !== 'Not Applicable' && (
                    <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-slate-500/15 text-slate-300">
                      Manipulation: {r.manipulation_risk_level}
                    </span>
                  )}
                  <span className="text-xs font-semibold text-slate-500">{r.fraud_category}</span>
                </div>
                <p className="text-sm font-bold truncate">{r.input_summary}</p>
                <p className="text-xs text-slate-500 line-clamp-2">{r.explanation}</p>
              </div>
              <div className="flex items-center gap-2">
                {r.id && (
                  <a
                    href={`${api.defaults.baseURL}/analysis/${r.id}/report`}
                    target="_blank"
                    rel="noreferrer"
                    className="p-2 rounded-xl text-[#06B6D4] hover:bg-slate-800/40"
                    title="Download PDF Report"
                  >
                    <Download className="w-4 h-4" />
                  </a>
                )}
                {r.id && (
                  <button
                    type="button"
                    onClick={() => handleDelete(r.id!)}
                    className="p-2 rounded-xl text-red-500 hover:bg-red-500/10"
                    title="Delete Record"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
