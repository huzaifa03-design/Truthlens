from pathlib import Path
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import (
    Achievement,
    CyberLaw,
    DailySafetyTip,
    KnowledgeBaseDocument,
    LegalSource,
    QuizQuestion,
    ScamAwarenessAlert,
    Tutorial,
    User,
    UserPreference,
)
from app.services.seed_quizzes import QUIZ_QUESTIONS
from app.services.seed_tips import DAILY_SAFETY_TIPS
from app.utils.security import hash_password

settings = get_settings()

TUTORIALS_DATA = [
    {
        "slug": "phishing-attacks-explained",
        "title": "Recognizing Phishing Links, Fake KYC & Lookalike Websites",
        "category": "Phishing attacks",
        "description": "Learn how attackers craft lookalike banking URLs, urgency lures, and fake SMS notices—and how to verify domains safely before clicking.",
        "video_url": "https://staysafeonline.in/",
        "source_name": "MeitY Stay Safe Online",
        "duration_minutes": 6,
        "difficulty": "Beginner",
        "related_quiz_category": "Phishing",
        "transcript_summary": "1. Inspect the exact domain name before the first single slash. 2. Watch for urgency tactics like 'account suspended in 2 hours'. 3. Never enter banking passwords from SMS or WhatsApp links; open your bank's official app directly.",
    },
    {
        "slug": "otp-scam-defense",
        "title": "How OTP Scams Work & Why You Must Never Share Verification Codes",
        "category": "OTP scams",
        "description": "Understand courier, bank-support, and call-forwarding OTP tricks and how to protect your accounts from unauthorized logins.",
        "video_url": "https://www.rbi.org.in/commonman/English/Scripts/Awareness.aspx",
        "source_name": "Reserve Bank of India (RBI Kehta Hai)",
        "duration_minutes": 5,
        "difficulty": "Beginner",
        "related_quiz_category": "OTP Scams",
        "transcript_summary": "1. Banks and delivery services never ask for OTPs to cancel transactions or verify refunds. 2. Never dial unfamiliar *401* or **21* forwarding codes. 3. Use app-based 2FA whenever available.",
    },
    {
        "slug": "upi-fraud-prevention",
        "title": "Safe UPI Practices: Collect Requests, Screenshots & PIN Rules",
        "category": "UPI fraud",
        "description": "Master the golden rule of UPI: entering your UPI PIN always debits money, never credits it. Learn to spot fake payment screenshots.",
        "video_url": "https://www.rbi.org.in/commonman/English/Scripts/Awareness.aspx",
        "source_name": "Reserve Bank of India (RBI)",
        "duration_minutes": 6,
        "difficulty": "Beginner",
        "related_quiz_category": "UPI Fraud",
        "transcript_summary": "1. Receiving money requires zero PIN entry. 2. Inspect UPI Collect request descriptions carefully. 3. Always confirm incoming payments inside your official bank or UPI app rather than trusting screenshots.",
    },
    {
        "slug": "qr-code-scam-awareness",
        "title": "QR Code Safety ('Quishing') & Merchant Verification",
        "category": "QR code fraud",
        "description": "See how fraudsters replace merchant QR stickers or hide malicious URLs inside QR codes, and how to inspect decoded details safely.",
        "video_url": "https://cybercrime.gov.in/Webform/Crime_Awareness.aspx",
        "source_name": "National Cyber Crime Reporting Portal (I4C)",
        "duration_minutes": 5,
        "difficulty": "Beginner",
        "related_quiz_category": "QR Code Fraud",
        "transcript_summary": "1. Never scan a QR code to receive money or refunds. 2. Verify the Payee Name shown on your phone matches the shopkeeper's registered name. 3. Scan unfamiliar URL QRs with SafeNet before opening links.",
    },
    {
        "slug": "digital-arrest-scams",
        "title": "Exposing 'Digital Arrest' & Fake Law Enforcement Video Calls",
        "category": "Digital arrest scams",
        "description": "Recognize scripts used by callers impersonating Police, CBI, ED, Customs, or TRAI over video calls and learn the immediate safe response.",
        "video_url": "https://cybercrime.gov.in/Webform/Crime_Awareness.aspx",
        "source_name": "I4C / Ministry of Home Affairs",
        "duration_minutes": 7,
        "difficulty": "Beginner",
        "related_quiz_category": "Digital Arrest",
        "transcript_summary": "1. Indian police and investigative agencies never arrest anyone over video calls. 2. No authority demands transfers to 'RBI verification accounts'. 3. Hang up immediately, inform family, and call 1930.",
    },
    {
        "slug": "online-job-task-scams",
        "title": "Spotting Fake Work-From-Home, Task & Recruitment Scams",
        "category": "Online job scams",
        "description": "Identify prepaid 'like-and-subscribe' task traps, fake MNC offer letters from free Gmail accounts, and upfront security deposit scams.",
        "video_url": "https://staysafeonline.in/",
        "source_name": "MeitY Stay Safe Online",
        "duration_minutes": 6,
        "difficulty": "Intermediate",
        "related_quiz_category": "Job Scams",
        "transcript_summary": "1. Legitimate employers never ask candidates to pay deposits for training, laptops, or task tiers. 2. Verify recruiter email domains carefully. 3. Walk away if asked to deposit money to withdraw earned commissions.",
    },
    {
        "slug": "investment-trading-scams",
        "title": "Avoiding Fake Stock Tips, Crypto Apps & Guaranteed Return Schemes",
        "category": "Investment scams",
        "description": "Learn how Telegram/WhatsApp trading groups and fake institutional IPO apps operate and how to verify SEBI registration.",
        "video_url": "https://www.cert-in.org.in/",
        "source_name": "CERT-In / Cyber Awareness",
        "duration_minutes": 7,
        "difficulty": "Intermediate",
        "related_quiz_category": "Investment Scams",
        "transcript_summary": "1. Reject promises of guaranteed high daily or monthly returns. 2. Never install unlisted '.apk' trading apps. 3. Verify advisor credentials on official SEBI directories.",
    },
    {
        "slug": "deepfake-voice-video-awareness",
        "title": "Deepfake Video Ads & AI Voice-Cloning Fraud Awareness",
        "category": "Deepfake awareness",
        "description": "Understand how AI-generated celebrity endorsements and cloned relative voices are used in modern fraud, and how out-of-band verification protects you.",
        "video_url": "https://staysafeonline.in/",
        "source_name": "MeitY Stay Safe Online",
        "duration_minutes": 6,
        "difficulty": "Intermediate",
        "related_quiz_category": "Deepfake Awareness",
        "transcript_summary": "1. Check lip-sync, unnatural edges, and source authenticity—remember authentic videos can still contain scams. 2. Verify urgent family distress calls by calling back on a saved number. 3. Cross-check celebrity investment claims on official channels.",
    },
    {
        "slug": "social-media-account-safety",
        "title": "Securing WhatsApp, Instagram & Social Profiles Against Hijacking",
        "category": "Social media safety",
        "description": "Lock down two-step verification, privacy visibility, and friend impersonation defenses across messaging and social platforms.",
        "video_url": "https://staysafeonline.in/",
        "source_name": "MeitY Stay Safe Online",
        "duration_minutes": 5,
        "difficulty": "Beginner",
        "related_quiz_category": "Social Media Safety",
        "transcript_summary": "1. Turn on WhatsApp Two-Step Verification PIN. 2. Never share 6-digit registration SMS codes. 3. Confirm urgent friend money requests with a voice call.",
    },
    {
        "slug": "password-2fa-hygiene",
        "title": "Strong Passwords, Passkeys & Two-Factor Authentication Guide",
        "category": "Password security",
        "description": "Build resilient authentication habits using unique passphrases, authenticator apps, and passkeys while auditing email forwarding rules.",
        "video_url": "https://www.cert-in.org.in/",
        "source_name": "CERT-In Security Best Practices",
        "duration_minutes": 6,
        "difficulty": "Intermediate",
        "related_quiz_category": "Password Security",
        "transcript_summary": "1. Never reuse passwords across banking and shopping sites. 2. Prefer TOTP authenticator apps or passkeys over SMS OTP where supported. 3. Check email recovery and forwarding settings regularly.",
    },
    {
        "slug": "online-shopping-fraud-guide",
        "title": "Safe Online Shopping: Spotting Fake Storefronts & COD Scams",
        "category": "Online shopping fraud",
        "description": "Evaluate unfamiliar e-commerce offers, avoid off-platform UPI prepayments, and recognize fake courier tracking links.",
        "video_url": "https://cybercrime.gov.in/Webform/Crime_Awareness.aspx",
        "source_name": "National Cyber Crime Reporting Portal",
        "duration_minutes": 5,
        "difficulty": "Beginner",
        "related_quiz_category": "Online Shopping Fraud",
        "transcript_summary": "1. Be wary of 80-90% discounts on new websites. 2. Keep marketplace chats and payments inside the official platform. 3. Verify courier tracking directly on official logistics portals.",
    },
    {
        "slug": "cybercrime-reporting-1930",
        "title": "Step-by-Step Guide to Reporting Cybercrime via 1930 & cybercrime.gov.in",
        "category": "Cybercrime reporting",
        "description": "Learn what evidence to collect, how the golden-hour 1930 helpline works, and how to file an official complaint cleanly.",
        "video_url": "https://cybercrime.gov.in/",
        "source_name": "Ministry of Home Affairs (NCRP)",
        "duration_minutes": 6,
        "difficulty": "Beginner",
        "related_quiz_category": "Cybercrime Reporting",
        "transcript_summary": "1. Call 1930 immediately for financial cyber fraud. 2. Preserve UTR/Transaction IDs, screenshots, URLs, and phone numbers. 3. Report at https://cybercrime.gov.in/ and notify your bank without delay.",
    },
]

