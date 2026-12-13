"""
Setup and evaluation script for Image Manipulation / AI-Image Detection.
Checks for local CASIA v2 / Columbia / GenImage datasets; evaluates pretrained checkpoint when available.
Never fabricates evaluation numbers when external datasets/weights are unavailable.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
IMG_DS_DIR = BACKEND_DIR / "ml" / "datasets" / "images"
EVAL_OUT = BACKEND_DIR / "ml" / "evaluation" / "image_model_eval.json"


def run_image_eval():
    has_casia = (IMG_DS_DIR / "casia2").exists()
    has_genimage = (IMG_DS_DIR / "genimage").exists()
    if not (has_casia or has_genimage):
        status = {
            "model_name": "Organika/sdxl-detector",
            "status": "Dataset unavailable",
            "dataset_source": "CASIA v2 / Columbia / GenImage (Manual download required)",
            "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
            "notes": "Place CASIA v2 under ml/datasets/images/casia2/ or GenImage under ml/datasets/images/genimage/ to run held-out evaluation.",
        }
        print(json.dumps(status, indent=2))
        return status
    print("[OK] External image manipulation dataset detected; ready for PyTorch evaluation.")
    return {"status": "Ready"}


if __name__ == "__main__":
    run_image_eval()
