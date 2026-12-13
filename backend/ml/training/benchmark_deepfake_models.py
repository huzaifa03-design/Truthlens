"""
Independent Benchmark & Threshold Calibration for TruthLens Video Deepfake Detection.
Evaluates multiple open-weight deepfake detection models across DFDC & FaceForensics++ video splits
with strict validation vs held-out test separation (no leakage, no tuning on test).
"""
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Import torch / transformers before OpenCV to avoid Windows scipy/docscrape DLL init quirks
import numpy as np
import timm
import torch
import torch.nn as nn
from PIL import Image
from huggingface_hub import hf_hub_download
from transformers.models.vit.modeling_vit import ViTForImageClassification
from transformers.models.swin.modeling_swin import SwinForImageClassification
from transformers.models.siglip.modeling_siglip import SiglipForImageClassification
import cv2


class DeepFakeClassifier(nn.Module):
    """Exact selimsef DFDC EfficientNet-B7 classifier architecture (MIT License)."""

    def __init__(self, encoder_name: str = "tf_efficientnet_b7.ns_jft_in1k", features: int = 2560) -> None:
        super().__init__()
        self.encoder = timm.create_model(encoder_name, pretrained=False, drop_path_rate=0.2)
        self.avg_pool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(0.0)
        self.fc = nn.Linear(features, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.encoder.forward_features(x)
        x = self.avg_pool(x).flatten(1)
        x = self.dropout(x)
        return self.fc(x)


def _binary_metrics(y_true: List[int], y_pred: List[int], y_score: List[float]) -> Dict[str, Any]:
    yt = np.asarray(y_true, dtype=int)
    yp = np.asarray(y_pred, dtype=int)
    ys = np.asarray(y_score, dtype=float)
    tn = int(np.sum((yt == 0) & (yp == 0)))
    fp = int(np.sum((yt == 0) & (yp == 1)))
    fn = int(np.sum((yt == 1) & (yp == 0)))
    tp = int(np.sum((yt == 1) & (yp == 1)))
    acc = (tp + tn) / max(1, len(yt))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    pos = ys[yt == 1]
    neg = ys[yt == 0]
    if len(pos) > 0 and len(neg) > 0:
        auc = float(np.mean([(1.0 if p > n else 0.5 if p == n else 0.0) for p in pos for n in neg]))
    else:
        auc = None
    thresholds = sorted(set([1.01] + [round(float(x), 4) for x in ys] + [-0.01]), reverse=True)
    roc_pts = []
    for t in thresholds:
        p_t = (ys >= t).astype(int)
        t_fp = int(np.sum((yt == 0) & (p_t == 1)))
        t_tp = int(np.sum((yt == 1) & (p_t == 1)))
        roc_pts.append([round(t_fp / max(1, int(np.sum(yt == 0))), 3), round(t_tp / max(1, int(np.sum(yt == 1))), 3)])
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(auc, 4) if auc is not None else None,
        "false_positive_rate": round(fp / max(1, fp + tn), 4),
        "false_negative_rate": round(fn / max(1, fn + tp), 4),
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "roc_points": roc_pts,
    }

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

DFDC_DIR = BACKEND_DIR / "ml" / "datasets" / "videos" / "dfdc_eval"
FFPP_DIR = BACKEND_DIR / "ml" / "datasets" / "videos" / "ffpp_eval"
DFD_DIR = BACKEND_DIR / "ml" / "datasets" / "videos" / "dfd_eval"
OUT_JSON = BACKEND_DIR / "ml" / "evaluation" / "video_model_benchmark.json"


def _load_video_dataset() -> List[Dict[str, Any]]:
    samples: List[Dict[str, Any]] = []
    for ds_name, base_dir in [("dfd", DFD_DIR), ("dfdc", DFDC_DIR), ("ffpp", FFPP_DIR)]:
        for label_val, sub in [(0, "real"), (1, "fake")]:
            files = sorted((base_dir / sub).glob("*.mp4"))
            mid = len(files) // 2
            for idx, vp in enumerate(files):
                samples.append({
                    "dataset": ds_name,
                    "split": "val" if idx < mid else "test",
                    "label": label_val,
                    "path": str(vp),
                    "name": vp.name,
                })
    return samples


