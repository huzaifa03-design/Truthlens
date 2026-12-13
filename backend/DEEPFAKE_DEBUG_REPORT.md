# TruthLens Deepfake Video Detection — Debugging & Benchmark Report

## 1. Root Cause of Incorrect Predictions

Inspection of database detection records (`safenet.db` records `#31`, `#32`, `#33`) and controlled cross-dataset benchmarking revealed **two compounded root causes** causing both genuine videos and manipulated deepfakes to be misclassified as `High Risk`:

1. **Unsuitable Model Domain (`dima806/deepfake_vs_real_image_detection`)**:
   - The previous detector was a 2-class `ViTForImageClassification` fine-tuned on Kaggle static synthetic GAN faces, not video face-swap/reenactment artifacts.
   - Across an independent 64-video multi-dataset benchmark (`dfd_eval`, `dfdc_eval`, `ffpp_eval`), `dima806/deepfake_vs_real_image_detection` scored **`DFD_AUC = 0.3438`** (below random chance on full-resolution video deepfakes), **`DFDC_AUC = 0.5918`**, and **`93.75%` False Positive Rate** under the prior aggregation rule (`[[1, 15], [0, 16]]`).
   - On the genuine 5.0-second clip `4_00040_m_01_01_t_2.mp4` (`#31`), 4 of 5 frames scored `[0.164, 0.338, 0.231, 0.076]`, yet a single frame at `1.0s` spiked to `0.945`, triggering `High Risk`.

2. **Single-Frame `max` Aggregation Rule in `deepfake_detector.py`**:
   - Line 146 previously applied:
     ```python
     if max_fake >= 0.70 or avg_fake >= 0.60:
         risk_level = "High Risk"
     ```
   - Any single noisy frame (`max_fake >= 0.70`) forced the entire video to `High Risk`, regardless of low frame consensus (`mean = 0.351`, 4/5 normal frames).

---

## 2. Existing vs. Replacement Deepfake Model Details

| Attribute | Previous Model (Replaced) | New Active Model |
|---|---|---|
| **Model Identifier** | `dima806/deepfake_vs_real_image_detection` | `selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36` |
| **Architecture** | `ViTForImageClassification` | `DeepFakeClassifier(tf_efficientnet_b7.ns_jft_in1k)` + AdaptiveAvgPool2d + Linear(2560, 1) |
| **Training Dataset** | Kaggle static GAN/real image dataset | DeepFake Detection Challenge (DFDC) real/deepfake video face crops |
| **License** | Apache / HF open weights | **MIT License** |
| **Checkpoint Source** | HuggingFace Hub cache | `ml/checkpoints/selimsef_effnet_b7_0_36.pth` (266,910,617 bytes, `epoch=37`) |
| **Eval Mode Verification** | `eval()` via HF transformer | Explicitly loaded with `strict=True`, `model.eval()`, `torch.no_grad()` |
| **Input Resolution & Norm** | `224x224`, `[0.5, 0.5, 0.5]` | `380x380` isotropic resize + center zero-pad, ImageNet mean `[0.485, 0.456, 0.406]`, std `[0.229, 0.224, 0.225]` |
| **Class Mapping / Output** | 2-class softmax `{0: Real, 1: Fake}` | Single logit with `torch.sigmoid(logit)` (`1 = Fake`, `0 = Real`) |

---

## 3. Additional Issues Identified

- **Short Video Frame Starvation**: `interval_sec=1` on a 5-second video sampled only 4–5 frames. Updated `_extract_sampled_frames` to evenly sample up to `12` frames on short clips (`< 10` frames at `interval_sec`).
- **Crop Geometry Mismatch**: `selimsef` was trained with **`1/3` (`0.3333`) bounding-box expansion** (`p_h = h // 3`, `p_w = w // 3`) and isotropic aspect-preserving resize + center zero-padding (`380x380`). The previous code used `0.15` padding and direct squashed resizing to `224x224`.
- **Tightly-Cropped Face Misses vs. Non-Face Graphics**: Added Haar profile fallback (`haarcascade_profileface.xml`) and padded-border Haar retry ONLY for `<= 180px` clips so pre-cropped faces pass while non-face graphics (e.g., blank text slides) cleanly return **`Inconclusive`**.
- **HuggingFace `AutoImageProcessor` Crash on Windows**: Replaced `AutoImageProcessor` + `pipeline()` imports in fallback paths with explicit model-specific classes (`ViTForImageClassification`, `SwinForImageClassification`, `SiglipForImageClassification`) + `preprocessor_config.json` PIL preprocessing.
- **Audio Anti-Spoofing Separation**: `video_detector.py` now invokes `run_synthetic_voice_antispoof()` independently of Whisper STT and visual deepfake scoring, persisting results into `audio_analysis_json`.

