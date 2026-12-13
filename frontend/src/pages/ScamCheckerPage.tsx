import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BrowserQRCodeReader } from '@zxing/browser';
import {
  AlertCircle,
  Camera,
  CameraOff,
  FileText,
  Image as ImageIcon,
  Link2,
  Loader2,
  Mic,
  QrCode,
  ShieldAlert,
  Upload,
  Video,
} from 'lucide-react';
import api from '../services/api';
import { DetectionResultCard } from '../components/DetectionResultCard';
import type { DetectionResult } from '../types';

type TabKey = 'url' | 'text' | 'image' | 'video' | 'audio' | 'qr';

const TABS: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: 'url', label: 'URL', icon: <Link2 className="w-4 h-4" /> },
  { key: 'text', label: 'Text Message', icon: <FileText className="w-4 h-4" /> },
  { key: 'image', label: 'Image', icon: <ImageIcon className="w-4 h-4" /> },
  { key: 'video', label: 'Video', icon: <Video className="w-4 h-4" /> },
  { key: 'audio', label: 'Audio', icon: <Mic className="w-4 h-4" /> },
  { key: 'qr', label: 'QR Code', icon: <QrCode className="w-4 h-4" /> },
];

export const ScamCheckerPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = (searchParams.get('tab') as TabKey) || 'url';
  const [activeTab, setActiveTab] = useState<TabKey>(
    ['url', 'text', 'image', 'video', 'audio', 'qr'].includes(initialTab) ? initialTab : 'url'
  );

  useEffect(() => {
    const t = searchParams.get('tab') as TabKey;
    if (t && ['url', 'text', 'image', 'video', 'audio', 'qr'].includes(t)) {
      setActiveTab(t);
    }
  }, [searchParams]);

  const switchTab = (tab: TabKey) => {
    setActiveTab(tab);
    setSearchParams({ tab });
    setError('');
  };

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<DetectionResult | null>(null);

  // URL
  const [urlInput, setUrlInput] = useState('');
  const [checkReputation, setCheckReputation] = useState(false);
  const [urlConsent, setUrlConsent] = useState(false);

  // Text
  const [textInput, setTextInput] = useState('');
  const [textChannel, setTextChannel] = useState('sms');

  // Image
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState('');

  // Video
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [videoPreview, setVideoPreview] = useState('');
  const [videoDuration, setVideoDuration] = useState<number | null>(null);
  const [videoLang, setVideoLang] = useState('');
  const [videoRetentionConsent, setVideoRetentionConsent] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [videoJob, setVideoJob] = useState<DetectionResult | null>(null);
  const videoPlayerRef = useRef<HTMLVideoElement | null>(null);

  // Audio
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioPreview, setAudioPreview] = useState('');
  const [audioLang, setAudioLang] = useState('');

  // QR
  const [qrManualInput, setQrManualInput] = useState('');
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const qrVideoRef = useRef<HTMLVideoElement | null>(null);
  const qrControlsRef = useRef<{ stop: () => void } | null>(null);

  useEffect(() => {
    return () => stopCameraScanner();
  }, []);

  const stopCameraScanner = () => {
    if (qrControlsRef.current) {
      try {
        qrControlsRef.current.stop();
      } catch {}
      qrControlsRef.current = null;
    }
    setCameraActive(false);
  };

  const handleUrlSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!urlInput.trim()) return setError('Please paste a URL to analyze.');
    if (checkReputation && !urlConsent) return setError('Please confirm consent before external reputation lookup.');
    setLoading(true);
    try {
      const res = await api.post<DetectionResult>('/detect/url', {
        url: urlInput.trim(),
        check_reputation: checkReputation,
        external_consent: urlConsent,
      });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'URL analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleTextSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (textInput.trim().length < 3) return setError('Please enter at least 3 characters.');
    setLoading(true);
    try {
      const res = await api.post<DetectionResult>('/detect/text', {
        text: textInput.trim(),
        channel: textChannel,
      });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Text analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const onSelectImage = (file: File | null) => {
    if (!file) return;
    if (!/\.(jpe?g|png|webp)$/i.test(file.name)) return setError('Allowed image formats: JPG, JPEG, PNG, WEBP.');
    if (file.size > 10 * 1024 * 1024) return setError('Image file exceeds 10 MB limit.');
    setError('');
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const handleImageSubmit = async () => {
    if (!imageFile) return setError('Please select or drop an image first.');
    setLoading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', imageFile);
      const res = await api.post<DetectionResult>('/detect/image', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Image analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const onSelectVideo = (file: File | null) => {
    if (!file) return;
    if (!/\.(mp4|mov|webm)$/i.test(file.name)) return setError('Allowed video formats: MP4, MOV, WEBM.');
    if (file.size > 50 * 1024 * 1024) return setError('Video file exceeds 50 MB size limit.');
    setError('');
    setVideoFile(file);
    const url = URL.createObjectURL(file);
    setVideoPreview(url);
    const vid = document.createElement('video');
    vid.preload = 'metadata';
    vid.onloadedmetadata = () => {
      setVideoDuration(Math.round(vid.duration));
      if (vid.duration > 60) setError(`Video duration (${Math.round(vid.duration)}s) exceeds 60s limit.`);
    };
    vid.src = url;
  };

  const handleVideoSubmit = async () => {
    if (!videoFile) return setError('Please select a video file.');
    if (videoDuration && videoDuration > 60) return setError('Video exceeds 60s limit.');
    setLoading(true);
    setError('');
    setUploadProgress(0);
    setVideoJob(null);
    setResult(null);

    try {
      const form = new FormData();
      form.append('file', videoFile);
      if (videoLang) form.append('language_hint', videoLang);
      form.append('retention_consented', String(videoRetentionConsent));

      const res = await api.post<DetectionResult>('/detect/video', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (evt.total) setUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        },
      });
      const initialJob = res.data;
      setVideoJob(initialJob);
      if (initialJob.job_id) {
        const poll = setInterval(async () => {
          try {
            const st = await api.get<DetectionResult>(`/detect/video/status/${initialJob.job_id}`);
            setVideoJob(st.data);
            if (st.data.status === 'completed' || st.data.status === 'failed') {
              clearInterval(poll);
              setResult(st.data);
              setLoading(false);
            }
          } catch {
            clearInterval(poll);
            setLoading(false);
            setError('Lost connection while polling video analysis status.');
          }
        }, 1500);
      } else {
        setResult(initialJob);
        setLoading(false);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Video upload failed.');
      setLoading(false);
    }
  };

  const onSelectAudio = (file: File | null) => {
    if (!file) return;
    if (!/\.(mp3|wav|m4a|ogg)$/i.test(file.name)) return setError('Allowed audio formats: MP3, WAV, M4A, OGG.');
    if (file.size > 25 * 1024 * 1024) return setError('Audio file exceeds 25 MB limit.');
    setError('');
    setAudioFile(file);
    setAudioPreview(URL.createObjectURL(file));
  };

  const handleAudioSubmit = async () => {
    if (!audioFile) return setError('Please choose an MP3, WAV, M4A, or OGG audio file.');
    setLoading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', audioFile);
      if (audioLang) form.append('language_hint', audioLang);
      const res = await api.post<DetectionResult>('/detect/audio', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Audio analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const startCameraScanner = async () => {
    setCameraError('');
    setError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError('Camera access is not supported in this browser.');
      return;
    }
    try {
      setCameraActive(true);
      const reader = new BrowserQRCodeReader();
      setTimeout(async () => {
        if (!qrVideoRef.current) return;
        try {
          const controls = await reader.decodeFromVideoDevice(undefined, qrVideoRef.current, async (scanRes) => {
            if (scanRes) {
              const text = scanRes.getText();
              stopCameraScanner();
              setQrManualInput(text);
              await analyzeQrText(text);
            }
          });
          qrControlsRef.current = controls;
        } catch (err: any) {
          setCameraError(err?.message || 'Camera permission denied.');
          setCameraActive(false);
        }
      }, 150);
    } catch {
      setCameraError('Unable to start camera scanner.');
      setCameraActive(false);
    }
  };

  const analyzeQrText = async (payload: string) => {
    if (!payload.trim()) return setError('Enter or decode a QR payload first.');
    setLoading(true);
    setError('');
    try {
      const res = await api.post<DetectionResult>('/detect/qr', { payload: payload.trim() });
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'QR payload analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleQrImageUpload = async (file: File | null) => {
    if (!file) return;
    setLoading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.post<DetectionResult>('/detect/qr/image', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
      if (res.data.metadata?.decoded_payload) setQrManualInput(res.data.metadata.decoded_payload);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'No readable QR code found in image.');
    } finally {
      setLoading(false);
    }
  };

  const seekVideoTo = (sec: number) => {
    if (videoPlayerRef.current) {
      videoPlayerRef.current.currentTime = sec;
      videoPlayerRef.current.play().catch(() => {});
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold flex items-center gap-2.5">
          <ShieldAlert className="w-7 h-7 text-[#6366F1]" />
          TruthLens Multimodal Scam &amp; Manipulation Checker
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Verify URLs, messages, images, videos, audio recordings, and QR codes with independent Fraud &amp; Manipulation Risk Assessments.
        </p>
      </div>

      {/* Six Tabs */}
      <div className="flex flex-wrap gap-2 bg-white dark:bg-[#172033] p-2 rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => switchTab(tab.key)}
            className={`btn-senior flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold transition-colors ${
              activeTab === tab.key
                ? 'bg-[#6366F1] text-white shadow-sm'
                : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#111827]'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Panel */}
      <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-6">
        {error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-red-500 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {activeTab === 'url' && (
          <form onSubmit={handleUrlSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-bold mb-1.5">Paste Suspicious Website URL</label>
              <input
                type="text"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://example.com/login"
                className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
              />
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#111827] text-xs space-y-2">
              <label className="flex items-center gap-2 font-semibold">
                <input type="checkbox" checked={checkReputation} onChange={(e) => setCheckReputation(e.target.checked)} />
                Optional: Query configured URL reputation API
              </label>
              {checkReputation && (
                <label className="flex items-center gap-2 pl-5">
                  <input type="checkbox" checked={urlConsent} onChange={(e) => setUrlConsent(e.target.checked)} />
                  I consent to sending this URL to the configured external reputation service.
                </label>
              )}
            </div>
            <button type="submit" disabled={loading} className="btn-senior px-6 py-3 rounded-xl bg-[#6366F1] text-white font-semibold inline-flex items-center gap-2">
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Analyzing URL...' : 'Analyze URL'}
            </button>
          </form>
        )}

        {activeTab === 'text' && (
          <form onSubmit={handleTextSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-bold mb-1.5">Message Channel</label>
                <select
                  value={textChannel}
                  onChange={(e) => setTextChannel(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
                >
                  <option value="sms">SMS</option>
                  <option value="whatsapp">WhatsApp</option>
                  <option value="telegram">Telegram</option>
                  <option value="email">Email</option>
                  <option value="social">Social Media</option>
                </select>
              </div>
            </div>
            <textarea
              rows={5}
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="Paste SMS, WhatsApp, Telegram, email, or social post..."
              className="w-full px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
            />
            <button type="submit" disabled={loading} className="btn-senior px-6 py-3 rounded-xl bg-[#6366F1] text-white font-semibold inline-flex items-center gap-2">
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Analyzing Message...' : 'Analyze Message'}
            </button>
          </form>
        )}

        {activeTab === 'image' && (
          <div className="space-y-4">
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                onSelectImage(e.dataTransfer.files?.[0] || null);
              }}
              className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-8 text-center bg-slate-50 dark:bg-[#111827]"
            >
              <Upload className="w-8 h-8 text-[#06B6D4] mx-auto mb-2" />
              <p className="text-sm font-semibold">Drag &amp; drop an image (JPG, JPEG, PNG, WEBP · Max 10 MB)</p>
              <label className="mt-4 inline-block px-4 py-2 rounded-xl bg-[#6366F1] text-white text-sm font-semibold cursor-pointer">
                Choose Image File
                <input type="file" accept=".jpg,.jpeg,.png,.webp" className="hidden" onChange={(e) => onSelectImage(e.target.files?.[0] || null)} />
              </label>
            </div>
            {imagePreview && (
              <div className="flex flex-col sm:flex-row gap-4 items-start">
                <img src={imagePreview} alt="Preview" className="w-48 h-48 object-contain rounded-xl border border-slate-700 bg-black/20" />
                <div className="space-y-2">
                  <p className="text-sm font-bold">{imageFile?.name}</p>
                  <button type="button" onClick={handleImageSubmit} disabled={loading} className="btn-senior px-6 py-3 rounded-xl bg-[#6366F1] text-white font-semibold inline-flex items-center gap-2">
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    {loading ? 'Running OCR, Provenance & Forensics...' : 'Scan Image'}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'video' && (
          <div className="space-y-4">
            <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-6 text-center bg-slate-50 dark:bg-[#111827]">
              <Video className="w-8 h-8 text-[#06B6D4] mx-auto mb-2" />
              <p className="text-sm font-semibold">Upload Video (MP4, MOV, WEBM · Max 60s · Max 50 MB)</p>
              <label className="mt-4 inline-block px-4 py-2 rounded-xl bg-[#6366F1] text-white text-sm font-semibold cursor-pointer">
                Choose Video File
                <input type="file" accept=".mp4,.mov,.webm" className="hidden" onChange={(e) => onSelectVideo(e.target.files?.[0] || null)} />
              </label>
            </div>
            {videoPreview && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
                <video ref={videoPlayerRef} src={videoPreview} controls className="w-full rounded-xl bg-black max-h-64" />
                <div className="space-y-3">
                  <p className="text-sm font-bold">{videoFile?.name} {videoDuration !== null && `(${videoDuration}s)`}</p>
                  <select
                    value={videoLang}
                    onChange={(e) => setVideoLang(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
                  >
                    <option value="">Auto-detect speech (EN / HI / KN)</option>
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                    <option value="kn">Kannada</option>
                  </select>
                  <label className="flex items-start gap-2 text-xs text-slate-400">
                    <input type="checkbox" checked={videoRetentionConsent} onChange={(e) => setVideoRetentionConsent(e.target.checked)} className="mt-0.5" />
                    <span>Optional: Retain temporary video file (unchecked = auto-deleted after analysis).</span>
                  </label>
                  <button type="button" onClick={handleVideoSubmit} disabled={loading} className="btn-senior px-6 py-3 rounded-xl bg-[#6366F1] text-white font-semibold inline-flex items-center gap-2">
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    {loading ? 'Processing Video...' : 'Analyze Video'}
                  </button>
                </div>
              </div>
            )}
            {(loading || videoJob) && activeTab === 'video' && (
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] space-y-2">
                <div className="flex justify-between text-xs font-semibold">
                  <span>{videoJob ? videoJob.progress_stage : `Uploading (${uploadProgress}%)`}</span>
                  <span>{videoJob ? `${videoJob.progress_percent}%` : `${uploadProgress}%`}</span>
                </div>
                <div className="w-full h-2.5 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-[#06B6D4] transition-all" style={{ width: `${videoJob ? videoJob.progress_percent : uploadProgress}%` }} />
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'audio' && (
          <div className="space-y-4">
            <div className="border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-6 text-center bg-slate-50 dark:bg-[#111827]">
              <Mic className="w-8 h-8 text-[#06B6D4] mx-auto mb-2" />
              <p className="text-sm font-semibold">Upload Audio Recording (MP3, WAV, M4A, OGG · Max 25 MB · Max 120s)</p>
              <p className="text-xs text-slate-400 mt-1">
                Runs Whisper speech fraud detection alongside acoustic feature &amp; anti-spoofing check.
              </p>
              <label className="mt-4 inline-block px-4 py-2 rounded-xl bg-[#6366F1] text-white text-sm font-semibold cursor-pointer">
                Choose Audio File
                <input type="file" accept=".mp3,.wav,.m4a,.ogg,audio/*" className="hidden" onChange={(e) => onSelectAudio(e.target.files?.[0] || null)} />
              </label>
            </div>
            {audioPreview && (
              <div className="space-y-3">
                <audio src={audioPreview} controls className="w-full" />
                <div className="flex flex-wrap gap-3 items-center">
                  <select
                    value={audioLang}
                    onChange={(e) => setAudioLang(e.target.value)}
                    className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
                  >
                    <option value="">Auto-detect language</option>
                    <option value="en">English</option>
                    <option value="hi">Hindi</option>
                    <option value="kn">Kannada</option>
                  </select>
                  <button type="button" onClick={handleAudioSubmit} disabled={loading} className="btn-senior px-6 py-2.5 rounded-xl bg-[#6366F1] text-white font-semibold inline-flex items-center gap-2">
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    {loading ? 'Analyzing Audio...' : 'Analyze Audio'}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'qr' && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-800 space-y-3">
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <Camera className="w-4 h-4 text-[#06B6D4]" /> Live Camera QR Scanner
                </h3>
                {!cameraActive ? (
                  <button type="button" onClick={startCameraScanner} className="btn-senior px-4 py-2.5 rounded-xl bg-[#6366F1] text-white text-sm font-semibold inline-flex items-center gap-2">
                    <Camera className="w-4 h-4" /> Start Camera Scan
                  </button>
                ) : (
                  <div className="space-y-2">
                    <video ref={qrVideoRef} className="w-full rounded-xl bg-black max-h-56" muted playsInline />
                    <button type="button" onClick={stopCameraScanner} className="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold inline-flex items-center gap-1.5">
                      <CameraOff className="w-4 h-4" /> Stop Camera
                    </button>
                  </div>
                )}
                {cameraError && <p className="text-xs text-red-500">{cameraError}</p>}
              </div>
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-[#111827] border border-slate-200 dark:border-slate-800 space-y-3">
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <Upload className="w-4 h-4 text-[#06B6D4]" /> Upload QR Image
                </h3>
                <label className="inline-block px-4 py-2.5 rounded-xl bg-[#6366F1] text-white text-sm font-semibold cursor-pointer">
                  Upload QR Image
                  <input type="file" accept=".jpg,.jpeg,.png,.webp" className="hidden" onChange={(e) => handleQrImageUpload(e.target.files?.[0] || null)} />
                </label>
              </div>
            </div>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={qrManualInput}
                onChange={(e) => setQrManualInput(e.target.value)}
                placeholder="Paste decoded QR URL or upi://pay payload..."
                className="flex-1 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] text-sm"
              />
              <button type="button" onClick={() => analyzeQrText(qrManualInput)} disabled={loading} className="btn-senior px-5 py-2.5 rounded-xl bg-[#6366F1] text-white text-sm font-semibold">
                Inspect QR Payload
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Audio Waveform Visualizer */}
      {result && result.modality === 'audio' && result.metadata?.waveform?.length > 0 && (
        <div className="truthlens-card bg-white dark:bg-[#172033] rounded-2xl shadow-card border border-slate-200 dark:border-slate-700/80 p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#06B6D4]">Audio Acoustic Waveform &amp; Speech Transcription</h3>
          <div className="flex items-end gap-1 h-16 p-2 rounded-xl bg-slate-50 dark:bg-[#111827]">
            {result.metadata.waveform.map((amp: number, i: number) => (
              <div key={i} className="flex-1 bg-[#06B6D4] rounded-t" style={{ height: `${Math.max(8, amp * 100)}%` }} />
            ))}
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-300">
            <strong>Transcript:</strong> {result.metadata?.transcription?.transcript || 'No spoken audio transcribed.'}
          </p>
        </div>
      )}

      {/* Result */}
      {result && <DetectionResultCard result={result} onSeekTimestamp={seekVideoTo} />}
    </div>
  );
};
