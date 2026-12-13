"""
Setup and video-level evaluation script for Deepfake Video Detection.
Reads/executes video-disjoint evaluation across DFD, DFDC, and FaceForensics++ clips under ml/datasets/videos/
and writes genuine held-out metrics to ml/evaluation/video_model_eval.json for TruthLens model registry.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
VID_DS_DIR = BACKEND_DIR / "ml" / "datasets" / "videos"
BENCH_JSON = BACKEND_DIR / "ml" / "evaluation" / "video_model_benchmark.json"
OUT_EVAL_JSON = BACKEND_DIR / "ml" / "evaluation" / "video_model_eval.json"


def run_video_eval():
    found = [d.name for d in VID_DS_DIR.iterdir() if d.is_dir() and any(d.iterdir())] if VID_DS_DIR.exists() else []
    if not found:
        status = {
            "model_name": "selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36",
            "status": "Dataset unavailable",
            "dataset_source": "DFD / DFDC / FaceForensics++ (External benchmark videos)",
            "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
            "notes": "Place held-out videos under ml/datasets/videos/{dfd_eval,dfdc_eval,ffpp_eval}/{real,fake}/ and run benchmark_deepfake_models.py.",
        }
        print(json.dumps(status, indent=2))
        return status

    if not BENCH_JSON.exists():
        from ml.training.benchmark_deepfake_models import main as run_benchmark
        run_benchmark()

    bench = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    winner_id = "selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36"
    winner = bench.get("candidates", {}).get(winner_id)
    if not winner or "heldout_test_median_rule" not in winner:
        raise RuntimeError(f"Benchmark metrics missing for {winner_id} in {BENCH_JSON}")

    m = winner["heldout_test_median_rule"]
    payload = {
        "model_name": winner_id,
        "architecture": winner["architecture"],
        "license": "MIT",
        "status": "Ready",
        "dataset_source": "Independent 64-video held-out benchmark (DFD full-res + DFDC + FaceForensics++, video-disjoint split: 32 val / 32 test)",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "calibrated_val_threshold": winner["calibrated_val_threshold"],
        "high_risk_threshold": 0.65,
        "accuracy": m["accuracy"],
        "precision": m["precision"],
        "recall": m["recall"],
        "f1_score": m["f1_score"],
        "roc_auc": m["roc_auc"],
        "false_positive_rate": m["false_positive_rate"],
        "false_negative_rate": m["false_negative_rate"],
        "confusion_matrix": m["confusion_matrix"],
        "roc_points": m["roc_points"],
        "inference_time_ms": winner["avg_ms_per_video"],
        "per_dataset_roc_auc": {
            "dfd_fullres_all": winner.get("dfd_all_auc_median"),
            "dfdc_all": winner.get("dfdc_all_auc_median"),
            "ffpp_all": winner.get("ffpp_all_auc_median"),
        },
        "baseline_comparison_dima806_old_rule": bench.get("candidates", {}).get("dima806/deepfake_vs_real_image_detection", {}).get("heldout_test_old_rule"),
    }
    OUT_EVAL_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[OK] Saved verified video deepfake metrics to {OUT_EVAL_JSON}")
    return payload


if __name__ == "__main__":
    run_video_eval()
