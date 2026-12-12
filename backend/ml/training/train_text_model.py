"""
Train and evaluate SafeNet's TF-IDF + Logistic Regression Text Scam Classifier.
Uses UCI SMS Spam Collection (if available) combined with the Indian Digital Fraud dataset.
Shares preprocess_text() identically between training and runtime inference.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.nlp_detector import preprocess_text
from ml.datasets.acquire_datasets import download_uci_sms_spam, write_indian_fraud_dataset


def train_text_classifier():
    uci_path = download_uci_sms_spam()
    indian_path = write_indian_fraud_dataset()

    frames = []
    sources_used = []

    if uci_path and uci_path.exists():
        uci_df = pd.read_csv(uci_path, sep="\t", header=None, names=["raw_label", "text"], encoding="utf-8", on_bad_lines="skip")
        uci_df["label"] = (uci_df["raw_label"].str.lower() == "spam").astype(int)
        frames.append(uci_df[["text", "label"]])
        sources_used.append("UCI SMS Spam Collection (CC BY 4.0)")

    ind_df = pd.read_csv(indian_path)
    frames.append(ind_df[["text", "label"]])
    sources_used.append("SafeNet Indian Digital Fraud Dataset")

    df = pd.concat(frames, ignore_index=True)
    df["text"] = df["text"].astype(str)
    df["clean_text"] = df["text"].map(preprocess_text)
    df = df.dropna(subset=["clean_text", "label"]).drop_duplicates(subset=["clean_text"]).reset_index(drop=True)

    X_train_txt, X_test_txt, y_train, y_test = train_test_split(
        df["clean_text"].values,
        df["label"].astype(int).values,
        test_size=0.20,
        random_state=42,
        stratify=df["label"].astype(int).values,
    )

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=8000, sublinear_tf=True)
    X_train = vectorizer.fit_transform(X_train_txt)
    X_test = vectorizer.transform(X_test_txt)

    clf = LogisticRegression(max_iter=1000, class_weight="balanced", C=1.5, random_state=42)
    clf.fit(X_train, y_train)

    t0 = time.perf_counter()
    y_pred = clf.predict(X_test)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    avg_inf_ms = elapsed_ms / max(1, len(X_test_txt))

    cm = confusion_matrix(y_test, y_pred).tolist()
    metrics = {
        "model_name": "TFIDF_LogisticRegressionScamClassifier",
        "dataset_source": " + ".join(sources_used),
        "total_samples_after_dedup": int(len(df)),
        "train_samples": int(len(X_train_txt)),
        "test_samples": int(len(X_test_txt)),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "confusion_matrix": cm,
        "avg_inference_time_ms": round(avg_inf_ms, 4),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": "Vectorizer fit strictly on training split only (no test data leakage).",
    }

    model_out = BACKEND_DIR / "ml" / "saved_models" / "text_lr_model.joblib"
    vec_out = BACKEND_DIR / "ml" / "saved_models" / "text_tfidf.joblib"
    eval_out = BACKEND_DIR / "ml" / "evaluation" / "text_model_eval.json"

    model_out.parent.mkdir(parents=True, exist_ok=True)
    eval_out.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(clf, model_out)
    joblib.dump(vectorizer, vec_out)
    eval_out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    train_text_classifier()
