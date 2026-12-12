import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Accessibility,
  AlertTriangle,
  ArrowRight,
  Award,
  BookOpen,
  Bot,
  ExternalLink,
  GraduationCap,
  Image as ImageIcon,
  Lightbulb,
  Link2,
  MessageSquareText,
  PhoneCall,
  QrCode,
  Scale,
  ShieldCheck,
  Video,
} from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import { CyberShieldIllustration } from '../components/CyberIllustration';
import type { SafetyTip, ScamAlert } from '../types';

const FEATURE_CARDS = [
  { title: 'Link Checker', desc: 'Inspect suspicious URLs for phishing & impersonation', to: '/scam-checker?tab=url', icon: Link2, color: 'bg-purple-100 text-[#5636B8]' },
  { title: 'Message Checker', desc: 'Analyze SMS, WhatsApp & emails for scam cues', to: '/scam-checker?tab=text', icon: MessageSquareText, color: 'bg-indigo-100 text-indigo-700' },
  { title: 'Image Detection', desc: 'OCR scan screenshots, notices & fake payment slips', to: '/scam-checker?tab=image', icon: ImageIcon, color: 'bg-violet-100 text-violet-700' },
  { title: 'Video Detection', desc: 'Multimodal speech, OCR, QR & deepfake inspection', to: '/scam-checker?tab=video', icon: Video, color: 'bg-fuchsia-100 text-fuchsia-700' },
  { title: 'QR Code Scanner', desc: 'Live camera or image QR & UPI payload check', to: '/scam-checker?tab=qr', icon: QrCode, color: 'bg-emerald-100 text-emerald-700' },
  { title: 'AI Chatbot', desc: 'RAG-powered SafeNet cyber safety & law assistant', to: '/ai-assistant', icon: Bot, color: 'bg-blue-100 text-blue-700' },
  { title: 'Video Tutorials', desc: '12 guided cybersecurity modules with transcripts', to: '/tutorials', icon: BookOpen, color: 'bg-amber-100 text-amber-700' },
  { title: 'Interactive Quizzes', desc: '50+ questions & simulated scam challenges', to: '/quizzes', icon: GraduationCap, color: 'bg-teal-100 text-teal-700' },
  { title: 'Cyber Laws & Regulations', desc: 'IT Act 2000, DPDP Act 2023 & RBI guidelines', to: '/laws', icon: Scale, color: 'bg-slate-100 text-slate-700' },
  { title: 'Daily Safety Tips', desc: 'Actionable daily tips with bookmarking & alerts', to: '/tips', icon: Lightbulb, color: 'bg-yellow-100 text-yellow-700' },
  { title: 'Emergency Help', desc: '1930 helpline, cybercrime.gov.in & checklists', to: '/emergency', icon: PhoneCall, color: 'bg-red-100 text-red-700' },
  { title: 'Senior Citizen Mode', desc: 'Large text, high contrast, EN/HI/KN & voice guide', to: '/senior-mode', icon: Accessibility, color: 'bg-purple-100 text-[#5636B8]' },
];

