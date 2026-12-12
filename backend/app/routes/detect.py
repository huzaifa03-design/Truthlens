import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models.detection import DetectionIndicator, DetectionRecord
from app.models.user import User
from app.schemas.detection import DetectionResultOut, QRDetectRequest, TextDetectRequest, URLDetectRequest
from app.services.awareness_service import evaluate_and_award_achievements
from app.services.image_detector import analyze_image_bytes
from app.services.nlp_detector import analyze_text
from app.services.qr_detector import analyze_qr_payload, decode_qr_from_image_bytes
from app.services.url_detector import analyze_url
from app.services.video_detector import inspect_video_metadata, process_video_job
from app.utils.security import get_current_user, get_optional_user

router = APIRouter(prefix="/detect", tags=["Scam Detection"])
settings = get_settings()

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".webm"}


def _save_detection_record(
    db: Session,
    user: Optional[User],
    res: dict,
    retention_consented: bool = False,
) -> DetectionRecord:
    record = DetectionRecord(
        user_id=user.id if user else None,
        job_id=res.get("job_id"),
        modality=res["modality"],
        status=res.get("status", "completed"),
        progress_percent=res.get("progress_percent", 100),
        progress_stage=res.get("progress_stage", "Completed"),
        input_summary=res["input_summary"][:500],
        risk_level=res["risk_level"],
        fraud_category=res["fraud_category"],
        model_confidence=res.get("model_confidence"),
        model_name=res.get("model_name"),
        rule_risk_score=res.get("rule_risk_score"),
        media_manipulation_status=res.get("media_manipulation_status"),
        explanation=res["explanation"],
        precautions=res.get("precautions", []),
        legal_references=res.get("legal_references", []),
        recommended_tutorial_slug=res.get("recommended_tutorial_slug"),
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
                severity=str(ind.get("severity", "medium"))[:20],
                description=str(ind["description"]),
                evidence=(str(ind.get("evidence"))[:500] if ind.get("evidence") else None),
                timestamp_seconds=ind.get("timestamp_seconds"),
            )
        )
    db.commit()
    db.refresh(record)

    if user is not None:
        evaluate_and_award_achievements(db, user)
    return record


def _record_to_out(record: DetectionRecord) -> DetectionResultOut:
    return DetectionResultOut(
        id=record.id,
        job_id=record.job_id,
        modality=record.modality,
        status=record.status,
        progress_percent=record.progress_percent,
        progress_stage=record.progress_stage,
        input_summary=record.input_summary,
        risk_level=record.risk_level,
        fraud_category=record.fraud_category,
        model_confidence=record.model_confidence,
        model_name=record.model_name,
        rule_risk_score=record.rule_risk_score,
        media_manipulation_status=record.media_manipulation_status,
        indicators=[
            {
                "indicator_type": i.indicator_type,
                "severity": i.severity,
                "description": i.description,
                "evidence": i.evidence,
                "timestamp_seconds": i.timestamp_seconds,
            }
            for i in record.indicators
        ],
        explanation=record.explanation,
        precautions=record.precautions or [],
        legal_references=record.legal_references or [],
        recommended_tutorial_slug=record.recommended_tutorial_slug,
        metadata=record.metadata_json or {},
        created_at=record.created_at,
    )


@router.post("/url", response_model=DetectionResultOut)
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


@router.post("/text", response_model=DetectionResultOut)
async def detect_text(
    payload: TextDetectRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = await analyze_text(payload.text, db=db, channel=payload.channel, source_modality="text")
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/qr", response_model=DetectionResultOut)
async def detect_qr_payload(
    payload: QRDetectRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    res = await analyze_qr_payload(payload.payload, db=db)
    record = _save_detection_record(db, user, res)
    return _record_to_out(record)


@router.post("/qr/image", response_model=DetectionResultOut)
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


@router.post("/image", response_model=DetectionResultOut)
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


@router.post("/video", response_model=DetectionResultOut)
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
        user_id=user.id if user else None,
        job_id=job_id,
        modality="video",
        status="queued",
        progress_percent=5,
        progress_stage="Queued for multimodal video analysis",
        input_summary=f"Video: {file.filename or safe_name} ({meta['duration_seconds']}s)",
        risk_level="Inconclusive",
        fraud_category="Processing",
        explanation="Video analysis is in progress across visual frames, audio speech, and on-screen text.",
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


@router.get("/video/status/{job_id}", response_model=DetectionResultOut)
def get_video_status(job_id: str, db: Session = Depends(get_db)):
    record = db.query(DetectionRecord).filter(DetectionRecord.job_id == job_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Video analysis job not found.")
    return _record_to_out(record)


@router.get("/history", response_model=List[DetectionResultOut])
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


@router.delete("/history/{detection_id}")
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
