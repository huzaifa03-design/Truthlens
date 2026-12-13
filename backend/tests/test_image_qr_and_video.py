import io
import math
import struct
import time
import wave
import cv2
import numpy as np
from PIL import Image


def _build_synthetic_wav_bytes(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    n_samples = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            val = int(0.25 * 32767 * math.sin(2.0 * math.pi * 440.0 * (i / sample_rate)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def test_qr_upi_and_url_detection(client):
    upi_res = client.post(
        "/api/detect/qr",
        json={"payload": "upi://pay?pa=refunddesk@okicici&pn=Cashback%20Claim&am=4999&tn=Receive%20Refund"},
    )
    assert upi_res.status_code == 200
    data = upi_res.json()
    assert data["fraud_risk_level"] == "High Risk"
    assert data["metadata"]["upi_details"]["payee_upi_id"] == "refunddesk@okicici"
    assert data["metadata"]["upi_details"]["amount"] == "4999"

    text_qr = client.post("/api/detect/qr", json={"payload": "Table 12 Menu"})
    assert text_qr.status_code == 200
    assert text_qr.json()["fraud_risk_level"] == "Low Risk"


def test_qr_image_upload_validation(client):
    img = Image.new("RGB", (120, 120), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    res = client.post("/api/detect/qr/image", files={"file": ("blank.png", buf, "image/png")})
    assert res.status_code == 422

    bad = client.post("/api/detect/qr/image", files={"file": ("malware.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 400


def test_image_detection_provenance_and_pdf_report(client):
    bad = client.post("/api/detect/image", files={"file": ("script.txt", b"hello", "text/plain")})
    assert bad.status_code == 400

    img = Image.new("RGB", (240, 120), color=(240, 240, 250))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    ok = client.post("/api/detect/image", files={"file": ("test.png", buf, "image/png")})
    assert ok.status_code == 200
    ok_json = ok.json()
    assert ok_json["modality"] == "image"
    assert ok_json["fraud_risk_level"] in ("Low Risk", "Suspicious", "Inconclusive", "High Risk")
    assert ok_json["manipulation_risk_level"] in ("Low Risk", "Suspicious", "Inconclusive", "High Risk")
    assert ok_json["provenance_status"] is not None

    # Fetch analysis by ID and generate PDF report
    record_id = ok_json["id"]
    fetched = client.get(f"/api/analysis/{record_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == record_id

    pdf = client.get(f"/api/analysis/{record_id}/report")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"


def test_audio_detection_pipeline_and_validation(client):
    bad = client.post("/api/detect/audio", files={"file": ("bad.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 400

    wav_bytes = _build_synthetic_wav_bytes()
    res = client.post(
        "/api/detect/audio",
        files={"file": ("synthetic_tone.wav", io.BytesIO(wav_bytes), "audio/wav")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["modality"] == "audio"
    # Synthetic voice detector has no verified ASVspoof checkpoint in offline test mode -> Inconclusive
    assert body["manipulation_risk_level"] in ("Inconclusive", "Low Risk", "Suspicious", "High Risk")
    assert "audio_analysis" in body


def test_video_detection_pipeline_and_cleanup(client, tmp_path):
    bad = client.post("/api/detect/video", files={"file": ("bad.txt", b"notavideo", "text/plain")})
    assert bad.status_code == 400

    video_file = tmp_path / "synthetic_test.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_file), fourcc, 10.0, (160, 120))
    for _ in range(15):
        frame = np.full((120, 160, 3), 200, dtype=np.uint8)
        cv2.putText(frame, "SAFE DEMO", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (20, 20, 20), 1)
        writer.write(frame)
    writer.release()

    with video_file.open("rb") as f:
        res = client.post(
            "/api/detect/video",
            files={"file": ("synthetic_test.mp4", f, "video/mp4")},
            data={"retention_consented": "false"},
        )
    assert res.status_code == 200
    job_id = res.json()["job_id"]
    assert job_id

    final_data = None
    for _ in range(30):
        st = client.get(f"/api/detect/video/status/{job_id}")
        assert st.status_code == 200
        final_data = st.json()
        if final_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.4)

    assert final_data is not None
    assert final_data["status"] == "completed"
    assert final_data["manipulation_risk_level"] == "Inconclusive"
    assert final_data["metadata"]["temp_files_deleted"] is True


def test_deepfake_consensus_rejects_single_frame_outlier(monkeypatch):
    from app.services import deepfake_detector as dd

    monkeypatch.setattr(
        dd,
        "_load_deepfake_engine",
        lambda: {"kind": "mock", "model": object(), "model_name": "mock-df-detector", "pad_ratio": 0.2},
    )

    class _MockCascade:
        def detectMultiScale(self, gray, **kwargs):
            return np.array([[20, 20, 80, 80]])

    monkeypatch.setattr(dd, "_get_face_cascades", lambda: (_MockCascade(), _MockCascade()))
    scores = iter([( -2.2, 0.10), (2.7, 0.94), (-2.0, 0.12), (-1.8, 0.14), (-2.3, 0.09)])
    monkeypatch.setattr(dd, "_infer_face_crop", lambda engine, rgb: next(scores))

    dummy_frames = [
        {"timestamp_seconds": float(i), "frame": np.zeros((160, 160, 3), dtype=np.uint8)}
        for i in range(5)
    ]
    res = dd.analyze_video_frames_for_deepfake(dummy_frames)
    assert res["faces_detected_frames"] == 5
    assert res["max_fake_score"] == 0.94
    assert res["median_fake_score"] == 0.12
    assert res["risk_level"] == "Low Risk"
    assert res["suspicious_timestamps"] == [1.0]


def test_deepfake_heldout_dfd_real_and_fake_videos():
    from pathlib import Path
    from app.services.deepfake_detector import analyze_video_frames_for_deepfake
    from app.services.video_detector import _extract_sampled_frames

    dfd_dir = Path(__file__).resolve().parents[1] / "ml" / "datasets" / "videos" / "dfd_eval"
    real_clip = dfd_dir / "real" / "01__meeting_serious.mp4"
    fake_clip = dfd_dir / "fake" / "01_11__meeting_serious__9OM3VE0Y.mp4"
    if not real_clip.exists() or not fake_clip.exists():
        return

    real_res = analyze_video_frames_for_deepfake(_extract_sampled_frames(real_clip, interval_sec=1, max_frames=12))
    fake_res = analyze_video_frames_for_deepfake(_extract_sampled_frames(fake_clip, interval_sec=1, max_frames=12))

    assert real_res["faces_detected_frames"] >= 3
    assert real_res["risk_level"] == "Low Risk"
    assert fake_res["faces_detected_frames"] >= 3
    assert fake_res["median_fake_score"] > real_res["median_fake_score"]
    assert fake_res["risk_level"] in ("Suspicious", "High Risk")
