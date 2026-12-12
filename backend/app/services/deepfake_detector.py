from typing import Any, Dict, List
import cv2
import numpy as np
from PIL import Image
from app.config import get_settings

settings = get_settings()

_face_cascade = None
_df_pipeline = None
_df_load_attempted = False
_df_load_error: str = ""


def _get_face_cascade():
    global _face_cascade
    if _face_cascade is None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(cascade_path)
    return _face_cascade


def _load_deepfake_pipeline():
    """Attempt to load a compatible pretrained deepfake classifier via transformers without fabricating results."""
    global _df_pipeline, _df_load_attempted, _df_load_error
    if _df_load_attempted:
        return _df_pipeline
    _df_load_attempted = True

    if not settings.DEEPFAKE_MODEL_ENABLED:
        _df_load_error = "Deepfake model disabled in configuration."
        return None

    try:
        from transformers import pipeline
        # local_files_only=True first or standard load; catches offline/missing weight errors cleanly
        _df_pipeline = pipeline(
            "image-classification",
            model=settings.DEEPFAKE_MODEL_NAME,
            device=-1,
        )
    except Exception as exc:
        _df_pipeline = None
        _df_load_error = f"Pretrained deepfake model '{settings.DEEPFAKE_MODEL_NAME}' unavailable: {str(exc)[:180]}"
    return _df_pipeline


def analyze_video_frames_for_deepfake(sampled_frames: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Detect faces across sampled frames and evaluate with pretrained deepfake model when available.
    Per project requirements: if model is unavailable or no suitable face is detected, return Inconclusive
    rather than generating fake predictions.
    """
    cascade = _get_face_cascade()
    faces_detected = 0
    face_crops: List[Dict[str, Any]] = []

    for item in sampled_frames:
        frame_bgr = item["frame"]
        ts = item["timestamp_seconds"]
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        rects = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(60, 60))
        if len(rects) > 0:
            faces_detected += 1
            # Pick largest face in frame
            x, y, w, h = max(rects, key=lambda r: int(r[2]) * int(r[3]))
            pad = int(0.15 * max(w, h))
            x1 = max(0, x - pad)
            y1 = max(0, y - pad)
            x2 = min(frame_bgr.shape[1], x + w + pad)
            y2 = min(frame_bgr.shape[0], y + h + pad)
            crop_rgb = cv2.cvtColor(frame_bgr[y1:y2, x1:x2], cv2.COLOR_BGR2RGB)
            face_crops.append({"timestamp_seconds": ts, "pil": Image.fromarray(crop_rgb)})

    if faces_detected == 0:
        return {
            "status": "Inconclusive",
            "model_used": None,
            "model_confidence": None,
            "faces_detected_frames": 0,
            "suspicious_timestamps": [],
            "reason": "No suitable human face was detected across sampled video frames; deepfake analysis is Inconclusive.",
        }

    clf = _load_deepfake_pipeline()
    if clf is None:
        return {
            "status": "Inconclusive",
            "model_used": None,
            "model_confidence": None,
            "faces_detected_frames": faces_detected,
            "suspicious_timestamps": [],
            "reason": (
                f"Detected faces in {faces_detected} frame(s), but pretrained deepfake weights are not locally available. "
                f"Returning Inconclusive rather than fabricating a manipulation score. ({_df_load_error})"
            ),
        }

    fake_scores: List[float] = []
    suspicious_timestamps: List[float] = []
    for crop in face_crops[:15]:
        try:
            preds = clf(crop["pil"])
            fake_prob = 0.0
            for p in preds:
                label = str(p.get("label", "")).lower()
                if "fake" in label or "deepfake" in label or "ai" in label:
                    fake_prob = max(fake_prob, float(p.get("score", 0.0)))
            fake_scores.append(fake_prob)
            if fake_prob >= 0.60:
                suspicious_timestamps.append(crop["timestamp_seconds"])
        except Exception:
            continue

    if not fake_scores:
        return {
            "status": "Inconclusive",
            "model_used": settings.DEEPFAKE_MODEL_NAME,
            "model_confidence": None,
            "faces_detected_frames": faces_detected,
            "suspicious_timestamps": [],
            "reason": "Deepfake inference failed on detected face crops; returning Inconclusive.",
        }

    avg_fake = float(np.mean(fake_scores))
    max_fake = float(np.max(fake_scores))
    if max_fake >= 0.65 or avg_fake >= 0.55:
        status = "Potential Manipulation"
    else:
        status = "Low Manipulation Likelihood"

    return {
        "status": status,
        "model_used": settings.DEEPFAKE_MODEL_NAME,
        "model_confidence": round(avg_fake, 3),
        "faces_detected_frames": faces_detected,
        "suspicious_timestamps": suspicious_timestamps,
        "reason": f"Evaluated {len(fake_scores)} face crops with {settings.DEEPFAKE_MODEL_NAME} (mean synthetic score: {avg_fake:.2f}).",
    }
