import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  ExternalLink,
  FileCheck2,
  Flag,
  HelpCircle,
  MessageSquare,
  PhoneCall,
  Scale,
  ShieldCheck,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import type { DetectionResult, HighlightedPhrase } from '../types';

const RISK_STYLES: Record<string, { badge: string; border: string; icon: React.ReactNode }> = {
  'Low Risk': {
    badge: 'bg-green-500/15 text-green-500 border border-green-500/30',
    border: 'border-green-500/30',
    icon: <CheckCircle2 className="w-5 h-5 text-green-500" />,
  },
  Suspicious: {
    badge: 'bg-amber-500/15 text-amber-500 border border-amber-500/30',
    border: 'border-amber-500/30',
    icon: <AlertTriangle className="w-5 h-5 text-amber-500" />,
  },
  'High Risk': {
    badge: 'bg-red-500/15 text-red-500 border border-red-500/30',
    border: 'border-red-500/30',
    icon: <AlertOctagon className="w-5 h-5 text-red-500" />,
  },
  Inconclusive: {
    badge: 'bg-slate-500/15 text-slate-400 border border-slate-500/30',
    border: 'border-slate-700',
    icon: <HelpCircle className="w-5 h-5 text-slate-400" />,
  },
  'Not Applicable': {
    badge: 'bg-slate-500/10 text-slate-400 border border-slate-600/30',
    border: 'border-slate-700',
    icon: <HelpCircle className="w-5 h-5 text-slate-400" />,
  },
};

function renderHighlightedText(text: string, highlights: HighlightedPhrase[]) {
  if (!highlights || highlights.length === 0) {
    return <span>{text}</span>;
  }
  const nodes: React.ReactNode[] = [];
  let cursor = 0;
  for (let idx = 0; idx < highlights.length; idx++) {
    const h = highlights[idx];
    if (h.start > cursor) {
      nodes.push(<span key={`t-${idx}`}>{text.slice(cursor, h.start)}</span>);
    }
    nodes.push(
      <mark
        key={`h-${idx}`}
        title={h.reason}
        className="px-1.5 py-0.5 mx-0.5 rounded bg-red-500/20 text-red-600 dark:text-red-300 border border-red-500/40 font-semibold"
      >
        {text.slice(h.start, h.end)}{' '}
        <span className="text-[10px] uppercase opacity-80">({h.reason})</span>
      </mark>
    );
    cursor = h.end;
  }
  if (cursor < text.length) {
    nodes.push(<span key="tail">{text.slice(cursor)}</span>);
  }
  return <>{nodes}</>;
}

