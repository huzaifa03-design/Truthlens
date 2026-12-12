import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';

export const AuthPage: React.FC = () => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login, register } = useApp();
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
      navigate('/profile');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Authentication failed. Please check your details.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-6">
      <div className="safenet-card bg-white dark:bg-[#17192E] rounded-3xl shadow-card border border-purple-100 dark:border-slate-800 p-7 space-y-5">
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-[#5636B8] text-white flex items-center justify-center mx-auto">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">
            {mode === 'login' ? 'Sign In to SafeNet' : 'Create SafeNet Account'}
          </h1>
          <p className="text-xs text-slate-500">
            Save your scan history, awareness score, bookmarks, and preferences. Or continue without signing in via Guest Mode.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError('');
            }}
            className={`py-2 rounded-lg text-sm font-bold ${
              mode === 'login' ? 'bg-[#5636B8] text-white' : 'text-slate-600 dark:text-slate-300'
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
              mode === 'register' ? 'bg-[#5636B8] text-white' : 'text-slate-600 dark:text-slate-300'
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
                className="w-full px-3.5 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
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
            className="w-full py-3 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-bold text-sm disabled:opacity-50"
          >
            {submitting ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div className="pt-3 border-t border-purple-100 dark:border-slate-800 space-y-2 text-xs text-slate-500">
          <button
            type="button"
            onClick={() => navigate('/')}
            className="w-full py-2 rounded-xl border border-purple-200 dark:border-slate-700 font-semibold text-slate-700 dark:text-slate-200 hover:bg-purple-50 dark:hover:bg-slate-800"
          >
            Continue in Guest Mode
          </button>
          <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-[11px] space-y-0.5">
            <p className="font-bold">Seeded Local Evaluation Accounts:</p>
            <p>User: <code>demo@safenet.example.com</code> / <code>Demo@SafeNet2026!</code></p>
            <p>Admin: <code>admin@safenet.example.com</code> / <code>Admin@SafeNet2026!</code></p>
          </div>
        </div>
      </div>
    </div>
  );
};
