import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import SessionLocal
from app.models.detection import DetectionIndicator, DetectionRecord
from app.services.deepfake_detector import analyze_video_frames_for_deepfake
from app.services.image_detector import extract_text_from_cv_image
from app.services.legal_helper import get_relevant_laws
from app.services.nlp_detector import PHONE_REGEX, analyze_text
from app.services.provenance_service import extract_video_provenance
from app.services.qr_detector import analyze_qr_payload, decode_qr_from_image_bytes

settings = get_settings()

_whisper_model = None
_whisper_init_attempted = False


def get_ffmpeg_executable() -> Optional[str]:
    if settings.FFMPEG_PATH and Path(settings.FFMPEG_PATH).exists():
        return settings.FFMPEG_PATH
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _get_whisper_model():
    global _whisper_model, _whisper_init_attempted
    if _whisper_init_attempted:
        return _whisper_model
    _whisper_init_attempted = True
    try:
        from faster_whisper import WhisperModel
        local_only = os.environ.get("SAFENET_OFFLINE_TEST_MODE") == "1"
        _whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8", local_files_only=local_only)
    except Exception:
        _whisper_model = None
    return _whisper_model


def inspect_video_metadata(video_path: Path) -> Dict[str, Any]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError("Unable to open uploaded video stream. Ensure file is a valid MP4, MOV, or WEBM video.")
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        duration = (frame_count / fps) if fps > 0 and frame_count > 0 else 0.0
        return {
            "fps": round(fps, 2),
            "frame_count": int(frame_count),
            "width": width,
            "height": height,
            "duration_seconds": round(duration, 2),
        }
    finally:
        cap.release()


def _extract_sampled_frames(video_path: Path, interval_sec: int = 1, max_frames: int = 30) -> List[Dict[str, Any]]:
    cap = cv2.VideoCapture(str(video_path))
    frames: List[Dict[str, Any]] = []
    if not cap.isOpened():
        return frames
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
        if fps <= 0:
            fps = 25.0
        total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        step = max(1, int(round(fps * max(1, interval_sec))))

        # On short clips (e.g. 5s), interval_sec=1 yields too few frames for robust median consensus;
        # sample up to 12 evenly spaced frames across the full clip instead.
        if total_f > 0 and (total_f / step) < 10:
            n_target = min(total_f, min(12, max_frames))
            target_indices = sorted(set(int(x) for x in np.linspace(0, max(0, total_f - 1), n_target)))
            for fi in target_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
                ret, frame = cap.read()
                if not ret:
                    continue
                frames.append({"timestamp_seconds": round(fi / fps, 2), "frame": frame})
        else:
            idx = 0
            while len(frames) < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                if idx % step == 0:
                    frames.append({"timestamp_seconds": round(idx / fps, 2), "frame": frame})
                idx += 1
    finally:
        cap.release()
    return frames


def _extract_audio_wav(video_path: Path, wav_path: Path) -> tuple[bool, str]:
    ffmpeg_exe = get_ffmpeg_executable()
    if not ffmpeg_exe:
        return False, "FFmpeg binary not available"
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        str(video_path),
        "-vn",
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
        if proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 1000:
            return True, "ok"
        return False, "Video contains no extractable audio stream"
    except Exception as exc:
        return False, f"FFmpeg audio extraction failed: {str(exc)[:120]}"


def _transcribe_audio(wav_path: Path, language_hint: Optional[str] = None) -> Dict[str, Any]:
    model = _get_whisper_model()
    if model is None:
        return {"transcript": "", "segments": [], "language": None, "engine": "whisper_unavailable"}
    try:
        kwargs: Dict[str, Any] = {"beam_size": 1}
        if language_hint in ("en", "hi", "kn"):
            kwargs["language"] = language_hint
        segments, info = model.transcribe(str(wav_path), **kwargs)
        seg_list = []
        for seg in segments:
            txt = seg.text.strip()
            if txt:
                seg_list.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": txt})
        full_text = " ".join(s["text"] for s in seg_list)
        return {
            "transcript": full_text,
            "segments": seg_list,
            "language": getattr(info, "language", language_hint or "unknown"),
            "engine": "faster-whisper",
        }
    except Exception as exc:
        return {"transcript": "", "segments": [], "language": None, "engine": f"whisper_error: {str(exc)[:100]}"}


