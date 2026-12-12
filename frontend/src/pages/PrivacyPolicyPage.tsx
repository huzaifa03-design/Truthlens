import React from 'react';
import { ShieldCheck } from 'lucide-react';

export const PrivacyPolicyPage: React.FC = () => (
  <div className="max-w-3xl mx-auto safenet-card bg-white dark:bg-[#17192E] rounded-3xl shadow-card border border-purple-100 dark:border-slate-800 p-8 space-y-5 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
    <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
      <ShieldCheck className="w-7 h-7 text-[#5636B8]" />
      SafeNet Privacy Policy & AI Limitations Disclaimer
    </h1>
    <section className="space-y-1.5">
      <h2 className="font-bold text-slate-900 dark:text-white">1. Media & Data Privacy</h2>
      <p>
        SafeNet does not store raw uploaded images or videos by default. Temporary uploaded video files and extracted audio streams are automatically deleted right after analysis unless you explicitly opt in to retention.
      </p>
    </section>
    <section className="space-y-1.5">
      <h2 className="font-bold text-slate-900 dark:text-white">2. Safe Threat Inspection (No Auto-Execution)</h2>
      <p>
        SafeNet never executes uploaded files, never visits suspicious URLs in your browser, blocks private/internal SSRF targets, and never initiates UPI or banking payments.
      </p>
    </section>
    <section className="space-y-1.5">
      <h2 className="font-bold text-slate-900 dark:text-white">3. External AI & Reputation Consent</h2>
      <p>
        Third-party LLM providers or URL reputation services are strictly optional and are never invoked without your explicit runtime consent and backend environment configuration.
      </p>
    </section>
    <section className="space-y-1.5">
      <h2 className="font-bold text-slate-900 dark:text-white">4. Limitations of AI Fraud Detection & Legal Information</h2>
      <p>
        AI models and heuristic rules can produce false positives or false negatives. A &ldquo;Low Risk&rdquo; result does not guarantee safety, and an &ldquo;Inconclusive&rdquo; deepfake check means the model or face evidence was insufficient. Legal summaries are provided for general cybersecurity awareness and are not professional legal advice.
      </p>
    </section>
  </div>
);
