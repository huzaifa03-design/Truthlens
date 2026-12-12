import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  MessageSquare,
  PhoneCall,
  Scale,
  ShieldCheck,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import type { DetectionResult } from '../types';

const RISK_STYLES: Record<string, { badge: string; border: string; icon: React.ReactNode }> = {
  'Low Risk': {
    badge: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-300',
    border: 'border-green-200 dark:border-green-800',
    icon: <CheckCircle2 className="w-6 h-6 text-green-600" />,
  },
  Suspicious: {
    badge: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
    border: 'border-amber-200 dark:border-amber-800',
    icon: <AlertTriangle className="w-6 h-6 text-amber-600" />,
  },
  'High Risk': {
    badge: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300',
    border: 'border-red-200 dark:border-red-800',
    icon: <AlertOctagon className="w-6 h-6 text-red-600" />,
  },
  Inconclusive: {
    badge: 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200',
    border: 'border-slate-200 dark:border-slate-700',
    icon: <HelpCircle className="w-6 h-6 text-slate-500" />,
  },
};

export const DetectionResultCard: React.FC<{ result: DetectionResult }> = ({ result }) => {
  const { setPendingChatContext, speakText } = useApp();
  const navigate = useNavigate();
  const style = RISK_STYLES[result.risk_level] || RISK_STYLES.Inconclusive;

  const handleAskAI = () => {
    setPendingChatContext(result);
    navigate('/ai-assistant');
  };

  return (
    <div className={`safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border ${style.border} p-6 space-y-5`}>
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          {style.icon}
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`px-3 py-1 rounded-full text-xs font-bold ${style.badge}`}>
                {result.risk_level}
              </span>
              <span className="text-xs uppercase tracking-wider font-semibold text-[#5636B8] dark:text-purple-300">
                {result.fraud_category}
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 break-all">
              Analyzed: {result.input_summary}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() =>
            speakText(
              `Result: ${result.risk_level}. Category: ${result.fraud_category}. ${result.explanation}`
            )
          }
          className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-purple-50 dark:bg-slate-800 text-[#5636B8] dark:text-purple-300 hover:bg-purple-100"
        >
          🔊 Read Aloud
        </button>
      </div>

      {/* Separate Model Confidence vs Rule-Based Risk Score & Media Manipulation */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70">
          <p className="text-[11px] uppercase font-semibold text-slate-500">Rule-Based Risk Score</p>
          <p className="text-lg font-bold text-slate-900 dark:text-white">
            {result.rule_risk_score !== null && result.rule_risk_score !== undefined
              ? `${Math.round(result.rule_risk_score * 100)} / 100`
              : 'Not computed'}
          </p>
        </div>
        <div className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70">
          <p className="text-[11px] uppercase font-semibold text-slate-500">Evaluated ML Confidence</p>
          <p className="text-lg font-bold text-slate-900 dark:text-white">
            {result.model_confidence !== null && result.model_confidence !== undefined
              ? `${(result.model_confidence * 100).toFixed(1)}%`
              : 'Rule-Based Mode'}
          </p>
          {result.model_name && <p className="text-[11px] text-slate-500 truncate">{result.model_name}</p>}
        </div>
        {result.media_manipulation_status && result.media_manipulation_status !== 'Not Applicable' && (
          <div className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70">
            <p className="text-[11px] uppercase font-semibold text-slate-500">Media Manipulation Check</p>
            <p className="text-base font-bold text-slate-900 dark:text-white">{result.media_manipulation_status}</p>
          </div>
        )}
      </div>

      {/* Explanation */}
      <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
        <p className="font-semibold text-slate-900 dark:text-white mb-1">Analysis Explanation</p>
        <p>{result.explanation}</p>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 italic">{result.safety_note}</p>
      </div>

      {/* Indicators */}
      {result.indicators.length > 0 && (
        <div>
          <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-2">
            Detected Warning Indicators ({result.indicators.length})
          </h4>
          <div className="space-y-2">
            {result.indicators.map((ind, i) => (
              <div
                key={i}
                className="flex items-start justify-between gap-3 p-3 rounded-xl border border-purple-100 dark:border-slate-700 bg-white dark:bg-slate-900/40 text-sm"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                        ind.severity === 'high'
                          ? 'bg-red-100 text-red-700'
                          : ind.severity === 'medium'
                          ? 'bg-amber-100 text-amber-700'
                          : 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {ind.severity}
                    </span>
                    {ind.timestamp_seconds !== null && ind.timestamp_seconds !== undefined && (
                      <span className="text-xs font-mono text-[#5636B8]">@{ind.timestamp_seconds}s</span>
                    )}
                  </div>
                  <p className="text-slate-700 dark:text-slate-200 mt-1">{ind.description}</p>
                  {ind.evidence && (
                    <p className="text-xs text-slate-500 font-mono mt-0.5 break-all">Evidence: {ind.evidence}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Safety Precautions */}
      {result.precautions.length > 0 && (
        <div>
          <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-2 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-green-600" />
            Recommended Safety Precautions
          </h4>
          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-700 dark:text-slate-300">
            {result.precautions.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Legal References & Tutorial */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {result.legal_references.length > 0 && (
          <div className="p-4 rounded-xl border border-purple-100 dark:border-slate-700">
            <h4 className="text-xs uppercase font-bold text-[#5636B8] dark:text-purple-300 mb-2 flex items-center gap-1.5">
              <Scale className="w-4 h-4" />
              Potentially Relevant Cyber Laws
            </h4>
            <ul className="space-y-1.5 text-sm">
              {result.legal_references.map((law, idx) => (
                <li key={idx}>
                  <a
                    href={law.official_source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-slate-800 dark:text-slate-200 hover:text-[#5636B8] inline-flex items-center gap-1"
                  >
                    {law.section_code}: {law.title}
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}

        {result.recommended_tutorial_slug && (
          <div className="p-4 rounded-xl border border-purple-100 dark:border-slate-700 flex flex-col justify-between">
            <div>
              <h4 className="text-xs uppercase font-bold text-[#5636B8] dark:text-purple-300 mb-1 flex items-center gap-1.5">
                <BookOpen className="w-4 h-4" />
                Recommended Educational Tutorial
              </h4>
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Learn how to spot and defend against this category of digital threat.
              </p>
            </div>
            <Link
              to={`/tutorials?highlight=${result.recommended_tutorial_slug}`}
              className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-[#5636B8] hover:underline"
            >
              Open Tutorial Module →
            </Link>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-3 pt-2 border-t border-purple-100 dark:border-slate-800">
        <Link
          to="/emergency"
          className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-sm font-semibold transition-colors"
        >
          <PhoneCall className="w-4 h-4" />
          Report Cybercrime (1930)
        </Link>
        <button
          type="button"
          onClick={handleAskAI}
          className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white text-sm font-semibold transition-colors"
        >
          <MessageSquare className="w-4 h-4" />
          Ask AI Assistant
        </button>
      </div>
    </div>
  );
};
