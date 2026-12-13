import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  ExternalLink,
  Image as ImageIcon,
  Link2,
  MessageSquareText,
  Mic,
  Network,
  PhoneCall,
  QrCode,
  ScanEye,
  ShieldCheck,
  Video,
} from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import { CyberShieldIllustration } from '../components/CyberIllustration';
import type { ScamAlert } from '../types';

const DETECTION_CARDS = [
  {
    title: 'URL Checker',
    desc: 'Detect phishing domains, brand spoofing, Punycode & SHAP feature drivers',
    to: '/scam-checker?tab=url',
    icon: Link2,
    accent: 'text-[#6366F1] bg-[#6366F1]/15',
  },
  {
    title: 'Message Checker',
    desc: 'Analyze SMS, WhatsApp, Telegram & emails with explainable phrase highlights',
    to: '/scam-checker?tab=text',
    icon: MessageSquareText,
    accent: 'text-[#06B6D4] bg-[#06B6D4]/15',
  },
  {
    title: 'Image Detector',
    desc: 'OCR bounding boxes, payment screenshot warnings, metadata & provenance checks',
    to: '/scam-checker?tab=image',
    icon: ImageIcon,
    accent: 'text-violet-400 bg-violet-500/15',
  },
  {
    title: 'Video Detector',
    desc: 'Deepfake frame scan, Whisper speech transcription & timestamp evidence timeline',
    to: '/scam-checker?tab=video',
    icon: Video,
    accent: 'text-rose-400 bg-rose-500/15',
  },
  {
    title: 'Audio Detector',
    desc: 'Analyze voice recordings for speech fraud & synthetic voice checks',
    to: '/scam-checker?tab=audio',
    icon: Mic,
    accent: 'text-amber-400 bg-amber-500/15',
  },
  {
    title: 'QR Code Scanner',
    desc: 'Live camera or image QR & UPI payload inspection without auto-payment',
    to: '/scam-checker?tab=qr',
    icon: QrCode,
    accent: 'text-emerald-400 bg-emerald-500/15',
  },
];

