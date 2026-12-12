import React from 'react';

export const CyberShieldIllustration: React.FC<{ className?: string }> = ({ className = 'w-64 h-64' }) => (
  <svg viewBox="0 0 320 260" fill="none" xmlns="http://www.w3.org/2000/svg" className={className} aria-hidden="true">
    <circle cx="160" cy="130" r="106" fill="#5636B8" fillOpacity="0.08" />
    <circle cx="160" cy="130" r="78" stroke="#7655D6" strokeOpacity="0.22" strokeWidth="2" strokeDasharray="6 6" />
    <path
      d="M160 36L234 66V128C234 176 202 214 160 228C118 214 86 176 86 128V66L160 36Z"
      fill="#5636B8"
      fillOpacity="0.14"
      stroke="#5636B8"
      strokeWidth="4"
      strokeLinejoin="round"
    />
    <path
      d="M160 54L216 77V126C216 164 191 195 160 207C129 195 104 164 104 126V77L160 54Z"
      fill="#FFFFFF"
      stroke="#7655D6"
      strokeWidth="2.5"
    />
    <rect x="136" y="114" width="48" height="38" rx="8" fill="#5636B8" />
    <path d="M145 114V102C145 93.7 151.7 87 160 87C168.3 87 175 93.7 175 102V114" stroke="#5636B8" strokeWidth="5" strokeLinecap="round" />
    <circle cx="160" cy="131" r="5" fill="#FFFFFF" />
    <path d="M160 136V143" stroke="#FFFFFF" strokeWidth="3" strokeLinecap="round" />
    <circle cx="62" cy="84" r="16" fill="#FFFFFF" stroke="#7655D6" strokeWidth="2" />
    <path d="M56 84L60 88L68 80" stroke="#16A34A" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="258" cy="164" r="16" fill="#FFFFFF" stroke="#7655D6" strokeWidth="2" />
    <path d="M258 156V165M258 170H258.01" stroke="#D97706" strokeWidth="2.8" strokeLinecap="round" />
  </svg>
);