export const HomePage: React.FC = () => {
  const { user, locale } = useApp();
  const [dailyTip, setDailyTip] = useState<SafetyTip | null>(null);
  const [alerts, setAlerts] = useState<ScamAlert[]>([]);
  const [dashboard, setDashboard] = useState<any>(null);

  useEffect(() => {
    api.get('/tips/daily').then((r) => setDailyTip(r.data)).catch(() => {});
    api.get('/alerts').then((r) => setAlerts(r.data)).catch(() => {});
    api.get('/dashboard').then((r) => setDashboard(r.data)).catch(() => {});
  }, [user]);

  return (
    <div className="space-y-8">
      {/* Hero Banner */}
      <section className="safenet-card bg-white dark:bg-[#17192E] rounded-3xl shadow-card border border-purple-100 dark:border-slate-800 p-6 sm:p-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-4">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-purple-100 dark:bg-purple-900/40 text-[#5636B8] dark:text-purple-200 text-xs font-bold">
              <ShieldCheck className="w-4 h-4" />
              AI-Powered Multimodal Cyber Safety Platform
            </span>
            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              {locale.welcomeHeading}
            </h1>
            <p className="text-lg sm:text-xl font-bold text-[#5636B8] dark:text-[#A892F0]">
              {locale.tagline}
            </p>
            <p className="text-slate-600 dark:text-slate-300 text-base max-w-2xl leading-relaxed">
              {locale.heroDescription}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/scam-checker"
                className="btn-senior inline-flex items-center gap-2 px-6 py-3 rounded-2xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold shadow-sm transition-colors"
              >
                Check a Suspicious Link or Message
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/emergency"
                className="btn-senior inline-flex items-center gap-2 px-5 py-3 rounded-2xl bg-red-50 hover:bg-red-100 text-red-700 dark:bg-red-950/40 dark:text-red-300 font-semibold border border-red-200 dark:border-red-800 transition-colors"
              >
                <PhoneCall className="w-4 h-4" />
                Emergency Help (1930)
              </Link>
            </div>
          </div>
          <div className="lg:col-span-5 flex justify-center">
            <CyberShieldIllustration className="w-60 h-52 sm:w-72 sm:h-60" />
          </div>
        </div>
      </section>

      {/* Top Insights Row: Daily Tip, Awareness Progress, Emergency Quick Box */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Today's Cybersecurity Tip */}
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#5636B8] dark:text-purple-300">
                <Lightbulb className="w-4 h-4 text-amber-500" />
                Today&apos;s Safety Tip
              </span>
              {dailyTip && (
                <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-purple-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-medium">
                  {dailyTip.category}
                </span>
              )}
            </div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {dailyTip ? dailyTip.title : 'Never Share Your OTP or UPI PIN'}
            </h2>
            <p className="text-sm text-slate-600 dark:text-slate-300 mt-2 leading-relaxed">
              {dailyTip
                ? dailyTip.content
                : 'Entering your UPI PIN always debits funds. Never share OTPs with callers.'}
            </p>
          </div>
          <Link
            to="/tips"
            className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-[#5636B8] hover:underline"
          >
            Browse 50+ Safety Tips →
          </Link>
        </div>

        {/* User Learning Progress & Awareness Score */}
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#5636B8] dark:text-purple-300">
                <Award className="w-4 h-4" />
                Learning Progress & Score
              </span>
              {user && (
                <span className="text-xs font-bold text-green-600">
                  🔥 {dashboard?.learning_progress?.current_streak || user.current_streak}d Streak
                </span>
              )}
            </div>

            {dashboard?.authenticated ? (
              <div className="space-y-3">
                <div className="flex items-baseline gap-2">
                  <span className="text-3xl font-extrabold text-[#5636B8] dark:text-white">
                    {dashboard.awareness_score?.overall_score ?? 0}
                  </span>
                  <span className="text-sm text-slate-500">/ 100 Awareness Score</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="p-2.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                    <p className="text-slate-500">Tutorials</p>
                    <p className="font-bold text-slate-800 dark:text-white">
                      {dashboard.learning_progress.completed_tutorials} / {dashboard.learning_progress.total_tutorials}
                    </p>
                  </div>
                  <div className="p-2.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                    <p className="text-slate-500">Quizzes Taken</p>
                    <p className="font-bold text-slate-800 dark:text-white">
                      {dashboard.learning_progress.quiz_attempts}
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-2">
                <p className="text-sm text-slate-600 dark:text-slate-300">
                  You are exploring in <strong>Guest Mode</strong>. Sign in to save detection history, earn badges, and track your Personal Cyber Awareness Score.
                </p>
                <p className="text-xs text-slate-500">
                  Available modules: {dashboard?.learning_progress?.total_tutorials ?? 12} Tutorials · 50+ Quiz Questions
                </p>
              </div>
            )}
          </div>

          <div className="mt-4 flex gap-3">
            <Link
              to={dashboard?.authenticated ? '/profile' : '/auth'}
              className="text-sm font-semibold text-[#5636B8] hover:underline"
            >
              {dashboard?.authenticated ? 'View Full Score Breakdown →' : 'Sign In / Create Account →'}
            </Link>
          </div>
        </div>

        {/* Quick Emergency Access */}
        <div className="safenet-card bg-red-50/80 dark:bg-red-950/30 rounded-2xl shadow-card border border-red-200 dark:border-red-900 p-6 flex flex-col justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-red-700 dark:text-red-300">
              <AlertTriangle className="w-4 h-4" />
              Immediate Fraud Response
            </span>
            <h2 className="text-xl font-extrabold text-red-900 dark:text-white mt-2">
              Helpline 1930
            </h2>
            <p className="text-sm text-red-800 dark:text-red-200 mt-1.5 leading-relaxed">
              Lost money to an online scam? Call 1930 immediately, notify your bank to block cards/UPI, and file a report with evidence.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 mt-4">
            <a
              href="tel:1930"
              className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-sm font-bold inline-flex items-center gap-1.5"
            >
              <PhoneCall className="w-4 h-4" />
              Call 1930
            </a>
            <Link
              to="/emergency"
              className="px-4 py-2 rounded-xl bg-white dark:bg-slate-900 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800 text-sm font-semibold"
            >
              Step-by-Step Guide
            </Link>
          </div>
        </div>
      </section>

      {/* 12 Feature Cards Grid */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white">
            Explore SafeNet Features
          </h2>
          <Link to="/scam-checker" className="text-sm font-semibold text-[#5636B8] hover:underline">
            Open Scam Checker →
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {FEATURE_CARDS.map((card) => {
            const Icon = card.icon;
            return (
              <Link
                key={card.title}
                to={card.to}
                className="safenet-card group bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-5 hover:border-[#7655D6] hover:-translate-y-0.5 transition-all"
              >
                <div className={`w-11 h-11 rounded-xl ${card.color} flex items-center justify-center mb-3.5`}>
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-slate-900 dark:text-white group-hover:text-[#5636B8] transition-colors">
                  {card.title}
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">
                  {card.desc}
                </p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Verified Scam Awareness Alerts & Recent User Detections */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Recent Verified Scam Awareness Alerts
            </h2>
            <Link to="/laws" className="text-xs font-semibold text-[#5636B8] hover:underline">
              Related Cyber Laws →
            </Link>
          </div>
          <div className="space-y-3">
            {alerts.map((a) => (
              <div
                key={a.id}
                className="p-4 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/60 border border-purple-100 dark:border-slate-700"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-red-100 text-red-700">
                    {a.severity} · {a.category}
                  </span>
                  <span className="text-xs text-slate-500">{a.published_date}</span>
                </div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white mt-2">{a.title}</h3>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{a.summary}</p>
                <div className="mt-2 flex items-center justify-between text-xs">
                  <span className="font-semibold text-green-700 dark:text-green-400">
                    Action: {a.safety_action}
                  </span>
                </div>
                <a
                  href={a.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#5636B8] mt-1.5 hover:underline"
                >
                  Source: {a.source_name} <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            ))}
          </div>
        </div>

        {/* Recently Analyzed Content (Authenticated) */}
        <div className="lg:col-span-5 safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              Recently Analyzed Content
            </h2>
            <Link to="/history" className="text-xs font-semibold text-[#5636B8] hover:underline">
              View All →
            </Link>
          </div>
          {!dashboard?.authenticated ? (
            <div className="p-6 text-center rounded-xl bg-[#F8F7FF] dark:bg-slate-800/60 space-y-3">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Sign in to view your personal scan history across URLs, messages, images, videos, and QR codes.
              </p>
              <Link
                to="/auth"
                className="inline-block px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-semibold"
              >
                Sign In
              </Link>
            </div>
          ) : dashboard.recent_detections.length === 0 ? (
            <div className="p-6 text-center rounded-xl bg-[#F8F7FF] dark:bg-slate-800/60 space-y-3">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                You have not analyzed any links or messages yet.
              </p>
              <Link
                to="/scam-checker"
                className="inline-block px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-semibold"
              >
                Run Your First Check
              </Link>
            </div>
          ) : (
            <div className="space-y-2.5">
              {dashboard.recent_detections.map((d: any) => (
                <div
                  key={d.id}
                  className="p-3 rounded-xl border border-purple-100 dark:border-slate-700 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <span className="text-[10px] uppercase font-bold text-[#5636B8]">{d.modality}</span>
                    <p className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                      {d.input_summary}
                    </p>
                    <p className="text-xs text-slate-500">{d.fraud_category}</p>
                  </div>
                  <span
                    className={`shrink-0 px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      d.risk_level === 'High Risk'
                        ? 'bg-red-100 text-red-700'
                        : d.risk_level === 'Suspicious'
                        ? 'bg-amber-100 text-amber-700'
                        : d.risk_level === 'Low Risk'
                        ? 'bg-green-100 text-green-700'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {d.risk_level}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
};
