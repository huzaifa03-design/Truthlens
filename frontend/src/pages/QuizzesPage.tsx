import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertCircle, Award, CheckCircle2, GraduationCap, ShieldAlert, XCircle } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { QuizQuestion } from '../types';

export const QuizzesPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { user } = useApp();
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [category, setCategory] = useState(searchParams.get('category') || 'all');
  const [difficulty, setDifficulty] = useState('all');
  const [qType, setQType] = useState('all');
  const [quickMode, setQuickMode] = useState(false);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<any>(null);
  const [achievements, setAchievements] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadQuizzes = () => {
    setLoading(true);
    setError('');
    api
      .get<QuizQuestion[]>('/quizzes', {
        params: { category, difficulty, question_type: qType, limit: quickMode ? 5 : 100 },
      })
      .then((r) => {
        setQuestions(r.data);
        setAnswers({});
        setResult(null);
      })
      .catch(() => {
        setError('Unable to load quizzes from the SafeNet backend. Ensure the API server on port 8000 is running.');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadQuizzes();
    api.get('/achievements').then((r) => setAchievements(r.data)).catch(() => {});
  }, [category, difficulty, qType, quickMode, user]);

  const handleSelect = (qId: number, optIdx: number) => {
    if (result) return;
    setAnswers((prev) => ({ ...prev, [qId]: optIdx }));
  };

  const handleSubmit = async () => {
    const payloadAnswers = Object.entries(answers).map(([qId, idx]) => ({
      question_id: Number(qId),
      selected_option_index: idx,
    }));
    if (payloadAnswers.length === 0) {
      alert('Please answer at least one question before submitting.');
      return;
    }
    try {
      const res = await api.post('/quizzes/submit', {
        category,
        difficulty,
        answers: payloadAnswers,
      });
      setResult(res.data);
      api.get('/achievements').then((r) => setAchievements(r.data)).catch(() => {});
    } catch {}
  };

  const feedbackMap: Record<number, any> = {};
  if (result?.feedback) {
    for (const f of result.feedback) {
      feedbackMap[f.question_id] = f;
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
            <GraduationCap className="w-7 h-7 text-[#5636B8]" />
            Interactive Cybersecurity Quizzes & Scam Simulations
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            50+ original questions including simulated educational scam scenarios. No real credentials or transactions are ever used.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setQuickMode((m) => !m)}
            className={`text-xs font-bold px-3.5 py-2 rounded-xl border ${
              quickMode ? 'bg-[#5636B8] text-white border-[#5636B8]' : 'bg-white dark:bg-[#17192E] border-purple-200 dark:border-slate-700'
            }`}
          >
            {quickMode ? 'Quick Mode: 5 Questions' : 'Showing Full Bank'}
          </button>
          <div className="text-xs font-bold px-3.5 py-2 rounded-xl bg-purple-100 dark:bg-purple-900/40 text-[#5636B8] dark:text-purple-200">
            Loaded: {questions.length} Question(s)
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
        >
          {[
            'all',
            'OTP Scams',
            'UPI Fraud',
            'Phishing',
            'Digital Arrest',
            'QR Code Fraud',
            'Job Scams',
            'Investment Scams',
            'Deepfake Awareness',
            'Cyber Laws',
            'Device Safety',
            'Password Security',
            'Banking Fraud',
            'Social Media Safety',
            'Online Shopping Fraud',
            'Cybercrime Reporting',
          ].map((c) => (
            <option key={c} value={c}>
              {c === 'all' ? 'All Categories' : c}
            </option>
          ))}
        </select>

        <select
          value={difficulty}
          onChange={(e) => setDifficulty(e.target.value)}
          className="px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
        >
          <option value="all">All Difficulty Levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>

        <select
          value={qType}
          onChange={(e) => setQType(e.target.value)}
          className="px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-white dark:bg-[#17192E] text-sm"
        >
          <option value="all">All Question Types</option>
          <option value="mcq">Multiple Choice</option>
          <option value="true_false">True or False</option>
          <option value="scenario">Scenario-Based</option>
          <option value="identify_scam">Identify the Scam</option>
        </select>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center justify-between gap-3">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {error}
          </span>
          <button type="button" onClick={loadQuizzes} className="px-3 py-1 rounded-lg bg-red-600 text-white text-xs font-bold">
            Retry
          </button>
        </div>
      )}

      {loading && (
        <div className="p-8 text-center text-sm text-slate-500">Loading quiz questions...</div>
      )}

      {/* Quiz Result Banner */}
      {result && (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border-2 border-[#5636B8] p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-extrabold text-slate-900 dark:text-white">
                Quiz Score: {result.correct_answers} / {result.total_questions} ({result.score_percent}%)
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                {user
                  ? 'Attempt saved to your profile and Personal Cyber Awareness Score.'
                  : 'Sign in to save quiz scores and unlock achievement badges.'}
              </p>
            </div>
            <button
              type="button"
              onClick={loadQuizzes}
              className="px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-semibold"
            >
              Retake Quiz
            </button>
          </div>
          {result.newly_earned_badges?.length > 0 && (
            <div className="p-3 rounded-xl bg-green-50 dark:bg-green-950/30 text-green-800 dark:text-green-300 text-sm font-bold flex items-center gap-2">
              <Award className="w-5 h-5" />
              Unlocked Badge(s): {result.newly_earned_badges.join(', ')}
            </div>
          )}
        </div>
      )}

      {/* Question List */}
      {!loading && (
        <div className="space-y-4">
          {questions.map((q, idx) => {
            const fb = feedbackMap[q.id];
            return (
              <div
                key={q.id}
                className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6 space-y-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-bold text-[#5636B8] dark:text-purple-300">
                    Q{idx + 1} · {q.category} · {q.difficulty.toUpperCase()}
                  </span>
                  {q.is_educational_simulation && (
                    <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 font-bold inline-flex items-center gap-1">
                      <ShieldAlert className="w-3.5 h-3.5" /> Educational Simulation
                    </span>
                  )}
                </div>

                <p className="font-bold text-slate-900 dark:text-white text-base">{q.question_text}</p>

                {q.scenario_payload && (
                  <div className="p-4 rounded-xl bg-amber-50/70 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800 text-xs space-y-1">
                    {Object.entries(q.scenario_payload).map(([k, v]) => (
                      <p key={k}>
                        <strong className="uppercase">{k.replace(/_/g, ' ')}:</strong> {String(v)}
                      </p>
                    ))}
                  </div>
                )}

                <div className="space-y-2">
                  {q.options.map((opt, optIdx) => {
                    const chosen = answers[q.id] === optIdx;
                    let cls =
                      'border-purple-200 dark:border-slate-700 hover:bg-[#F8F7FF] dark:hover:bg-slate-800';
                    if (fb) {
                      if (optIdx === fb.correct_option_index) {
                        cls = 'border-green-500 bg-green-50 dark:bg-green-950/30 font-semibold';
                      } else if (chosen && !fb.is_correct) {
                        cls = 'border-red-500 bg-red-50 dark:bg-red-950/30';
                      }
                    } else if (chosen) {
                      cls = 'border-[#5636B8] bg-purple-50 dark:bg-purple-950/40 font-semibold';
                    }

                    return (
                      <button
                        key={optIdx}
                        type="button"
                        onClick={() => handleSelect(q.id, optIdx)}
                        className={`w-full text-left px-4 py-3 rounded-xl border text-sm transition-colors flex items-center justify-between gap-2 ${cls}`}
                      >
                        <span>{opt}</span>
                        {fb && optIdx === fb.correct_option_index && <CheckCircle2 className="w-4 h-4 text-green-600 shrink-0" />}
                        {fb && chosen && !fb.is_correct && <XCircle className="w-4 h-4 text-red-600 shrink-0" />}
                      </button>
                    );
                  })}
                </div>

                {fb && (
                  <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 text-xs text-slate-700 dark:text-slate-200">
                    <strong>Explanation:</strong> {fb.explanation}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {!loading && !result && questions.length > 0 && (
        <div className="sticky bottom-4 flex justify-center">
          <button
            type="button"
            onClick={handleSubmit}
            className="btn-senior px-8 py-3.5 rounded-2xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-bold shadow-xl"
          >
            Submit Answered Questions ({Object.keys(answers).length} / {questions.length})
          </button>
        </div>
      )}

      {/* Achievement Badges */}
      {achievements.length > 0 && (
        <section className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6">
          <h2 className="text-lg font-bold mb-3 flex items-center gap-2">
            <Award className="w-5 h-5 text-[#5636B8]" />
            Achievement Badges
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {achievements.map((a) => (
              <div
                key={a.id}
                className={`p-3.5 rounded-xl border text-xs ${
                  a.earned
                    ? 'bg-purple-50 dark:bg-purple-950/30 border-[#5636B8]'
                    : 'bg-slate-50 dark:bg-slate-800/40 border-slate-200 dark:border-slate-700 opacity-65'
                }`}
              >
                <p className="font-bold text-slate-900 dark:text-white">{a.name}</p>
                <p className="text-slate-600 dark:text-slate-300 mt-1">{a.description}</p>
                <p className="mt-1.5 font-bold text-[#5636B8]">{a.earned ? '✓ Earned' : 'Locked'}</p>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
};
