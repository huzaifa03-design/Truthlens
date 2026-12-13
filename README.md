# TruthLens – AI-Powered Digital Trust & Safety Platform

**Tagline:** *Detect. Verify. Explain. Protect.*

Upgraded from **SafeNet** on Git branch `truthlens-hackathon` for the HackInfinity Hackathon (*"Create an intelligent solution that detects deepfakes, fraudulent messages, and manipulated digital content while providing understandable risk assessments to users"*). The original SafeNet project state is preserved on branch `main` alongside `backend/safenet_original_backup.db`.

---

## 1. Key TruthLens Capabilities

- **Dual Independent Risk Assessments**: Every scan strictly separates **Fraud Risk** (`Low Risk`, `Suspicious`, `High Risk`, `Inconclusive`) from **Media Manipulation Risk** (`Low Risk`, `Suspicious`, `High Risk`, `Inconclusive`, `Not Applicable`). An authentic video can still promote a financial scam, and an AI-generated clip is not automatically fraudulent.
- **Unified Multimodal Scam & Manipulation Checker (`/scam-checker` & `/deepfake-detector`)**:
  - **URL Detection**: 18 structural/lexical features, Random Forest phishing classifier, separate rule risk score, SHAP / tree feature attributions, SSRF protection against localhost/private IPs, and optional consent-gated reputation checks.
  - **Text Message Detection**: Shared NLP pipeline (text normalization + TF-IDF + Logistic Regression baseline trained on UCI SMS Spam Collection + labelled synthetic Indian digital fraud corpus) supporting English, Hindi, Kannada, and mixed-language scam phrases, inline explainable phrase highlighting, URL/phone/UPI extraction, and spam-vs-fraud distinction.
  - **Image Detection**: Drag-and-drop upload (`JPG`, `JPEG`, `PNG`, `WEBP`), OpenCV preprocessing, EasyOCR text extraction & bounding boxes, embedded QR decoding, Error Level Analysis (ELA), EXIF/C2PA provenance inspection, perceptual hashing (`pHash`/`dHash`), and optional compatible pretrained image manipulation checkpoint inference (`Organika/sdxl-detector`).
  - **Video Deepfake & Fraud Detection**: Async background processing (`MP4`, `MOV`, `WEBM`, up to 60s / 50MB configurable) combining OpenCV frame sampling + face detection + compatible deepfake classifier (`dima806/deepfake_vs_real_image_detection`, returning `Inconclusive` if checkpoint or face is absent), FFmpeg + Faster Whisper speech transcription (used strictly for speech fraud detection, never voice anti-spoofing), EasyOCR on-screen text deduplication, QR detection, clickable timestamp evidence timeline, and automatic temporary file deletion unless consented.
  - **Audio Fraud & Synthetic Voice Detection**: Accepts `MP3`, `WAV`, `M4A`, `OGG` (up to 25MB / 120s), runs Whisper speech transcription -> NLP fraud pipeline + MFCC/acoustic checks and optional ASVspoof anti-spoofing checkpoint inference (`Inconclusive` if AASIST/RawNet2 checkpoint is unavailable).
  - **QR Code Scanner**: Live camera (`@zxing/browser`) and image QR decoding (`OpenCV QRCodeDetector`), UPI payload inspection (`pa`, `pn`, `am`, `tn`) without initiating payments.
- **Digital Content Provenance Verification**: EXIF metadata, editing software markers, C2PA container inspection (honestly reporting `"Credentials unavailable"` / `"Verification inconclusive"` without treating missing metadata as tampering proof), and perceptual hash duplicate matching.
- **Scam Campaign Correlation & Threat Intelligence (`/threat-intelligence`)**: Graph-based NetworkX correlation across masked domains, masked phone numbers, masked UPI IDs, perceptual hashes, and semantic claim similarity, paired with an interactive network visualization, Recharts category analytics, community scam reporting (`/report-scam`), moderation queue, and an explicitly labelled **Synthetic Demonstration Dataset** toggle.
- **Downloadable PDF Analysis Reports**: ReportLab PDF export (`GET /api/analysis/{id}/report`) including unique analysis ID, dual risk assessments, timestamps/evidence, provenance status, model limitations, applicable Indian cyber laws, and reporting resources.
- **TruthLens AI Assistant (`/ai-assistant` + Floating Widget)**: Context-aware RAG assistant grounded in India Code, RBI, CERT-In, MeitY, and NCRP documentation, explaining actual detection evidence with prompt-injection guards and EN/HI/KN TTS/STT.
- **Model Registry (`/models`)**: Transparent live view of checkpoint availability (`Ready`, `Checkpoint missing`, `Dataset unavailable`, `Rule-based fallback`) and held-out evaluation JSON reports (`backend/ml/evaluation/*.json`).
- **Cyber Laws, Emergency Help & Accessibility Mode**: IT Act 2000 (Sec. 43, 66, 66C, 66D, 66E), DPDP Act 2023, RBI/CERT-In/Consumer Protection Act references, helpline **1930** + `https://cybercrime.gov.in/`, and Senior/Accessibility Mode (`EN`/`HI`/`KN`).

---

## 2. Retired SafeNet Educational Features

Interactive quizzes, video tutorials, daily safety tips pages, learning streaks, badges, and quiz-based cyber awareness scores were removed from the TruthLens UI. Their legacy database tables are preserved non-destructively, and `/api/tutorials`, `/api/quizzes`, `/api/tips` return `410 Gone`.

---

## 3. Running Locally on Windows

### Backend (`http://localhost:8000`)
```powershell
cd safenet/backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger Docs: `http://localhost:8000/docs`

### Frontend (`http://localhost:5173`)
```powershell
cd safenet/frontend
npm install
copy .env.example .env
npm run dev
```

### Native Windows Desktop App
```powershell
cd safenet
.\backend\.venv\Scripts\python.exe desktop\desktop_app.py
```
Or double-click `safenet/Launch-TruthLens-App.bat`.

---

## 4. Datasets, ML Training & Verification Commands

See [`backend/BACKEND_STATUS.md`](backend/BACKEND_STATUS.md) and `backend/ml/datasets/dataset_registry.json` for full details on dataset sources, licenses, and genuine metrics.

```powershell
cd safenet/backend
.\.venv\Scripts\python.exe ml\datasets\prepare_datasets.py
.\.venv\Scripts\python.exe ml\training\train_url_model.py
.\.venv\Scripts\python.exe ml\training\train_text_model.py
.\.venv\Scripts\python.exe ml\training\evaluate_models.py
.\.venv\Scripts\python.exe ml\training\build_knowledge_base.py
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend tests & build:
```powershell
cd safenet/frontend
npm test -- --run
npm run build
```

---

## 5. User Accounts & Authentication
Users register directly via `/auth` (creating real JWT + bcrypt database accounts) or use Guest Mode without signing in.
