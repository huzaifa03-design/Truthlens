# SafeNet Architecture & Database Design

## Database Schema (18 SQLAlchemy Models)
Designed with standard SQLAlchemy types for seamless migration from SQLite (`safenet.db`) to PostgreSQL:
1. `users` — accounts, bcrypt password hashes, roles (`user`/`admin`), activity streaks
2. `user_preferences` — EN/HI/KN language, senior mode, dark mode, high contrast, voice & external AI consent flags
3. `detection_records` — privacy-conscious scan metadata, separate `rule_risk_score`, `model_confidence`, and `media_manipulation_status`
4. `detection_indicators` — granular warning flags with severity, evidence, and video `timestamp_seconds`
5. `tutorials` & `tutorial_progress` — 12 awareness modules and user completion state
6. `quiz_questions` & `quiz_attempts` — 52 original questions + simulated scenarios and scored attempts
7. `daily_safety_tips` & `bookmarked_tips` — 52 tips and user bookmarks
8. `achievements` & `user_achievements` — milestone badges
9. `legal_sources` & `cyber_laws` — verified Indian cyber law cards with source links and verification dates
10. `chat_conversations` & `chat_messages` — user/guest AI assistant history with citations and mode metadata
11. `knowledge_base_documents` — verified RAG source corpus
12. `scam_awareness_alerts` — curated advisories
13. `user_feedback` — user feedback & admin review status

## Security Controls
- **SSRF Guard (`app/utils/ssrf.py`)**: Rejects `localhost`, private/loopback/link-local/reserved IPv4 & IPv6 targets and non-HTTP(S) schemes before URL checks or outbound reputation queries.
- **No Auto-Execution / No Auto-Visit**: Uploaded images and videos are processed strictly as pixel/audio streams; URLs are never fetched automatically; UPI QR codes are never auto-paid.
- **Automatic Media Cleanup**: Uploaded videos and extracted `.wav` audio files are deleted in `finally:` immediately after processing unless `retention_consented=True`.
- **Prompt Injection Defense**: Extracted OCR/URL/transcript context is wrapped in untrusted data delimiters and never executed as instructions.
