import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Award, Bookmark, CheckCircle2, GraduationCap, Shield, Trash2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import api from '../services/api';
import { useApp } from '../context/AppContext';

export const ProfileDashboardPage: React.FC = () => {
  const { user, logout } = useApp();
  const [dashboard, setDashboard] = useState<any>(null);
  const [fbSubject, setFbSubject] = useState('');
  const [fbMessage, setFbMessage] = useState('');
  const [fbSent, setFbSent] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    api.get('/dashboard').then((r) => setDashboard(r.data)).catch(() => {});
  }, [user]);

  const handleFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/feedback', {
      category: 'general',
      subject: fbSubject,
      message: fbMessage,
    });
    setFbSubject('');
    setFbMessage('');
    setFbSent('Feedback submitted! Thank you.');
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm('Are you sure you want to permanently delete your SafeNet account and personal history?')) {
      return;
    }
    await api.delete('/auth/account');
    logout();
    navigate('/');
  };

  if (!user) {
    return (
      <div className="max-w-lg mx-auto safenet-card bg-white dark:bg-[#17192E] rounded-3xl shadow-card border border-purple-100 dark:border-slate-800 p-8 text-center space-y-4">
        <Shield className="w-12 h-12 text-[#5636B8] mx-auto" />
        <h1 className="text-2xl font-extrabold">Guest Mode Active</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Sign in or register to view your Personal Cyber Awareness Score, quiz history, saved safety tips, and detection history.
        </p>
        <Link to="/auth" className="inline-block px-6 py-3 rounded-xl bg-[#5636B8] text-white font-bold text-sm">
          Sign In / Register
        </Link>
      </div>
    );
  }

  const score = dashboard?.awareness_score;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
            {user.full_name}&apos;s Cyber Safety Dashboard
          </h1>
          <p className="text-sm text-slate-500">
            {user.email} · Role: {user.role.toUpperCase()} · Streak: 🔥 {dashboard?.learning_progress?.current_streak || user.current_streak} day(s)
          </p>
        </div>
        {user.role === 'admin' && (
          <Link to="/admin" className="px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-bold">
            Open Admin Dashboard
          </Link>
        )}
      </div>

      {/* Awareness Score Breakdown */}
      {score && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold flex items-center gap-2">
                <Award className="w-5 h-5 text-[#5636B8]" />
                Personal Cyber Awareness Score
              </h2>
              <span className="text-3xl font-extrabold text-[#5636B8] dark:text-[#A892F0]">
                {score.overall_score}/100
              </span>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between p-2.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                <span>Quiz Mastery (50% weight)</span>
                <strong>{score.components.quiz_mastery_50} / 50</strong>
              </div>
              <div className="flex justify-between p-2.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                <span>Completed Modules (30% weight)</span>
                <strong>{score.components.module_completion_30} / 30</strong>
              </div>
              <div className="flex justify-between p-2.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                <span>Consistency & Breadth (20% weight)</span>
                <strong>{score.components.consistency_and_breadth_20} / 20</strong>
              </div>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed">{score.formula_documentation}</p>
          </div>

          <div className="lg:col-span-7 safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-4">
            <h3 className="text-base font-bold">Category-Wise Quiz Performance</h3>
            {score.category_performance.length > 0 ? (
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={score.category_performance}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="average_score" fill="#5636B8" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-slate-500 py-8 text-center">
                Complete a cybersecurity quiz to see your category-wise chart, strengths, and recommended modules.
              </p>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-green-50 dark:bg-green-950/30">
                <p className="font-bold text-green-800 dark:text-green-300">Strengths</p>
                <p className="mt-1">{score.strengths.length ? score.strengths.join(', ') : 'Practice quizzes to build strengths'}</p>
              </div>
              <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30">
                <p className="font-bold text-amber-800 dark:text-amber-300">Areas to Improve</p>
                <p className="mt-1">{score.areas_for_improvement.length ? score.areas_for_improvement.join(', ') : 'None flagged yet'}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Quiz History & Bookmarked Tips */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-3">
          <h3 className="font-bold flex items-center gap-2">
            <GraduationCap className="w-5 h-5 text-[#5636B8]" />
            Recent Quiz History
          </h3>
          {dashboard?.quiz_history?.length ? (
            <div className="space-y-2 text-xs">
              {dashboard.quiz_history.map((q: any) => (
                <div key={q.id} className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800 flex justify-between">
                  <span>{q.category} ({q.difficulty})</span>
                  <strong>{q.correct_answers}/{q.total_questions} ({q.score_percent}%)</strong>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">No quiz attempts recorded yet.</p>
          )}
        </div>

        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-3">
          <h3 className="font-bold flex items-center gap-2">
            <Bookmark className="w-5 h-5 text-[#5636B8]" />
            Saved Safety Tips ({dashboard?.bookmarked_tips?.length || 0})
          </h3>
          {dashboard?.bookmarked_tips?.length ? (
            <div className="space-y-2 text-xs">
              {dashboard.bookmarked_tips.map((t: any) => (
                <div key={t.id} className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
                  <p className="font-bold">{t.title}</p>
                  <p className="text-slate-600 dark:text-slate-300 mt-0.5">{t.content}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-500">No bookmarked tips yet.</p>
          )}
        </div>
      </div>

      {/* Feedback & Account Deletion */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <form onSubmit={handleFeedback} className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-3">
          <h3 className="font-bold flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-[#5636B8]" />
            Send Feedback to SafeNet Team
          </h3>
          {fbSent && <p className="text-xs font-bold text-green-600">{fbSent}</p>}
          <input
            type="text"
            required
            value={fbSubject}
            onChange={(e) => setFbSubject(e.target.value)}
            placeholder="Subject"
            className="w-full px-3.5 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
          />
          <textarea
            rows={3}
            required
            value={fbMessage}
            onChange={(e) => setFbMessage(e.target.value)}
            placeholder="Share suggestions, bug reports, or educational requests..."
            className="w-full px-3.5 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
          />
          <button type="submit" className="px-4 py-2 rounded-xl bg-[#5636B8] text-white text-xs font-bold">
            Submit Feedback
          </button>
        </form>

        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-red-200 dark:border-red-900 p-6 flex flex-col justify-between space-y-4">
          <div>
            <h3 className="font-bold text-red-700 dark:text-red-400 flex items-center gap-2">
              <Trash2 className="w-5 h-5" />
              Account Privacy & Deletion
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5">
              Deleting your account permanently removes your profile, detection history, quiz attempts, and chat conversations from SafeNet.
            </p>
          </div>
          <button
            type="button"
            onClick={handleDeleteAccount}
            className="self-start px-4 py-2.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold"
          >
            Delete My Account
          </button>
        </div>
      </div>
    </div>
  );
};
