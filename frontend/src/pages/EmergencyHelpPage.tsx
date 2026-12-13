import React, { useState } from 'react';
import { AlertTriangle, CheckSquare, ExternalLink, PhoneCall, ShieldAlert } from 'lucide-react';

const INCIDENT_GUIDES: Record<string, string[]> = {
  'Financial Fraud / UPI Scam': [
    'Dial 1930 immediately (National Financial Cyber Fraud Helpline) to request a hold on the transferred funds.',
    'Call your bank’s official customer care number immediately to freeze your bank account, UPI ID, or debit/credit card.',
    'File an official report at https://cybercrime.gov.in/ under "Report Financial Fraud" with UTR/Transaction IDs and screenshots.',
    'Do NOT trust anyone calling back offering "refund processing" via remote-access apps or QR codes.',
  ],
  'Identity Theft': [
    'Lock your Aadhaar biometrics via the official mAadhaar app or UIDAI portal.',
    'Check your credit report for unauthorized loans/credit cards opened in your PAN.',
    'Change passwords on primary email, banking, and DigiLocker accounts immediately and enable 2FA.',
    'Report impersonation or stolen identity misuse on https://cybercrime.gov.in/.',
  ],
  'Social Media Impersonation': [
    'Warn friends and family via another trusted channel so they do not transfer money to the fake profile.',
    'Collect screenshots and exact profile URL of the impersonating account.',
    'Use the platform’s official "Report Impersonation" tool and turn on Two-Factor Authentication on your real account.',
    'Submit an official complaint at https://cybercrime.gov.in/ if financial solicitation or defamation occurred.',
  ],
  'Account Compromise': [
    'Disconnect compromised device from internet if a suspicious APK or remote-access app was installed.',
    'Use a clean trusted device to change passwords for email first, then banking and social accounts.',
    'Check email settings for unauthorized auto-forwarding rules and revoke unknown active sessions.',
    'Contact your bank immediately if banking SMS or OTPs may have been exposed.',
  ],
  'Online Harassment': [
    'Do NOT delete threatening messages, emails, or call logs — take uncropped screenshots showing usernames, dates, and URLs.',
    'Block the harasser after preserving evidence and tighten social media privacy controls.',
    'File a complaint on https://cybercrime.gov.in/ (including dedicated Women/Child cybercrime reporting options if applicable).',
  ],
};

export const EmergencyHelpPage: React.FC = () => {
  const [selectedType, setSelectedType] = useState<string>('Financial Fraud / UPI Scam');

  return (
    <div className="space-y-6">
      {/* High-Visibility Hero Banner */}
      <div className="rounded-3xl bg-red-600 text-white p-6 sm:p-8 shadow-lg space-y-4">
        <div className="flex items-center gap-2 text-red-100 text-xs font-bold uppercase tracking-wider">
          <AlertTriangle className="w-5 h-5" />
          Emergency Cybercrime Assistance (India)
        </div>
        <h1 className="text-2xl sm:text-4xl font-extrabold">
          Act Fast: Call 1930 & Report at cybercrime.gov.in
        </h1>
        <p className="text-red-100 text-sm sm:text-base max-w-3xl">
          TruthLens does not automatically submit complaints on your behalf. Follow these official steps immediately to maximize recovery chances and preserve legal evidence.
        </p>
        <div className="flex flex-wrap gap-3 pt-1">
          <a
            href="tel:1930"
            className="btn-senior px-6 py-3.5 rounded-2xl bg-white text-red-700 font-extrabold inline-flex items-center gap-2 shadow"
          >
            <PhoneCall className="w-5 h-5" />
            Call 1930 Now (Click-to-Call)
          </a>
          <a
            href="https://cybercrime.gov.in/"
            target="_blank"
            rel="noreferrer"
            className="btn-senior px-6 py-3.5 rounded-2xl bg-red-800 hover:bg-red-900 text-white font-bold inline-flex items-center gap-2 border border-red-400"
          >
            Report Online on cybercrime.gov.in
            <ExternalLink className="w-4 h-4" />
          </a>
        </div>
      </div>

      {/* Step-by-Step Incident Guidance */}
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-4">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <ShieldAlert className="w-5 h-5 text-red-600" />
          Step-by-Step Guidance by Incident Type
        </h2>
        <div className="flex flex-wrap gap-2">
          {Object.keys(INCIDENT_GUIDES).map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => setSelectedType(k)}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold ${
                selectedType === k
                  ? 'bg-[#6366F1] text-white'
                  : 'bg-slate-100 dark:bg-[#080D19] text-slate-700 dark:text-slate-200'
              }`}
            >
              {k}
            </button>
          ))}
        </div>
        <ol className="list-decimal pl-5 space-y-2.5 text-sm text-slate-700 dark:text-slate-200 pt-2">
          {INCIDENT_GUIDES[selectedType].map((step, idx) => (
            <li key={idx} className="leading-relaxed">
              {step}
            </li>
          ))}
        </ol>
      </div>

      {/* Evidence & Transaction Checklists */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
          <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CheckSquare className="w-5 h-5 text-[#6366F1]" />
            Evidence Preservation Checklist
          </h3>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
            <li>☐ Uncropped screenshots of SMS, WhatsApp, Telegram, or email messages</li>
            <li>☐ Scammer phone numbers, caller IDs, or social profile URLs</li>
            <li>☐ Phishing website links or QR code images used in the scam</li>
            <li>☐ Bank SMS debit alerts and official mini-statement PDF</li>
            <li>☐ Note exact date, time, and sequence of events before deleting anything</li>
          </ul>
        </div>

        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
          <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <CheckSquare className="w-5 h-5 text-red-600" />
            Financial Transaction Details Checklist
          </h3>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
            <li>☐ 12-digit UTR / Transaction Reference Number for each transfer</li>
            <li>☐ Debited Bank Name, Account Number (last 4 digits), or Card/Wallet name</li>
            <li>☐ Beneficiary UPI ID or Bank Account Number shown in receipt</li>
            <li>☐ Exact Amount (INR) and Date/Time of each transaction</li>
            <li>☐ Immediate bank complaint reference number after calling your bank</li>
          </ul>
        </div>
      </div>
    </div>
  );
};