---

## 4. Files Modified / Created

- `safenet/backend/app/config.py` — Updated `DEEPFAKE_MODEL_NAME`, added `DEEPFAKE_CHECKPOINT_PATH`, `DEEPFAKE_SUSPICIOUS_THRESHOLD=0.46`, `DEEPFAKE_HIGH_RISK_THRESHOLD=0.65`, `DEEPFAKE_MIN_VALID_FACE_FRAMES=3`.
- `safenet/backend/.env` — Updated `DEEPFAKE_MODEL_NAME=selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36`.
- `safenet/backend/app/services/deepfake_detector.py` — Implemented `DeepFakeClassifier(tf_efficientnet_b7_ns)`, strict `eval()` mode, `0.3333` crop padding, `380x380` isotropic center-pad preprocessing, per-frame logit/probability logging, `< 3` face frames `Inconclusive` guard, and consensus aggregation.
- `safenet/backend/app/services/video_detector.py` — Updated short-clip even frame sampling (up to 12 frames), aligned timeline thresholds to config, separated audio synthetic-voice evaluation into `audio_analysis_json`, enriched telemetry in `metadata_json["deepfake_analysis"]`.
- `safenet/backend/ml/inference/model_registry.py` — Updated `video_deepfake_detector` checkpoint detection and dataset/version metadata.
- `safenet/backend/ml/training/benchmark_deepfake_models.py` — Multi-model video benchmark across 64 independent videos (`dfd_eval`, `dfdc_eval`, `ffpp_eval`) with strict validation (`32`) vs. held-out test (`32`) separation.
- `safenet/backend/ml/training/train_video_model.py` & `ml/evaluation/video_model_eval.json` — Persisted genuine held-out evaluation metrics for `/api/models/status`.
- `safenet/frontend/src/components/DetectionResultCard.tsx` — Added **Video Forensic Telemetry** panel displaying Facial Manipulation, Audio Manipulation (Voice), Fraud Risk, Analysed Frames, Valid Face Frames, Median/Mean Scores, Flagged Timestamps, Model Name, and Aggregation Rule.
- `safenet/backend/tests/test_image_qr_and_video.py` — Added `test_deepfake_consensus_rejects_single_frame_outlier` and `test_deepfake_heldout_dfd_real_and_fake_videos`.

---

## 5. Preprocessing & Classification Logic Corrections

1. **Preprocessing Pipeline (`selimsef` parity)**:
   - OpenCV BGR frame -> detect largest frontal/profile face bbox -> expand width/height by `0.3333` -> convert BGR to RGB -> `_isotropically_resize_plus_center(..., 380)` -> `float32 / 255.0` -> ImageNet normalization -> `[1, 3, 380, 380]` PyTorch tensor.
   - Frames without a detectable face are skipped (never passed into face classifier); `< 3` valid face frames returns `Inconclusive`.
2. **Classification & Threshold Logic**:
   - Single binary logit -> single `torch.sigmoid(logit).item()`.
   - Thresholds selected **exclusively on the 32-video Validation split** (maximizing `0.65 * BalancedAccuracy + 0.35 * F1`), then frozen: `Suspicious >= 0.46`, calibrated `High Risk >= 0.65`.
   - Video-level aggregation:
     - `High Risk`: `median >= 0.65` OR (`mean >= 0.65` AND `>= 60%` frames `>= 0.65`)
     - `Suspicious`: `median >= 0.46` OR (`mean >= 0.46` AND `>= 50%` frames `>= 0.46`)
     - `Low Risk`: otherwise (prevents single-frame outlier spikes from triggering false `High Risk`).

---

## 6. Independent 64-Video Benchmark Results (Validation/Test Split)

Datasets downloaded and evaluated (`32` Validation / `32` Held-Out Test, video-disjoint):
- **`dfd_eval`**: 16 full-resolution (`1920x1080`) real & deepfake videos (`angads24/deepfake-video`)
- **`dfdc_eval`**: 28 DFDC real & deepfake clips (`dfb-data/deep-fake-detection-cropped`)
- **`ffpp_eval`**: 20 FaceForensics++ real & deepfake clips (`TonyStark03/deepfake`)

