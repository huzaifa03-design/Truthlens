import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Flag, Lock, PhoneCall, ShieldAlert } from 'lucide-react';
import { useApp } from '../context/AppContext';
import api from '../services/api';

const SCAM_CATEGORIES = [
  'OTP Scam',
  'Fake KYC Fraud',
  'UPI Payment Fraud',
  'Digital Arrest Threat',
  'Fake Job Offer',
  'Investment Scam',
  'Phishing URL',
  'Deepfake Impersonation',
  'Synthetic Voice Fraud',
  'Malicious QR Link',
  'Banking Impersonation',
  'Other',
];

export const ReportScamPage: React.FC = () => {
  const { pendingReportContext, setPendingReportContext } = useApp();

  const [modality, setModality] = useState<'url' | 'text' | 'image' | 'video' | 'audio' | 'qr'>('text');
  const [scamCategory, setScamCategory] = useState('Fake KYC Fraud');
  const [description, setDescription] = useState('');
  const [evidenceText, setEvidenceText] = useState('');
  const [perceptualHash, setPerceptualHash] = useState('');
  const [detectionRecordId, setDetectionRecordId] = useState<number | undefined>(undefined);
  const [consentForIntel, setConsentForIntel] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [submittedResult, setSubmittedResult] = useState<{
    report_uid: string;
    moderation_status: string;
    consent_for_intel: boolean;
    message: string;
  } | null>(null);

  useEffect(() => {
    if (pendingReportContext) {
      setModality(pendingReportContext.modality);
      if (pendingReportContext.fraud_category) {
        setScamCategory(pendingReportContext.fraud_category);
      }
      setDescription(
        pendingReportContext.explanation ||
          `Flagged during ${pendingReportContext.modality.toUpperCase()} inspection (${pendingReportContext.analysis_uid || 'scan'}).`
      );
      setEvidenceText(
        pendingReportContext.metadata?.original_text ||
          pendingReportContext.input_summary ||
          ''
      );
      if (pendingReportContext.provenance?.phash) {
        setPerceptualHash(pendingReportContext.provenance.phash);
      }
      if (pendingReportContext.id) {
        setDetectionRecordId(pendingReportContext.id);
      }
      setPendingReportContext(null);
    }
  }, [pendingReportContext, setPendingReportContext]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmittedResult(null);
    setSubmitting(true);
    try {
      const res = await api.post('/threat-intelligence/report', {
        modality,
        scam_category: scamCategory,
        description: description.trim(),
        evidence_text: evidenceText.trim(),
        perceptual_hash: perceptualHash.trim() || undefined,
        detection_record_id: detectionRecordId,
        consent_for_intel: consentForIntel,
      });
      setSubmittedResult(res.data);
      setDescription('');
      setEvidenceText('');
      setPerceptualHash('');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to submit community scam report.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] text-xs font-bold mb-2">
          <Flag className="w-3.5 h-3.5" />
          Community Threat Reporting
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">
          Report Suspicious Content or Scam
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
          Submit suspicious URLs, messages, images, videos, audio clips, or QR codes for moderator review and optional anonymized campaign correlation.
        </p>
      </div>

      {/* Official Cybercrime Notice */}
      <div className="p-4 rounded-2xl bg-red-500/10 border border-red-500/30 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <PhoneCall className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
          <div className="text-xs text-slate-700 dark:text-slate-200">
            <strong className="text-red-500">Lost money or experienced financial fraud?</strong>{' '}
            Submitting a community report here does <strong>not</strong> file an official police or cybercrime complaint. Call <strong>1930</strong> or report directly on{' '}
            <a
              href="https://cybercrime.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="underline font-bold text-[#6366F1] dark:text-[#06B6D4]"
            >
              cybercrime.gov.in
            </a>
            .
          </div>
        </div>
        <Link
          to="/emergency"
          className="px-3.5 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold"
        >
          Emergency Steps
        </Link>
      </div>

      {submittedResult && (
        <div className="p-5 rounded-2xl bg-green-500/10 border border-green-500/30 space-y-2">
          <div className="flex items-center gap-2 text-green-500 font-bold">
            <CheckCircle2 className="w-5 h-5" />
            Report Submitted ({submittedResult.report_uid})
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-200">{submittedResult.message}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Moderation status: <strong>{submittedResult.moderation_status}</strong> • Threat Intelligence Correlation:{' '}
            <strong>{submittedResult.consent_for_intel ? 'Consented (Masked)' : 'Private Only'}</strong>
          </p>
          <div className="pt-2">
            <Link
              to="/threat-intelligence"
              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#6366F1] dark:text-[#06B6D4] hover:underline"
            >
              View Threat Intelligence Network →
            </Link>
          </div>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-500">
          {error}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="bg-white dark:bg-[#172033] rounded-2xl p-6 border border-slate-200 dark:border-slate-700/80 space-y-5"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1.5">
              Content Format / Modality
            </label>
            <select
              value={modality}
              onChange={(e) => setModality(e.target.value as any)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-300 dark:border-slate-700 text-sm"
            >
              <option value="text">Text / SMS / WhatsApp / Email</option>
              <option value="url">Suspicious Website URL</option>
              <option value="image">Screenshot / Poster Image</option>
              <option value="video">Video / Potential Deepfake</option>
              <option value="audio">Audio / Voice Call Clip</option>
              <option value="qr">QR Code / Payment Link</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1.5">
              Suspected Scam Category
            </label>
            <select
              value={scamCategory}
              onChange={(e) => setScamCategory(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-300 dark:border-slate-700 text-sm"
            >
              {SCAM_CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1.5">
            Incident Description
          </label>
          <textarea
            required
            minLength={10}
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe how this content approached you and what indicators looked suspicious..."
            className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-300 dark:border-slate-700 text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1.5">
            Evidence Text / Extracted URL / Decoded Payload (Personal Numbers & UPI Handles Are Masked)
          </label>
          <textarea
            rows={3}
            value={evidenceText}
            onChange={(e) => setEvidenceText(e.target.value)}
            placeholder="Paste the suspicious message, URL, or OCR snippet here (do NOT enter your OTP, PIN, or passwords)."
            className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-300 dark:border-slate-700 text-sm"
          />
        </div>

        {perceptualHash && (
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800 text-xs">
            Linked Media Fingerprint (pHash): <code className="text-[#06B6D4]">{perceptualHash}</code>
          </div>
        )}

        <label className="flex items-start gap-3 p-3.5 rounded-xl bg-slate-50 dark:bg-[#080D19] border border-slate-200 dark:border-slate-800 cursor-pointer">
          <input
            type="checkbox"
            checked={consentForIntel}
            onChange={(e) => setConsentForIntel(e.target.checked)}
            className="mt-1 rounded border-slate-400 text-[#6366F1]"
          />
          <span className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
            <strong>Consent for Threat Intelligence Correlation:</strong> Allow TruthLens to store masked entity hashes (e.g., partial phone digits, domain hashes, perceptual image hashes) for scam campaign clustering after moderation verification. Unverified reports are never publicly displayed.
          </span>
        </label>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
          <span className="inline-flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <Lock className="w-3.5 h-3.5" />
            Protected by privacy masking & moderation review
          </span>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-[#6366F1] hover:bg-[#4F46E5] text-white text-sm font-bold disabled:opacity-60"
          >
            <ShieldAlert className="w-4 h-4" />
            {submitting ? 'Submitting Report...' : 'Submit Scam Report'}
          </button>
        </div>
      </form>
    </div>
  );
};
