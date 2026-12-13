import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PhoneCall, Scale, ScanEye } from 'lucide-react';
import { useApp } from '../context/AppContext';

export const AuthPage: React.FC = () => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login, register, enterGuestMode } = useApp();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register(fullName, email, password);
      }
      navigate('/');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Authentication failed. Please check your details.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-4">
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-3xl shadow-card border border-slate-200 dark:border-slate-700/80 p-7 space-y-5">
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-[#080D19] border border-[#6366F1] text-[#06B6D4] flex items-center justify-center mx-auto">
            <ScanEye className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {mode === 'login' ? 'Sign In to TruthLens' : 'Create TruthLens Account'}
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Detect. Verify. Explain. Protect. — Sign in to save analysis history, PDF reports, and threat reports, or continue in Guest Mode.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-[#080D19]">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError('');
            }}
            className={`py-2 rounded-lg text-sm font-bold ${
              mode === 'login' ? 'bg-[#6366F1] text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Login
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setError('');
            }}
            className={`py-2 rounded-lg text-sm font-bold ${
              mode === 'register' ? 'bg-[#6366F1] text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Register
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <div>
              <label className="block text-xs font-bold mb-1">Full Name</label>
              <input
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Sharma"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#080D19] text-sm"
              />
            </div>
          )}
          <div>
            <label className="block text-xs font-bold mb-1">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full px-3.5 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3.5 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-xl bg-[#6366F1] hover:bg-[#4F46E5] text-white font-bold text-sm disabled:opacity-50"
          >
            {submitting ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div className="pt-3 border-t border-slate-200 dark:border-slate-700/80 space-y-3 text-xs text-slate-500">
          <button
            type="button"
            onClick={() => {
              enterGuestMode();
              navigate('/');
            }}
            className="w-full py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#080D19]"
          >
            Continue in Guest Mode
          </button>
          <div className="flex items-center justify-between pt-1">
            <Link to="/emergency" className="inline-flex items-center gap-1 text-red-500 font-bold hover:underline">
              <PhoneCall className="w-3.5 h-3.5" /> Emergency Help (1930)
            </Link>
            <Link to="/laws" className="inline-flex items-center gap-1 text-[#06B6D4] font-semibold hover:underline">
              <Scale className="w-3.5 h-3.5" /> Cyber Laws
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