def _extract_face_crops(video_path: str, pad_ratio: float = 0.25, max_frames: int = 12) -> Tuple[int, List[Image.Image]]:
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0, []
    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total_f <= 0:
        cap.release()
        return 0, []
    target_indices = sorted(set(int(x) for x in np.linspace(0, max(0, total_f - 1), max_frames)))

    sampled_count = 0
    crops: List[Image.Image] = []
    for fi in target_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ret, frame = cap.read()
        if not ret:
            continue
        sampled_count += 1
        h_img, w_img = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        min_face = max(32, min(h_img, w_img) // 14)
        rects = cascade.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=4, minSize=(min_face, min_face))
        if len(rects) > 0:
            x, y, w, h = max(rects, key=lambda r: int(r[2]) * int(r[3]))
            pad_w = int(pad_ratio * w)
            pad_h = int(pad_ratio * h)
            x1, y1 = max(0, x - pad_w), max(0, y - pad_h)
            x2, y2 = min(w_img, x + w + pad_w), min(h_img, y + h + pad_h)
            crop_bgr = frame[y1:y2, x1:x2]
        elif min(h_img, w_img) <= 160:
            crop_bgr = frame
        else:
            continue
        crops.append(Image.fromarray(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)))
    cap.release()
    return sampled_count, crops


def _isotropically_resize_plus_center(rgb_arr: np.ndarray, input_size: int = 380) -> np.ndarray:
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
    canvas[sh:sh + rgb_arr.shape[0], sw:sw + rgb_arr.shape[1], :] = rgb_arr
    return canvas


def _score_selimsef(ckpt_path: Path, samples: List[Dict[str, Any]], pad_ratio: float = 0.3333) -> Dict[str, Any]:
    print(f"\n[Benchmark] Loading selimsef DeepFakeClassifier (tf_efficientnet_b7_ns, pad={pad_ratio:.2f}) ...")
    mdl = DeepFakeClassifier()
    ckpt = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
    sd = ckpt.get("state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
    clean_sd = {k[7:] if k.startswith("module.") else k: v for k, v in sd.items()}
    mdl.load_state_dict(clean_sd, strict=True)
    mdl.eval()

    mean = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)

    per_video: List[Dict[str, Any]] = []
    t_start = time.perf_counter()
    for s in samples:
        sampled_cnt, crops = _extract_face_crops(s["path"], pad_ratio=pad_ratio, max_frames=8)
        if not crops:
            continue
        batch = []
        for img in crops:
            padded = _isotropically_resize_plus_center(np.asarray(img, dtype=np.uint8), 380)
            arr = (padded.astype(np.float32) / 255.0 - mean) / std
            batch.append(np.transpose(arr, (2, 0, 1)))
        tensor_x = torch.from_numpy(np.stack(batch, axis=0)).float()
        probs_list: List[float] = []
        with torch.no_grad():
            for i in range(len(tensor_x)):
                logit = mdl(tensor_x[i:i + 1]).squeeze()
                probs_list.append(float(torch.sigmoid(logit).item()))
        per_video.append({
            **s,
            "sampled_frames": sampled_cnt,
            "face_frames": len(crops),
            "frame_probs": [round(x, 4) for x in probs_list],
            "mean_prob": float(np.mean(probs_list)),
            "median_prob": float(np.median(probs_list)),
            "max_prob": float(np.max(probs_list)),
            "pct_ge_05": float(np.mean([p >= 0.50 for p in probs_list])),
            "pct_ge_06": float(np.mean([p >= 0.60 for p in probs_list])),
        })
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    import gc
    del mdl, ckpt, sd, clean_sd
    gc.collect()
    return {
        "model_id": "selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36",
        "architecture": "DeepFakeClassifier(tf_efficientnet_b7_ns)",
        "num_labels": 1,
        "id2label": {"0": "Real (sigmoid<th)", "1": "Fake (sigmoid>=th)"},
        "fake_class_index": 1,
        "input_size": {"height": 380, "width": 380},
        "mean": [0.485, 0.456, 0.406],
        "std": [0.229, 0.224, 0.225],
        "avg_ms_per_video": round(elapsed_ms / max(1, len(per_video)), 2),
        "videos": per_video,
    }


