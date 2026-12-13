import hashlib
import io
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np
from PIL import ExifTags, Image
from sqlalchemy.orm import Session

try:
    import imagehash  # type: ignore
except ImportError:
    imagehash = None


def _compute_phash_from_pil(pil_img: Image.Image) -> str:
    if imagehash is not None:
        return str(imagehash.phash(pil_img))
    gray = np.asarray(pil_img.convert("L").resize((32, 32), Image.Resampling.LANCZOS), dtype=np.float32)
    dct_low = cv2.dct(gray)[:8, :8]
    med = float(np.median(dct_low[1:])) if dct_low.size > 1 else float(np.median(dct_low))
    bits = (dct_low > med).flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(bool(b))
    return f"{val:016x}"


def _compute_dhash_from_pil(pil_img: Image.Image) -> str:
    if imagehash is not None:
        return str(imagehash.dhash(pil_img))
    gray = np.asarray(pil_img.convert("L").resize((9, 8), Image.Resampling.LANCZOS), dtype=np.float32)
    diff = gray[:, 1:] > gray[:, :-1]
    val = 0
    for b in diff.flatten():
        val = (val << 1) | int(bool(b))
    return f"{val:016x}"


def compute_image_perceptual_hashes(image_bytes: bytes) -> Dict[str, str]:
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    ph = _compute_phash_from_pil(pil_img)
    dh = _compute_dhash_from_pil(pil_img)
    sha = hashlib.sha256(image_bytes).hexdigest()
    return {"phash": ph, "dhash": dh, "sha256": sha}


def extract_image_provenance(image_bytes: bytes, db: Optional[Session] = None) -> Dict[str, Any]:
    """
    Inspect EXIF metadata, editing software tags, C2PA/JUMBF provenance markers,
    and perceptual hashes. Never treats missing metadata/credentials as proof of tampering.
    """
    exif_summary: Dict[str, str] = {}
    software = ""
    creation_time = ""
    c2pa_status = "Credentials unavailable"
    c2pa_note = "No signed C2PA Content Credentials manifest found in file container."

    try:
        pil_img = Image.open(io.BytesIO(image_bytes))
        info = pil_img.info or {}
        if "Software" in info:
            software = str(info["Software"])
        elif "software" in info:
            software = str(info["software"])

        raw_exif = pil_img.getexif()
        if raw_exif:
            for tag_id, val in raw_exif.items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                if tag_name in ("Make", "Model", "Software", "DateTime", "DateTimeOriginal", "DateTimeDigitized", "Artist"):
                    exif_summary[tag_name] = str(val)[:120]
                if tag_name == "Software" and not software:
                    software = str(val)
                if tag_name in ("DateTimeOriginal", "DateTime") and not creation_time:
                    creation_time = str(val)

        # Inspect raw container bytes for C2PA JUMBF / XMP c2pa markers
        # (Use c2pa-python if installed; otherwise honestly report container marker inspection status)
        has_c2pa_marker = b"c2pa" in image_bytes[:65536] or b"jumb" in image_bytes[:65536]
        if has_c2pa_marker:
            try:
                import c2pa  # type: ignore
                reader = c2pa.Reader.from_stream(pil_img.format.lower() if pil_img.format else "jpeg", io.BytesIO(image_bytes))
                manifest = reader.json()
                c2pa_status = "Verified credentials"
                c2pa_note = f"C2PA manifest validated ({len(manifest)} bytes)."
            except ImportError:
                c2pa_status = "Verification inconclusive"
                c2pa_note = "C2PA/JUMBF metadata bytes detected, but cryptographic C2PA SDK verification is unavailable in this environment."
            except Exception as exc:
                c2pa_status = "Invalid credentials"
                c2pa_note = f"C2PA manifest signature verification failed: {str(exc)[:140]}"
    except Exception:
        c2pa_status = "Verification inconclusive"
        c2pa_note = "Container metadata could not be parsed."

    hashes = {}
    try:
        hashes = compute_image_perceptual_hashes(image_bytes)
    except Exception:
        pass

    matching_reports: List[str] = []
    if db is not None and hashes.get("phash"):
        from app.models.threat_intel import ScamReport
        matches = (
            db.query(ScamReport)
            .filter(ScamReport.perceptual_hash == hashes["phash"], ScamReport.consent_for_intel == True)
            .limit(5)
            .all()
        )
        matching_reports = [m.report_uid for m in matches]

    return {
        "status": c2pa_status,
        "provenance_note": c2pa_note,
        "limitation_note": (
            "Missing EXIF metadata or absent Content Credentials are common on social media/messaging platforms and do NOT prove manipulation. "
            "Conversely, valid credentials verify origin/editing chain, not whether textual claims are truthful."
        ),
        "software": software or None,
        "creation_time": creation_time or None,
        "exif_fields": exif_summary,
        "perceptual_hash": hashes.get("phash"),
        "dhash": hashes.get("dhash"),
        "sha256": hashes.get("sha256"),
        "matching_reported_ids": matching_reports,
    }


def extract_video_provenance(video_path: Path, sampled_frames: List[Dict[str, Any]], db: Optional[Session] = None) -> Dict[str, Any]:
    """Compute SHA-256, representative frame perceptual hash, and MP4/container C2PA/metadata check."""
    sha = ""
    has_c2pa = False
    try:
        data = video_path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        has_c2pa = b"c2pa" in data[:131072]
    except Exception:
        pass

    phash_val = None
    if sampled_frames:
        try:
            rgb = cv2.cvtColor(sampled_frames[0]["frame"], cv2.COLOR_BGR2RGB)
            phash_val = _compute_phash_from_pil(Image.fromarray(rgb))
        except Exception:
            pass

    c2pa_status = "Verification inconclusive" if has_c2pa else "Credentials unavailable"
    c2pa_note = (
        "C2PA atoms detected in video container; cryptographic validation requires c2pa SDK."
        if has_c2pa
        else "No C2PA Content Credentials manifest found in video container."
    )

    matching_reports: List[str] = []
    if db is not None and phash_val:
        from app.models.threat_intel import ScamReport
        matches = (
            db.query(ScamReport)
            .filter(ScamReport.perceptual_hash == phash_val, ScamReport.consent_for_intel == True)
            .limit(5)
            .all()
        )
        matching_reports = [m.report_uid for m in matches]

    return {
        "status": c2pa_status,
        "provenance_note": c2pa_note,
        "limitation_note": "Re-encoded social media videos routinely strip metadata and Content Credentials; absence does not imply deepfake manipulation.",
        "perceptual_hash": phash_val,
        "sha256": sha,
        "matching_reported_ids": matching_reports,
    }
