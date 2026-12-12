"""
Generates 12 short animated MP4 explainer videos, thumbnails, and WebVTT caption files
for SafeNet's Tutorial Library using PIL + FFmpeg (H.264/AAC) + Windows SAPI5 voice narration
(with silent fallback on non-Windows environments).
"""
import math
import subprocess
import textwrap
import wave
from pathlib import Path
from typing import Dict, List, Tuple
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parents[2]
MEDIA_DIR = BASE_DIR / "media" / "tutorials"

WIDTH, HEIGHT = 960, 540
FPS = 12

PRIMARY = (86, 54, 184)      # #5636B8
SECONDARY = (118, 85, 214)   # #7655D6
DARK_BG = (20, 18, 44)       # Deep cyber navy
LIGHT_BG = (248, 247, 255)   # #F8F7FF
WHITE = (255, 255, 255)
SLATE = (203, 213, 225)
DANGER = (220, 38, 38)
AMBER = (217, 119, 6)
SUCCESS = (22, 163, 74)

TUTORIAL_SCRIPTS: List[Dict] = [
    {
        "slug": "phishing-attacks-explained",
        "category": "Phishing attacks",
        "title": "Recognizing Phishing Links & Fake KYC",
        "scam_label": "FAKE BANK KYC SMS",
        "scam_example": "URGENT: Your SBI YONO KYC expires in 2 hours!\nClick http://sbi-kyc-verify.example.xyz/login",
        "scam_red_flag": "Lookalike non-bank domain + panic deadline",
        "rules": [
            "Check the exact domain before the first single '/'",
            "Never click KYC or account-block links in SMS",
            "Open your official bank app directly instead",
        ],
        "source_name": "MeitY Stay Safe Online (staysafeonline.in)",
    },
    {
        "slug": "otp-scam-defense",
        "category": "OTP scams",
        "title": "How OTP & Call-Forwarding Scams Work",
        "scam_label": "FAKE FRAUD-DESK CALL",
        "scam_example": "\"Sir, share the 6-digit OTP to cancel a Rs. 15,000 debit\"\nor \"Dial *401*98XXXXXX# for courier redelivery\"",
        "scam_red_flag": "OTPs authorize debits — never cancellations",
        "rules": [
            "Banks never ask for OTPs to cancel or refund payments",
            "Never dial *401* or **21* forwarding codes from callers",
            "Use authenticator apps or passkeys where supported",
        ],
        "source_name": "Reserve Bank of India (rbi.org.in)",
    },
    {
        "slug": "upi-fraud-prevention",
        "category": "UPI fraud",
        "title": "Safe UPI: Collect Requests & Fake Receipts",
        "scam_label": "FAKE BUYER / COLLECT LURE",
        "scam_example": "UPI Request: \"Cashback Rs. 2,500 Credited\"\nPrompt asks you to tap PAY & enter UPI PIN",
        "scam_red_flag": "Entering UPI PIN ALWAYS sends money out",
        "rules": [
            "You NEVER need a UPI PIN to receive money",
            "Decline disguised Collect requests promising refunds",
            "Verify credits inside your official bank app, not screenshots",
        ],
        "source_name": "Reserve Bank of India (rbi.org.in)",
    },
    {
        "slug": "qr-code-scam-awareness",
        "category": "QR code fraud",
        "title": "QR Code Safety & Quishing Defense",
        "scam_label": "TAMPERED / PAYMENT QR",
        "scam_example": "QR code redirects to bit.ly/pay-parking-fast\nor opens a Rs. 4,999 UPI debit request",
        "scam_red_flag": "Sticker swap or hidden malicious URL redirect",
        "rules": [
            "Never scan a QR code to receive money or prizes",
            "Confirm the Payee Name matches the merchant before PIN",
            "Scan unfamiliar QR images in SafeNet before opening",
        ],
        "source_name": "NCRP / I4C (cybercrime.gov.in)",
    },
    {
        "slug": "digital-arrest-scams",
        "category": "Digital arrest scams",
        "title": "Exposing 'Digital Arrest' Video Call Scams",
        "scam_label": "FAKE POLICE / CBI VIDEO CALL",
        "scam_example": "\"Your Aadhaar parcel had illegal goods. Stay on Skype\nand transfer Rs. 1,50,000 to RBI Safe Custody Account!\"",
        "scam_red_flag": "Police & CBI NEVER conduct 'Digital Arrests'",
        "rules": [
            "No Indian agency arrests anyone over WhatsApp/Skype",
            "RBI never asks citizens to transfer money for verification",
            "Disconnect immediately, tell family, and call 1930",
        ],
        "source_name": "Ministry of Home Affairs (cybercrime.gov.in)",
    },
    {
        "slug": "online-job-task-scams",
        "category": "Online job scams",
        "title": "Spotting Fake Work-From-Home & Task Scams",
        "scam_label": "PREPAID TASK / FAKE OFFER",
        "scam_example": "Earn Rs. 5,000/day liking videos!\nDeposit Rs. 2,000 for VIP tasks — hr@gmail.com",
        "scam_red_flag": "Upfront fees or Gmail-based 'no interview' offers",
        "rules": [
            "Legitimate employers never charge training/laptop deposits",
            "Verify corporate email domains (not @gmail.com)",
            "Walk away if asked to deposit funds to unlock earnings",
        ],
        "source_name": "MeitY Stay Safe Online (staysafeonline.in)",
    },
    {
        "slug": "investment-trading-scams",
        "category": "Investment scams",
        "title": "Avoiding Fake Stock Tips & Trading APKs",
        "scam_label": "WHATSAPP / TELEGRAM IPO TRAP",
        "scam_example": "\"Guaranteed 35% weekly return! Install our private\ninstitutional_trade.apk to join VIP block trades.\"",
        "scam_red_flag": "Guaranteed returns + sideloaded .apk trading app",
        "rules": [
            "Reject any offer promising guaranteed high returns",
            "Never install unlisted .apk files from chat groups",
            "Verify investment advisors on official SEBI directories",
        ],
        "source_name": "CERT-In Awareness (cert-in.org.in)",
    },
    {
        "slug": "deepfake-voice-video-awareness",
        "category": "Deepfake awareness",
        "title": "Deepfake Video Ads & Voice-Cloning Fraud",
        "scam_label": "CLONED VOICE / CELEBRITY REEL",
        "scam_example": "Viral celebrity video pitching a fake AI stock app\nor cloned relative voice begging for urgent UPI transfer",
        "scam_red_flag": "AI voice/face cloning + high urgency",
        "rules": [
            "Check lip-sync & edges; verify on official channels",
            "Call relatives back on their saved phone number first",
            "Remember: real videos can promote scams too",
        ],
        "source_name": "MeitY Stay Safe Online (staysafeonline.in)",
    },
    {
        "slug": "social-media-account-safety",
        "category": "Social media safety",
        "title": "Securing WhatsApp & Social Profiles",
        "scam_label": "ACCOUNT HIJACKING PRETEXT",
        "scam_example": "\"Sorry! Sent my 6-digit WhatsApp code to your SMS\nby mistake. Please forward it to me urgently!\"",
        "scam_red_flag": "Tricking you into handing over your login code",
        "rules": [
            "Enable Two-Step Verification PIN inside WhatsApp",
            "Never forward 6-digit registration SMS codes to anyone",
            "Confirm urgent friend money requests via voice call",
        ],
        "source_name": "MeitY Stay Safe Online (staysafeonline.in)",
    },
    {
        "slug": "password-2fa-hygiene",
        "category": "Password security",
        "title": "Strong Passwords, Passkeys & 2FA Guide",
        "scam_label": "CREDENTIAL STUFFING RISK",
        "scam_example": "Same password reused on shopping, email & banking\n+ attacker adds hidden email forwarding rule",
        "scam_red_flag": "Single leaked password compromises all accounts",
        "rules": [
            "Use a unique long passphrase for every critical site",
            "Prefer TOTP authenticator apps or passkeys over SMS",
            "Check primary email for unknown auto-forwarding rules",
        ],
        "source_name": "CERT-In Best Practices (cert-in.org.in)",
    },
    {
        "slug": "online-shopping-fraud-guide",
        "category": "Online shopping fraud",
        "title": "Spotting Fake Storefronts & COD Scams",
        "scam_label": "85% OFF PREPAID STOREFRONT",
        "scam_example": "Brand-new phone at 85% off on unknown site!\nPay via personal UPI handle before deal ends in 5 min",
        "scam_red_flag": "Unrealistic discount + off-platform UPI payment",
        "rules": [
            "Be skeptical of huge discounts on unfamiliar domains",
            "Keep marketplace chats & payments inside official apps",
            "Verify parcels before paying unexpected COD deliveries",
        ],
        "source_name": "NCRP Awareness (cybercrime.gov.in)",
    },
    {
        "slug": "cybercrime-reporting-1930",
        "category": "Cybercrime reporting",
        "title": "Reporting Cybercrime: 1930 & cybercrime.gov.in",
        "scam_label": "GOLDEN HOUR RESPONSE",
        "scam_example": "Unauthorized debit detected -> Preserve UTR number,\ntake screenshots, call 1930 & alert your bank immediately",
        "scam_red_flag": "Delaying action lets funds leave the banking trail",
        "rules": [
            "Call 1930 immediately for financial cyber fraud",
            "Save 12-digit UTR, screenshots, URLs & phone numbers",
            "File official report at https://cybercrime.gov.in/",
        ],
        "source_name": "Ministry of Home Affairs (cybercrime.gov.in)",
    },
]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _synthesize_wav(narration: str, wav_path: Path) -> float:
    """Use Windows SAPI.SpVoice to synthesize speech WAV; returns duration in seconds."""
    ps_script = (
        "$voice = New-Object -ComObject SAPI.SpVoice; "
        "$voice.Rate = 0; "
        "$stream = New-Object -ComObject SAPI.SpFileStream; "
        f"$stream.Open('{str(wav_path)}', 3); "
        "$voice.AudioOutputStream = $stream; "
        f"$voice.Speak('{narration.replace(chr(39), '')}'); "
        "$stream.Close();"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 1000:
            with wave.open(str(wav_path), "rb") as wf:
                return wf.getnframes() / float(wf.getframerate())
    except Exception:
        pass
    return 18.0


def _draw_rounded_rect(draw: ImageDraw.ImageDraw, xy: Tuple[int, int, int, int], radius: int, fill, outline=None, width=2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def _draw_shield(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, fill=PRIMARY):
    pts = [
        (cx, cy - int(48 * scale)),
        (cx + int(42 * scale), cy - int(30 * scale)),
        (cx + int(42 * scale), cy + int(8 * scale)),
        (cx, cy + int(48 * scale)),
        (cx - int(42 * scale), cy + int(8 * scale)),
        (cx - int(42 * scale), cy - int(30 * scale)),
    ]
    draw.polygon(pts, fill=fill, outline=WHITE)


def _render_frame(spec: Dict, t: float, total_dur: float) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), DARK_BG)
    draw = ImageDraw.Draw(img)

    f_badge = _load_font(18, bold=True)
    f_title = _load_font(34, bold=True)
    f_sub = _load_font(22, bold=True)
    f_body = _load_font(21, bold=False)
    f_small = _load_font(16, bold=False)

    # Top header bar
    draw.rectangle((0, 0, WIDTH, 64), fill=PRIMARY)
    draw.text((32, 18), f"SafeNet Video Lesson  |  {spec['category']}", font=f_badge, fill=WHITE)
    progress = min(1.0, max(0.0, t / max(1.0, total_dur)))
    draw.rectangle((0, 64, WIDTH, 70), fill=(42, 38, 82))
    draw.rectangle((0, 64, int(WIDTH * progress), 70), fill=SECONDARY)

    # 4 timed scenes across total_dur
    p1 = total_dur * 0.22
    p2 = total_dur * 0.52
    p3 = total_dur * 0.82

    if t < p1:
        # Scene 1: Intro & Shield pulse
        pulse = 1.0 + 0.06 * math.sin(t * 4.0)
        _draw_shield(draw, WIDTH // 2, 185, scale=1.35 * pulse, fill=SECONDARY)
        draw.text((WIDTH // 2, 185), "!", font=_load_font(44, bold=True), fill=WHITE, anchor="mm")
        wrapped = textwrap.wrap(spec["title"], width=36)
        y = 285
        for line in wrapped:
            draw.text((WIDTH // 2, y), line, font=f_title, fill=WHITE, anchor="mm")
            y += 44
        draw.text((WIDTH // 2, 415), "Learn. Stay Alert. Stay Safe.", font=f_sub, fill=(196, 181, 253), anchor="mm")

    elif t < p2:
        # Scene 2: Animated Scam Mockup Card
        _draw_rounded_rect(draw, (80, 110, WIDTH - 80, 445), radius=24, fill=(32, 29, 68), outline=DANGER, width=3)
        _draw_rounded_rect(draw, (110, 136, 440, 174), radius=12, fill=DANGER)
        draw.text((128, 144), f"SCAM EXAMPLE: {spec['scam_label']}", font=f_small, fill=WHITE)

        y = 205
        for line in spec["scam_example"].splitlines():
            for sub in textwrap.wrap(line, width=54):
                draw.text((115, y), sub, font=f_body, fill=WHITE)
                y += 32

        # Animated red-flag banner sliding in
        local_p = min(1.0, (t - p1) / 0.8)
        box_y = int(350 + (1.0 - local_p) * 30)
        _draw_rounded_rect(draw, (110, box_y, WIDTH - 110, box_y + 62), radius=14, fill=(127, 29, 29), outline=(248, 113, 113), width=2)
        draw.text((134, box_y + 18), f"RED FLAG: {spec['scam_red_flag']}", font=f_sub, fill=(254, 226, 226))

    elif t < p3:
        # Scene 3: 3 Key Safety Rules appearing sequentially
        draw.text((88, 105), "How to Protect Yourself", font=f_title, fill=WHITE)
        scene_dur = max(1.0, p3 - p2)
        for idx, rule in enumerate(spec["rules"]):
            appear_at = p2 + idx * (scene_dur / 3.4)
            if t >= appear_at:
                ry = 175 + idx * 92
                _draw_rounded_rect(draw, (88, ry, WIDTH - 88, ry + 72), radius=16, fill=(30, 41, 59), outline=SUCCESS, width=2)
                draw.ellipse((108, ry + 18, 144, ry + 54), fill=SUCCESS)
                draw.text((126, ry + 36), str(idx + 1), font=f_badge, fill=WHITE, anchor="mm")
                draw.text((164, ry + 23), rule, font=f_body, fill=WHITE)

    else:
        # Scene 4: Reporting 1930 & Official Portal
        _draw_rounded_rect(draw, (90, 120, WIDTH - 90, 435), radius=24, fill=PRIMARY, outline=WHITE, width=2)
        draw.text((WIDTH // 2, 175), "If You Suspect Fraud — Act Fast!", font=f_title, fill=WHITE, anchor="mm")
        _draw_rounded_rect(draw, (220, 225, WIDTH - 220, 300), radius=18, fill=DANGER)
        draw.text((WIDTH // 2, 262), "Call Helpline: 1930", font=f_title, fill=WHITE, anchor="mm")
        draw.text((WIDTH // 2, 340), "Report Online: https://cybercrime.gov.in/", font=f_sub, fill=WHITE, anchor="mm")
        draw.text((WIDTH // 2, 392), f"Verified Source: {spec['source_name']}", font=f_small, fill=(221, 214, 254), anchor="mm")

    # Footer
    draw.text((32, HEIGHT - 34), "SafeNet Educational Simulation — Never share OTPs, UPI PINs, or Passwords", font=f_small, fill=SLATE)
    return img


def _write_vtt(spec: Dict, total_dur: float, vtt_path: Path):
    p1 = round(total_dur * 0.22, 2)
    p2 = round(total_dur * 0.52, 2)
    p3 = round(total_dur * 0.82, 2)
    end = round(total_dur, 2)

    def fmt(sec: float) -> str:
        m = int(sec // 60)
        s = sec % 60
        return f"00:{m:02d}:{s:06.3f}"

    rules_txt = " ".join(f"{i+1}. {r}." for i, r in enumerate(spec["rules"]))
    vtt = (
        "WEBVTT\n\n"
        f"1\n{fmt(0)} --> {fmt(p1)}\n{spec['title']}. SafeNet Cyber Safety Lesson.\n\n"
        f"2\n{fmt(p1)} --> {fmt(p2)}\nWarning signs: {spec['scam_red_flag']}.\n\n"
        f"3\n{fmt(p2)} --> {fmt(p3)}\nSafety steps: {rules_txt}\n\n"
        f"4\n{fmt(p3)} --> {fmt(end)}\nReport cyber fraud immediately on helpline 1930 or cybercrime.gov.in.\n"
    )
    vtt_path.write_text(vtt, encoding="utf-8")


def generate_all_tutorial_videos() -> None:
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    for spec in TUTORIAL_SCRIPTS:
        slug = spec["slug"]
        mp4_path = MEDIA_DIR / f"{slug}.mp4"
        thumb_path = MEDIA_DIR / f"{slug}.png"
        vtt_path = MEDIA_DIR / f"{slug}.vtt"
        wav_path = MEDIA_DIR / f"{slug}_tmp.wav"

        if mp4_path.exists() and thumb_path.exists() and vtt_path.exists():
            continue

        narration = (
            f"{spec['title']}. "
            f"Watch out for this common scam: {spec['scam_red_flag']}. "
            f"Remember these safety rules: {'. '.join(spec['rules'])}. "
            "If you are targeted, call helpline 1930 or report at cybercrime dot gov dot in."
        )
        duration = max(14.0, _synthesize_wav(narration, wav_path) + 0.8)

        # Save thumbnail from Scene 2 mockup frame
        thumb_img = _render_frame(spec, duration * 0.35, duration)
        thumb_img.save(thumb_path, format="PNG")
        _write_vtt(spec, duration, vtt_path)

        total_frames = int(duration * FPS)
        cmd = [
            ffmpeg_exe,
            "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{WIDTH}x{HEIGHT}",
            "-r", str(FPS),
            "-i", "-",
        ]
        if wav_path.exists() and wav_path.stat().st_size > 1000:
            cmd.extend(["-i", str(wav_path), "-c:a", "aac", "-b:a", "96k"])
        cmd.extend([
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(mp4_path),
        ])

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert proc.stdin is not None
        for idx in range(total_frames):
            frame_img = _render_frame(spec, idx / float(FPS), duration)
            proc.stdin.write(frame_img.tobytes())
        proc.stdin.close()
        proc.wait()

        if wav_path.exists():
            wav_path.unlink(missing_ok=True)
        print(f"[OK] Generated {mp4_path.name} ({duration:.1f}s)")


if __name__ == "__main__":
    generate_all_tutorial_videos()
