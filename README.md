# SafeNet – AI-Powered Multimodal Cyber Safety and Digital Fraud Awareness Application

**Tagline:** *Learn. Stay Alert. Stay Safe.*

SafeNet is a full-stack cybersecurity awareness, digital fraud detection, legal education, and cybercrime reporting guidance platform built as an academic PBL project.

---

## 1. Key Features

- **Multimodal AI Scam Checker (`/scam-checker`)**:
  - **URL Detection**: Extracts 18 structural URL features (length, subdomains, raw IP, Punycode/homoglyphs, brand impersonation, shorteners, entropy, HTTPS, suspicious TLDs), scores with a trained Random Forest classifier + separate rule-based risk score, guards against SSRF, and supports optional consent-gated reputation checks.
  - **Text Message Detection**: Reusable NLP service (text normalization, TF-IDF + Logistic Regression classifier, rule-based Indian scam detection across OTP, Fake KYC, UPI, Digital Arrest, Loan, Job, Lottery, Investment, and Phishing scams) that distinguishes general marketing spam from financial fraud.
  - **Image Detection**: Drag-and-drop image upload (`JPG`, `JPEG`, `PNG`, `WEBP`), OpenCV preprocessing, EasyOCR text extraction, embedded QR detection, Error Level Analysis (ELA) / EXIF metadata forensics, and fake payment screenshot warnings.
  - **Video Detection**: Async background job processing (`MP4`, `MOV`, `WEBM`, configurable up to 60s / 50MB) with OpenCV frame sampling, face detection + compatible pretrained deepfake classifier (`Inconclusive` if model or face unavailable), FFmpeg audio extraction, Faster Whisper speech transcription (EN/HI/KN), EasyOCR on-screen text deduplication, QR detection, separate media manipulation vs fraud risk fusion, and automatic temporary file deletion unless user consents.
  - **QR Code Detection**: Live camera scanning (`@zxing/browser`) and server-side image QR decoding (`OpenCV QRCodeDetector`), parsing `upi://pay` fields (`pa`, `pn`, `am`, `tn`) and URLs without initiating payments.
- **SafeNet AI Assistant (`/ai-assistant` + Floating Widget)**:
  - RAG pipeline over verified Indian cyber law & regulatory documents (`backend/knowledge_base/`) using Sentence Transformers + FAISS (with TF-IDF offline fallback), configurable Gemini / OpenAI-compatible LLM integration with explicit user consent, clearly labelled Knowledge-Base FAQ Retrieval Mode when no API key is configured, prompt-injection defense, and source citations.
- **Educational Ecosystem**:
  - **Video & Guided Tutorials (`/tutorials`)**: 12 categories linked to verified MeitY, RBI, CERT-In, and NCRP portals with progress tracking, captions, and voice narration.
  - **Interactive Quizzes (`/quizzes`)**: 52 original questions across Beginner, Intermediate, and Advanced levels including educational simulated scam scenarios, immediate feedback, badges, and streaks.
  - **Personal Cyber Awareness Score (`/profile`)**: Documented 0–100 educational score (50% Quiz Mastery + 30% Module Completion + 20% Consistency & Breadth) with category charts.
  - **Daily Safety Tips (`/tips`)**: 52 original tips with daily rotation, category filters, bookmarks, sharing, and optional browser notifications.
  - **Cyber Laws & Regulations (`/laws`)**: Plain-language verified summaries of IT Act 2000 (Sec. 43, 66, 66C, 66D, 66E), DPDP Act 2023, RBI Guidelines, CERT-In Sec. 70B Directions, and Consumer Protection Act 2019.
  - **Emergency Help (`/emergency`)**: Prominent **1930** click-to-call helpline, `https://cybercrime.gov.in/`, step-by-step response playbooks, and evidence/UTR checklists.
  - **Senior Citizen Mode (`/senior-mode`)**: Persistent large-text, high-contrast, simplified-navigation accessibility mode with English, Hindi, and Kannada UI + Web Speech TTS/STT.
  - **Admin Dashboard (`/admin`)**: Role-protected CRUD for tutorials, quizzes, tips, laws, alerts, KB documents, anonymized detection statistics, feedback queue, and genuine ML evaluation JSON reports.

---

## 2. System Architecture

```
React + Vite + TypeScript + Tailwind + ZXing + Recharts (http://localhost:5173)
                         │  REST + JWT + X-Guest-Session
                         ▼
FastAPI + Uvicorn + RateLimit/Security Middleware (http://localhost:8000)
  ├── Auth & Preferences (JWT + bcrypt)
  ├── Multimodal Detection Services (URL RF, Text TF-IDF/LR, OpenCV+EasyOCR, QR, FFmpeg+Whisper+Deepfake)
  ├── RAG Assistant (Knowledge Base -> FAISS/SentenceTransformers + TF-IDF fallback -> Optional LLM)
  ├── Education & Awareness Engine (Tutorials, Quizzes, Tips, Laws, Score, Badges)
  └── SQLAlchemy ORM -> SQLite (safenet.db) / PostgreSQL-ready
```

