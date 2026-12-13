import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models.detection import DetectionIndicator, DetectionRecord
from app.models.threat_intel import GeneratedReport
from app.models.user import User
from app.schemas.detection import DetectionResultOut, QRDetectRequest, TextDetectRequest, URLDetectRequest
from app.services.audio_detector import ALLOWED_AUDIO_EXTS, analyze_audio_file
from app.services.image_detector import analyze_image_bytes
from app.services.nlp_detector import analyze_text
from app.services.qr_detector import analyze_qr_payload, decode_qr_from_image_bytes
from app.services.report_service import generate_analysis_pdf_bytes
from app.services.url_detector import analyze_url
from app.services.video_detector import inspect_video_metadata, process_video_job
from app.utils.security import get_current_user, get_optional_user

router = APIRouter(tags=["TruthLens Detection & Reports"])
settings = get_settings()

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".webm"}


def _save_detection_record(
    db: Session,
    user: Optional[User],
    res: dict,
    retention_consented: bool = False,
) -> DetectionRecord:
    uid = f"TL-{uuid.uuid4().hex[:10].upper()}"
    fraud_risk = res.get("fraud_risk_level") or res["risk_level"]
    manip_risk = res.get("manipulation_risk_level") or res.get("media_manipulation_status") or "Not Applicable"
    prov = res.get("provenance") or {}

    record = DetectionRecord(
        analysis_uid=uid,
        user_id=user.id if user else None,
        job_id=res.get("job_id"),
        modality=res["modality"],
        status=res.get("status", "completed"),
        progress_percent=res.get("progress_percent", 100),
        progress_stage=res.get("progress_stage", "Completed"),
        input_summary=res["input_summary"][:500],
        risk_level=fraud_risk,
        fraud_risk_level=fraud_risk,
        manipulation_risk_level=manip_risk,
        fraud_category=res["fraud_category"],
        model_confidence=res.get("model_confidence"),
        manipulation_model_confidence=res.get("manipulation_model_confidence"),
        model_name=res.get("model_name"),
        model_version=res.get("model_version", "1.1.0"),
        model_availability=res.get("model_availability", "Ready"),
        rule_risk_score=res.get("rule_risk_score"),
        media_manipulation_status=manip_risk,
        processing_time_ms=res.get("processing_time_ms"),
        limitations=res.get("limitations"),
        provenance_status=prov.get("status") if isinstance(prov, dict) else None,
        provenance_json=prov if isinstance(prov, dict) else {},
        audio_analysis_json=res.get("audio_analysis") or {},
        highlighted_phrases_json=res.get("highlighted_phrases") or [],
        explanation=res["explanation"],
        precautions=res.get("precautions", []),
        legal_references=res.get("legal_references", []),
        metadata_json=res.get("metadata", {}),
        retention_consented=retention_consented,
    )
    db.add(record)
    db.flush()

    for ind in res.get("indicators", []):
        db.add(
            DetectionIndicator(
                detection_id=record.id,
                indicator_type=str(ind["indicator_type"])[:64],
                source_modality=str(ind.get("source_modality", res["modality"]))[:32],
                severity=str(ind.get("severity", "medium"))[:20],
                description=str(ind["description"]),
                evidence=(str(ind.get("evidence"))[:500] if ind.get("evidence") else None),
                model_or_rule=ind.get("model_or_rule"),
                confidence=ind.get("confidence"),
                bounding_box=ind.get("bounding_box"),
                timestamp_seconds=ind.get("timestamp_seconds"),
                timestamp_end_seconds=ind.get("timestamp_end_seconds"),
            )
        )
    db.commit()
    db.refresh(record)
    return record


