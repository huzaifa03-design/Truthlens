"""
Setup and evaluation script for Audio Anti-Spoofing (AASIST / RawNet2 on ASVspoof / FakeAVCeleb).
"""
import json
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
AUD_DS_DIR = BACKEND_DIR / "ml" / "datasets" / "audio"
CKPT_DIR = BACKEND_DIR / "ml" / "checkpoints"


def run_audio_eval():
    has_asv = (AUD_DS_DIR / "asvspoof").exists() and any((AUD_DS_DIR / "asvspoof").iterdir())
    has_ckpt = (CKPT_DIR / "aasist_asvspoof.pth").exists() or (CKPT_DIR / "rawnet2_asvspoof.pth").exists()
    status = {
        "model_name": "AASIST / RawNet2",
        "dataset_available": has_asv,
        "checkpoint_available": has_ckpt,
        "status": "Ready" if (has_asv and has_ckpt) else ("Checkpoint missing" if not has_ckpt else "Dataset unavailable"),
        "dataset_source": "ASVspoof 2019/2021 LA / FakeAVCeleb",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": "Place TorchScript checkpoint at ml/checkpoints/aasist_asvspoof.pth and ASVspoof LA eval split under ml/datasets/audio/asvspoof/ to compute EER and F1.",
    }
    print(json.dumps(status, indent=2))
    return status


if __name__ == "__main__":
    run_audio_eval()
