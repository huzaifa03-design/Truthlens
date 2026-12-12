import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { History, Trash2 } from 'lucide-react';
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
      <div className="max-w-lg mx-auto safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-8 text-center space-y-3 border border-purple-100 dark:border-slate-800">
        <History className="w-10 h-10 text-[#5636B8] mx-auto" />
        <h1 className="text-xl font-extrabold">Sign In to View Detection History</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Guest scans are not stored to a personal profile. Sign in to track and manage your past scan results.
        </p>
        <Link to="/auth" className="inline-block px-5 py-2.5 rounded-xl bg-[#5636B8] text-white text-sm font-bold">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-extrabold flex items-center gap-2">
          <History className="w-6 h-6 text-[#5636B8]" />
          Detection History
        </h1>
        <select
          value={modality}
          onChange={(e) => setModality(e.target.value)}
          className="px-4 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
        >
          <option value="all">All Modalities</option>
          <option value="url">URL</option>
          <option value="text">Text</option>
          <option value="image">Image</option>
          <option value="video">Video</option>
          <option value="qr">QR Code</option>
        </select>
      </div>

      {records.length === 0 ? (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl p-8 text-center text-sm text-slate-500">
          No detection history found for this filter.
        </div>
      ) : (
        <div className="space-y-3">
          {records.map((r) => (
            <div
              key={r.id}
              className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-5 flex flex-wrap items-center justify-between gap-4"
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-[11px] uppercase font-bold px-2.5 py-0.5 rounded-full bg-purple-100 text-[#5636B8]">
                    {r.modality}
                  </span>
                  <span
                    className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                      r.risk_level === 'High Risk'
                        ? 'bg-red-100 text-red-700'
                        : r.risk_level === 'Suspicious'
                        ? 'bg-amber-100 text-amber-700'
                        : r.risk_level === 'Low Risk'
                        ? 'bg-green-100 text-green-700'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {r.risk_level}
                  </span>
                  <span className="text-xs font-semibold text-slate-500">{r.fraud_category}</span>
                </div>
                <p className="text-sm font-bold truncate">{r.input_summary}</p>
                <p className="text-xs text-slate-500 line-clamp-2">{r.explanation}</p>
              </div>
              {r.id && (
                <button
                  type="button"
                  onClick={() => handleDelete(r.id!)}
                  className="p-2 rounded-xl text-red-600 hover:bg-red-50"
                  title="Delete Record"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
