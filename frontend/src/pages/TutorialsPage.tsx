import React, { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  PlayCircle,
  Search,
} from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { Tutorial } from '../types';

const BACKEND_ORIGIN =
  typeof window !== 'undefined' && window.location.port === '8000'
    ? ''
    : (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api').replace(/\/api\/?$/, '');

function resolveMediaUrl(url?: string | null): string {
  if (!url) return '';
  if (url.startsWith('http://') || url.startsWith('https://')) return url;
  return `${BACKEND_ORIGIN}${url.startsWith('/') ? '' : '/'}${url}`;
}

function extractPortalUrl(sourceName: string): string | null {
  const match = sourceName.match(/https?:\/\/[^\s)]+/i);
  return match ? match[0] : null;
}

export const TutorialsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const highlightSlug = searchParams.get('highlight');
  const { user } = useApp();
  const [tutorials, setTutorials] = useState<Tutorial[]>([]);
  const [selected, setSelected] = useState<Tutorial | null>(null);
  const [category, setCategory] = useState('all');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [durationSec, setDurationSec] = useState<number>(18);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const loadTutorials = () => {
    setLoading(true);
    setError('');
    api
      .get<Tutorial[]>('/tutorials', { params: { category, search: search || undefined } })
      .then((r) => {
        setTutorials(r.data);
        if (highlightSlug) {
          const match = r.data.find((t) => t.slug === highlightSlug);
          if (match) setSelected(match);
        } else if (r.data.length > 0) {
          setSelected((prev) => (prev ? r.data.find((t) => t.id === prev.id) || r.data[0] : r.data[0]));
        } else {
          setSelected(null);
        }
      })
      .catch(() => {
        setError('Unable to load tutorials from the SafeNet backend. Ensure the API server on port 8000 is running.');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadTutorials();
  }, [category, search, user]);

  const markProgress = async (tut: Tutorial, watchPercent: number, completed: boolean) => {
    if (!user) return;
    try {
      await api.post('/tutorials/progress', {
        tutorial_id: tut.id,
        watch_percent: watchPercent,
        completed,
      });
      setTutorials((prev) =>
        prev.map((t) => (t.id === tut.id ? { ...t, watch_percent: completed ? 100 : watchPercent, completed } : t))
      );
      setSelected((prev) =>
        prev && prev.id === tut.id ? { ...prev, watch_percent: completed ? 100 : watchPercent, completed } : prev
      );
    } catch {}
  };

  const seekToRatio = (ratio: number) => {
    if (!videoRef.current) return;
    const dur = videoRef.current.duration || durationSec;
    videoRef.current.currentTime = Math.max(0, dur * ratio);
    videoRef.current.play().catch(() => {});
  };

  const categories = [
    'all',
    'Phishing attacks',
    'OTP scams',
    'UPI fraud',
    'QR code fraud',
    'Digital arrest scams',
    'Online job scams',
    'Investment scams',
    'Deepfake awareness',
    'Social media safety',
    'Password security',
    'Online shopping fraud',
    'Cybercrime reporting',
  ];

  const isPlayableVideo = (url: string) => /\.(mp4|webm|ogg)(\?|$)/i.test(url);
  const selectedVideoSrc = resolveMediaUrl(selected?.video_url);
  const selectedThumbSrc = resolveMediaUrl(selected?.thumbnail_url);
  const selectedVttSrc = selectedVideoSrc ? selectedVideoSrc.replace(/\.mp4(\?.*)?$/i, '.vtt') : '';
  const officialPortal = selected ? extractPortalUrl(selected.source_name) : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
          <BookOpen className="w-7 h-7 text-[#5636B8]" />
          Cybersecurity Explainer Video Library
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Short interactive explainer videos with voice narration, closed captions, chapter jumps, and verified official awareness links.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search tutorials..."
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
              {c === 'all' ? 'All 12 Categories' : c}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center justify-between gap-3">
          <span className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {error}
          </span>
          <button type="button" onClick={loadTutorials} className="px-3 py-1 rounded-lg bg-red-600 text-white text-xs font-bold">
            Retry
          </button>
        </div>
      )}

      {loading && (
        <div className="p-8 text-center text-sm text-slate-500">Loading cybersecurity video tutorials...</div>
      )}

      {/* Video Player Panel */}
      {!loading && selected && (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-200 dark:border-slate-800 p-6 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <span className="text-xs font-bold uppercase text-[#5636B8] dark:text-purple-300">
                {selected.category} · {selected.difficulty} · Interactive Short Video
              </span>
              <h2 className="text-xl font-extrabold text-slate-900 dark:text-white mt-1">
                {selected.title}
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">{selected.description}</p>
            </div>
            <div className="flex flex-wrap gap-2">
              {selected.completed ? (
                <span className="px-3 py-1.5 rounded-xl bg-green-100 text-green-800 text-xs font-bold inline-flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" /> Completed
                </span>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    if (!user) {
                      alert('Please sign in to save your tutorial completion progress.');
                      return;
                    }
                    markProgress(selected, 100, true);
                  }}
                  className="px-4 py-2 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white text-xs font-bold"
                >
                  Mark as Completed
                </button>
              )}
            </div>
          </div>

          {isPlayableVideo(selectedVideoSrc) ? (
            <div className="space-y-3">
              <div className="rounded-2xl overflow-hidden bg-black border border-purple-200 dark:border-slate-700">
                <video
                  key={selectedVideoSrc}
                  ref={videoRef}
                  src={selectedVideoSrc}
                  poster={selectedThumbSrc || undefined}
                  controls
                  playsInline
                  crossOrigin="anonymous"
                  onLoadedMetadata={(e) => setDurationSec((e.target as HTMLVideoElement).duration || 18)}
                  onEnded={() => markProgress(selected, 100, true)}
                  className="w-full max-h-[430px] mx-auto"
                >
                  {selectedVttSrc && (
                    <track kind="captions" src={selectedVttSrc} srcLang="en" label="English Captions" default />
                  )}
                </video>
              </div>

              {/* Interactive Chapter Jump Controls */}
              <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-bold text-slate-600 dark:text-slate-300">Jump to Scene:</span>
                  {[
                    ['1. Overview', 0.0],
                    ['2. Scam Example', 0.24],
                    ['3. Safety Rules', 0.54],
                    ['4. Report 1930', 0.83],
                  ].map(([label, ratio]) => (
                    <button
                      key={String(label)}
                      type="button"
                      onClick={() => seekToRatio(Number(ratio))}
                      className="px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-purple-200 dark:border-slate-700 font-semibold text-[#5636B8] dark:text-purple-300 hover:bg-purple-50"
                    >
                      {label}
                    </button>
                  ))}
                </div>

                <div className="flex flex-wrap items-center gap-3 text-xs">
                  {officialPortal && (
                    <a
                      href={officialPortal}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-[#5636B8] hover:underline"
                    >
                      Official Resource <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                  {selected.related_quiz_category && (
                    <Link
                      to={`/quizzes?category=${encodeURIComponent(selected.related_quiz_category)}`}
                      className="px-3.5 py-1.5 rounded-xl bg-[#5636B8] text-white font-bold"
                    >
                      Take Related Quiz →
                    </Link>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="p-6 rounded-2xl bg-[#1A1238] text-white space-y-3">
              <p className="text-sm">{selected.transcript_summary || selected.description}</p>
              <a
                href={selected.video_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-purple-200 underline text-xs font-bold"
              >
                Open Official Portal ({selected.source_name}) <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          )}
        </div>
      )}

      {/* Tutorial Cards Grid with Thumbnails */}
      {!loading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {tutorials.map((t) => {
            const thumb = resolveMediaUrl(t.thumbnail_url);
            return (
              <div
                key={t.id}
                onClick={() => setSelected(t)}
                className={`safenet-card cursor-pointer bg-white dark:bg-[#17192E] rounded-2xl shadow-card border overflow-hidden transition-all hover:border-[#5636B8] flex flex-col ${
                  selected?.id === t.id ? 'border-[#5636B8] ring-2 ring-[#5636B8]/20' : 'border-purple-100 dark:border-slate-800'
                }`}
              >
                <div className="relative h-40 bg-[#14122C] flex items-center justify-center overflow-hidden">
                  {thumb ? (
                    <img src={thumb} alt={t.title} className="w-full h-full object-cover" />
                  ) : null}
                  <div className="absolute inset-0 bg-black/25 flex items-center justify-center">
                    <PlayCircle className="w-12 h-12 text-white/90 drop-shadow" />
                  </div>
                  <span className="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-full bg-[#5636B8] text-white text-[11px] font-bold">
                    {t.category}
                  </span>
                  {t.completed && (
                    <span className="absolute top-2.5 right-2.5 px-2 py-0.5 rounded-full bg-green-600 text-white text-[11px] font-bold inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> Done
                    </span>
                  )}
                </div>
                <div className="p-4 flex-1 flex flex-col justify-between">
                  <div>
                    <h3 className="font-bold text-slate-900 dark:text-white text-sm line-clamp-2">{t.title}</h3>
                    <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">{t.description}</p>
                  </div>
                  <div className="mt-3 pt-2 border-t border-purple-50 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                    <span className="truncate max-w-[70%]">{t.source_name.replace(/\s*\(https?:\/\/.*\)/, '')}</span>
                    <span>{t.difficulty}</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