LEGAL_SOURCES_DATA = [
    {
        "authority_name": "India Code (Ministry of Law and Justice)",
        "document_title": "Information Technology Act, 2000",
        "official_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "authority_name": "Ministry of Electronics and Information Technology (MeitY)",
        "document_title": "Digital Personal Data Protection Act, 2023",
        "official_url": "https://www.meity.gov.in/digital-personal-data-protection-act-2023",
        "last_verified_date": "2026-12-01",
    },
    {
        "authority_name": "Reserve Bank of India (RBI)",
        "document_title": "RBI Digital Payment Security & Customer Liability Guidelines",
        "official_url": "https://www.rbi.org.in/",
        "last_verified_date": "2026-12-01",
    },
    {
        "authority_name": "Indian Computer Emergency Response Team (CERT-In)",
        "document_title": "CERT-In Directions under Section 70B of IT Act, 2000",
        "official_url": "https://www.cert-in.org.in/",
        "last_verified_date": "2026-12-01",
    },
    {
        "authority_name": "India Code / Department of Consumer Affairs",
        "document_title": "Consumer Protection Act, 2019",
        "official_url": "https://www.indiacode.nic.in/handle/123456789/15256",
        "last_verified_date": "2026-12-01",
    },
]

CYBER_LAWS_DATA = [
    {
        "title": "Information Technology Act, 2000 — Section 43",
        "section_code": "IT Act Sec. 43",
        "category": "Computer & Data Offences",
        "simple_explanation": "Provides civil liability and compensation when someone accesses a computer or network without permission, downloads/copies data, introduces malware/viruses, disrupts systems, or assists unauthorized access.",
        "example_scenario": "A malicious script or unauthorized remote-access tool steals files or damages data on a victim's computer without permission.",
        "applicability": "Applies across India to unauthorized access, data extraction, malware introduction, or denial of service affecting individuals or organizations.",
        "fraud_categories": ["Malicious APK / Malware", "Phishing", "Account Compromise"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Information Technology Act, 2000 — Section 66",
        "section_code": "IT Act Sec. 66",
        "category": "Computer & Data Offences",
        "simple_explanation": "Makes acts described under Section 43 a criminal offence when committed dishonestly or fraudulently.",
        "example_scenario": "An attacker dishonestly compromises an email or banking portal session to siphon funds or steal personal records.",
        "applicability": "Applies whenever unauthorized computer access or data interference is done with dishonest or fraudulent intent.",
        "fraud_categories": ["Phishing", "Banking Fraud", "Account Compromise"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Information Technology Act, 2000 — Section 66C (Identity Theft)",
        "section_code": "IT Act Sec. 66C",
        "category": "Identity & Impersonation",
        "simple_explanation": "Addresses fraudulently or dishonestly making use of another person's electronic signature, password, or unique identification feature.",
        "example_scenario": "Fraudsters obtain a victim's banking password, OTP, or Aadhaar/PAN credentials via phishing and use them to access financial accounts.",
        "applicability": "Relevant to OTP theft, credential phishing, SIM-swap credential abuse, and unauthorized electronic identity misuse.",
        "fraud_categories": ["OTP Scam", "Phishing", "Identity Theft", "Banking Fraud"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Information Technology Act, 2000 — Section 66D (Cheating by Personation)",
        "section_code": "IT Act Sec. 66D",
        "category": "Identity & Impersonation",
        "simple_explanation": "Covers cheating by pretending to be another person, bank, company, or public authority using a communication device or computer resource.",
        "example_scenario": "A caller impersonates a police officer in a 'digital arrest' video call, or creates a fake bank website/social profile to deceive victims into sending money.",
        "applicability": "Directly relevant to digital arrest scams, fake customer care calls, brand impersonation links, and deepfake impersonation fraud.",
        "fraud_categories": ["Digital Arrest Scam", "Impersonation", "Deepfake / Impersonation Scam", "Fake Job Offer", "Phishing"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Information Technology Act, 2000 — Section 66E (Violation of Privacy)",
        "section_code": "IT Act Sec. 66E",
        "category": "Privacy & Data Protection",
        "simple_explanation": "Protects individuals against the intentional capture, publication, or transmission of private bodily images without consent.",
        "example_scenario": "Extortionists threaten to publish private or morphed intimate images obtained illegally from a victim's device or video call.",
        "applicability": "Applies to non-consensual capture or sharing of private images and online harassment/sextortion threats.",
        "fraud_categories": ["Online Harassment", "Extortion / Blackmail", "Privacy Violation"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1999",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Digital Personal Data Protection Act, 2023 (DPDP Act)",
        "section_code": "DPDP Act 2023",
        "category": "Privacy & Data Protection",
        "simple_explanation": "Establishes India's statutory framework for lawful processing of digital personal data based on informed consent, purpose limitation, security safeguards, and Data Principal rights.",
        "example_scenario": "A digital platform collects personal phone numbers or identity documents without clear notice/consent or fails to safeguard stored user data.",
        "applicability": "Applies to processing of digital personal data in India; subordinate DPDP Rules and phased commencement dates are notified by the Central Government in the Official Gazette.",
        "fraud_categories": ["Data Privacy", "Fake KYC Request", "Identity Theft"],
        "official_source_url": "https://www.meity.gov.in/digital-personal-data-protection-act-2023",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "RBI Digital Payment Security Controls",
        "section_code": "RBI Payment Security",
        "category": "Banking & Payment Guidelines",
        "simple_explanation": "RBI Master Directions requiring regulated banks and payment providers to enforce multi-factor authentication, transaction alerts, and secure digital banking controls.",
        "example_scenario": "Receiving instant SMS/email alerts for UPI or card debits and authenticating payments through secure bank-controlled channels.",
        "applicability": "Applies to Scheduled Commercial Banks, Payment Banks, and regulated digital payment systems in India.",
        "fraud_categories": ["UPI Scam", "QR Code Payment Fraud", "Banking Fraud"],
        "official_source_url": "https://www.rbi.org.in/",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "RBI Customer Protection — Limiting Liability in Unauthorised Transactions",
        "section_code": "RBI Customer Liability",
        "category": "Banking & Payment Guidelines",
        "simple_explanation": "Outlines how customer liability is limited or zero when unauthorized electronic banking transactions are reported promptly to the bank.",
        "example_scenario": "A victim notices an unauthorized debit alert, immediately blocks their card/UPI and notifies their bank and 1930 to protect their rights under RBI guidelines.",
        "applicability": "Applies to unauthorized electronic banking transactions; reporting timelines and fault determination follow official RBI circulars.",
        "fraud_categories": ["UPI Scam", "Banking Fraud", "OTP Scam", "QR Code Payment Fraud"],
        "official_source_url": "https://www.rbi.org.in/",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "CERT-In Cyber Security Directions (IT Act Section 70B)",
        "section_code": "CERT-In Sec. 70B",
        "category": "Cybersecurity Governance",
        "simple_explanation": "Issued by India's national incident response agency (CERT-In) for cybersecurity incident reporting, log retention, and national threat advisories.",
        "example_scenario": "CERT-In publishes advisories alerting citizens and organizations about malicious APK campaigns, phishing kits, and fake software updates.",
        "applicability": "Covers service providers, intermediaries, data centres, corporate bodies, and public cybersecurity advisories across India.",
        "fraud_categories": ["Phishing", "Malicious APK / Malware", "Investment Scam"],
        "official_source_url": "https://www.cert-in.org.in/",
        "last_verified_date": "2026-12-01",
    },
    {
        "title": "Consumer Protection Act, 2019",
        "section_code": "CPA 2019",
        "category": "Consumer & E-Commerce Protection",
        "simple_explanation": "Protects consumers from unfair trade practices, defective goods, deficiency in services, and misleading digital or e-commerce advertisements.",
        "example_scenario": "An online seller advertises fake electronics or misleading cashback schemes and refuses refunds or customer redressal.",
        "applicability": "Applies to goods, services, and e-commerce transactions involving Indian consumers.",
        "fraud_categories": ["Online Shopping Fraud", "Fake Cashback / Lottery", "Investment Scam"],
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/15256",
        "last_verified_date": "2026-12-01",
    },
]

ALERTS_DATA = [
    {
        "title": "Advisory: 'Digital Arrest' & Fake Law Enforcement Video Call Scams",
        "category": "Digital Arrest",
        "severity": "Critical",
        "summary": "Fraudsters pose as Police, CBI, Customs, or TRAI officers on video calls alleging parcel or Aadhaar misuse and pressuring victims to stay on camera and transfer funds to 'verification accounts'.",
        "safety_action": "Indian law enforcement never arrests citizens via video calls or demands verification transfers. Disconnect immediately and report on 1930 / cybercrime.gov.in.",
        "source_name": "I4C / National Cyber Crime Reporting Portal",
        "source_url": "https://cybercrime.gov.in/",
        "published_date": "2026-11-28",
    },
    {
        "title": "Alert: Malicious '.apk' Files Disguised as Bank KYC, Challan & Wedding Invites",
        "category": "Malware & Phishing",
        "severity": "High",
        "summary": "Scammers send Android .apk files over WhatsApp/SMS claiming to be e-challan receipts, bank KYC updates, or wedding invitations to steal SMS OTPs.",
        "safety_action": "Never install .apk files from messaging apps. Download apps only from official app stores and verify challans/KYC directly in official portals.",
        "source_name": "CERT-In / Cyber Awareness",
        "source_url": "https://www.cert-in.org.in/",
        "published_date": "2026-12-02",
    },
    {
        "title": "RBI Awareness Reminder: UPI PIN Is Only for Debiting Money",
        "category": "UPI & QR Fraud",
        "severity": "High",
        "summary": "Fraudsters continue sending QR codes and disguised UPI Collect requests to online marketplace sellers promising advance payments or cashbacks.",
        "safety_action": "Decline any collect request or QR scan meant for 'receiving' funds, and never rely on payment screenshots without checking your official bank app.",
        "source_name": "Reserve Bank of India (RBI)",
        "source_url": "https://www.rbi.org.in/",
        "published_date": "2026-12-05",
    },
    {
        "title": "Warning: Fake Deepfake Celebrity Investment Reels & Telegram Trading Groups",
        "category": "Investment Scams",
        "severity": "High",
        "summary": "AI-manipulated videos of prominent business figures promote fraudulent trading apps promising unrealistic guaranteed profits.",
        "safety_action": "Verify investment platforms via official SEBI registrations and never transfer funds to personal accounts or unlisted apps.",
        "source_name": "MeitY Stay Safe Online",
        "source_url": "https://staysafeonline.in/",
        "published_date": "2026-12-07",
    },
]

ACHIEVEMENTS_DATA = [
    ("first_scan", "First Threat Check", "Completed your first URL, text, QR, image, or video check.", "ShieldCheck", "scans", 1),
    ("five_scans", "Vigilant Verifier", "Completed 5 multimodal scam checks on SafeNet.", "ScanSearch", "scans", 5),
    ("first_quiz", "Quiz Starter", "Completed your first cybersecurity awareness quiz.", "GraduationCap", "quizzes", 1),
    ("quiz_master", "Cyber Quiz Master", "Achieved 80% or higher on a cybersecurity quiz.", "Trophy", "quiz_high_score", 80),
    ("first_tutorial", "Safety Scholar", "Completed your first educational cybersecurity tutorial.", "BookOpen", "tutorials", 1),
    ("five_tutorials", "Awareness Champion", "Completed 5 educational cybersecurity tutorials.", "Award", "tutorials", 5),
    ("tip_collector", "Tip Collector", "Bookmarked at least 3 daily cybersecurity safety tips.", "Bookmark", "bookmarks", 3),
    ("streak_3", "3-Day Vigilance Streak", "Maintained 3 consecutive days of cybersecurity learning.", "Flame", "streak", 3),
]


def seed_database(db: Session) -> None:
    """Idempotently populate verified educational content, laws, tips, quizzes, KB docs, and demo/admin users."""
    # 1. Seed default admin and demo user if no users exist
    if db.query(User).count() == 0:
        admin = User(
            full_name="SafeNet Administrator",
            email="admin@safenet.example.com",
            hashed_password=hash_password("Admin@SafeNet2026!"),
            role="admin",
            current_streak=1,
        )
        demo = User(
            full_name="Aarav Demo User",
            email="demo@safenet.example.com",
            hashed_password=hash_password("Demo@SafeNet2026!"),
            role="user",
            current_streak=1,
        )
        db.add_all([admin, demo])
        db.flush()
        db.add(UserPreference(user_id=admin.id, language="en"))
        db.add(UserPreference(user_id=demo.id, language="en"))

    # 2. Tutorials
    tut_by_slug = {t.slug: t for t in db.query(Tutorial).all()}
    for item in TUTORIALS_DATA:
        slug = item["slug"]
        media_video = f"/media/tutorials/{slug}.mp4"
        media_thumb = f"/media/tutorials/{slug}.png"
        if slug not in tut_by_slug:
            db.add(
                Tutorial(
                    **{
                        **item,
                        "video_url": media_video,
                        "thumbnail_url": media_thumb,
                        "source_name": f"{item['source_name']} ({item['video_url']})",
                    }
                )
            )
        else:
            existing_tut = tut_by_slug[slug]
            if not existing_tut.video_url.endswith((".mp4", ".webm")):
                if item["video_url"] not in existing_tut.source_name:
                    existing_tut.source_name = f"{item['source_name']} ({item['video_url']})"
                existing_tut.video_url = media_video
                existing_tut.thumbnail_url = media_thumb

    # 3. Daily Safety Tips
    if db.query(DailySafetyTip).count() == 0:
        for title, content, category, action_step, day_order in DAILY_SAFETY_TIPS:
            db.add(
                DailySafetyTip(
                    title=title,
                    content=content,
                    category=category,
                    action_step=action_step,
                    day_order=day_order,
                )
            )

    # 4. Quiz Questions
    if db.query(QuizQuestion).count() == 0:
        for q in QUIZ_QUESTIONS:
            db.add(QuizQuestion(**q))

    # 5. Legal Sources & Cyber Laws
    if db.query(CyberLaw).count() == 0:
        sources_map = {}
        for src in LEGAL_SOURCES_DATA:
            ls = LegalSource(**src)
            db.add(ls)
            db.flush()
            sources_map[src["official_url"]] = ls.id

        for law in CYBER_LAWS_DATA:
            src_id = sources_map.get(law["official_source_url"])
            db.add(CyberLaw(source_id=src_id, **law))

    # 6. Scam Awareness Alerts
    if db.query(ScamAwarenessAlert).count() == 0:
        for alert in ALERTS_DATA:
            db.add(ScamAwarenessAlert(**alert))

    # 7. Achievements
    if db.query(Achievement).count() == 0:
        for code, name, desc, icon, ctype, cval in ACHIEVEMENTS_DATA:
            db.add(
                Achievement(
                    code=code,
                    name=name,
                    description=desc,
                    icon=icon,
                    criteria_type=ctype,
                    criteria_value=cval,
                )
            )

    # 8. Sync Knowledge Base Markdown files into DB
    if db.query(KnowledgeBaseDocument).count() == 0:
        kb_files = sorted(Path(settings.KB_DIR).glob("*.md"))
        for md_path in kb_files:
            raw = md_path.read_text(encoding="utf-8")
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            title = lines[0].lstrip("# ").strip() if lines else md_path.stem
            org = "SafeNet Verified Reference"
            url = "https://cybercrime.gov.in/"
            verified = "2026-12-01"
            for ln in lines[:8]:
                if ln.startswith("Source Organization:"):
                    org = ln.split(":", 1)[1].strip()
                elif ln.startswith("Official URL:"):
                    url = ln.split(":", 1)[1].strip()
                elif ln.startswith("Last Verified:"):
                    verified = ln.split(":", 1)[1].strip()
            db.add(
                KnowledgeBaseDocument(
                    doc_key=md_path.stem,
                    title=title,
                    source_organization=org,
                    source_url=url,
                    category="Cyber Safety & Law",
                    content=raw,
                    last_verified_date=verified,
                    is_active=True,
                )
            )

    db.commit()
