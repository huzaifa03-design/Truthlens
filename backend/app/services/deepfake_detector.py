import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

_face_cascade = None
_profile_cascade = None
_df_engine: Optional[Dict[str, Any]] = None
_df_load_attempted = False
_df_load_error: str = ""

_IMAGENET_MEAN = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
_IMAGENET_STD = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)


class DeepFakeClassifier(nn.Module):
    """
    Compatible EfficientNet-B7 NoisyStudent video deepfake detector architecture
    from selimsef/dfdc_deepfake_challenge (MIT License).
    Single binary logit trained with BCEWithLogitsLoss (1 = Deepfake, 0 = Real).
    """

    def __init__(self, encoder_name: str = "tf_efficientnet_b7.ns_jft_in1k", features: int = 2560) -> None:
        super().__init__()
        import timm

        self.encoder = timm.create_model(encoder_name, pretrained=False, drop_path_rate=0.2)
        self.avg_pool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(0.0)
        self.fc = nn.Linear(features, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.encoder.forward_features(x)
        x = self.avg_pool(x).flatten(1)
        x = self.dropout(x)
        return self.fc(x)


def _get_face_cascades() -> Tuple[cv2.CascadeClassifier, cv2.CascadeClassifier]:
    global _face_cascade, _profile_cascade
    if _face_cascade is None:
        _face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if _profile_cascade is None:
        _profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")
    return _face_cascade, _profile_cascade


def _resolve_fake_index(id2label: Dict[Any, str]) -> int:
    for k, v in id2label.items():
        lbl = str(v).lower()
        if "fake" in lbl or "deepfake" in lbl or "spoof" in lbl:
            return int(k)
    return 1


def _load_deepfake_engine() -> Optional[Dict[str, Any]]:
    """
    Load the configured deepfake detector strictly in eval() mode with verified
    checkpoint weights, class mappings, and training preprocessing parameters.
    """
    global _df_engine, _df_load_attempted, _df_load_error
    if _df_load_attempted:
        return _df_engine
    _df_load_attempted = True

    if not settings.DEEPFAKE_MODEL_ENABLED:
        _df_load_error = "Deepfake model disabled in configuration."
        return None

    model_name = settings.DEEPFAKE_MODEL_NAME
    ckpt_path = Path(settings.DEEPFAKE_CHECKPOINT_PATH)

    # 1. Primary specialized video deepfake detector: selimsef EfficientNet-B7 (DFDC MIT)
    if model_name.startswith("selimsef/") or model_name.endswith(".pth"):
        target_ckpt = Path(model_name) if model_name.endswith(".pth") else ckpt_path
        if not target_ckpt.exists():
            _df_load_error = f"Video deepfake checkpoint missing at '{target_ckpt}'."
            return None
        try:
            model = DeepFakeClassifier()
            ckpt = torch.load(str(target_ckpt), map_location="cpu", weights_only=False)
            sd = ckpt.get("state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
            clean_sd = {k[7:] if k.startswith("module.") else k: v for k, v in sd.items()}
            model.load_state_dict(clean_sd, strict=True)
            model.eval()
            _df_engine = {
                "kind": "selimsef_effnet_b7",
                "model": model,
                "model_name": model_name,
                "pad_ratio": 0.3333,
                "input_size": 380,
                "id2label": {0: "Real", 1: "Fake"},
            }
            logger.info("[DeepfakeDetector] Loaded %s in eval() mode from %s", model_name, target_ckpt)
            return _df_engine
        except Exception as exc:
            _df_engine = None
            _df_load_error = f"Failed to load video deepfake checkpoint '{target_ckpt}': {str(exc)[:140]}"
            return None

    # 2. Fallback configurable HuggingFace ViT / Swin / SigLIP deepfake classifier (no AutoImageProcessor)
    local_only = os.environ.get("SAFENET_OFFLINE_TEST_MODE") == "1"
    try:
        from huggingface_hub import hf_hub_download
        from transformers.models.siglip.modeling_siglip import SiglipForImageClassification
        from transformers.models.swin.modeling_swin import SwinForImageClassification
        from transformers.models.vit.modeling_vit import ViTForImageClassification

        cfg_path = hf_hub_download(model_name, "config.json", local_files_only=local_only)
        pre_path = hf_hub_download(model_name, "preprocessor_config.json", local_files_only=local_only)
        cfg_json = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
        preproc_cfg = json.loads(Path(pre_path).read_text(encoding="utf-8"))
        mtype = cfg_json.get("model_type", "vit")
        if mtype == "swin":
            model = SwinForImageClassification.from_pretrained(model_name, local_files_only=local_only)
        elif mtype == "siglip":
            model = SiglipForImageClassification.from_pretrained(model_name, local_files_only=local_only)
        else:
            model = ViTForImageClassification.from_pretrained(model_name, local_files_only=local_only)
        model.eval()
        id2label = getattr(model.config, "id2label", {0: "Real", 1: "Fake"})
        _df_engine = {
            "kind": "hf_transformer",
            "model": model,
            "model_name": model_name,
            "pad_ratio": 0.25,
            "preproc_cfg": preproc_cfg,
            "num_labels": int(getattr(model.config, "num_labels", 2)),
            "id2label": id2label,
            "fake_idx": _resolve_fake_index(id2label),
            "real_indices": [int(k) for k, v in id2label.items() if "real" in str(v).lower()],
        }
        logger.info("[DeepfakeDetector] Loaded HF model %s in eval() mode (id2label=%s)", model_name, id2label)
    except Exception as exc:
        _df_engine = None
        _df_load_error = f"Pretrained deepfake model '{model_name}' unavailable ({str(exc)[:140]})."
    return _df_engine


def _isotropically_resize_plus_center(rgb_arr: np.ndarray, input_size: int = 380) -> np.ndarray:
    """Match selimsef DFDC training geometry: aspect-preserving resize + zero-padded square center."""
    h, w = rgb_arr.shape[:2]
    if max(w, h) != input_size:
        scale = input_size / max(w, h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        interp = cv2.INTER_CUBIC if scale > 1.0 else cv2.INTER_AREA
        rgb_arr = cv2.resize(rgb_arr, (nw, nh), interpolation=interp)
    rgb_arr = rgb_arr[:input_size, :input_size]
    canvas = np.zeros((input_size, input_size, 3), dtype=np.uint8)
    sh = (input_size - rgb_arr.shape[0]) // 2
    sw = (input_size - rgb_arr.shape[1]) // 2
    canvas[sh : sh + rgb_arr.shape[0], sw : sw + rgb_arr.shape[1], :] = rgb_arr
    return canvas


def _preprocess_hf_crop(img: Image.Image, preproc_cfg: Dict[str, Any]) -> torch.Tensor:
    mean = np.asarray(preproc_cfg.get("image_mean", [0.5, 0.5, 0.5]), dtype=np.float32)
    std = np.asarray(preproc_cfg.get("image_std", [0.5, 0.5, 0.5]), dtype=np.float32)
    resample = Image.Resampling.BICUBIC if int(preproc_cfg.get("resample", 2)) == 3 else Image.Resampling.BILINEAR
    size_cfg = preproc_cfg.get("size", {"height": 224, "width": 224})
    if "shortest_edge" in size_cfg:
        se = int(size_cfg["shortest_edge"])
        w, h = img.size
        nw, nh = (se, int(round(h * se / max(1, w)))) if w <= h else (int(round(w * se / max(1, h))), se)
        img = img.resize((nw, nh), resample=resample)
    else:
        img = img.resize((int(size_cfg.get("width", 224)), int(size_cfg.get("height", 224))), resample=resample)
    if preproc_cfg.get("do_center_crop", False):
        cs = preproc_cfg.get("crop_size", 384)
        cs = int(cs.get("height", 384)) if isinstance(cs, dict) else int(cs)
        w, h = img.size
        left, top = max(0, (w - cs) // 2), max(0, (h - cs) // 2)
        img = img.crop((left, top, left + cs, top + cs))
    arr = ((np.asarray(img, dtype=np.float32) / 255.0) - mean) / std
    return torch.from_numpy(np.transpose(arr, (2, 0, 1))).unsqueeze(0).float()


def _infer_face_crop(engine: Dict[str, Any], rgb_crop: np.ndarray) -> Tuple[float, float]:
    """Run eval() forward pass on one RGB face crop, returning (raw_logit, fake_probability)."""
    model = engine["model"]
    if engine["kind"] == "selimsef_effnet_b7":
        padded = _isotropically_resize_plus_center(rgb_crop, int(engine["input_size"]))
        arr = (padded.astype(np.float32) / 255.0 - _IMAGENET_MEAN) / _IMAGENET_STD
        tensor_x = torch.from_numpy(np.transpose(arr, (2, 0, 1))).unsqueeze(0).float()
        with torch.no_grad():
            logit = float(model(tensor_x).squeeze().item())
            fake_prob = float(torch.sigmoid(torch.tensor(logit)).item())
        return logit, fake_prob

    tensor_x = _preprocess_hf_crop(Image.fromarray(rgb_crop), engine["preproc_cfg"])
    with torch.no_grad():
        logits = model(pixel_values=tensor_x).logits
        num_labels = engine["num_labels"]
        if num_labels == 1:
            logit = float(logits.squeeze().item())
            fake_prob = float(torch.sigmoid(torch.tensor(logit)).item())
        elif num_labels > 2 and engine["real_indices"]:
            sm = torch.softmax(logits, dim=-1)
            fake_prob = float((1.0 - sm[0, engine["real_indices"][0]]).item())
            logit = float(logits[0, engine["fake_idx"]].item())
        else:
            sm = torch.softmax(logits, dim=-1)
            fake_prob = float(sm[0, engine["fake_idx"]].item())
            logit = float(logits[0, engine["fake_idx"]].item())
    return logit, fake_prob


def analyze_video_frames_for_deepfake(sampled_frames: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Detect faces across sampled frames, crop strictly to face regions, run pretrained
    deepfake model inference in eval() mode, and apply multi-frame consensus aggregation.
    Returns Inconclusive if weights are unavailable or < MIN_VALID_FACE_FRAMES contain faces.
    """
    total_sampled = len(sampled_frames)
    engine = _load_deepfake_engine()
    if engine is None:
        return {
            "status": "Inconclusive",
            "risk_level": "Inconclusive",
            "model_used": settings.DEEPFAKE_MODEL_NAME,
            "model_availability": "Unavailable",
            "model_confidence": None,
            "total_sampled_frames": total_sampled,
            "faces_detected_frames": 0,
            "valid_face_ratio": 0.0,
            "mean_fake_score": None,
            "median_fake_score": None,
            "max_fake_score": None,
            "suspicious_frame_ratio": 0.0,
            "suspicious_timestamps": [],
            "frame_predictions": [],
            "aggregation_rule": "Model unavailable — returned Inconclusive",
            "reason": _df_load_error or "Pretrained deepfake model unavailable; returning Inconclusive.",
        }

    frontal_cascade, profile_cascade = _get_face_cascades()
    pad_ratio = float(engine.get("pad_ratio", 0.3333))
    face_crops: List[Dict[str, Any]] = []
    faces_detected = 0

    for item in sampled_frames:
        frame_bgr = item["frame"]
        h_img, w_img = frame_bgr.shape[:2]
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        min_face = max(32, min(h_img, w_img) // 14)

        rects = frontal_cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=4, minSize=(min_face, min_face))
        if len(rects) == 0:
            rects = profile_cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=4, minSize=(min_face, min_face))

        if len(rects) > 0:
            faces_detected += 1
            x, y, w, h = max(rects, key=lambda r: int(r[2]) * int(r[3]))
            pad_w = int(pad_ratio * w)
            pad_h = int(pad_ratio * h)
            x1, y1 = max(0, x - pad_w), max(0, y - pad_h)
            x2, y2 = min(w_img, x + w + pad_w), min(h_img, y + h + pad_h)
            crop_bgr = frame_bgr[y1:y2, x1:x2]
            face_crops.append({
                "timestamp_seconds": item["timestamp_seconds"],
                "rgb": cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB),
                "bbox": [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
            })
        elif min(h_img, w_img) <= 180:
            # Tightly pre-cropped face videos can clip Haar boundary features; pad border & retry Haar
            pad_b = 40
            padded_gray = cv2.copyMakeBorder(gray, pad_b, pad_b, pad_b, pad_b, cv2.BORDER_REPLICATE)
            padded_rects = frontal_cascade.detectMultiScale(
                padded_gray, scaleFactor=1.10, minNeighbors=4, minSize=(36, 36)
            )
            if len(padded_rects) > 0:
                faces_detected += 1
                face_crops.append({
                    "timestamp_seconds": item["timestamp_seconds"],
                    "rgb": cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB),
                    "bbox": [0, 0, w_img, h_img],
                })

    min_valid_faces = int(settings.DEEPFAKE_MIN_VALID_FACE_FRAMES)
    valid_face_ratio = round(faces_detected / max(1, total_sampled), 3)

    if faces_detected < min_valid_faces:
        return {
            "status": "Inconclusive",
            "risk_level": "Inconclusive",
            "model_used": engine["model_name"],
            "model_availability": "Ready",
            "model_confidence": None,
            "total_sampled_frames": total_sampled,
            "faces_detected_frames": faces_detected,
            "valid_face_ratio": valid_face_ratio,
            "mean_fake_score": None,
            "median_fake_score": None,
            "max_fake_score": None,
            "suspicious_frame_ratio": 0.0,
            "suspicious_timestamps": [],
            "frame_predictions": [],
            "aggregation_rule": f"Minimum {min_valid_faces} valid face frames required",
            "reason": (
                f"Only {faces_detected} of {total_sampled} sampled frames contained a sufficiently clear detectable face "
                f"(minimum {min_valid_faces} required); returning Inconclusive rather than classifying background frames."
            ),
        }

    suspicious_th = float(settings.DEEPFAKE_SUSPICIOUS_THRESHOLD)
    high_th = float(settings.DEEPFAKE_HIGH_RISK_THRESHOLD)

    fake_scores: List[float] = []
    suspicious_timestamps: List[float] = []
    frame_predictions: List[Dict[str, Any]] = []
    for crop in face_crops[:24]:
        try:
            raw_logit, fake_prob = _infer_face_crop(engine, crop["rgb"])
            logger.info(
                "[DeepfakeDetector] model=%s frame=@%ss bbox=%s raw_logit=%.4f fake_prob=%.4f",
                engine["model_name"],
                crop["timestamp_seconds"],
                crop["bbox"],
                raw_logit,
                fake_prob,
            )
            fake_scores.append(fake_prob)
            frame_predictions.append({
                "timestamp_seconds": crop["timestamp_seconds"],
                "raw_logit": round(raw_logit, 4),
                "fake_probability": round(fake_prob, 4),
                "bbox": crop["bbox"],
            })
            if fake_prob >= suspicious_th:
                suspicious_timestamps.append(crop["timestamp_seconds"])
        except Exception as exc:
            logger.warning("[DeepfakeDetector] Frame inference failed at @%ss: %s", crop["timestamp_seconds"], exc)
            continue

    if len(fake_scores) < min_valid_faces:
        return {
            "status": "Inconclusive",
            "risk_level": "Inconclusive",
            "model_used": engine["model_name"],
            "model_availability": "Inference error",
            "model_confidence": None,
            "total_sampled_frames": total_sampled,
            "faces_detected_frames": faces_detected,
            "valid_face_ratio": valid_face_ratio,
            "mean_fake_score": None,
            "median_fake_score": None,
            "max_fake_score": None,
            "suspicious_frame_ratio": 0.0,
            "suspicious_timestamps": [],
            "frame_predictions": frame_predictions,
            "aggregation_rule": "Insufficient successful frame inferences",
            "reason": "Deepfake inference failed on too many face crops; returning Inconclusive.",
        }

    avg_fake = float(np.mean(fake_scores))
    med_fake = float(np.median(fake_scores))
    max_fake = float(np.max(fake_scores))
    pct_suspicious = float(np.mean([s >= suspicious_th for s in fake_scores]))
    pct_high = float(np.mean([s >= high_th for s in fake_scores]))

    # Multi-frame consensus aggregation: a single noisy frame spike NEVER marks a genuine video fake
    if med_fake >= high_th or (avg_fake >= high_th and pct_high >= 0.60):
        risk_level = "High Risk"
    elif med_fake >= suspicious_th or (avg_fake >= suspicious_th and pct_suspicious >= 0.50):
        risk_level = "Suspicious"
    else:
        risk_level = "Low Risk"

    agg_rule = (
        f"Consensus median/mean aggregation (Suspicious >= {suspicious_th:.2f}, "
        f"High Risk >= {high_th:.2f}, min_frames={min_valid_faces})"
    )

    return {
        "status": risk_level,
        "risk_level": risk_level,
        "model_used": engine["model_name"],
        "model_availability": "Ready",
        "model_confidence": round(med_fake, 4),
        "total_sampled_frames": total_sampled,
        "faces_detected_frames": len(fake_scores),
        "valid_face_ratio": valid_face_ratio,
        "mean_fake_score": round(avg_fake, 4),
        "median_fake_score": round(med_fake, 4),
        "max_fake_score": round(max_fake, 4),
        "suspicious_frame_ratio": round(pct_suspicious, 4),
        "suspicious_timestamps": suspicious_timestamps,
        "frame_predictions": frame_predictions,
        "aggregation_rule": agg_rule,
        "reason": (
            f"Evaluated {len(fake_scores)} valid face frames out of {total_sampled} sampled frames with "
            f"{engine['model_name']} (median fake score: {med_fake:.3f}, mean: {avg_fake:.3f}, peak: {max_fake:.3f}, "
            f"{round(pct_suspicious * 100, 1)}% frames >= {suspicious_th:.2f})."
        ),
    }
