import React, { useRef, useState } from 'react';
import { Image as ImageIcon, Loader2, Mic, ScanEye, Video } from 'lucide-react';
import api from '../services/api';
import { DetectionResultCard } from '../components/DetectionResultCard';
import type { DetectionResult } from '../types';

export const DeepfakeDetectorPage: React.FC = () => {
  const [mode, setMode] = useState<'video' | 'image' | 'audio'>('video');
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [job, setJob] = useState<DetectionResult | null>(null);
  const [result, setResult] = useState<DetectionResult | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const handleSelect = (f: File | null) => {
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setError('');
    setResult(null);
  };

  const runAnalysis = async () => {
    if (!file) return setError('Please upload a media file first.');
    setLoading(true);
    setError('');
    setResult(null);
    const form = new FormData();
    form.append('file', file);
    try {
      if (mode === 'image') {
        const res = await api.post<DetectionResult>('/detect/image', form);
        setResult(res.data);
        setLoading(false);
      } else if (mode === 'audio') {
        const res = await api.post<DetectionResult>('/detect/audio', form);
        setResult(res.data);
        setLoading(false);
      } else {
        const res = await api.post<DetectionResult>('/detect/video', form);
        setJob(res.data);
        if (res.data.job_id) {
          const poll = setInterval(async () => {
            const st = await api.get<DetectionResult>(`/detect/video/status/${res.data.job_id}`);
            setJob(st.data);
            if (st.data.status === 'completed' || st.data.status === 'failed') {
              clearInterval(poll);
              setResult(st.data);
              setLoading(false);
            }
          }, 1400);
        }
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Media analysis failed.');
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold flex items-center gap-2.5">
          <ScanEye className="w-7 h-7 text-[#06B6D4]" />
          Deepfake &amp; Digital Content Provenance Studio
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Evaluate video deepfakes, image tampering, synthetic voices, and C2PA/EXIF provenance while keeping Manipulation Risk independent of Fraud Risk.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          ['video', 'Video Deepfake', Video],
          ['image', 'Image Manipulation & Provenance', ImageIcon],
          ['audio', 'Audio / Voice Anti-Spoofing', Mic],
        ].map(([k, label, Icon]: any) => (
          <button
            key={k}
            type="button"
            onClick={() => {
              setMode(k);
              setFile(null);
              setPreview('');
              setResult(null);
            }}
            className={`px-4 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2 ${
              mode === k ? 'bg-[#6366F1] text-white' : 'bg-white dark:bg-[#172033] border border-slate-200 dark:border-slate-700'
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </div>

      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6 space-y-4">
        {error && <p className="text-sm text-red-500 font-medium">{error}</p>}
        <input
          type="file"
          accept={mode === 'video' ? '.mp4,.mov,.webm' : mode === 'image' ? '.jpg,.jpeg,.png,.webp' : '.mp3,.wav,.m4a,.ogg'}
          onChange={(e) => handleSelect(e.target.files?.[0] || null)}
          className="block w-full text-sm file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:bg-[#6366F1] file:text-white file:font-semibold"
        />

        {preview && mode === 'video' && <video ref={videoRef} src={preview} controls className="w-full max-h-72 rounded-xl bg-black" />}
        {preview && mode === 'image' && <img src={preview} alt="Preview" className="max-h-72 rounded-xl border border-slate-700" />}
        {preview && mode === 'audio' && <audio src={preview} controls className="w-full" />}

        <button
          type="button"
          onClick={runAnalysis}
          disabled={loading || !file}
          className="btn-senior px-6 py-3 rounded-xl bg-[#06B6D4] text-slate-950 font-bold inline-flex items-center gap-2 disabled:opacity-50"
        >
          {loading && <Loader2 className="w-4 h-4 animate-spin" />}
          {loading ? (job ? `${job.progress_stage} (${job.progress_percent}%)` : 'Analyzing Media...') : 'Run Dual-Risk Deepfake & Provenance Scan'}
        </button>
      </div>

      {result && (
        <DetectionResultCard
          result={result}
          onSeekTimestamp={(s) => {
            if (videoRef.current) {
              videoRef.current.currentTime = s;
              videoRef.current.play().catch(() => {});
            }
          }}
        />
      )}
    </div>
  );
};
