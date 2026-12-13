"""
Train and compare TruthLens Phishing URL Classifiers:
- Logistic Regression
- Random Forest
- XGBoost (when installed)
Uses identical 18 structural URL features extracted by app.services.url_detector.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.url_detector import URL_FEATURE_NAMES, extract_url_features, features_to_vector
from ml.datasets.prepare_datasets import prepare_all


def _eval_binary(y_test, y_pred, y_prob, inf_ms: float) -> dict:
    cm = confusion_matrix(y_test, y_pred).tolist()
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "false_positive_rate": round(float(fp / max(1, fp + tn)), 4),
        "false_negative_rate": round(float(fn / max(1, fn + tp)), 4),
        "confusion_matrix": cm,
        "avg_inference_time_ms": round(inf_ms, 4),
    }


def train_url_classifier():
    dataset_path = BACKEND_DIR / "ml" / "datasets" / "urls" / "url_phishing_benchmark.csv"
    if not dataset_path.exists():
        prepare_all()

    df = pd.read_csv(dataset_path)
    df = df.dropna(subset=["url", "label"]).drop_duplicates(subset=["url"]).reset_index(drop=True)

    X = np.vstack([features_to_vector(extract_url_features(str(u)))[0] for u in df["url"]])
    y = df["label"].astype(int).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    candidates = {
        "LogisticRegression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)),
        "RandomForestPhishingClassifier": RandomForestClassifier(n_estimators=150, max_depth=10, random_state=42, class_weight="balanced"),
        "GradientBoostingPhishingClassifier": GradientBoostingClassifier(n_estimators=120, max_depth=4, random_state=42),
    }
    try:
        from xgboost import XGBClassifier
        candidates["XGBoostPhishingClassifier"] = XGBClassifier(
            n_estimators=120, max_depth=5, learning_rate=0.1, random_state=42, eval_metric="logloss"
        )
    except Exception:
        pass

    comparison = {}
    best_name = None
    best_model = None
    best_f1 = -1.0

    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        t0 = time.perf_counter()
        y_pred = clf.predict(X_test)
        inf_ms = ((time.perf_counter() - t0) * 1000.0) / max(1, len(X_test))
        y_prob = clf.predict_proba(X_test)[:, 1]
        metrics = _eval_binary(y_test, y_pred, y_prob, inf_ms)
        comparison[name] = metrics
        # Prefer tree model on ties for SHAP TreeExplainer compatibility
        if metrics["f1_score"] > best_f1 or (metrics["f1_score"] == best_f1 and "Forest" in name):
            best_f1 = metrics["f1_score"]
            best_name = name
            best_model = clf

    best_metrics = comparison[best_name]
    report = {
        "model_name": best_name,
        "best_model_name": best_name,
        "dataset_source": "TruthLens Safe URL Benchmark (url_phishing_benchmark.csv)",
        "total_samples_after_dedup": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "features": URL_FEATURE_NAMES,
        **best_metrics,
        "model_comparison": comparison,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": "Evaluated on stratified held-out split using 18 reproducible lexical features; integrate PhishTank CSV for broader coverage.",
    }

    rf_model = candidates["RandomForestPhishingClassifier"]
    joblib.dump(rf_model, BACKEND_DIR / "ml" / "saved_models" / "url_rf_model.joblib")
    joblib.dump({"model": best_model, "model_name": best_name}, BACKEND_DIR / "ml" / "saved_models" / "url_best_model.joblib")
    (BACKEND_DIR / "ml" / "evaluation" / "url_model_eval.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_url_classifier()
