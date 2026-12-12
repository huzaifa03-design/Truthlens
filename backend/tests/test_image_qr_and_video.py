import io
import time
import cv2
import numpy as np
from PIL import Image


def test_qr_upi_and_url_detection(client):
    upi_res = client.post(
        "/api/detect/qr",
        json={"payload": "upi://pay?pa=refunddesk@okicici&pn=Cashback%20Claim&am=4999&tn=Receive%20Refund"},
    )
    assert upi_res.status_code == 200
    data = upi_res.json()
    assert data["risk_level"] == "High Risk"
    assert data["metadata"]["upi_details"]["payee_upi_id"] == "refunddesk@okicici"
    assert data["metadata"]["upi_details"]["amount"] == "4999"

    text_qr = client.post("/api/detect/qr", json={"payload": "Table 12 Menu"})
    assert text_qr.status_code == 200
    assert text_qr.json()["risk_level"] == "Low Risk"


def test_qr_image_upload_validation(client):
    # Blank PNG without QR -> 422
    img = Image.new("RGB", (120, 120), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    res = client.post("/api/detect/qr/image", files={"file": ("blank.png", buf, "image/png")})
    assert res.status_code == 422

    # Invalid extension -> 400
    bad = client.post("/api/detect/qr/image", files={"file": ("malware.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 400


def test_image_detection_and_validation(client):
    # Reject invalid image file type
    bad = client.post("/api/detect/image", files={"file": ("script.txt", b"hello", "text/plain")})
    assert bad.status_code == 400

    # Valid PNG image passes safely through OpenCV + ELA pipeline
    img = Image.new("RGB", (240, 120), color=(240, 240, 250))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    ok = client.post("/api/detect/image", files={"file": ("test.png", buf, "image/png")})
    assert ok.status_code == 200
    assert ok.json()["modality"] == "image"
    assert ok.json()["risk_level"] in ("Low Risk", "Suspicious", "Inconclusive", "High Risk")


def test_video_detection_pipeline_and_cleanup(client, tmp_path):
    # Reject invalid video extension
    bad = client.post("/api/detect/video", files={"file": ("bad.txt", b"notavideo", "text/plain")})
    assert bad.status_code == 400

    # Create a tiny synthetic 1.5s MP4 video using OpenCV
    video_file = tmp_path / "synthetic_test.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_file), fourcc, 10.0, (160, 120))
    for i in range(15):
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

    # Poll status until background task finishes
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
    # No face in synthetic blank frames -> deepfake must return Inconclusive (never fake scores!)
    assert final_data["media_manipulation_status"] == "Inconclusive"
    assert final_data["metadata"]["temp_files_deleted"] is True
