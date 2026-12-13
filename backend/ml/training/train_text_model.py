"""
Train and compare TruthLens Text Fraud / Spam Classifiers:
- Logistic Regression
- Multinomial Naive Bayes (baseline)
Evaluated on UCI SMS Spam Collection + labelled Indian Digital Fraud synthetic samples.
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
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.nlp_detector import preprocess_text
from ml.datasets.prepare_datasets import prepare_all


def _eval_binary(y_test, y_pred, y_prob, inf_ms: float) -> dict:
    cm = confusion_matrix(y_test, y_pred).tolist()
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    fpr = fp / max(1, fp + tn)
    fnr = fn / max(1, fn + tp)
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "false_positive_rate": round(float(fpr), 4),
        "false_negative_rate": round(float(fnr), 4),
        "confusion_matrix": cm,
        "avg_inference_time_ms": round(inf_ms, 4),
    }


def train_text_classifier():
    uci_path = BACKEND_DIR / "ml" / "datasets" / "text" / "SMSSpamCollection"
    ind_path = BACKEND_DIR / "ml" / "datasets" / "text" / "indian_digital_fraud_dataset.csv"
    if not ind_path.exists():
        prepare_all()

    frames = []
    sources_used = []
    if uci_path.exists():
        uci_df = pd.read_csv(uci_path, sep="\t", header=None, names=["raw_label", "text"], encoding="utf-8", on_bad_lines="skip")
        uci_df["label"] = (uci_df["raw_label"].str.lower() == "spam").astype(int)
        frames.append(uci_df[["text", "label"]])
        sources_used.append("UCI SMS Spam Collection (CC BY 4.0)")

    ind_df = pd.read_csv(ind_path)
    frames.append(ind_df[["text", "label"]])
    sources_used.append("TruthLens Indian Digital Fraud Dataset (Synthetic)")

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

    candidates = {
        "TFIDF_LogisticRegression": LogisticRegression(max_iter=1000, class_weight="balanced", C=1.5, random_state=42),
        "TFIDF_MultinomialNB": MultinomialNB(alpha=0.5),
    }

    comparison = {}
    best_name = None
    best_model = None
    best_f1 = -1.0

    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        t0 = time.perf_counter()
        y_pred = clf.predict(X_test)
        inf_ms = ((time.perf_counter() - t0) * 1000.0) / max(1, len(X_test_txt))
        y_prob = clf.predict_proba(X_test)[:, 1]
        metrics = _eval_binary(y_test, y_pred, y_prob, inf_ms)
        comparison[name] = metrics
        if metrics["f1_score"] > best_f1:
            best_f1 = metrics["f1_score"]
            best_name = name
            best_model = clf

    best_metrics = comparison[best_name]
    report = {
        "model_name": f"{best_name}ScamClassifier",
        "best_model_name": f"{best_name}ScamClassifier",
        "dataset_source": " + ".join(sources_used),
        "total_samples_after_dedup": int(len(df)),
        "train_samples": int(len(X_train_txt)),
        "test_samples": int(len(X_test_txt)),
        **best_metrics,
        "model_comparison": comparison,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": "Vectorizer fit strictly on training split only. Synthetic Indian fraud examples are explicitly labelled as synthetic.",
    }

    model_out = BACKEND_DIR / "ml" / "saved_models" / "text_lr_model.joblib"
    vec_out = BACKEND_DIR / "ml" / "saved_models" / "text_tfidf.joblib"
    eval_out = BACKEND_DIR / "ml" / "evaluation" / "text_model_eval.json"

    joblib.dump(best_model, model_out)
    joblib.dump(vectorizer, vec_out)
    eval_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_text_classifier()