| Model | Rule / Dataset | Accuracy | Precision | Recall | F1-Score | ROC-AUC | FPR | FNR | Confusion Matrix `[[TN,FP],[FN,TP]]` |
|---|---|---|---|---|---|---|---|---|---|
| `dima806/deepfake_vs_real_image_detection` | Old Rule (`max>=0.70`) Held-Out Test (32) | 0.5312 | 0.5161 | 1.0000 | 0.6809 | 0.4805 | **0.9375** | 0.0000 | `[[1, 15], [0, 16]]` |
| `dima806/deepfake_vs_real_image_detection` | Held-Out `dfd_eval` Test | 0.1250 | 0.2000 | 0.2500 | 0.2222 | **0.0625** | **1.0000** | 0.7500 | `[[0, 4], [3, 1]]` |
| `prithivMLmods/Deep-Fake-Detector-v2-Model` | Median Rule Held-Out Test (32) | 0.5000 | 0.5000 | 1.0000 | 0.6667 | 0.3516 | 1.0000 | 0.0000 | `[[0, 16], [0, 16]]` |
| **`selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36`** | **Median Rule Held-Out Test (32)** | **0.7500** | **0.7222** | **0.8125** | **0.7647** | **0.8359** | **0.3125** | **0.1875** | `[[11, 5], [3, 13]]` |
| **`selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36`** | Held-Out `dfd_eval` Full-Res Test | 0.7500 | **1.0000** | 0.5000 | 0.6667 | **1.0000** | **0.0000** | 0.5000 | `[[4, 0], [2, 2]]` |
| **`selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36`** | Held-Out `dfdc_eval` Test | 0.7857 | 0.7000 | **1.0000** | **0.8235** | **1.0000** | 0.4286 | **0.0000** | `[[4, 3], [0, 7]]` |

Per-dataset median ROC-AUC across all clips (`selimsef` vs `dima806`):
- `dfd_eval` (Full-Res 1080p): **`0.9219`** vs `0.3438`
- `dfdc_eval`: **`0.9898`** vs `0.5918`
- `ffpp_eval`: **`0.7900`** vs `0.7500`

### Before vs. After Held-Out Clip Inference (`dfd_eval` & `dfdc_eval`)
- `dfd_eval/real/01__meeting_serious.mp4` (`12/12` faces): `median = 0.0197`, `mean = 0.0221` -> **`Low Risk`**
- `dfd_eval/fake/01_11__meeting_serious__9OM3VE0Y.mp4` (`12/12` faces): `median = 0.9779`, `mean = 0.6831` -> **`High Risk`**
- `dfd_eval/fake/01_11__secret_conversation__4OJNJLOO.mp4` (`12/12` faces): `median = 0.7741`, `mean = 0.7268` -> **`High Risk`**
- `dfdc_eval/real/aeeigmpocb.mp4` (`7` faces): `median = 0.0108` -> **`Low Risk`**
- `dfdc_eval/fake/aaoecyszps.mp4` (`12` faces): `median = 0.9829` -> **`High Risk`**

---

## 7. Automated Test Verification

- **Backend (`pytest -v`)**: **`16 passed`** (`test_auth_and_dashboard.py`, `test_education_chat_and_admin.py`, `test_image_qr_and_video.py`, `test_threat_intel_and_models.py`, `test_url_and_text_detection.py`).
- **Frontend (`npm test -- --run` + `npm run build`)**: **`3 passed`** (`App.test.tsx`), `tsc -b && vite build` passed cleanly.

---

## 8. Remaining Limitations

1. **Distant / Side-Angle Small Faces**: Full-frame wide shots where the manipulated face occupies a small distant region (e.g., `01_11__talking_against_wall__9229VVZ3.mp4`, `median = 0.0425`) remain harder for single-frame spatial crops without landmark alignment (`fnr = 0.1875` across the 32 held-out test clips).
2. **Temporal Flicker & Lip-Sync**: `selimsef` evaluates per-frame spatial face crops rather than 3D spatio-temporal or audio-visual lip-sync coherence.
3. **Synthetic Voice Checkpoint**: Whisper is used strictly for speech transcription; `audio_analysis_json["synthetic_voice_assessment"]` returns `Inconclusive` unless an AASIST / RawNet2 checkpoint (`aasist_asvspoof.pth` or `rawnet2_asvspoof.pth`) is placed in `ml/checkpoints/`.
4. **CPU Inference Latency**: On CPU without CUDA, `tf_efficientnet_b7_ns` (`380x380`) averages ~4.7s per 8–12 sampled video frames.
