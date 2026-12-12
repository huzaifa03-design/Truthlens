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
  QrCode,
  ShieldAlert,
  Upload,
  Video,
} from 'lucide-react';
import api from '../services/api';
import { DetectionResultCard } from '../components/DetectionResultCard';
import type { DetectionResult } from '../types';

type TabKey = 'url' | 'text' | 'image' | 'video' | 'qr';

const TABS: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: 'url', label: 'URL Detection', icon: <Link2 className="w-4 h-4" /> },
  { key: 'text', label: 'Text Message', icon: <FileText className="w-4 h-4" /> },
  { key: 'image', label: 'Image Detection', icon: <ImageIcon className="w-4 h-4" /> },
  { key: 'video', label: 'Video Detection', icon: <Video className="w-4 h-4" /> },
  { key: 'qr', label: 'QR Code Detection', icon: <QrCode className="w-4 h-4" /> },
];

export const ScamCheckerPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = (searchParams.get('tab') as TabKey) || 'url';
  const [activeTab, setActiveTab] = useState<TabKey>(
    ['url', 'text', 'image', 'video', 'qr'].includes(initialTab) ? initialTab : 'url'
  );

  useEffect(() => {
    const t = searchParams.get('tab') as TabKey;
    if (t && ['url', 'text', 'image', 'video', 'qr'].includes(t)) {
      setActiveTab(t);
    }
  }, [searchParams]);

  const switchTab = (tab: TabKey) => {
    setActiveTab(tab);
    setSearchParams({ tab });
    setError('');
  };

  // Shared state
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<DetectionResult | null>(null);

  // URL Tab State
  const [urlInput, setUrlInput] = useState('');
  const [checkReputation, setCheckReputation] = useState(false);
  const [urlConsent, setUrlConsent] = useState(false);

  // Text Tab State
  const [textInput, setTextInput] = useState('');
  const [textChannel, setTextChannel] = useState('sms');

  // Image Tab State
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string>('');

  // Video Tab State
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [videoPreview, setVideoPreview] = useState<string>('');
  const [videoDuration, setVideoDuration] = useState<number | null>(null);
  const [videoLang, setVideoLang] = useState('');
  const [videoRetentionConsent, setVideoRetentionConsent] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [videoJob, setVideoJob] = useState<DetectionResult | null>(null);

  // QR Tab State
  const [qrManualInput, setQrManualInput] = useState('');
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const qrControlsRef = useRef<{ stop: () => void } | null>(null);

  useEffect(() => {
    return () => {
      stopCameraScanner();
    };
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
    if (!urlInput.trim()) {
      setError('Please paste a URL to analyze.');
      return;
    }
    if (checkReputation && !urlConsent) {
      setError('Please confirm privacy consent before enabling external URL reputation lookup.');
      return;
    }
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
    if (textInput.trim().length < 3) {
      setError('Please enter at least 3 characters of message text.');
      return;
    }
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
    const valid = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
    if (!valid.includes(file.type) && !/\.(jpe?g|png|webp)$/i.test(file.name)) {
      setError('Unsupported file. Please upload a JPG, JPEG, PNG, or WEBP image.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('Image file exceeds 10 MB limit.');
      return;
    }
    setError('');
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const handleImageSubmit = async () => {
    if (!imageFile) {
      setError('Please select or drop an image first.');
      return;
    }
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
    if (!/\.(mp4|mov|webm)$/i.test(file.name)) {
      setError('Unsupported video format. Allowed: MP4, MOV, WEBM.');
      return;
    }
    if (file.size > 50 * 1024 * 1024) {
      setError('Video file exceeds 50 MB size limit.');
      return;
    }
    setError('');
    setVideoFile(file);
    const url = URL.createObjectURL(file);
    setVideoPreview(url);
    const vid = document.createElement('video');
    vid.preload = 'metadata';
    vid.onloadedmetadata = () => {
      setVideoDuration(Math.round(vid.duration));
      if (vid.duration > 60) {
        setError(`Video duration (${Math.round(vid.duration)}s) exceeds 60-second limit.`);
      }
    };
    vid.src = url;
  };

  const handleVideoSubmit = async () => {
    if (!videoFile) {
      setError('Please choose an MP4, MOV, or WEBM video first.');
      return;
    }
    if (videoDuration && videoDuration > 60) {
      setError('Video exceeds maximum duration of 60 seconds.');
      return;
    }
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
          if (evt.total) {
            setUploadProgress(Math.round((evt.loaded / evt.total) * 100));
          }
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

  const startCameraScanner = async () => {
    setCameraError('');
    setError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError('Camera access is not supported in this browser. Please upload a QR image instead.');
      return;
    }
    try {
      setCameraActive(true);
      const reader = new BrowserQRCodeReader();
      // Wait next tick for video element mount
      setTimeout(async () => {
        if (!videoRef.current) return;
        try {
          const controls = await reader.decodeFromVideoDevice(
            undefined,
            videoRef.current,
            async (scanResult, _err) => {
              if (scanResult) {
                const text = scanResult.getText();
                stopCameraScanner();
                setQrManualInput(text);
                await analyzeQrText(text);
              }
            }
          );
          qrControlsRef.current = controls;
        } catch (err: any) {
          setCameraError(err?.message || 'Camera permission denied or no camera available.');
          setCameraActive(false);
        }
      }, 150);
    } catch {
      setCameraError('Unable to initialize camera QR scanner.');
      setCameraActive(false);
    }
  };

  const analyzeQrText = async (payload: string) => {
    if (!payload.trim()) {
      setError('Enter or decode a QR payload first.');
      return;
    }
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
      if (res.data.metadata?.decoded_payload) {
        setQrManualInput(res.data.metadata.decoded_payload);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'No readable QR code found in image.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
            <ShieldAlert className="w-7 h-7 text-[#5636B8]" />
            Multimodal AI Scam Checker
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            Analyze suspicious links, messages, screenshots, videos, and QR codes safely without opening external threats.
          </p>
        </div>
      </div>

      {/* Five Tabs */}
      <div className="flex flex-wrap gap-2 bg-white dark:bg-[#17192E] p-2 rounded-2xl shadow-card border border-purple-100 dark:border-slate-800">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => switchTab(tab.key)}
            className={`btn-senior flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold transition-colors ${
              activeTab === tab.key
                ? 'bg-[#5636B8] text-white shadow-sm'
                : 'text-slate-700 dark:text-slate-300 hover:bg-[#F8F7FF] dark:hover:bg-slate-800'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Input Card */}
      <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-6">
        {error && (
          <div className="mb-4 p-3.5 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* TAB 1: URL */}
        {activeTab === 'url' && (
          <form onSubmit={handleUrlSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-bold text-slate-800 dark:text-white mb-1.5">
                Paste Suspicious Website URL
              </label>
              <input
                type="text"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://example-login-kyc.example.xyz/verify"
                className="w-full px-4 py-3 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-[#5636B8]"
              />
              <p className="text-xs text-slate-500 mt-1">
                SafeNet analyzes URL structure and ML features offline without opening the suspicious website.
              </p>
            </div>

            <div className="flex flex-wrap gap-2 text-xs">
              <span className="text-slate-500 self-center">Safe Test Examples:</span>
              <button
                type="button"
                onClick={() => setUrlInput('http://sbi-kyc-verify-login.example.xyz/update/pan')}
                className="px-3 py-1 rounded-lg bg-purple-50 dark:bg-slate-800 text-[#5636B8] dark:text-purple-300 hover:bg-purple-100"
              >
                Synthetic Phishing URL
              </button>
              <button
                type="button"
                onClick={() => setUrlInput('https://cybercrime.gov.in/')}
                className="px-3 py-1 rounded-lg bg-green-50 dark:bg-slate-800 text-green-700 dark:text-green-300 hover:bg-green-100"
              >
                Official Government URL
              </button>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2 text-xs">
              <label className="flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-200">
                <input
                  type="checkbox"
                  checked={checkReputation}
                  onChange={(e) => setCheckReputation(e.target.checked)}
                />
                Optional: Query configured third-party URL reputation API (if API key configured)
              </label>
              {checkReputation && (
                <label className="flex items-center gap-2 text-slate-600 dark:text-slate-300 pl-5">
                  <input
                    type="checkbox"
                    checked={urlConsent}
                    onChange={(e) => setUrlConsent(e.target.checked)}
                  />
                  I consent to sending this URL to the configured external reputation service.
                </label>
              )}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="btn-senior px-6 py-3 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold inline-flex items-center gap-2 disabled:opacity-50"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Analyzing URL...' : 'Analyze URL'}
            </button>
          </form>
        )}

        {/* TAB 2: TEXT */}
        {activeTab === 'text' && (
          <form onSubmit={handleTextSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-bold text-slate-800 dark:text-white mb-1.5">
                  Message Source
                </label>
                <select
                  value={textChannel}
                  onChange={(e) => setTextChannel(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
                >
                  <option value="sms">SMS</option>
                  <option value="whatsapp">WhatsApp</option>
                  <option value="email">Email</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className="sm:col-span-2 flex flex-wrap items-end gap-2 text-xs">
                <span className="text-slate-500">Safe Synthetic Examples:</span>
                <button
                  type="button"
                  onClick={() =>
                    setTextInput(
                      'URGENT: Your SBI YONO KYC is suspended! Update PAN at http://sbi-kyc-verify.example/update or account blocks in 2 hours.'
                    )
                  }
                  className="px-3 py-1.5 rounded-lg bg-purple-50 dark:bg-slate-800 text-[#5636B8] dark:text-purple-300"
                >
                  Fake KYC SMS
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setTextInput(
                      'TRAI CBI Notice: Your Aadhaar is linked to a seized customs parcel. Join Skype Digital Arrest verification and transfer Rs 50000 to RBI custody account.'
                    )
                  }
                  className="px-3 py-1.5 rounded-lg bg-purple-50 dark:bg-slate-800 text-[#5636B8] dark:text-purple-300"
                >
                  Digital Arrest Script
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setTextInput(
                      'Weekend Sale: Flat 20% off winter jackets at our store. Reply STOP to unsubscribe from promotional newsletter.'
                    )
                  }
                  className="px-3 py-1.5 rounded-lg bg-green-50 dark:bg-slate-800 text-green-700 dark:text-green-300"
                >
                  Marketing Promo (Non-Fraud)
                </button>
              </div>
            </div>

            <div>
              <label className="block text-sm font-bold text-slate-800 dark:text-white mb-1.5">
                Paste SMS, WhatsApp Message, or Email Content
              </label>
              <textarea
                rows={5}
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Paste the suspicious message here..."
                className="w-full px-4 py-3 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-[#5636B8]"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="btn-senior px-6 py-3 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold inline-flex items-center gap-2 disabled:opacity-50"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Analyzing Message...' : 'Analyze Message'}
            </button>
          </form>
        )}

        {/* TAB 3: IMAGE */}
        {activeTab === 'image' && (
          <div className="space-y-4">
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                onSelectImage(e.dataTransfer.files?.[0] || null);
              }}
              className="border-2 border-dashed border-purple-300 dark:border-slate-700 rounded-2xl p-8 text-center bg-[#F8F7FF] dark:bg-slate-800/40"
            >
              <Upload className="w-8 h-8 text-[#5636B8] mx-auto mb-2" />
              <p className="text-sm font-semibold text-slate-800 dark:text-white">
                Drag & drop a screenshot or image here (JPG, JPEG, PNG, WEBP · Max 10 MB)
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Extracts text with EasyOCR, detects embedded QR codes, and warns against fake payment receipts.
              </p>
              <label className="mt-4 inline-block px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-semibold cursor-pointer hover:bg-[#7655D6]">
                Choose Image File
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(e) => onSelectImage(e.target.files?.[0] || null)}
                />
              </label>
            </div>

            {imagePreview && (
              <div className="flex flex-col sm:flex-row gap-4 items-start">
                <img
                  src={imagePreview}
                  alt="Uploaded preview"
                  className="w-48 h-48 object-contain rounded-xl border border-purple-200 dark:border-slate-700 bg-slate-50"
                />
                <div className="space-y-2">
                  <p className="text-sm font-bold">{imageFile?.name}</p>
                  <button
                    type="button"
                    onClick={handleImageSubmit}
                    disabled={loading}
                    className="btn-senior px-6 py-3 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold inline-flex items-center gap-2 disabled:opacity-50"
                  >
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    {loading ? 'Running OCR & Forensics...' : 'Scan Image'}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: VIDEO */}
        {activeTab === 'video' && (
          <div className="space-y-4">
            <div className="border-2 border-dashed border-purple-300 dark:border-slate-700 rounded-2xl p-6 text-center bg-[#F8F7FF] dark:bg-slate-800/40">
              <Video className="w-8 h-8 text-[#5636B8] mx-auto mb-2" />
              <p className="text-sm font-semibold text-slate-800 dark:text-white">
                Upload Suspicious Video (MP4, MOV, WEBM · Max 60s · Max 50 MB)
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Runs visual frame extraction, face deepfake inspection, FFmpeg + Whisper speech transcription, EasyOCR, and QR scanning.
              </p>
              <label className="mt-4 inline-block px-4 py-2 rounded-xl bg-[#5636B8] text-white text-sm font-semibold cursor-pointer hover:bg-[#7655D6]">
                Choose Video File
                <input
                  type="file"
                  accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
                  className="hidden"
                  onChange={(e) => onSelectVideo(e.target.files?.[0] || null)}
                />
              </label>
            </div>

            {videoPreview && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
                <video src={videoPreview} controls className="w-full rounded-xl border border-purple-200 max-h-64 bg-black" />
                <div className="space-y-3">
                  <p className="text-sm font-bold">
                    {videoFile?.name} {videoDuration !== null && `(${videoDuration}s)`}
                  </p>
                  <div>
                    <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                      Speech Language Hint (Whisper)
                    </label>
                    <select
                      value={videoLang}
                      onChange={(e) => setVideoLang(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
                    >
                      <option value="">Auto-detect (English / Hindi / Kannada)</option>
                      <option value="en">English</option>
                      <option value="hi">Hindi</option>
                      <option value="kn">Kannada</option>
                    </select>
                  </div>
                  <label className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300">
                    <input
                      type="checkbox"
                      checked={videoRetentionConsent}
                      onChange={(e) => setVideoRetentionConsent(e.target.checked)}
                      className="mt-0.5"
                    />
                    <span>
                      Optional: Retain temporary video file after analysis (unchecked = automatically deleted immediately after analysis).
                    </span>
                  </label>
                  <button
                    type="button"
                    onClick={handleVideoSubmit}
                    disabled={loading}
                    className="btn-senior px-6 py-3 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold inline-flex items-center gap-2 disabled:opacity-50"
                  >
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    {loading ? 'Processing Video...' : 'Start Multimodal Video Analysis'}
                  </button>
                </div>
              </div>
            )}

            {(loading || videoJob) && activeTab === 'video' && (
              <div className="p-4 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/70 space-y-2">
                <div className="flex justify-between text-xs font-semibold">
                  <span>{videoJob ? videoJob.progress_stage : `Uploading (${uploadProgress}%)`}</span>
                  <span>{videoJob ? `${videoJob.progress_percent}%` : `${uploadProgress}%`}</span>
                </div>
                <div className="w-full h-2.5 bg-purple-100 dark:bg-slate-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-[#5636B8] transition-all duration-300"
                    style={{ width: `${videoJob ? videoJob.progress_percent : uploadProgress}%` }}
                  />
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 5: QR CODE */}
        {activeTab === 'qr' && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/50 border border-purple-100 dark:border-slate-700 space-y-3">
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <Camera className="w-4 h-4 text-[#5636B8]" />
                  Live Camera QR Scanner (ZXing)
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  Scan QR codes safely without automatically opening links or initiating payments.
                </p>
                {!cameraActive ? (
                  <button
                    type="button"
                    onClick={startCameraScanner}
                    className="btn-senior px-4 py-2.5 rounded-xl bg-[#5636B8] text-white text-sm font-semibold inline-flex items-center gap-2"
                  >
                    <Camera className="w-4 h-4" />
                    Start Camera Scan
                  </button>
                ) : (
                  <div className="space-y-2">
                    <video ref={videoRef} className="w-full rounded-xl bg-black max-h-56" muted playsInline />
                    <button
                      type="button"
                      onClick={stopCameraScanner}
                      className="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                    >
                      <CameraOff className="w-4 h-4" />
                      Stop Camera
                    </button>
                  </div>
                )}
                {cameraError && <p className="text-xs text-red-600">{cameraError}</p>}
              </div>

              <div className="p-4 rounded-xl bg-[#F8F7FF] dark:bg-slate-800/50 border border-purple-100 dark:border-slate-700 space-y-3">
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <Upload className="w-4 h-4 text-[#5636B8]" />
                  Upload QR Code Image (OpenCV)
                </h3>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  Upload a screenshot or photo of a QR code (JPG, PNG, WEBP).
                </p>
                <label className="inline-block px-4 py-2.5 rounded-xl bg-white dark:bg-slate-900 border border-purple-300 dark:border-slate-600 text-sm font-semibold cursor-pointer hover:bg-purple-50">
                  Upload QR Image
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.webp"
                    className="hidden"
                    onChange={(e) => handleQrImageUpload(e.target.files?.[0] || null)}
                  />
                </label>
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-bold">Decoded or Manual QR Payload</label>
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={qrManualInput}
                  onChange={(e) => setQrManualInput(e.target.value)}
                  placeholder="upi://pay?pa=merchant@okaxis&pn=Cashback%20Refund&am=4500&tn=Claim%20Refund"
                  className="flex-1 px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm"
                />
                <button
                  type="button"
                  onClick={() => analyzeQrText(qrManualInput)}
                  disabled={loading}
                  className="btn-senior px-5 py-2.5 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white text-sm font-semibold"
                >
                  {loading ? 'Analyzing...' : 'Inspect Payload'}
                </button>
              </div>
              <button
                type="button"
                onClick={() =>
                  setQrManualInput('upi://pay?pa=refunddesk@okicici&pn=Cashback%20Claim&am=4999&tn=Receive%20Refund')
                }
                className="text-xs text-[#5636B8] hover:underline"
              >
                Load Safe Synthetic UPI Scam Payload
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Modality-Specific Rich Extras (OCR Text, UPI Details, Video Dashboard) */}
      {result && result.modality === 'qr' && result.metadata?.upi_details && (
        <div className="safenet-card bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-2xl p-5 space-y-3">
          <h3 className="font-bold text-amber-900 dark:text-amber-200">
            Decoded UPI Payment Details (No Payment Initiated)
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
            <div>
              <p className="text-xs text-slate-500">Payee Name</p>
              <p className="font-bold">{result.metadata.upi_details.payee_name || 'Not specified'}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">UPI ID (`pa`)</p>
              <p className="font-mono text-xs break-all font-bold">{result.metadata.upi_details.payee_upi_id || 'N/A'}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Requested Amount</p>
              <p className="font-bold">
                {result.metadata.upi_details.amount
                  ? `${result.metadata.upi_details.currency} ${result.metadata.upi_details.amount}`
                  : 'Open Amount'}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Transaction Note</p>
              <p className="font-bold">{result.metadata.upi_details.transaction_note || 'None'}</p>
            </div>
          </div>
          <p className="text-xs font-semibold text-amber-800 dark:text-amber-300">
            ⚠️ Reminder: Entering your UPI PIN always authorizes sending money — never receiving money.
          </p>
        </div>
      )}

      {result && result.modality === 'image' && (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-5 space-y-3">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            Image OCR & Embedded Findings
          </h3>
          {result.metadata?.is_payment_screenshot && (
            <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 text-xs font-semibold text-amber-800 dark:text-amber-200">
              ⚠️ Payment screenshot detected: Do NOT treat a screenshot as proof of a successful transaction. Verify funds in your official banking app.
            </div>
          )}
          <div className="p-3 rounded-xl bg-[#F8F7FF] dark:bg-slate-800 text-xs font-mono whitespace-pre-wrap max-h-44 overflow-y-auto">
            {result.metadata?.extracted_text || 'No readable text extracted from image.'}
          </div>
          {result.metadata?.suspicious_text_snippets?.length > 0 && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="font-bold text-red-600">Highlighted Suspicious Snippets:</span>
              {result.metadata.suspicious_text_snippets.map((s: string, i: number) => (
                <span key={i} className="px-2 py-0.5 rounded bg-red-100 text-red-800 font-mono">
                  {s}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {result && result.modality === 'video' && (
        <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 p-5 space-y-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Multimodal Video Analysis Breakdown
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-3.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
              <p className="text-xs font-bold uppercase text-[#5636B8] mb-1">
                Speech Transcription ({result.metadata?.speech_transcription?.language || 'N/A'})
              </p>
              <p className="text-xs text-slate-700 dark:text-slate-300 whitespace-pre-wrap max-h-40 overflow-y-auto">
                {result.metadata?.speech_transcription?.transcript || 'No spoken audio transcribed.'}
              </p>
            </div>
            <div className="p-3.5 rounded-xl bg-[#F8F7FF] dark:bg-slate-800">
              <p className="text-xs font-bold uppercase text-[#5636B8] mb-1">
                On-Screen OCR Text
              </p>
              <p className="text-xs text-slate-700 dark:text-slate-300 whitespace-pre-wrap max-h-40 overflow-y-auto">
                {result.metadata?.on_screen_text || 'No on-screen text detected.'}
              </p>
            </div>
          </div>
          {result.metadata?.deepfake_analysis?.reason && (
            <p className="text-xs text-slate-600 dark:text-slate-300">
              <strong>Deepfake / Frame Note:</strong> {result.metadata.deepfake_analysis.reason}
            </p>
          )}
        </div>
      )}

      {/* Main Unified Result Card */}
      {result && <DetectionResultCard result={result} />}
    </div>
  );
};
