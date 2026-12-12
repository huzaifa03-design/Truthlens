"""
Train and evaluate SafeNet's Random Forest Phishing URL Classifier.
Uses the exact same extract_url_features() and features_to_vector() functions used at runtime inference.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.url_detector import URL_FEATURE_NAMES, extract_url_features, features_to_vector
from ml.datasets.acquire_datasets import write_url_benchmark_dataset


def train_url_classifier():
    dataset_path = BACKEND_DIR / "ml" / "datasets" / "url_phishing_benchmark.csv"
    if not dataset_path.exists():
        write_url_benchmark_dataset()

    df = pd.read_csv(dataset_path)
    df = df.dropna(subset=["url", "label"]).drop_duplicates(subset=["url"]).reset_index(drop=True)

    X_list = []
    for u in df["url"]:
        feat = extract_url_features(str(u))
        X_list.append(features_to_vector(feat)[0])
    X = np.vstack(X_list)
    y = df["label"].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=10,
        random_state=42,
        class_weight="balanced",
    )
    clf.fit(X_train, y_train)

    t0 = time.perf_counter()
    y_pred = clf.predict(X_test)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    avg_inf_ms = elapsed_ms / max(1, len(X_test))

    cm = confusion_matrix(y_test, y_pred).tolist()
    metrics = {
        "model_name": "RandomForestPhishingClassifier",
        "dataset_source": "SafeNet Safe URL Benchmark (url_phishing_benchmark.csv)",
        "total_samples_after_dedup": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "features": URL_FEATURE_NAMES,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "confusion_matrix": cm,
        "avg_inference_time_ms": round(avg_inf_ms, 4),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": "Evaluated on stratified held-out split; combine with UCI Phishing Websites or PhishTank feed (per terms) for broader production generalization.",
    }

    model_out = BACKEND_DIR / "ml" / "saved_models" / "url_rf_model.joblib"
    eval_out = BACKEND_DIR / "ml" / "evaluation" / "url_model_eval.json"
    model_out.parent.mkdir(parents=True, exist_ok=True)
    eval_out.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(clf, model_out)
    eval_out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    train_url_classifier()
