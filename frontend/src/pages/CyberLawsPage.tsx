import React, { useEffect, useState } from 'react';
import { ExternalLink, Scale, Search } from 'lucide-react';
import api from '../services/api';
import type { CyberLaw } from '../types';

export const CyberLawsPage: React.FC = () => {
  const [laws, setLaws] = useState<CyberLaw[]>([]);
  const [disclaimer, setDisclaimer] = useState('');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');

  useEffect(() => {
    api
      .get('/laws', { params: { category, search: search || undefined } })
      .then((r) => {
        setLaws(r.data.laws || []);
        setDisclaimer(r.data.disclaimer || '');
      })
      .catch(() => {});
  }, [category, search]);

  const categories = [
    'all',
    'Computer & Data Offences',
    'Identity & Impersonation',
    'Privacy & Data Protection',
    'Banking & Payment Guidelines',
    'Cybersecurity Governance',
    'Consumer & E-Commerce Protection',
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
          <Scale className="w-7 h-7 text-[#5636B8]" />
          Indian Cyber Laws & Digital Safety Regulations
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Understand key provisions of the IT Act 2000, DPDP Act 2023, RBI guidelines, CERT-In directions, and Consumer Protection Act 2019 in simple language.
        </p>
      </div>

      {disclaimer && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-200 font-medium">
          <strong>Legal Awareness Disclaimer:</strong> {disclaimer}
        </div>
      )}

      {/* Search & Category Filter */}
      <div className="flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by law, section (e.g. 66D, DPDP, RBI), or keyword..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm font-medium"
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              {c === 'all' ? 'All Categories' : c}
            </option>
          ))}
        </select>
      </div>

      {/* Law Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {laws.map((law) => (
          <div
            key={law.id}
            className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 flex flex-col justify-between space-y-4"
          >
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="px-3 py-1 rounded-full bg-purple-100 dark:bg-purple-900/40 text-[#5636B8] dark:text-purple-200 text-xs font-bold">
                  {law.section_code}
                </span>
                <span className="text-xs text-slate-500">{law.category}</span>
              </div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">{law.title}</h2>
              <div>
                <p className="text-xs font-bold uppercase text-slate-500">Simple Explanation</p>
                <p className="text-sm text-slate-700 dark:text-slate-200 mt-0.5">{law.simple_explanation}</p>
              </div>
              <div className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70">
                <p className="text-xs font-bold text-[#5636B8] dark:text-purple-300">Example Scenario</p>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{law.example_scenario}</p>
              </div>
              <div>
                <p className="text-xs font-bold uppercase text-slate-500">Applicability</p>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{law.applicability}</p>
              </div>
              {law.fraud_categories?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {law.fraud_categories.map((fc) => (
                    <span
                      key={fc}
                      className="text-[11px] px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                    >
                      {fc}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="pt-3 border-t border-purple-100 dark:border-slate-800 flex items-center justify-between text-xs">
              <span className="text-slate-500">Last verified: {law.last_verified_date}</span>
              <a
                href={law.official_source_url}
                target="_blank"
                rel="noreferrer"
                className="font-bold text-[#5636B8] hover:underline inline-flex items-center gap-1"
              >
                Official Source <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