---

## 3. Installation & Running Locally on Windows

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**
- **FFmpeg**: Bundled automatically via `imageio-ffmpeg` in `requirements.txt`, or install system FFmpeg (`winget install Gyan.FFmpeg`) and optionally set `FFMPEG_PATH` in `backend/.env`.

### Backend Setup (`http://localhost:8000`)
```powershell
cd safenet/backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger API Docs: `http://localhost:8000/docs`

### Frontend Setup (`http://localhost:5173`)
```powershell
cd safenet/frontend
npm install
copy .env.example .env
npm run dev
```
- Frontend URL: `http://localhost:5173`

### Standalone Desktop App (Windows Native App)
```powershell
cd safenet
.\backend\.venv\Scripts\python.exe desktop\desktop_app.py
```
Or double-click `safenet/Launch-SafeNet-App.bat` (uses Windows Edge WebView2 via `pywebview` and automatically boots the FastAPI engine with no browser URL bar). An optional Electron wrapper is also provided in `safenet/desktop/main.js`.

### Installable PWA (Desktop & Mobile)
When running `http://localhost:8000` (production bundle) or via HTTPS on mobile, SafeNet registers `manifest.webmanifest` and `sw.js` and displays an **Install App** button in the sidebar/header and browser address bar.

### Docker Compose
```powershell
cd safenet
docker-compose up --build
```

---

## 4. Environment Variables

See `backend/.env.example` and `frontend/.env.example`:
- `JWT_SECRET_KEY`: Random secret string for signing JWTs.
- `DATABASE_URL`: Defaults to `sqlite:///./safenet.db`. Swap to `postgresql+psycopg://user:pass@host:5432/safenet` for PostgreSQL migration.
- `LLM_PROVIDER` (`none` | `gemini` | `openai_compatible`), `GEMINI_API_KEY`, `OPENAI_API_KEY`: Optional LLM keys for generative RAG synthesis (defaults to local Knowledge-Base FAQ Retrieval Mode).
- `GOOGLE_SAFE_BROWSING_API_KEY` / `VIRUSTOTAL_API_KEY`: Optional URL reputation APIs (requires user opt-in consent).
- `DEEPFAKE_MODEL_NAME`: Compatible HuggingFace image-classification model ID for face deepfake inspection (`Inconclusive` if weights are not downloaded).
- `MAX_VIDEO_SIZE_MB=50`, `MAX_VIDEO_DURATION_SECONDS=60`, `VIDEO_FRAME_INTERVAL_SECONDS=1`.

---

## 5. Datasets & Model Training Instructions

See `backend/ml/datasets/README.md` for dataset licensing details (UCI SMS Spam Collection CC BY 4.0, UCI Phishing Websites, PhishTank, FaceForensics++, Celeb-DF, FakeAVCeleb).

```powershell
# 1. Acquire UCI SMS Spam Collection & generate structured Indian fraud / safe URL datasets
.\.venv\Scripts\python.exe ml/datasets/acquire_datasets.py

# 2. Train URL Random Forest classifier & write ml/evaluation/url_model_eval.json
.\.venv\Scripts\python.exe ml/training/train_url_model.py

# 3. Train Text TF-IDF + Logistic Regression classifier & write ml/evaluation/text_model_eval.json
.\.venv\Scripts\python.exe ml/training/train_text_model.py
```

---

## 6. Testing

```powershell
# Backend tests (unit, integration, auth, SSRF, URL, text, image, QR, video, RAG, admin RBAC)
.\.venv\Scripts\python.exe -m pytest tests -v

# Frontend navigation & component tests
cd ../frontend
npm test
```

---

## 7. Seeded Evaluation Accounts (Local Development Only)
- **Standard User**: `demo@safenet.example.com` / `Demo@SafeNet2026!`
- **Administrator**: `admin@safenet.example.com` / `Admin@SafeNet2026!`

---

## 8. Known Limitations
1. **AI Detection**: Heuristic and ML predictions can yield false positives or false negatives; a `Low Risk` result never guarantees safety.
2. **Pretrained Deepfake / Whisper / EasyOCR Weights**: Large neural model weights (`dima806/deepfake_vs_real_image_detection`, `faster-whisper`, `easyocr`, `all-MiniLM-L6-v2`) require internet download on first inference or local caching; when offline/unavailable, SafeNet explicitly falls back to `Inconclusive` (for deepfake) or rule-based / TF-IDF modes rather than fabricating predictions.
3. **Optional External Services**: Gemini/OpenAI LLM and Google Safe Browsing require API keys in `backend/.env` and explicit user consent.
4. **Legal Awareness**: Legal summaries are educational references only and do not constitute professional legal advice.