def _resolve_fake_index(id2label: Dict[Any, str]) -> int:
    for k, v in id2label.items():
        if "fake" in str(v).lower() or "deepfake" in str(v).lower() or "spoof" in str(v).lower():
            return int(k)
    return 1


def _preprocess_crops(crops: List[Image.Image], preproc_cfg: Dict[str, Any]) -> torch.Tensor:
    mean = np.asarray(preproc_cfg.get("image_mean", [0.5, 0.5, 0.5]), dtype=np.float32)
    std = np.asarray(preproc_cfg.get("image_std", [0.5, 0.5, 0.5]), dtype=np.float32)
    resample_code = int(preproc_cfg.get("resample", 2))
    resample = Image.Resampling.BICUBIC if resample_code == 3 else Image.Resampling.BILINEAR
    size_cfg = preproc_cfg.get("size", {"height": 224, "width": 224})
    do_center_crop = bool(preproc_cfg.get("do_center_crop", False))
    crop_size = preproc_cfg.get("crop_size", 384)
    if isinstance(crop_size, dict):
        crop_size = int(crop_size.get("height", 384))

    tensors = []
    for img in crops:
        if "shortest_edge" in size_cfg:
            se = int(size_cfg["shortest_edge"])
            w, h = img.size
            if w <= h:
                nw, nh = se, int(round(h * se / max(1, w)))
            else:
                nw, nh = int(round(w * se / max(1, h))), se
            img = img.resize((nw, nh), resample=resample)
        else:
            tw = int(size_cfg.get("width", 224))
            th = int(size_cfg.get("height", 224))
            img = img.resize((tw, th), resample=resample)

        if do_center_crop:
            w, h = img.size
            left = max(0, (w - crop_size) // 2)
            top = max(0, (h - crop_size) // 2)
            img = img.crop((left, top, left + crop_size, top + crop_size))

        arr = np.asarray(img, dtype=np.float32) / 255.0
        arr = (arr - mean) / std
        arr = np.transpose(arr, (2, 0, 1))
        tensors.append(arr)
    return torch.from_numpy(np.stack(tensors, axis=0)).float()


def _score_model(model_id: str, samples: List[Dict[str, Any]], pad_ratio: float = 0.25) -> Dict[str, Any]:
    print(f"\n[Benchmark] Loading {model_id} (pad_ratio={pad_ratio}) ...")
    cfg_path = hf_hub_download(model_id, "config.json", local_files_only=True)
    pre_path = hf_hub_download(model_id, "preprocessor_config.json", local_files_only=True)
    cfg_json = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    preproc_cfg = json.loads(Path(pre_path).read_text(encoding="utf-8"))
    if cfg_json.get("model_type") == "swin":
        mdl = SwinForImageClassification.from_pretrained(model_id, local_files_only=True)
    elif cfg_json.get("model_type") == "siglip":
        mdl = SiglipForImageClassification.from_pretrained(model_id, local_files_only=True)
    else:
        mdl = ViTForImageClassification.from_pretrained(model_id, local_files_only=True)
    mdl.eval()

    num_labels = int(getattr(mdl.config, "num_labels", 2))
    id2label = getattr(mdl.config, "id2label", {0: "Real", 1: "Fake"})
    fake_idx = _resolve_fake_index(id2label)
    real_indices = [int(k) for k, v in id2label.items() if "real" in str(v).lower()]

    per_video: List[Dict[str, Any]] = []
    t_start = time.perf_counter()
    for s in samples:
        sampled_cnt, crops = _extract_face_crops(s["path"], pad_ratio=pad_ratio, max_frames=8)
        if not crops:
            continue
        pixel_values = _preprocess_crops(crops, preproc_cfg)
        with torch.no_grad():
            logits = mdl(pixel_values=pixel_values).logits
            if num_labels == 1:
                probs = torch.sigmoid(logits.squeeze(-1)).cpu().numpy()
            elif num_labels > 2 and real_indices:
                sm = torch.softmax(logits, dim=-1)
                probs = (1.0 - sm[:, real_indices[0]]).cpu().numpy()
            else:
                probs = torch.softmax(logits, dim=-1)[:, fake_idx].cpu().numpy()

        probs_list = [float(x) for x in probs]
        per_video.append({
            **s,
            "sampled_frames": sampled_cnt,
            "face_frames": len(crops),
            "frame_probs": [round(x, 4) for x in probs_list],
            "mean_prob": float(np.mean(probs_list)),
            "median_prob": float(np.median(probs_list)),
            "max_prob": float(np.max(probs_list)),
            "pct_ge_05": float(np.mean([p >= 0.50 for p in probs_list])),
            "pct_ge_06": float(np.mean([p >= 0.60 for p in probs_list])),
        })
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    arch = mdl.config.architectures[0] if getattr(mdl.config, "architectures", None) else mdl.config.model_type
    in_size = preproc_cfg.get("size")
    img_mean = preproc_cfg.get("image_mean")
    img_std = preproc_cfg.get("image_std")
    import gc
    del mdl
    gc.collect()

    return {
        "model_id": model_id,
        "architecture": arch,
        "num_labels": num_labels,
        "id2label": id2label,
        "fake_class_index": fake_idx,
        "input_size": in_size,
        "mean": img_mean,
        "std": img_std,
        "avg_ms_per_video": round(elapsed_ms / max(1, len(per_video)), 2),
        "videos": per_video,
    }


def _compute_metrics(y_true: List[int], y_pred: List[int], y_score: List[float]) -> Dict[str, Any]:
    return _binary_metrics(y_true, y_pred, y_score)


def main():
    samples = _load_video_dataset()
    print(f"Loaded {len(samples)} videos ({sum(s['label']==0 for s in samples)} real, {sum(s['label']==1 for s in samples)} fake).")

    candidates = [
        ("selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36", 0.3333),
        ("dima806/deepfake_vs_real_image_detection", 0.15),
        ("prithivMLmods/Deep-Fake-Detector-v2-Model", 0.25),
    ]

    report: Dict[str, Any] = {"datasets": ["dfd_eval (full-res)", "dfdc_eval (unseen)", "ffpp_eval"], "candidates": {}}
    selim_ckpt = BACKEND_DIR / "ml" / "checkpoints" / "selimsef_effnet_b7_0_36.pth"
    for mid, pad in candidates:
        try:
            if mid.startswith("selimsef/"):
                res = _score_selimsef(selim_ckpt, samples, pad_ratio=pad)
            else:
                res = _score_model(mid, samples, pad_ratio=pad)
            vids = res["videos"]
            dfd_vids = [v for v in vids if v["dataset"] == "dfd"]
            dfdc_vids = [v for v in vids if v["dataset"] == "dfdc"]
            ffpp_vids = [v for v in vids if v["dataset"] == "ffpp"]
            val_vids = [v for v in vids if v["split"] == "val"]
            test_vids = [v for v in vids if v["split"] == "test"]
            dfd_test = [v for v in dfd_vids if v["split"] == "test"]
            dfdc_test = [v for v in dfdc_vids if v["split"] == "test"]

            # Sweep thresholds on Validation split ONLY maximizing Balanced Accuracy (Youden J) + F1
            best_th, best_score = 0.50, -1.0
            cand_ths = sorted(set([round(float(x), 4) for x in np.linspace(0.02, 0.90, 45)] + [round(float(np.quantile([v["median_prob"] for v in val_vids], q)), 4) for q in np.linspace(0.1, 0.9, 17)]))
            for th in cand_ths:
                y_val = [v["label"] for v in val_vids]
                p_val = [1 if (v["median_prob"] >= th or (v["mean_prob"] >= th and float(np.mean([x >= th for x in v["frame_probs"]])) >= 0.40)) else 0 for v in val_vids]
                m_val = _binary_metrics(y_val, p_val, [v["median_prob"] for v in val_vids])
                bal_acc = (m_val["recall"] + (1.0 - m_val["false_positive_rate"])) / 2.0
                score = 0.65 * bal_acc + 0.35 * m_val["f1_score"]
                if score > best_score:
                    best_score = score
                    best_th = float(th)

            # Evaluate old rule vs consensus rule on Held-Out Test split + DFD Full-Res + DFDC Test
            old_test_pred = [1 if (v["max_prob"] >= 0.70 or v["mean_prob"] >= 0.60) else 0 for v in test_vids]
            med_test_pred = [1 if v["median_prob"] >= best_th else 0 for v in test_vids]
            cons_test_pred = [1 if (v["median_prob"] >= best_th or (v["mean_prob"] >= best_th and float(np.mean([x >= best_th for x in v["frame_probs"]])) >= 0.40)) else 0 for v in test_vids]
            y_test = [v["label"] for v in test_vids]

            dfd_test_y = [v["label"] for v in dfd_test]
            dfd_test_cons = [1 if (v["median_prob"] >= best_th or (v["mean_prob"] >= best_th and float(np.mean([x >= best_th for x in v["frame_probs"]])) >= 0.40)) else 0 for v in dfd_test]

            dfdc_test_y = [v["label"] for v in dfdc_test]
            dfdc_test_cons = [1 if (v["median_prob"] >= best_th or (v["mean_prob"] >= best_th and float(np.mean([x >= best_th for x in v["frame_probs"]])) >= 0.40)) else 0 for v in dfdc_test]

            summary = {
                "architecture": res["architecture"],
                "num_labels": res["num_labels"],
                "id2label": res["id2label"],
                "fake_class_index": res["fake_class_index"],
                "input_size": res["input_size"],
                "mean": res["mean"],
                "std": res["std"],
                "avg_ms_per_video": res["avg_ms_per_video"],
                "calibrated_val_threshold": best_th,
                "dfd_all_auc_median": _binary_metrics([v["label"] for v in dfd_vids], [0]*len(dfd_vids), [v["median_prob"] for v in dfd_vids])["roc_auc"],
                "dfdc_all_auc_median": _binary_metrics([v["label"] for v in dfdc_vids], [0]*len(dfdc_vids), [v["median_prob"] for v in dfdc_vids])["roc_auc"],
                "ffpp_all_auc_median": _binary_metrics([v["label"] for v in ffpp_vids], [0]*len(ffpp_vids), [v["median_prob"] for v in ffpp_vids])["roc_auc"],
                "heldout_test_old_rule": _compute_metrics(y_test, old_test_pred, [v["max_prob"] for v in test_vids]),
                "heldout_test_median_rule": _compute_metrics(y_test, med_test_pred, [v["median_prob"] for v in test_vids]),
                "heldout_test_consensus_rule": _compute_metrics(y_test, cons_test_pred, [v["median_prob"] for v in test_vids]),
                "dfd_fullres_test_consensus": _compute_metrics(dfd_test_y, dfd_test_cons, [v["median_prob"] for v in dfd_test]),
                "dfdc_unseen_test_consensus": _compute_metrics(dfdc_test_y, dfdc_test_cons, [v["median_prob"] for v in dfdc_test]),
            }
            report["candidates"][mid] = summary
            print(f"RESULT {mid}: th={best_th} | DFD_AUC={summary['dfd_all_auc_median']} DFDC_AUC={summary['dfdc_all_auc_median']} FFPP_AUC={summary['ffpp_all_auc_median']} | TestCons Acc={summary['heldout_test_consensus_rule']['accuracy']} F1={summary['heldout_test_consensus_rule']['f1_score']} FPR={summary['heldout_test_consensus_rule']['false_positive_rate']} | DFD_Test Acc={summary['dfd_fullres_test_consensus']['accuracy']} FPR={summary['dfd_fullres_test_consensus']['false_positive_rate']}")
        except Exception as exc:
            print(f"FAILED {mid}: {exc}")
            report["candidates"][mid] = {"error": str(exc)}

    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n[OK] Saved full video benchmark to {OUT_JSON}")


if __name__ == "__main__":
    main()