def _record_to_out(record: DetectionRecord) -> DetectionResultOut:
    fraud_risk = record.fraud_risk_level or record.risk_level
    manip_risk = record.manipulation_risk_level or record.media_manipulation_status or "Not Applicable"
    return DetectionResultOut(
        id=record.id,
        analysis_uid=record.analysis_uid or f"TL-{record.id}",
        job_id=record.job_id,
        modality=record.modality,
        status=record.status,
        progress_percent=record.progress_percent,
        progress_stage=record.progress_stage,
        input_summary=record.input_summary,
        risk_level=fraud_risk,
        fraud_risk_level=fraud_risk,
        manipulation_risk_level=manip_risk,
        fraud_category=record.fraud_category,
        model_confidence=record.model_confidence,
        manipulation_model_confidence=record.manipulation_model_confidence,
        model_name=record.model_name,
        model_version=record.model_version,
        model_availability=record.model_availability,
        rule_risk_score=record.rule_risk_score,
        media_manipulation_status=manip_risk,
        processing_time_ms=record.processing_time_ms,
        limitations=record.limitations,
        provenance_status=record.provenance_status,
        provenance=record.provenance_json or {},
        audio_analysis=record.audio_analysis_json or {},
        highlighted_phrases=record.highlighted_phrases_json or [],
        indicators=[
            {
                "indicator_type": i.indicator_type,
                "source_modality": i.source_modality or record.modality,
                "severity": i.severity,
                "description": i.description,
                "evidence": i.evidence,
                "model_or_rule": i.model_or_rule,
                "confidence": i.confidence,
                "bounding_box": i.bounding_box,
                "timestamp_seconds": i.timestamp_seconds,
                "timestamp_end_seconds": i.timestamp_end_seconds,
            }
            for i in record.indicators
        ],
        explanation=record.explanation,
        precautions=record.precautions or [],
        legal_references=record.legal_references or [],
        metadata=record.metadata_json or {},
        created_at=record.created_at,
    )


