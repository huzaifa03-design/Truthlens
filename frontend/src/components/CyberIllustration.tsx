import React from 'react';

export const CyberShieldIllustration: React.FC<{ className?: string }> = ({ className = 'w-64 h-64' }) => (
  <svg viewBox="0 0 340 270" fill="none" xmlns="http://www.w3.org/2000/svg" className={className} aria-hidden="true">
    <circle cx="170" cy="135" r="112" fill="#6366F1" fillOpacity="0.1" />
    <circle cx="170" cy="135" r="84" stroke="#06B6D4" strokeOpacity="0.35" strokeWidth="2" strokeDasharray="6 6" />
    <path
      d="M170 36L246 68V132C246 182 213 220 170 234C127 220 94 182 94 132V68L170 36Z"
      fill="#111827"
      stroke="#6366F1"
      strokeWidth="3.5"
      strokeLinejoin="round"
    />
    {/* Digital Lens Ring */}
    <circle cx="170" cy="132" r="40" fill="#172033" stroke="#06B6D4" strokeWidth="3" />
    <circle cx="170" cy="132" r="22" fill="#6366F1" fillOpacity="0.25" stroke="#6366F1" strokeWidth="2.5" />
    <circle cx="170" cy="132" r="8" fill="#06B6D4" />
    <path d="M198 160L220 182" stroke="#06B6D4" strokeWidth="4.5" strokeLinecap="round" />
    {/* Modality Nodes */}
    <circle cx="62" cy="84" r="16" fill="#172033" stroke="#22C55E" strokeWidth="2" />
    <path d="M56 84L60 88L68 80" stroke="#22C55E" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="278" cy="176" r="16" fill="#172033" stroke="#F59E0B" strokeWidth="2" />
    <path d="M278 168V177M278 182H278.01" stroke="#F59E0B" strokeWidth="2.8" strokeLinecap="round" />
  </svg>
);
