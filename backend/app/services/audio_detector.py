import os
import subprocess
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
from scipy.fft import dct
from sqlalchemy.orm import Session
from app.config import get_settings
from app.services.legal_helper import get_relevant_laws
from app.services.nlp_detector import analyze_text
from app.services.video_detector import _transcribe_audio, get_ffmpeg_executable

settings = get_settings()

ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg"}


def _convert_audio_to_16k_wav(src_path: Path, wav_path: Path) -> tuple[bool, str]:
    ffmpeg_exe = get_ffmpeg_executable()
    if not ffmpeg_exe:
        if src_path.suffix.lower() == ".wav":
            return True, "direct_wav"
        return False, "FFmpeg binary unavailable for non-WAV audio decoding."
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        str(src_path),
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(wav_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 200:
            return True, "ffmpeg"
        return False, "Audio stream could not be decoded."
    except Exception as exc:
        return False, f"FFmpeg audio decode error: {str(exc)[:120]}"


def extract_audio_acoustic_features(wav_path: Path) -> Dict[str, Any]:
    """Read 16kHz PCM WAV, compute waveform preview bins and MFCC summary features."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

    duration = nframes / float(sr or 16000)
    if len(samples) == 0:
        return {"duration_seconds": 0.0, "sample_rate": sr, "waveform": [], "mfcc_mean": []}

    # 64-bin normalized waveform envelope for UI audio visualizer
    bins = np.array_split(np.abs(samples), min(64, len(samples)))
    waveform = [round(float(np.max(b)), 3) for b in bins]

    # Frame-level short-time energy & spectral MFCC summary (20 coefficients)
    frame_len = min(512, len(samples))
    hop = max(128, frame_len // 2)
    frames = []
    for start in range(0, max(1, len(samples) - frame_len + 1), hop):
        seg = samples[start : start + frame_len] * np.hamming(frame_len)
        spec = np.abs(np.fft.rfft(seg)) + 1e-8
        log_spec = np.log(spec)
        cep = dct(log_spec, type=2, norm="ortho")[:13]
        frames.append(cep)
        if len(frames) >= 200:
            break
    mfcc_mean = np.mean(frames, axis=0).tolist() if frames else []

    return {
        "duration_seconds": round(duration, 2),
        "sample_rate": sr,
        "waveform": waveform,
        "mfcc_mean": [round(float(x), 3) for x in mfcc_mean],
        "rms_energy": round(float(np.sqrt(np.mean(samples ** 2))), 4),
    }


def run_synthetic_voice_antispoof(wav_path: Path, acoustic_features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check for compatible pretrained anti-spoofing checkpoint (AASIST / RawNet2) in ml/checkpoints/.
    Never uses Whisper as a deepfake detector and never fabricates spoofing predictions.
    """
    aasist_ckpt = Path(settings.ML_CHECKPOINTS_DIR) / "aasist_asvspoof.pth"
    rawnet_ckpt = Path(settings.ML_CHECKPOINTS_DIR) / "rawnet2_asvspoof.pth"

    ckpt_path = aasist_ckpt if aasist_ckpt.exists() else (rawnet_ckpt if rawnet_ckpt.exists() else None)
    if ckpt_path is None:
        return {
            "status": "Inconclusive",
            "model_name": "AASIST / RawNet2 Anti-Spoofing",
            "model_availability": "Checkpoint missing",
            "model_confidence": None,
            "reason": (
                "No pretrained AASIST or RawNet2 anti-spoofing checkpoint found in backend/ml/checkpoints/. "
                "Acoustic MFCC/waveform features were extracted, and synthetic voice detection is honestly reported as Inconclusive. "
                "Whisper is used strictly for speech-to-text, never as a voice deepfake classifier."
            ),
        }

    # If user supplies a compatible TorchScript or PyTorch module checkpoint, execute inference
    try:
        import torch
        model = torch.jit.load(str(ckpt_path), map_location="cpu")
        model.eval()
        with wave.open(str(wav_path), "rb") as wf:
            raw = wf.readframes(min(wf.getnframes(), 64600))
            audio_tensor = torch.from_numpy(np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).unsqueeze(0)
        with torch.no_grad():
            out = model(audio_tensor)
            prob_spoof = float(torch.sigmoid(out).flatten()[0]) if out.numel() == 1 else float(torch.softmax(out, dim=-1)[0, 1])
        status = "High Risk" if prob_spoof >= 0.7 else ("Suspicious" if prob_spoof >= 0.4 else "Low Risk")
        return {
            "status": status,
            "model_name": ckpt_path.stem,
            "model_availability": "Ready",
            "model_confidence": round(prob_spoof, 3),
            "reason": f"Evaluated 16kHz audio waveform with {ckpt_path.name} (spoof probability: {prob_spoof:.2f}).",
        }
    except Exception as exc:
        return {
            "status": "Inconclusive",
            "model_name": ckpt_path.stem,
            "model_availability": "Checkpoint incompatible",
            "model_confidence": None,
            "reason": f"Checkpoint {ckpt_path.name} could not execute TorchScript inference ({str(exc)[:100]}).",
        }


async def analyze_audio_file(
    audio_bytes: bytes,
    filename: str,
    language_hint: Optional[str] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTS:
        raise ValueError("Unsupported audio format. Allowed formats: MP3, WAV, M4A, OGG.")

    tmp_src = settings.TEMP_MEDIA_DIR / f"aud_{int(time.time() * 1000)}{ext}"
    tmp_wav = tmp_src.with_suffix(".16k.wav")
    try:
        tmp_src.write_bytes(audio_bytes)
        ok, msg = _convert_audio_to_16k_wav(tmp_src, tmp_wav)
        if not ok:
            raise ValueError(msg)
        target_wav = tmp_wav if tmp_wav.exists() else tmp_src

        acoustic = extract_audio_acoustic_features(target_wav)
        if acoustic["duration_seconds"] > settings.MAX_AUDIO_DURATION_SECONDS:
            raise ValueError(
                f"Audio duration ({acoustic['duration_seconds']}s) exceeds {settings.MAX_AUDIO_DURATION_SECONDS}s limit."
            )

        # Pipeline 1: Speech Fraud Detection via Faster Whisper + NLP
        transcript_info = _transcribe_audio(target_wav, language_hint=language_hint)
        transcript_text = transcript_info.get("transcript", "")
        segments = transcript_info.get("segments", [])

        speech_nlp = None
        suspicious_segments: List[Dict[str, Any]] = []
        evidence_list: List[Dict[str, Any]] = []

        if transcript_text.strip():
            speech_nlp = await analyze_text(transcript_text, db=None, channel="audio_speech", source_modality="audio")
            for ind in speech_nlp.get("indicators", []):
                evidence_list.append({
                    **ind,
                    "source_modality": "audio_speech",
                    "model_or_rule": speech_nlp.get("model_name") or "RuleBasedNLPScamDetector",
                })
            # Map suspicious phrases back to Whisper segments with start/end timestamps
            for seg in segments:
                seg_lower = seg["text"].lower()
                matched_phrases = [
                    hp for hp in speech_nlp.get("highlighted_phrases", [])
                    if hp["phrase"].lower() in seg_lower
                ]
                if matched_phrases:
                    suspicious_segments.append({
                        "start": seg["start"],
                        "end": seg["end"],
                        "text": seg["text"],
                        "reasons": [m["reason"] for m in matched_phrases],
                    })
                    evidence_list.append({
                        "indicator_type": "suspicious_speech_segment",
                        "source_modality": "audio_speech",
                        "severity": "high",
                        "description": f"Spoken segment ({seg['start']}s–{seg['end']}s): {', '.join(m['reason'] for m in matched_phrases)}.",
                        "evidence": seg["text"][:200],
                        "model_or_rule": "Faster-Whisper + NLP Scam Detector",
                        "timestamp_seconds": seg["start"],
                        "timestamp_end_seconds": seg["end"],
                    })

        # Pipeline 2: Synthetic Voice Detection (strictly separate from speech fraud!)
        spoof_res = run_synthetic_voice_antispoof(target_wav, acoustic)
        if spoof_res["status"] != "Inconclusive":
            evidence_list.append({
                "indicator_type": "synthetic_voice_check",
                "source_modality": "audio_acoustics",
                "severity": "high" if spoof_res["status"] == "High Risk" else "low",
                "description": spoof_res["reason"],
                "evidence": f"Confidence={spoof_res['model_confidence']}",
                "model_or_rule": spoof_res["model_name"],
                "confidence": spoof_res["model_confidence"],
            })

        fraud_risk = speech_nlp["risk_level"] if speech_nlp else "Inconclusive"
        fraud_category = speech_nlp["fraud_category"] if speech_nlp else "No Speech Transcribed"
        manipulation_risk = spoof_res["status"]

        explanation = (
            f"Audio '{filename}' ({acoustic['duration_seconds']}s) analyzed across two independent pipelines. "
            f"Speech Fraud Risk: {fraud_risk} ({fraud_category}; ASR engine: {transcript_info.get('engine')}). "
            f"Synthetic Voice Assessment: {manipulation_risk} ({spoof_res['reason']})"
        )

        precautions = [
            "If a caller claims to be a relative in distress or a police/CBI/bank official, hang up and call back on a verified official or saved number.",
            "Never share OTPs, UPI PINs, or transfer money under urgency during voice calls.",
            "Preserve suspicious call recordings and report financial fraud immediately on 1930 or cybercrime.gov.in.",
        ]

        legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []
        proc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "modality": "audio",
            "input_summary": f"Audio: {filename} ({acoustic['duration_seconds']}s)",
            "risk_level": fraud_risk,
            "fraud_risk_level": fraud_risk,
            "manipulation_risk_level": manipulation_risk,
            "fraud_category": fraud_category,
            "model_confidence": speech_nlp.get("model_confidence") if speech_nlp else None,
            "manipulation_model_confidence": spoof_res.get("model_confidence"),
            "model_name": f"{speech_nlp.get('model_name') if speech_nlp else 'WhisperASR'} | {spoof_res['model_name']}",
            "model_version": "1.1.0",
            "model_availability": f"Speech: {transcript_info.get('engine')} | Anti-spoof: {spoof_res['model_availability']}",
            "rule_risk_score": speech_nlp.get("rule_risk_score") if speech_nlp else 0.0,
            "media_manipulation_status": manipulation_risk,
            "processing_time_ms": proc_ms,
            "limitations": (
                "Whisper transcribes speech and is not a voice deepfake detector. "
                "When AASIST/RawNet2 anti-spoofing weights are missing, synthetic voice assessment returns Inconclusive."
            ),
            "indicators": evidence_list,
            "highlighted_phrases": speech_nlp.get("highlighted_phrases", []) if speech_nlp else [],
            "audio_analysis": {
                "acoustic_features": acoustic,
                "transcription": transcript_info,
                "suspicious_segments": suspicious_segments,
                "synthetic_voice_assessment": spoof_res,
            },
            "explanation": explanation,
            "precautions": precautions,
            "legal_references": legal_refs,
            "metadata": {
                "waveform": acoustic["waveform"],
                "mfcc_mean": acoustic["mfcc_mean"],
                "duration_seconds": acoustic["duration_seconds"],
                "transcription": transcript_info,
                "suspicious_segments": suspicious_segments,
                "synthetic_voice": spoof_res,
                "extracted_urls": speech_nlp["metadata"]["extracted_urls"] if speech_nlp else [],
            },
        }
    finally:
        for p in (tmp_src, tmp_wav):
            try:
                if p.exists():
                    os.remove(p)
            except OSError:
                pass