def _update_job_progress(db: Session, record: DetectionRecord, pct: int, stage: str, status: str = "processing"):
    record.progress_percent = pct
    record.progress_stage = stage
    record.status = status
    db.commit()


async def process_video_job(
    record_id: int,
    video_path_str: str,
    original_filename: str,
    language_hint: Optional[str],
    retention_consented: bool,
) -> None:
    """Background multimodal video deepfake + fraud pipeline with timestamped evidence and auto-cleanup."""
    t0 = time.perf_counter()
    video_path = Path(video_path_str)
    wav_path = video_path.with_suffix(".wav")
    db = SessionLocal()
    try:
        record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
        if not record:
            return

        _update_job_progress(db, record, 10, "Inspecting video stream & sampling frames")
        video_meta = inspect_video_metadata(video_path)
        sampled_frames = _extract_sampled_frames(
            video_path, interval_sec=settings.VIDEO_FRAME_INTERVAL_SECONDS, max_frames=30
        )

        # Provenance & perceptual hash check
        provenance = extract_video_provenance(video_path, sampled_frames, db=db)

        # A. Visual Frame Deepfake Analysis
        _update_job_progress(db, record, 30, "Running visual face & deepfake analysis")
        deepfake_res = analyze_video_frames_for_deepfake(sampled_frames)

        # B. Audio Extraction + Separate Faster Whisper STT & Synthetic Voice Anti-Spoofing check
        _update_job_progress(db, record, 55, "Extracting audio, transcribing speech & checking voice anti-spoof")
        audio_ok, audio_msg = _extract_audio_wav(video_path, wav_path)
        transcript_info = (
            _transcribe_audio(wav_path, language_hint=language_hint)
            if audio_ok
            else {"transcript": "", "segments": [], "language": None, "engine": audio_msg}
        )
        if audio_ok:
            from app.services.audio_detector import extract_audio_acoustic_features, run_synthetic_voice_antispoof

            try:
                acoustic = extract_audio_acoustic_features(wav_path)
                antispoof_res = run_synthetic_voice_antispoof(wav_path, acoustic)
            except Exception as exc:
                acoustic = {}
                antispoof_res = {
                    "risk_level": "Inconclusive",
                    "model_used": settings.AUDIO_ANTISPOOF_MODEL_NAME,
                    "model_availability": "Error",
                    "model_confidence": None,
                    "reason": f"Audio feature extraction error: {str(exc)[:100]}",
                }
        else:
            acoustic = {}
            antispoof_res = {
                "risk_level": "Inconclusive",
                "model_used": settings.AUDIO_ANTISPOOF_MODEL_NAME,
                "model_availability": "No audio stream",
                "model_confidence": None,
                "reason": audio_msg,
            }

        transcript_text = transcript_info.get("transcript", "")
        speech_nlp = (
            await analyze_text(transcript_text, db=None, channel="video_speech", source_modality="video_audio")
            if transcript_text.strip()
            else None
        )

        # C. On-Screen Text & QR Detection preserving exact frame timestamps
        _update_job_progress(db, record, 78, "Scanning video frames for on-screen text and QR codes")
        seen_lines: set[str] = set()
        dedup_lines: List[Dict[str, Any]] = []
        timeline_events: List[Dict[str, Any]] = []
        evidence_records: List[Dict[str, Any]] = []
        qr_findings: List[Dict[str, Any]] = []
        seen_qr_payloads: set[str] = set()

        for item in sampled_frames[:20]:
            ts = item["timestamp_seconds"]
            frame = item["frame"]
            _, lines, _, _ = extract_text_from_cv_image(frame)
            for ln in lines:
                norm = " ".join(ln.lower().split())
                if len(norm) >= 3 and norm not in seen_lines:
                    seen_lines.add(norm)
                    dedup_lines.append({"timestamp": ts, "text": ln})

            ok_enc, buf = cv2.imencode(".png", frame)
            if ok_enc:
                for qp in decode_qr_from_image_bytes(buf.tobytes()):
                    if qp not in seen_qr_payloads:
                        seen_qr_payloads.add(qp)
                        q_res = await analyze_qr_payload(qp, db=None)
                        q_res["timestamp_seconds"] = ts
                        qr_findings.append(q_res)
                        sev = "high" if q_res["risk_level"] == "High Risk" else "medium"
                        timeline_events.append({
                            "start": ts,
                            "end": round(ts + 1.0, 2),
                            "category": "QR Code Detected",
                            "severity": sev,
                            "explanation": f"QR code in video frame ({q_res['fraud_category']}).",
                            "excerpt": qp[:140],
                            "source_modality": "video_qr",
                        })
                        evidence_records.append({
                            "indicator_type": "video_frame_qr_code",
                            "source_modality": "video_qr",
                            "severity": sev,
                            "description": f"QR code detected in video frame ({q_res['fraud_category']}).",
                            "evidence": qp[:140],
                            "model_or_rule": "OpenCV QRCodeDetector",
                            "timestamp_seconds": ts,
                            "timestamp_end_seconds": round(ts + 1.0, 2),
                        })

        on_screen_text = "\n".join(x["text"] for x in dedup_lines)
        ocr_nlp = (
            await analyze_text(on_screen_text, db=None, channel="video_ocr", source_modality="video_ocr")
            if on_screen_text.strip()
            else None
        )

        # Build timestamped timeline entries from Visual, Speech, and OCR findings
        _update_job_progress(db, record, 92, "Building dual-risk assessment & evidence timeline")

        for fp in deepfake_res.get("frame_predictions", []):
            if fp["fake_probability"] >= settings.DEEPFAKE_SUSPICIOUS_THRESHOLD:
                ts = fp["timestamp_seconds"]
                sev = "high" if fp["fake_probability"] >= settings.DEEPFAKE_HIGH_RISK_THRESHOLD else "medium"
                timeline_events.append({
                    "start": ts,
                    "end": round(ts + 1.0, 2),
                    "category": "Potential Facial Manipulation",
                    "severity": sev,
                    "explanation": f"Visual deepfake classifier flagged face crop (score: {fp['fake_probability']}).",
                    "excerpt": f"Frame @{ts}s",
                    "source_modality": "video_visual",
                })
                evidence_records.append({
                    "indicator_type": "visual_manipulation_signal",
                    "source_modality": "video_visual",
                    "severity": sev,
                    "description": f"Potential facial manipulation detected at {ts}s (score: {fp['fake_probability']}).",
                    "evidence": f"Timestamp {ts}s",
                    "model_or_rule": deepfake_res.get("model_used") or "Deepfake Classifier",
                    "confidence": fp["fake_probability"],
                    "bounding_box": fp.get("bbox"),
                    "timestamp_seconds": ts,
                    "timestamp_end_seconds": round(ts + 1.0, 2),
                })

        if speech_nlp:
            for seg in transcript_info.get("segments", []):
                seg_l = seg["text"].lower()
                matched_hp = [hp for hp in speech_nlp.get("highlighted_phrases", []) if hp["phrase"].lower() in seg_l]
                if matched_hp:
                    reasons = ", ".join(m["reason"] for m in matched_hp)
                    timeline_events.append({
                        "start": seg["start"],
                        "end": seg["end"],
                        "category": "Suspicious Spoken Claim",
                        "severity": "high",
                        "explanation": f"Speech segment flagged: {reasons}.",
                        "excerpt": seg["text"][:160],
                        "source_modality": "video_audio",
                    })
                    evidence_records.append({
                        "indicator_type": "suspicious_speech_claim",
                        "source_modality": "video_audio",
                        "severity": "high",
                        "description": f"Spoken claim ({seg['start']}s–{seg['end']}s): {reasons}.",
                        "evidence": seg["text"][:200],
                        "model_or_rule": "Faster-Whisper + NLP Scam Detector",
                        "timestamp_seconds": seg["start"],
                        "timestamp_end_seconds": seg["end"],
                    })
            for ind in speech_nlp.get("indicators", []):
                evidence_records.append({**ind, "timestamp_seconds": 0.0})

        if ocr_nlp:
            for ind in ocr_nlp.get("indicators", []):
                ev_str = (ind.get("evidence") or "").lower()
                match_ts = next((x["timestamp"] for x in dedup_lines if ev_str and ev_str.split(",")[0].strip() in x["text"].lower()), 0.0)
                timeline_events.append({
                    "start": match_ts,
                    "end": round(match_ts + 1.0, 2),
                    "category": "Suspicious On-Screen Text / Link",
                    "severity": ind["severity"],
                    "explanation": ind["description"],
                    "excerpt": (ind.get("evidence") or "")[:160],
                    "source_modality": "video_ocr",
                })
                evidence_records.append({**ind, "timestamp_seconds": match_ts, "timestamp_end_seconds": round(match_ts + 1.0, 2)})

        timeline_events.sort(key=lambda e: e["start"])

        # Independent Fraud Risk vs Manipulation Risk!
        rule_scores = []
        model_confs = []
        extracted_urls: List[str] = []

        if speech_nlp:
            rule_scores.append(float(speech_nlp.get("rule_risk_score") or 0.0))
            if speech_nlp.get("model_confidence") is not None:
                model_confs.append(float(speech_nlp["model_confidence"]))
            extracted_urls.extend(speech_nlp["metadata"].get("extracted_urls", []))

        if ocr_nlp:
            rule_scores.append(float(ocr_nlp.get("rule_risk_score") or 0.0))
            if ocr_nlp.get("model_confidence") is not None:
                model_confs.append(float(ocr_nlp["model_confidence"]))
            extracted_urls.extend(ocr_nlp["metadata"].get("extracted_urls", []))

        for qr in qr_findings:
            rule_scores.append(float(qr.get("rule_risk_score") or 0.0))

        max_fraud_rule = max(rule_scores) if rule_scores else 0.0
        max_fraud_conf = max(model_confs) if model_confs else None

        fraud_category = "No Immediate Threat Indicators"
        if speech_nlp and speech_nlp["fraud_category"] != "No Immediate Threat Indicators":
            fraud_category = speech_nlp["fraud_category"]
        elif ocr_nlp and ocr_nlp["fraud_category"] != "No Immediate Threat Indicators":
            fraud_category = ocr_nlp["fraud_category"]
        elif qr_findings:
            fraud_category = qr_findings[0]["fraud_category"]

        # Fraud Risk depends ONLY on fraud signals (never assume AI media == scam!)
        if max_fraud_rule >= 0.60 or (speech_nlp and speech_nlp["risk_level"] == "High Risk") or (ocr_nlp and ocr_nlp["risk_level"] == "High Risk") or any(q["risk_level"] == "High Risk" for q in qr_findings):
            fraud_risk = "High Risk"
        elif max_fraud_rule >= 0.25 or any(q["risk_level"] == "Suspicious" for q in qr_findings):
            fraud_risk = "Suspicious"
        elif not transcript_text.strip() and not on_screen_text.strip():
            fraud_risk = "Inconclusive"
        else:
            fraud_risk = "Low Risk"

        # Manipulation Risk depends ONLY on visual deepfake analysis!
        manipulation_risk = deepfake_res["risk_level"]

        explanation = (
            f"Video '{original_filename}' ({video_meta['duration_seconds']}s, {len(sampled_frames)} sampled frames, "
            f"{deepfake_res.get('faces_detected_frames', 0)} valid face frames) evaluated with independent assessments. "
            f"Fraud Risk: {fraud_risk} ({fraud_category}). "
            f"Facial Manipulation Risk: {manipulation_risk} ({deepfake_res['reason']}). "
            f"Audio Synthetic Voice Risk: {antispoof_res.get('risk_level', 'Inconclusive')} ({antispoof_res.get('reason', '')}). "
            "Remember: an unedited authentic video can still promote fraud, while an AI-generated video may be non-fraudulent."
        )

        precautions = [
            "Verify celebrity endorsements, investment schemes, or official notices through verified official channels.",
            "Never transfer funds, share OTPs, or install APKs promoted inside social media videos or ads.",
            "Preserve suspicious video URLs or screen recordings when reporting fraud on 1930 or cybercrime.gov.in.",
        ]

        legal_refs = get_relevant_laws(db, fraud_category if fraud_risk != "Low Risk" else "Deepfake Manipulation")
        proc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        record.status = "completed"
        record.progress_percent = 100
        record.progress_stage = "Analysis complete"
        record.risk_level = fraud_risk
        record.fraud_risk_level = fraud_risk
        record.manipulation_risk_level = manipulation_risk
        record.fraud_category = fraud_category
        record.model_confidence = max_fraud_conf
        record.manipulation_model_confidence = deepfake_res.get("model_confidence")
        record.model_name = f"MultimodalVideoFusion(Whisper+EasyOCR+{deepfake_res.get('model_used', settings.DEEPFAKE_MODEL_NAME)})"
        record.model_version = "1.2.0"
        record.model_availability = (
            f"Deepfake: {deepfake_res['model_availability']} | "
            f"VoiceAntiSpoof: {antispoof_res.get('model_availability', 'Inconclusive')} | "
            f"ASR: {transcript_info['engine']}"
        )
        record.rule_risk_score = round(min(1.0, max_fraud_rule), 3)
        record.media_manipulation_status = manipulation_risk
        record.processing_time_ms = proc_ms
        record.limitations = (
            "Visual deepfake assessment crops detectable frontal/profile faces and uses multi-frame median consensus; "
            f"videos with fewer than {settings.DEEPFAKE_MIN_VALID_FACE_FRAMES} valid face frames return Inconclusive. "
            "Whisper is used strictly for speech transcription, while synthetic voice detection remains independent."
        )
        record.provenance_status = provenance["status"]
        record.provenance_json = provenance
        record.audio_analysis_json = {
            "synthetic_voice_assessment": antispoof_res,
            "speech_transcription": transcript_info,
            "acoustic_features": acoustic,
        }
        record.highlighted_phrases_json = (
            (speech_nlp.get("highlighted_phrases", []) if speech_nlp else [])
            + (ocr_nlp.get("highlighted_phrases", []) if ocr_nlp else [])
        )
        record.explanation = explanation
        record.precautions = precautions
        record.legal_references = legal_refs
        record.metadata_json = {
            "video_metadata": video_meta,
            "deepfake_analysis": deepfake_res,
            "audio_manipulation_assessment": antispoof_res,
            "speech_transcription": transcript_info,
            "on_screen_text": on_screen_text,
            "on_screen_segments": dedup_lines,
            "timeline": timeline_events,
            "extracted_urls": list(dict.fromkeys(extracted_urls)),
            "extracted_phones": list(dict.fromkeys(PHONE_REGEX.findall(transcript_text + "\n" + on_screen_text))),
            "qr_findings": qr_findings,
            "provenance": provenance,
            "temp_files_deleted": not retention_consented,
        }

        for ind in evidence_records:
            db.add(
                DetectionIndicator(
                    detection_id=record.id,
                    indicator_type=str(ind["indicator_type"])[:64],
                    source_modality=str(ind.get("source_modality", "video"))[:32],
                    severity=str(ind.get("severity", "medium"))[:20],
                    description=str(ind["description"]),
                    evidence=(str(ind.get("evidence"))[:500] if ind.get("evidence") else None),
                    model_or_rule=ind.get("model_or_rule"),
                    confidence=ind.get("confidence"),
                    bounding_box=ind.get("bounding_box"),
                    timestamp_seconds=ind.get("timestamp_seconds"),
                    timestamp_end_seconds=ind.get("timestamp_end_seconds"),
                )
            )
        db.commit()
    except Exception as exc:
        record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
        if record:
            record.status = "failed"
            record.progress_percent = 100
            record.progress_stage = "Analysis failed"
            record.risk_level = "Inconclusive"
            record.fraud_risk_level = "Inconclusive"
            record.manipulation_risk_level = "Inconclusive"
            record.explanation = f"Video processing could not be completed: {str(exc)[:250]}"
            db.commit()
    finally:
        db.close()
        if not retention_consented:
            for p in (video_path, wav_path):
                try:
                    if p.exists():
                        os.remove(p)
                except OSError:
                    pass
