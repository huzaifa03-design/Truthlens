import React from 'react';
import { Link } from 'react-router-dom';
import { Accessibility, PhoneCall, ShieldAlert, Volume2 } from 'lucide-react';
import { useApp } from '../context/AppContext';
import type { LanguageCode } from '../types';

export const SeniorModePage: React.FC = () => {
  const { prefs, locale, updatePrefs, speakText, stopSpeech } = useApp();

  const voiceInstructions: Record<LanguageCode, string> = {
    en: 'Welcome to TruthLens Senior Citizen Mode. Never share your OTP or UPI PIN with anyone. Police never arrest on video calls. Tap Check Suspicious Link or Message to verify safely, or tap Call 1930 for urgent fraud help.',
    hi: 'ट्रूथलेंस वरिष्ठ नागरिक मोड में आपका स्वागत है। अपना ओटीपी या यूपीआई पिन किसी से साझा न करें। पुलिस वीडियो कॉल पर गिरफ्तारी नहीं करती। संदिग्ध संदेश जांचने या 1930 पर कॉल करने के लिए बड़े बटन दबाएं।',
    kn: 'ಟ್ರೂತ್‌ಲೆನ್ಸ್ ಹಿರಿಯ ನಾಗರಿಕರ ಮೋಡ್‌ಗೆ ಸ್ವಾಗತ. ನಿಮ್ಮ ಒಟಿಪಿ ಅಥವಾ ಯುಪಿಐ ಪಿನ್ ಅನ್ನು ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ. ಪೊಲೀಸರು ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಬಂಧಿಸುವುದಿಲ್ಲ. ತುರ್ತು ಸಹಾಯಕ್ಕಾಗಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ.',
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-3xl shadow-card border-2 border-[#6366F1] p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-[#6366F1] text-white flex items-center justify-center">
              <Accessibility className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
                {locale.senior.title}
              </h1>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">{locale.senior.subtitle}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() =>
              updatePrefs({
                senior_mode: !prefs.senior_mode,
                high_contrast: !prefs.senior_mode,
              })
            }
            className={`px-6 py-3 rounded-2xl font-bold text-base ${
              prefs.senior_mode ? 'bg-green-600 text-white' : 'bg-[#6366F1] text-white'
            }`}
          >
            {prefs.senior_mode ? '✓ Senior Mode ON (Tap to Turn Off)' : 'Turn ON Senior Mode'}
          </button>
        </div>

        {/* Language Selection */}
        <div className="flex flex-wrap items-center gap-3 pt-2">
          <span className="font-bold text-sm">Select Language:</span>
          {[
            ['en', 'English'],
            ['hi', 'हिन्दी (Hindi)'],
            ['kn', 'ಕನ್ನಡ (Kannada)'],
          ].map(([code, label]) => (
            <button
              key={code}
              type="button"
              onClick={() => updatePrefs({ language: code as LanguageCode })}
              className={`px-5 py-2.5 rounded-xl font-bold text-sm border ${
                prefs.language === code
                  ? 'bg-[#6366F1] text-white border-[#6366F1]'
                  : 'bg-slate-100 dark:bg-[#080D19] border-slate-300 dark:border-slate-700'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Voice Guide */}
        <div className="p-5 rounded-2xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800 flex flex-wrap items-center justify-between gap-4">
          <p className="text-sm font-medium text-slate-800 dark:text-slate-100 max-w-xl">
            {voiceInstructions[prefs.language]}
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => speakText(voiceInstructions[prefs.language])}
              className="px-5 py-3 rounded-xl bg-[#6366F1] text-white font-bold inline-flex items-center gap-2"
            >
              <Volume2 className="w-5 h-5" />
              {locale.senior.listenBtn}
            </button>
            <button
              type="button"
              onClick={stopSpeech}
              className="px-4 py-3 rounded-xl bg-white dark:bg-slate-800 border border-purple-200 font-bold text-sm"
            >
              Stop
            </button>
          </div>
        </div>
      </div>

      {/* Simple Large Action Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Link
          to="/scam-checker"
          className="truthlens-card p-7 rounded-3xl bg-[#6366F1] hover:bg-[#4F46E5] text-white shadow-lg flex flex-col justify-between gap-4"
        >
          <ShieldAlert className="w-10 h-10" />
          <div>
            <h2 className="text-2xl font-extrabold">{locale.senior.checkLinkOrMsg}</h2>
            <p className="text-purple-100 text-sm mt-1">
              Paste any SMS, WhatsApp message, link, or photo to check if it is safe.
            </p>
          </div>
        </Link>

        <Link
          to="/emergency"
          className="safenet-card p-7 rounded-3xl bg-red-600 hover:bg-red-700 text-white shadow-lg flex flex-col justify-between gap-4"
        >
          <PhoneCall className="w-10 h-10" />
          <div>
            <h2 className="text-2xl font-extrabold">{locale.senior.callHelp}</h2>
            <p className="text-red-100 text-sm mt-1">
              Immediate help if someone tricked you into sending money or sharing an OTP.
            </p>
          </div>
        </Link>
      </div>

      {/* Golden Rules in Plain Language */}
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-3xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-3">
        <h2 className="text-xl font-extrabold">4 Simple Golden Rules</h2>
        <ul className="space-y-2.5 text-base font-medium text-slate-800 dark:text-slate-200">
          <li>1. Never tell anyone your OTP or UPI PIN on phone or WhatsApp.</li>
          <li>2. Police or Courts never arrest you on a video call (&ldquo;Digital Arrest&rdquo; is always a scam).</li>
          <li>3. Never scan a QR code or enter a PIN to receive money.</li>
          <li>4. Always pause and call a trusted family member before sending money in panic.</li>
        </ul>
      </div>
    </div>
  );
};