export const HomePage: React.FC = () => {
  const { user, locale } = useApp();
  const [alerts, setAlerts] = useState<ScamAlert[]>([]);
  const [dashboard, setDashboard] = useState<any>(null);

  useEffect(() => {
    api.get('/alerts').then((r) => setAlerts(r.data)).catch(() => {});
    api.get('/dashboard').then((r) => setDashboard(r.data)).catch(() => {});
  }, [user]);

  const stats = dashboard?.actual_stats;

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <section className="truthlens-card bg-white dark:bg-[#172033] rounded-3xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 sm:p-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] text-xs font-bold border border-[#6366F1]/30">
              <ScanEye className="w-4 h-4" />
              TruthLens – AI-Powered Digital Trust &amp; Safety Platform
            </span>
            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-[#F8FAFC]">
              {locale.welcomeHeading}
            </h1>
            <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
              {locale.heroDescription}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/scam-checker"
                className="btn-senior inline-flex items-center gap-2 px-6 py-3 rounded-2xl bg-[#6366F1] hover:bg-indigo-600 text-white font-semibold shadow-sm"
              >
                Analyse Content
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/threat-intelligence"
                className="btn-senior inline-flex items-center gap-2 px-5 py-3 rounded-2xl bg-[#06B6D4]/15 hover:bg-[#06B6D4]/25 text-cyan-700 dark:text-[#06B6D4] font-semibold border border-[#06B6D4]/30"
              >
                <Network className="w-4 h-4" />
                Explore Threat Intelligence
              </Link>
            </div>
          </div>
          <div className="lg:col-span-5 flex justify-center">
            <CyberShieldIllustration className="w-60 h-52 sm:w-72 sm:h-60" />
          </div>
        </div>
      </section>

      {/* Six Main Detection Cards */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white">
            Multimodal Verification Engines
          </h2>
          <Link to="/deepfake-detector" className="text-sm font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline">
            Open Deepfake Studio →
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {DETECTION_CARDS.map((card) => {
            const Icon = card.icon;
            return (
              <Link
                key={card.title}
                to={card.to}
                className="truthlens-card group bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-5 hover:border-[#6366F1] transition-all"
              >
                <div className={`w-11 h-11 rounded-xl ${card.accent} flex items-center justify-center mb-3.5`}>
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-slate-900 dark:text-white group-hover:text-[#6366F1] dark:group-hover:text-[#06B6D4]">
                  {card.title}
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">{card.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Actual Database Telemetry, Threat Intel Preview & Emergency Box */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#6366F1] dark:text-[#06B6D4]">
            Actual Platform Telemetry (Live DB)
          </h3>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827]">
              <p className="text-slate-400">Total Analyses</p>
              <p className="text-2xl font-extrabold">{stats?.total_analyses ?? 0}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827]">
              <p className="text-slate-400">High Risk Flagged</p>
              <p className="text-2xl font-extrabold text-red-500">{stats?.high_risk_detected ?? 0}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827]">
              <p className="text-slate-400">Community Reports</p>
              <p className="text-xl font-bold">{stats?.community_reports ?? 0}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827]">
              <p className="text-slate-400">Campaign Clusters</p>
              <p className="text-xl font-bold text-[#06B6D4]">
                {stats?.active_campaign_clusters ?? 0}
              </p>
            </div>
          </div>
          <Link to="/models" className="inline-block text-xs font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline">
            View Model Availability &amp; Genuine Metrics →
          </Link>
        </div>

        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 flex flex-col justify-between space-y-3">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#06B6D4] flex items-center gap-1.5">
              <Network className="w-4 h-4" />
              Threat Intelligence &amp; Emerging Patterns
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 mt-2">
              Correlates cross-modal scam incidents sharing masked domains, phone numbers, UPI handles, perceptual image hashes, or semantic claims.
            </p>
            {dashboard?.emerging_scam_categories?.length > 0 ? (
              <div className="flex flex-wrap gap-1.5 mt-3">
                {dashboard.emerging_scam_categories.map((c: any) => (
                  <span key={c.category} className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-[#111827] border border-slate-200 dark:border-slate-700">
                    {c.category}: <strong>{c.count}</strong>
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-400 mt-3 italic">Run analyses to populate emerging category telemetry.</p>
            )}
          </div>
          <Link to="/threat-intelligence" className="text-xs font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline">
            Inspect Campaign Graph →
          </Link>
        </div>

        <div className="truthlens-card bg-red-500/10 dark:bg-red-950/30 rounded-2xl shadow-card border border-red-500/30 p-6 flex flex-col justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-red-600 dark:text-red-400">
              <AlertTriangle className="w-4 h-4" />
              Immediate Cybercrime Help
            </span>
            <h2 className="text-xl font-extrabold mt-2">Helpline 1930</h2>
            <p className="text-xs text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
              Targeted by financial fraud or impersonation? Call 1930 immediately, alert your bank, and report at cybercrime.gov.in.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 mt-4">
            <a
              href="tel:1930"
              className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold inline-flex items-center gap-1.5"
            >
              <PhoneCall className="w-4 h-4" /> Call 1930
            </a>
            <Link
              to="/emergency"
              className="px-4 py-2 rounded-xl bg-white dark:bg-[#111827] text-red-600 dark:text-red-300 border border-red-500/30 text-xs font-semibold"
            >
              Checklist &amp; Steps
            </Link>
          </div>
        </div>
      </section>

      {/* Verified Alerts & User Analysis History */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold">Recent Verified Scam Alerts</h2>
            <Link to="/laws" className="text-xs font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline">
              Indian Cyber Laws →
            </Link>
          </div>
          <div className="space-y-3">
            {alerts.map((a) => (
              <div key={a.id} className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-800">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-red-500/15 text-red-500">
                    {a.severity} · {a.category}
                  </span>
                  <span className="text-xs text-slate-400">{a.published_date}</span>
                </div>
                <h3 className="font-bold text-sm mt-2">{a.title}</h3>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{a.summary}</p>
                <a
                  href={a.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#6366F1] dark:text-[#06B6D4] mt-2 hover:underline"
                >
                  Source: {a.source_name} <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5 space-y-6">
          <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-lg font-bold">User Analysis History</h2>
              <Link to="/history" className="text-xs font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline">
                View All →
              </Link>
            </div>
            {!dashboard?.authenticated ? (
              <div className="p-5 text-center rounded-xl bg-slate-50 dark:bg-[#111827] space-y-2.5">
                <p className="text-xs text-slate-500 dark:text-slate-300">
                  Sign in to persist and manage your personal scan reports and downloadable PDFs.
                </p>
                <Link to="/auth" className="inline-block px-4 py-2 rounded-xl bg-[#6366F1] text-white text-xs font-semibold">
                  Sign In
                </Link>
              </div>
            ) : dashboard.recent_detections.length === 0 ? (
              <p className="text-xs text-slate-400 py-4 text-center">No recent scans yet.</p>
            ) : (
              <div className="space-y-2">
                {dashboard.recent_detections.map((d: any) => (
                  <div key={d.id} className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <span className="text-[10px] font-mono text-[#06B6D4]">{d.modality.toUpperCase()}</span>
                      <p className="text-xs font-bold truncate">{d.input_summary}</p>
                    </div>
                    <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4]">
                      {d.risk_level}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-5 text-xs space-y-2">
            <h3 className="font-bold flex items-center gap-1.5 text-slate-900 dark:text-white">
              <ShieldCheck className="w-4 h-4 text-[#22C55E]" />
              Privacy &amp; AI Reliability Standard
            </h3>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              TruthLens keeps Fraud Risk and Media Manipulation Risk strictly independent, deletes temporary media after analysis, and reports <strong>Inconclusive</strong> whenever model weights or evidence are unavailable.
            </p>
            <Link to="/privacy" className="font-semibold text-[#6366F1] dark:text-[#06B6D4] hover:underline inline-block">
              Read Privacy &amp; AI Limitations →
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};
