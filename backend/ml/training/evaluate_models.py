"""Unified TruthLens model evaluation & registry audit script."""
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from ml.inference.model_registry import get_model_registry_status
from ml.training.train_audio_model import run_audio_eval
from ml.training.train_image_model import run_image_eval
from ml.training.train_video_model import run_video_eval


def main():
    run_image_eval()
    run_video_eval()
    run_audio_eval()
    reg = get_model_registry_status()
    summary_path = BACKEND_DIR / "ml" / "evaluation" / "registry_summary.json"
    summary_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    print(f"[OK] Saved registry summary to {summary_path}")


if __name__ == "__main__":
    main()