@router.post("/detect/url", response_model=DetectionResultOut)
async def detect_url(
    payload: URLDetectRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = await analyze_url(
        payload.url,
        db=db,
        check_reputation=payload.check_reputation,
        external_consent=payload.external_consent,
    )
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/text", response_model=DetectionResultOut)
async def detect_text(
    payload: TextDetectRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = await analyze_text(payload.text, db=db, channel=payload.channel, source_modality="text")
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/qr", response_model=DetectionResultOut)
async def detect_qr_payload(
    payload: QRDetectRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = await analyze_qr_payload(payload.payload, db=db)
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/qr/image", response_model=DetectionResultOut)
async def detect_qr_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Allowed QR image formats: JPG, JPEG, PNG, WEBP.")
    raw_bytes = await file.read()
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Image exceeds {settings.MAX_IMAGE_SIZE_MB} MB limit.")

    decoded = decode_qr_from_image_bytes(raw_bytes)
    if not decoded:
        raise HTTPException(status_code=422, detail="No readable QR code was found in the uploaded image.")

    res = await analyze_qr_payload(decoded[0], db=db)
    res["metadata"]["all_decoded_qr_payloads"] = decoded
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/image", response_model=DetectionResultOut)
async def detect_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail="Allowed image formats: JPG, JPEG, PNG, WEBP.")

    raw_bytes = await file.read()
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Image must be non-empty and under {settings.MAX_IMAGE_SIZE_MB} MB.",
        )

    try:
        res = await analyze_image_bytes(raw_bytes, filename=file.filename or "upload", db=db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/audio", response_model=DetectionResultOut)
async def detect_audio(
    file: UploadFile = File(...),
    language_hint: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTS:
        raise HTTPException(status_code=400, detail="Allowed audio formats: MP3, WAV, M4A, OGG.")

    raw_bytes = await file.read()
    max_bytes = settings.MAX_AUDIO_SIZE_MB * 1024 * 1024
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Audio must be non-empty and under {settings.MAX_AUDIO_SIZE_MB} MB.",
        )

    try:
        res = await analyze_audio_file(raw_bytes, filename=file.filename or "audio.wav", language_hint=language_hint, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/detect/video", response_model=DetectionResultOut)
async def detect_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    language_hint: Optional[str] = Form(default=None),
    retention_consented: bool = Form(default=False),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTS:
        raise HTTPException(status_code=400, detail="Allowed video formats: MP4, MOV, WEBM.")

    max_bytes = settings.MAX_VIDEO_SIZE_MB * 1024 * 1024
    raw_bytes = await file.read()
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Video must be non-empty and under {settings.MAX_VIDEO_SIZE_MB} MB.",
        )

    job_id = uuid.uuid4().hex
    uid = f"TL-{uuid.uuid4().hex[:10].upper()}"
    safe_name = f"{job_id}{ext}"
    temp_path = settings.TEMP_MEDIA_DIR / safe_name
    temp_path.write_bytes(raw_bytes)

    try:
        meta = inspect_video_metadata(temp_path)
    except ValueError as exc:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc))

    if meta["duration_seconds"] > settings.MAX_VIDEO_DURATION_SECONDS:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Video duration ({meta['duration_seconds']}s) exceeds limit of {settings.MAX_VIDEO_DURATION_SECONDS} seconds.",
        )

    record = DetectionRecord(
        analysis_uid=uid,
        user_id=user.id if user else None,
        job_id=job_id,
        modality="video",
        status="queued",
        progress_percent=5,
        progress_stage="Queued for multimodal video analysis",
        input_summary=f"Video: {file.filename or safe_name} ({meta['duration_seconds']}s)",
        risk_level="Inconclusive",
        fraud_risk_level="Inconclusive",
        manipulation_risk_level="Inconclusive",
        fraud_category="Processing",
        explanation="Video analysis is in progress across visual frames, speech audio, OCR, and provenance.",
        precautions=[],
        legal_references=[],
        metadata_json={"video_metadata": meta},
        retention_consented=retention_consented,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    background_tasks.add_task(
        process_video_job,
        record.id,
        str(temp_path),
        file.filename or safe_name,
        language_hint,
        retention_consented,
    )
    return _record_to_out(record)


@router.get("/detect/video/status/{job_id}", response_model=DetectionResultOut)
def get_video_status(job_id: str, db: Session = Depends(get_db)):
    record = db.query(DetectionRecord).filter(DetectionRecord.job_id == job_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Video analysis job not found.")
    return _record_to_out(record)


@router.get("/analysis/{detection_id}", response_model=DetectionResultOut)
def get_analysis_detail(detection_id: int, db: Session = Depends(get_db)):
    record = db.query(DetectionRecord).filter(DetectionRecord.id == detection_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return _record_to_out(record)


@router.get("/analysis/{detection_id}/report")
def download_analysis_pdf_report(
    detection_id: int,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    record = db.query(DetectionRecord).filter(DetectionRecord.id == detection_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")

    report_code = f"PDF-{uuid.uuid4().hex[:8].upper()}"
    db.add(
        GeneratedReport(
            report_code=report_code,
            detection_record_id=record.id,
            user_id=user.id if user else None,
            file_format="pdf",
        )
    )
    db.commit()

    pdf_bytes = generate_analysis_pdf_bytes(record, report_code=report_code)
    filename = f"TruthLens_Report_{record.analysis_uid or record.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/detect/history", response_model=List[DetectionResultOut])
def get_detection_history(
    modality: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(DetectionRecord).filter(DetectionRecord.user_id == current_user.id)
    if modality and modality != "all":
        q = q.filter(DetectionRecord.modality == modality)
    records = q.order_by(DetectionRecord.created_at.desc()).limit(100).all()
    return [_record_to_out(r) for r in records]


@router.delete("/detect/history/{detection_id}")
def delete_detection_record(
    detection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = (
        db.query(DetectionRecord)
        .filter(DetectionRecord.id == detection_id, DetectionRecord.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Detection record not found.")
    db.delete(record)
    db.commit()
    return {"message": "Detection record deleted."}