const BACKEND_ORIGIN =
  typeof window !== 'undefined' && window.location.port === '8000'
    ? ''
    : (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(/\/api\/?$/, '');

export const DetectionResultCard: React.FC<{
  result: DetectionResult;
  onSeekTimestamp?: (sec: number) => void;
}> = ({ result, onSeekTimestamp }) => {
  const { setPendingChatContext, setPendingReportContext, speakText } = useApp();
  const navigate = useNavigate();

  const fraudRisk = result.fraud_risk_level || result.risk_level;
  const manipRisk = result.manipulation_risk_level || result.media_manipulation_status || 'Not Applicable';
  const fraudStyle = RISK_STYLES[fraudRisk] || RISK_STYLES.Inconclusive;
  const manipStyle = RISK_STYLES[manipRisk] || RISK_STYLES['Not Applicable'];

  const handleAskAI = () => {
    setPendingChatContext(result);
    navigate('/ai-assistant');
  };

  const handleReportScam = () => {
    setPendingReportContext(result);
    navigate('/report-scam');
  };

  const timeline = result.metadata?.timeline || [];
  const shapExplanations = result.metadata?.shap_explanations || [];
  const originalText = result.metadata?.original_text;
  const highlights = result.highlighted_phrases?.length ? result.highlighted_phrases : result.metadata?.highlighted_phrases || [];
  const provenance = result.provenance && Object.keys(result.provenance).length ? result.provenance : result.metadata?.provenance;
  const deepfakeMeta = result.metadata?.deepfake_analysis;
  const voiceAntispoof =
    result.audio_analysis?.synthetic_voice_assessment ||
    result.metadata?.audio_manipulation_assessment;

  return (
    <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-mono px-2.5 py-0.5 rounded-lg bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] font-bold">
              {result.analysis_uid || `TL-${result.id || 'SCAN'}`}
            </span>
            <span className="text-xs uppercase font-bold text-slate-500 dark:text-slate-400">
              {result.modality} · {result.fraud_category}
            </span>
            {result.processing_time_ms !== null && result.processing_time_ms !== undefined && (
              <span className="text-xs text-slate-400 font-mono">{result.processing_time_ms} ms</span>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 break-all">
            Analyzed: {result.input_summary}
          </p>
        </div>
        <button
          type="button"
          onClick={() =>
            speakText(
              `Fraud Risk: ${fraudRisk}. Manipulation Risk: ${manipRisk}. Category: ${result.fraud_category}. ${result.explanation}`
            )
          }
          className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-[#111827] text-[#6366F1] dark:text-[#06B6D4] border border-slate-200 dark:border-slate-700"
        >
          🔊 Listen
        </button>
      </div>

      {/* Dual Independent Risk Assessments */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className={`p-4 rounded-2xl border ${fraudStyle.border} bg-slate-50 dark:bg-[#111827]`}>
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase font-bold tracking-wider text-slate-500">
              A. Fraud Risk Assessment
            </span>
            {fraudStyle.icon}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <span className={`px-3 py-1 rounded-full text-xs font-bold ${fraudStyle.badge}`}>{fraudRisk}</span>
            <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
              Rule Score: {result.rule_risk_score !== null && result.rule_risk_score !== undefined ? `${Math.round(result.rule_risk_score * 100)}/100` : 'N/A'}
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
            Model Probability:{' '}
            <strong>
              {result.model_confidence !== null && result.model_confidence !== undefined
                ? `${(result.model_confidence * 100).toFixed(1)}%`
                : 'Rule-Based Fallback'}
            </strong>
          </p>
        </div>

        <div className={`p-4 rounded-2xl border ${manipStyle.border} bg-slate-50 dark:bg-[#111827]`}>
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase font-bold tracking-wider text-slate-500">
              B. Media Manipulation Risk
            </span>
            {manipStyle.icon}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <span className={`px-3 py-1 rounded-full text-xs font-bold ${manipStyle.badge}`}>{manipRisk}</span>
            {result.provenance_status && (
              <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-cyan-500/10 text-cyan-600 dark:text-[#06B6D4] border border-cyan-500/30 inline-flex items-center gap-1">
                <FileCheck2 className="w-3 h-3" /> {result.provenance_status}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
            Manipulation Confidence:{' '}
            <strong>
              {result.manipulation_model_confidence !== null && result.manipulation_model_confidence !== undefined
                ? `${(result.manipulation_model_confidence * 100).toFixed(1)}%`
                : manipRisk === 'Not Applicable'
                ? 'Not Applicable'
                : 'Unavailable / Inconclusive'}
            </strong>
          </p>
        </div>
      </div>

      {/* Video Multimodal Diagnostics (Facial vs Audio vs Frame Telemetry) */}
      {result.modality === 'video' && deepfakeMeta && (
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700 space-y-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-bold uppercase text-[#6366F1] dark:text-[#06B6D4]">
              Video Forensic Telemetry (Independent Assessments)
            </p>
            <span className="font-mono text-[11px] text-slate-500">
              Model: {deepfakeMeta.model_used || result.model_name}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <div className="p-2.5 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <p className="text-[10px] uppercase text-slate-400 font-semibold">Facial Manipulation</p>
              <p className="font-bold text-slate-900 dark:text-white mt-0.5">{deepfakeMeta.risk_level || manipRisk}</p>
            </div>
            <div className="p-2.5 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <p className="text-[10px] uppercase text-slate-400 font-semibold">Audio Manipulation (Voice)</p>
              <p className="font-bold text-slate-900 dark:text-white mt-0.5">
                {voiceAntispoof?.risk_level || 'Inconclusive'}
              </p>
            </div>
            <div className="p-2.5 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <p className="text-[10px] uppercase text-slate-400 font-semibold">Fraud Risk</p>
              <p className="font-bold text-slate-900 dark:text-white mt-0.5">{fraudRisk}</p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
            <div className="p-2 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400">Analysed Frames</span>
              <p className="font-mono font-bold text-slate-800 dark:text-slate-100">
                {deepfakeMeta.total_sampled_frames ?? (deepfakeMeta.frame_predictions?.length || 0)}
              </p>
            </div>
            <div className="p-2 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400">Valid Face Frames</span>
              <p className="font-mono font-bold text-slate-800 dark:text-slate-100">
                {deepfakeMeta.faces_detected_frames ?? 0}
              </p>
            </div>
            <div className="p-2 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400">Median / Mean Score</span>
              <p className="font-mono font-bold text-slate-800 dark:text-slate-100">
                {deepfakeMeta.median_fake_score !== null && deepfakeMeta.median_fake_score !== undefined
                  ? `${(deepfakeMeta.median_fake_score * 100).toFixed(1)}% / ${((deepfakeMeta.mean_fake_score ?? 0) * 100).toFixed(1)}%`
                  : 'Inconclusive'}
              </p>
            </div>
            <div className="p-2 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
              <span className="text-slate-400">Flagged Timestamps</span>
              <p className="font-mono font-bold text-slate-800 dark:text-slate-100">
                {deepfakeMeta.suspicious_timestamps?.length
                  ? deepfakeMeta.suspicious_timestamps.map((t: number) => `${t}s`).join(', ')
                  : 'None'}
              </p>
            </div>
          </div>

          {deepfakeMeta.aggregation_rule && (
            <p className="text-[11px] text-slate-500">
              Aggregation: <span className="font-mono">{deepfakeMeta.aggregation_rule}</span>
            </p>
          )}
          {voiceAntispoof?.reason && (
            <p className="text-[11px] text-slate-500">
              Voice Anti-Spoof Note: {voiceAntispoof.reason}
            </p>
          )}
        </div>
      )}

      {/* Explainable Highlighted Text */}
      {originalText && (
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700 space-y-2">
          <p className="text-xs font-bold uppercase text-[#6366F1] dark:text-[#06B6D4]">
            Explainable Phrase Highlighting ({highlights.length} flagged span{highlights.length === 1 ? '' : 's'})
          </p>
          <p className="text-sm leading-relaxed text-slate-800 dark:text-slate-100 whitespace-pre-wrap">
            {renderHighlightedText(originalText, highlights)}
          </p>
        </div>
      )}

      {/* SHAP Feature Explanations (URL) */}
      {shapExplanations.length > 0 && (
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700 space-y-2">
          <p className="text-xs font-bold uppercase text-[#6366F1] dark:text-[#06B6D4]">
            Explainable AI — Top Feature Contributions ({shapExplanations[0]?.method})
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            {shapExplanations.map((s: any, idx: number) => (
              <div key={idx} className="flex items-center justify-between p-2 rounded-lg bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-800">
                <span className="font-mono">{s.feature} = {s.value}</span>
                <span className={s.shap_impact > 0 ? 'text-red-500 font-bold' : 'text-green-500 font-bold'}>
                  {s.shap_impact > 0 ? `+${s.shap_impact} (risk)` : `${s.shap_impact}`}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Interactive Video Evidence Timeline */}
      {timeline.length > 0 && (
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700 space-y-2.5">
          <p className="text-xs font-bold uppercase text-[#6366F1] dark:text-[#06B6D4] flex items-center gap-1.5">
            <Clock className="w-4 h-4" />
            Interactive Evidence Timeline (Click timestamp to seek video)
          </p>
          <div className="space-y-2">
            {timeline.map((ev: any, idx: number) => (
              <button
                key={idx}
                type="button"
                onClick={() => onSeekTimestamp && onSeekTimestamp(ev.start)}
                className="w-full text-left p-3 rounded-xl bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-700 hover:border-[#6366F1] flex flex-wrap items-center justify-between gap-2 text-xs"
              >
                <div className="space-y-0.5">
                  <span className="font-mono font-bold text-[#06B6D4]">
                    {ev.start}s – {ev.end}s
                  </span>{' '}
                  <span className="font-bold text-slate-900 dark:text-white">{ev.category}</span>
                  <p className="text-slate-600 dark:text-slate-300">{ev.explanation}</p>
                  {ev.excerpt && <p className="font-mono text-[11px] text-slate-400">Excerpt: {ev.excerpt}</p>}
                </div>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                  ev.severity === 'high' ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'
                }`}>
                  {ev.severity}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Content Provenance Card */}
      {provenance && (
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-700 space-y-1.5 text-xs">
          <p className="font-bold text-slate-900 dark:text-white">
            Digital Content Provenance: {provenance.status}
          </p>
          <p className="text-slate-600 dark:text-slate-300">{provenance.provenance_note}</p>
          {provenance.perceptual_hash && (
            <p className="font-mono text-[11px] text-slate-400">
              pHash: {provenance.perceptual_hash} {provenance.software ? `· Software: ${provenance.software}` : ''}
            </p>
          )}
          <p className="text-[11px] text-slate-400 italic">{provenance.limitation_note}</p>
        </div>
      )}

      {/* Explanation & Model Telemetry */}
      <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] text-sm text-slate-700 dark:text-slate-200 space-y-1.5">
        <p className="font-bold text-slate-900 dark:text-white">Analysis Explanation</p>
        <p>{result.explanation}</p>
        <p className="text-xs text-slate-400">
          Model: {result.model_name || 'TruthLens Engine'} ({result.model_availability || 'Ready'})
          {result.limitations ? ` · Limitations: ${result.limitations}` : ''}
        </p>
        <p className="text-xs text-slate-400 italic">{result.safety_note}</p>
      </div>

      {/* Warning Indicators */}
      {result.indicators.length > 0 && (
        <div>
          <h4 className="text-sm font-bold mb-2">Detected Evidence ({result.indicators.length})</h4>
          <div className="space-y-2">
            {result.indicators.map((ind, i) => (
              <div
                key={i}
                className="p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#111827] text-sm"
              >
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <span
                    className={`px-2 py-0.5 rounded-full font-bold uppercase ${
                      ind.severity === 'high'
                        ? 'bg-red-500/20 text-red-500'
                        : ind.severity === 'medium'
                        ? 'bg-amber-500/20 text-amber-500'
                        : 'bg-slate-500/20 text-slate-400'
                    }`}
                  >
                    {ind.severity}
                  </span>
                  <span className="font-semibold text-[#6366F1] dark:text-[#06B6D4]">
                    {ind.model_or_rule || ind.source_modality || result.modality}
                  </span>
                  {ind.timestamp_seconds !== null && ind.timestamp_seconds !== undefined && (
                    <span className="font-mono text-cyan-500">@{ind.timestamp_seconds}s</span>
                  )}
                </div>
                <p className="text-slate-700 dark:text-slate-200 mt-1">{ind.description}</p>
                {ind.evidence && (
                  <p className="text-xs text-slate-500 font-mono mt-0.5 break-all">Evidence: {ind.evidence}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Precautions & Legal References */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {result.precautions.length > 0 && (
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700">
            <h4 className="text-xs uppercase font-bold text-green-500 mb-2 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4" />
              Recommended Actions
            </h4>
            <ul className="list-disc pl-4 space-y-1 text-xs text-slate-600 dark:text-slate-300">
              {result.precautions.map((p, i) => (
                <li key={i}>{p}</li>
              ))}
            </ul>
          </div>
        )}

        {result.legal_references.length > 0 && (
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700">
            <h4 className="text-xs uppercase font-bold text-[#6366F1] dark:text-[#06B6D4] mb-2 flex items-center gap-1.5">
              <Scale className="w-4 h-4" />
              Relevant Cyber Laws (Awareness Only)
            </h4>
            <ul className="space-y-1.5 text-xs">
              {result.legal_references.map((law, idx) => (
                <li key={idx}>
                  <a
                    href={law.official_source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-slate-700 dark:text-slate-200 hover:text-[#06B6D4] inline-flex items-center gap-1"
                  >
                    {law.section_code}: {law.title}
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-2.5 pt-2 border-t border-slate-200 dark:border-slate-800">
        <button
          type="button"
          onClick={handleAskAI}
          className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#6366F1] hover:bg-indigo-600 text-white text-xs sm:text-sm font-semibold"
        >
          <MessageSquare className="w-4 h-4" />
          Ask AI Assistant
        </button>

        {result.id && (
          <a
            href={`${BACKEND_ORIGIN}/api/analysis/${result.id}/report`}
            target="_blank"
            rel="noreferrer"
            className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#06B6D4] hover:bg-cyan-600 text-slate-950 text-xs sm:text-sm font-bold"
          >
            <Download className="w-4 h-4" />
            Download PDF Report
          </a>
        )}

        <button
          type="button"
          onClick={handleReportScam}
          className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs sm:text-sm font-semibold"
        >
          <Flag className="w-4 h-4 text-amber-500" />
          Report Scam
        </button>

        <Link
          to="/emergency"
          className="btn-senior inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs sm:text-sm font-semibold"
        >
          <PhoneCall className="w-4 h-4" />
          Emergency 1930
        </Link>
      </div>
    </div>
  );
};
