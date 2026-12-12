import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import SessionLocal
from app.models.detection import DetectionIndicator, DetectionRecord
from app.services.deepfake_detector import analyze_video_frames_for_deepfake
from app.services.image_detector import extract_text_from_cv_image
from app.services.legal_helper import get_recommended_tutorial_slug, get_relevant_laws
from app.services.nlp_detector import PHONE_REGEX, URL_REGEX, analyze_text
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
        step = max(1, int(round(fps * max(1, interval_sec))))
        idx = 0
        while len(frames) < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % step == 0:
                ts = round(idx / fps, 2)
                frames.append({"timestamp_seconds": ts, "frame": frame})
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
        return False, "Video contains no extractable audio stream or audio extraction failed"
    except Exception as exc:
        return False, f"FFmpeg audio extraction failed: {str(exc)[:120]}"


def _transcribe_audio(wav_path: Path, language_hint: Optional[str] = None) -> Dict[str, Any]:
    model = _get_whisper_model()
    if model is None:
        return {"transcript": "", "language": None, "engine": "whisper_unavailable"}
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
        return {"transcript": "", "language": None, "engine": f"whisper_error: {str(exc)[:100]}"}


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
    """Background multimodal video analysis pipeline with automatic temp-file cleanup."""
    video_path = Path(video_path_str)
    wav_path = video_path.with_suffix(".wav")
    db = SessionLocal()
    try:
        record = db.query(DetectionRecord).filter(DetectionRecord.id == record_id).first()
        if not record:
            return

        _update_job_progress(db, record, 10, "Inspecting video stream & extracting frames")
        video_meta = inspect_video_metadata(video_path)
        sampled_frames = _extract_sampled_frames(
            video_path, interval_sec=settings.VIDEO_FRAME_INTERVAL_SECONDS, max_frames=30
        )

        # A. Visual Frame & Deepfake Analysis
        _update_job_progress(db, record, 30, "Analyzing visual frames & face manipulation")
        deepfake_res = analyze_video_frames_for_deepfake(sampled_frames)

        # B. Audio Extraction + Faster Whisper Speech-to-Text
        _update_job_progress(db, record, 50, "Extracting audio and transcribing speech")
        audio_ok, audio_msg = _extract_audio_wav(video_path, wav_path)
        transcript_info = (
            _transcribe_audio(wav_path, language_hint=language_hint)
            if audio_ok
            else {"transcript": "", "segments": [], "language": None, "engine": audio_msg}
        )
        transcript_text = transcript_info.get("transcript", "")
        speech_nlp = (
            await analyze_text(transcript_text, db=None, channel="video_speech", source_modality="video")
            if transcript_text.strip()
            else None
        )

        # C. On-Screen OCR & QR Code Detection
        _update_job_progress(db, record, 75, "Scanning sampled frames for on-screen text and QR codes")
        seen_lines: set[str] = set()
        dedup_lines: List[str] = []
        timeline_indicators: List[Dict[str, Any]] = []
        qr_findings: List[Dict[str, Any]] = []
        seen_qr_payloads: set[str] = set()

        for item in sampled_frames[:20]:
            ts = item["timestamp_seconds"]
            frame = item["frame"]
            _, lines, _ = extract_text_from_cv_image(frame)
            for ln in lines:
                norm = " ".join(ln.lower().split())
                if len(norm) >= 3 and norm not in seen_lines:
                    seen_lines.add(norm)
                    dedup_lines.append(ln)

            ok_enc, buf = cv2.imencode(".png", frame)
            if ok_enc:
                for qp in decode_qr_from_image_bytes(buf.tobytes()):
                    if qp not in seen_qr_payloads:
                        seen_qr_payloads.add(qp)
                        q_res = await analyze_qr_payload(qp, db=None)
                        q_res["timestamp_seconds"] = ts
                        qr_findings.append(q_res)
                        timeline_indicators.append({
                            "indicator_type": "video_frame_qr_code",
                            "severity": "high" if q_res["risk_level"] == "High Risk" else "medium",
                            "description": f"QR code detected in video frame ({q_res['fraud_category']}).",
                            "evidence": qp[:140],
                            "timestamp_seconds": ts,
                        })

        on_screen_text = "\n".join(dedup_lines)
        ocr_nlp = (
            await analyze_text(on_screen_text, db=None, channel="video_ocr", source_modality="video")
            if on_screen_text.strip()
            else None
        )

        # D. Multimodal Result Fusion (Keep media manipulation and fraud risk separate!)
        _update_job_progress(db, record, 90, "Combining multimodal evidence and legal guidance")

        for ts in deepfake_res.get("suspicious_timestamps", []):
            timeline_indicators.append({
                "indicator_type": "visual_manipulation_signal",
                "severity": "medium",
                "description": "Face region showed synthetic manipulation indicators in pretrained classifier.",
                "evidence": f"Timestamp {ts}s",
                "timestamp_seconds": ts,
            })

        rule_scores = []
        model_confs = []
        extracted_urls: List[str] = []

        if speech_nlp:
            rule_scores.append(float(speech_nlp.get("rule_risk_score") or 0.0))
            if speech_nlp.get("model_confidence") is not None:
                model_confs.append(float(speech_nlp["model_confidence"]))
            extracted_urls.extend(speech_nlp["metadata"].get("extracted_urls", []))
            for ind in speech_nlp.get("indicators", []):
                timeline_indicators.append({**ind, "indicator_type": f"audio_{ind['indicator_type']}", "timestamp_seconds": 0.0})

        if ocr_nlp:
            rule_scores.append(float(ocr_nlp.get("rule_risk_score") or 0.0))
            if ocr_nlp.get("model_confidence") is not None:
                model_confs.append(float(ocr_nlp["model_confidence"]))
            extracted_urls.extend(ocr_nlp["metadata"].get("extracted_urls", []))
            for ind in ocr_nlp.get("indicators", []):
                timeline_indicators.append({**ind, "indicator_type": f"ocr_{ind['indicator_type']}"})

        for qr in qr_findings:
            rule_scores.append(float(qr.get("rule_risk_score") or 0.0))

        max_fraud_rule = max(rule_scores) if rule_scores else 0.0
        max_model_conf = max(model_confs) if model_confs else None

        # Fraud category aggregation
        fraud_category = "No Immediate Threat Indicators"
        if speech_nlp and speech_nlp["fraud_category"] != "No Immediate Threat Indicators":
            fraud_category = speech_nlp["fraud_category"]
        elif ocr_nlp and ocr_nlp["fraud_category"] != "No Immediate Threat Indicators":
            fraud_category = ocr_nlp["fraud_category"]
        elif qr_findings:
            fraud_category = qr_findings[0]["fraud_category"]

        # Documented Multimodal Aggregation Rules:
        # 1. Media manipulation status is tracked independently from fraud risk.
        # 2. A deepfake video with no financial/scam claims is NOT automatically High Risk financial fraud,
        #    though Potential Manipulation elevates caution to at least Suspicious.
        # 3. Any high-risk scam speech/OCR/URL/QR elevates fraud risk to High Risk even if video is real.
        if max_fraud_rule >= 0.60 or (speech_nlp and speech_nlp["risk_level"] == "High Risk") or (ocr_nlp and ocr_nlp["risk_level"] == "High Risk") or any(q["risk_level"] == "High Risk" for q in qr_findings):
            overall_risk = "High Risk"
        elif max_fraud_rule >= 0.25 or deepfake_res["status"] == "Potential Manipulation" or any(q["risk_level"] == "Suspicious" for q in qr_findings):
            overall_risk = "Suspicious"
        elif not transcript_text.strip() and not on_screen_text.strip() and deepfake_res["status"] == "Inconclusive":
            overall_risk = "Inconclusive"
        else:
            overall_risk = "Low Risk"

        explanation = (
            f"Video '{original_filename}' ({video_meta['duration_seconds']}s, {len(sampled_frames)} sampled frames) analyzed across visual, audio, OCR, and QR channels. "
            f"Media manipulation check: {deepfake_res['status']} ({deepfake_res['reason']}). "
            f"Fraud content assessment: {overall_risk} ({fraud_category}). "
            "Note: Media authenticity and scam intent are evaluated independently — an unedited video can still promote fraud, and AI media is not inherently fraudulent."
        )

        precautions = [
            "Verify celebrity endorsements, investment claims, or government notices through official verified channels.",
            "Never transfer money, share OTPs, or install APKs promoted inside social media videos or ads.",
            "Keep suspicious video links or screen recordings if filing a complaint at 1930 or cybercrime.gov.in.",
        ]

        legal_refs = get_relevant_laws(db, fraud_category)

        record.status = "completed"
        record.progress_percent = 100
        record.progress_stage = "Analysis complete"
        record.risk_level = overall_risk
        record.fraud_category = fraud_category
        record.model_confidence = max_model_conf
        record.model_name = "MultimodalVideoFusion(Whisper+EasyOCR+Deepfake)"
        record.rule_risk_score = round(min(1.0, max_fraud_rule), 3)
        record.media_manipulation_status = deepfake_res["status"]
        record.explanation = explanation
        record.precautions = precautions
        record.legal_references = legal_refs
        record.recommended_tutorial_slug = get_recommended_tutorial_slug(fraud_category)
        record.metadata_json = {
            "video_metadata": video_meta,
            "deepfake_analysis": deepfake_res,
            "speech_transcription": transcript_info,
            "on_screen_text": on_screen_text,
            "extracted_urls": list(dict.fromkeys(extracted_urls)),
            "extracted_phones": list(dict.fromkeys(PHONE_REGEX.findall(transcript_text + "\n" + on_screen_text))),
            "qr_findings": qr_findings,
            "temp_files_deleted": not retention_consented,
        }

        for ind in timeline_indicators:
            db.add(
                DetectionIndicator(
                    detection_id=record.id,
                    indicator_type=ind["indicator_type"][:64],
                    severity=ind["severity"],
                    description=ind["description"],
                    evidence=(ind.get("evidence") or "")[:500] or None,
                    timestamp_seconds=ind.get("timestamp_seconds"),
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
            record.explanation = f"Video processing could not be completed: {str(exc)[:250]}"
            db.commit()
    finally:
        db.close()
        # Automatic cleanup unless user explicitly consented to retention
        if not retention_consented:
            for p in (video_path, wav_path):
                try:
                    if p.exists():
                        os.remove(p)
                except OSError:
                    pass
