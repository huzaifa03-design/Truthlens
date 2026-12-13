import json
from pathlib import Path
from typing import Any, Dict, List
from app.config import get_settings

settings = get_settings()


def _load_eval_json(filename: str) -> Dict[str, Any] | None:
    p = Path(settings.EVAL_DIR) / filename
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def get_model_registry_status() -> List[Dict[str, Any]]:
    """Return real-time availability, datasets, versions, and saved metrics for all TruthLens models."""
    url_eval = _load_eval_json("url_model_eval.json")
    text_eval = _load_eval_json("text_model_eval.json")
    image_eval = _load_eval_json("image_model_eval.json")
    video_eval = _load_eval_json("video_model_eval.json")
    audio_eval = _load_eval_json("audio_model_eval.json")

    url_model_exists = (Path(settings.MODEL_DIR) / "url_best_model.joblib").exists() or (
        Path(settings.MODEL_DIR) / "url_rf_model.joblib"
    ).exists()
    text_model_exists = (Path(settings.MODEL_DIR) / "text_lr_model.joblib").exists() and (
        Path(settings.MODEL_DIR) / "text_tfidf.joblib"
    ).exists()

    # Check local HuggingFace cache / checkpoints for heavy pretrained vision & audio models
    hf_cache = Path.home() / ".cache" / "huggingface" / "hub"
    deepfake_ckpt_exists = Path(settings.DEEPFAKE_CHECKPOINT_PATH).exists()
    deepfake_cached = deepfake_ckpt_exists or (
        hf_cache.exists() and any("deepfake" in d.name.lower() for d in hf_cache.iterdir() if d.is_dir())
    )
    img_manip_cached = hf_cache.exists() and any(
        "sdxl-detector" in d.name.lower() or "image" in d.name.lower() and "detect" in d.name.lower()
        for d in hf_cache.iterdir()
        if d.is_dir()
    )
    whisper_cached = hf_cache.exists() and any("whisper" in d.name.lower() for d in hf_cache.iterdir() if d.is_dir())
    easyocr_cached = (Path.home() / ".EasyOCR" / "model" / "craft_mlt_25k.pth").exists()
    audio_ckpt_exists = (Path(settings.ML_CHECKPOINTS_DIR) / "aasist_asvspoof.pth").exists() or (
        Path(settings.ML_CHECKPOINTS_DIR) / "rawnet2_asvspoof.pth"
    ).exists()

    return [
        {
            "id": "url_phishing_classifier",
            "model_name": (url_eval or {}).get("best_model_name", "RandomForestPhishingClassifier"),
            "model_version": "1.1.0",
            "modality": "url",
            "dataset_used": (url_eval or {}).get("dataset_source", "TruthLens Safe URL Benchmark"),
            "training_status": "Trained" if url_model_exists else "Training required",
            "evaluation_status": "Evaluated" if url_eval else "Pending",
            "checkpoint_availability": "Present" if url_model_exists else "Missing",
            "supported_languages": ["URL / ASCII / IDN Punycode"],
            "last_evaluation_date": (url_eval or {}).get("trained_at_utc"),
            "metrics": url_eval,
            "inference_availability": "Ready" if url_model_exists else "Rule-based fallback",
        },
        {
            "id": "text_scam_classifier",
            "model_name": (text_eval or {}).get("best_model_name", "TFIDF_LogisticRegressionScamClassifier"),
            "model_version": "1.1.0",
            "modality": "text",
            "dataset_used": (text_eval or {}).get("dataset_source", "UCI SMS Spam Collection + Indian Fraud Dataset"),
            "training_status": "Trained" if text_model_exists else "Training required",
            "evaluation_status": "Evaluated" if text_eval else "Pending",
            "checkpoint_availability": "Present" if text_model_exists else "Missing",
            "supported_languages": ["en", "hi (rule+translit)", "kn (rule+translit)"],
            "last_evaluation_date": (text_eval or {}).get("trained_at_utc"),
            "metrics": text_eval,
            "inference_availability": "Ready" if text_model_exists else "Rule-based fallback",
        },
        {
            "id": "ocr_easyocr_engine",
            "model_name": "EasyOCR (CRAFT + CRNN)",
            "model_version": "1.7.2",
            "modality": "image_ocr",
            "dataset_used": "Pretrained scene text weights",
            "training_status": "Pretrained",
            "evaluation_status": "Operational check passed" if easyocr_cached else "Pending weight cache",
            "checkpoint_availability": "Present" if easyocr_cached else "Checkpoint missing",
            "supported_languages": ["en"],
            "last_evaluation_date": None,
            "metrics": None,
            "inference_availability": "Ready" if easyocr_cached else "Checkpoint missing",
        },
        {
            "id": "image_manipulation_detector",
            "model_name": settings.IMAGE_MANIPULATION_MODEL_NAME,
            "model_version": "pretrained",
            "modality": "image_manipulation",
            "dataset_used": "CASIA v2 / Columbia / GenImage (Manual external datasets)",
            "training_status": "Pretrained checkpoint reference",
            "evaluation_status": "Evaluated" if image_eval else "Dataset unavailable",
            "checkpoint_availability": "Present" if img_manip_cached else "Checkpoint missing",
            "supported_languages": ["Visual RGB"],
            "last_evaluation_date": (image_eval or {}).get("evaluated_at_utc"),
            "metrics": image_eval,
            "inference_availability": "Ready" if img_manip_cached else "Rule-based fallback",
        },
        {
            "id": "video_deepfake_detector",
            "model_name": settings.DEEPFAKE_MODEL_NAME,
            "model_version": "tf_efficientnet_b7_ns-dfdc-0.36" if deepfake_ckpt_exists else "pretrained-vit",
            "modality": "video_deepfake",
            "dataset_used": (video_eval or {}).get("dataset_source", "DFD + DFDC + FaceForensics++ (64-video held-out benchmark)"),
            "training_status": "Pretrained MIT checkpoint loaded" if deepfake_ckpt_exists else "Pretrained checkpoint reference",
            "evaluation_status": "Evaluated" if video_eval else "Dataset unavailable",
            "checkpoint_availability": "Present" if deepfake_cached else "Checkpoint missing",
            "supported_languages": ["Visual Face Crops (380x380 RGB)"],
            "last_evaluation_date": (video_eval or {}).get("evaluated_at_utc"),
            "metrics": video_eval,
            "inference_availability": "Ready" if deepfake_cached else "Checkpoint missing",
        },
        {
            "id": "whisper_speech_transcriber",
            "model_name": "Faster-Whisper (tiny)",
            "model_version": "1.1.0",
            "modality": "speech_to_text",
            "dataset_used": "Multilingual ASR (Speech transcription only — NOT a deepfake detector)",
            "training_status": "Pretrained",
            "evaluation_status": "Operational" if whisper_cached else "Downloads on first run",
            "checkpoint_availability": "Present" if whisper_cached else "Checkpoint missing",
            "supported_languages": ["en", "hi", "kn"],
            "last_evaluation_date": None,
            "metrics": None,
            "inference_availability": "Ready" if whisper_cached else "Checkpoint missing",
        },
        {
            "id": "audio_antispoof_detector",
            "model_name": "AASIST / RawNet2 Anti-Spoofing",
            "model_version": "asvspoof-checkpoint",
            "modality": "audio_deepfake",
            "dataset_used": "ASVspoof 2019/2021 LA / FakeAVCeleb (Manual registration)",
            "training_status": "Requires ASVspoof checkpoint",
            "evaluation_status": "Evaluated" if audio_eval else "Dataset unavailable",
            "checkpoint_availability": "Present" if audio_ckpt_exists else "Checkpoint missing",
            "supported_languages": ["16kHz Mono Audio"],
            "last_evaluation_date": (audio_eval or {}).get("evaluated_at_utc"),
            "metrics": audio_eval,
            "inference_availability": "Ready" if audio_ckpt_exists else "Checkpoint missing",
        },
    ]
