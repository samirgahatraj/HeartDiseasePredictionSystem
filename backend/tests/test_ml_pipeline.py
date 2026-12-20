"""Tests for ML dataset cleaning, leakage-free Pipeline, and calibrated predictions."""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ARTIFACTS_DIR = ROOT_DIR / "ml_model" / "artifacts"


def test_dataset_cleaning_removes_duplicate_and_marks_missing_codes():
    from ml_model.train import load_and_clean_dataset

    X, y, audit = load_and_clean_dataset()
    assert audit["raw_rows"] == 303
    assert audit["duplicate_rows_removed"] == 1
    assert audit["cleaned_rows"] == 302
    assert len(X) == 302
    assert len(y) == 302
    # Missing-value codes converted to NaN
    assert int(X["ca"].isna().sum()) == 4
    assert int(X["thal"].isna().sum()) == 2
    assert 4 not in set(X["ca"].dropna().unique())
    assert 0 not in set(X["thal"].dropna().unique())


def test_saved_pipelines_predict_calibrated_probabilities():
    knn_pipe = joblib.load(ARTIFACTS_DIR / "knn_pipeline.joblib")
    svm_pipe = joblib.load(ARTIFACTS_DIR / "svm_pipeline.joblib")

    sample = pd.DataFrame([
        {
            "age": 67, "sex": 1, "cp": 0, "trestbps": 160, "chol": 286,
            "fbs": 0, "restecg": 0, "thalach": 108, "exang": 1,
            "oldpeak": 2.5, "slope": 1, "ca": 2, "thal": 3,
        },
        {
            "age": 35, "sex": 0, "cp": 2, "trestbps": 110, "chol": 170,
            "fbs": 0, "restecg": 0, "thalach": 175, "exang": 0,
            "oldpeak": 0.0, "slope": 2, "ca": 0, "thal": 2,
        },
    ])

    for pipe in (knn_pipe, svm_pipe):
        probs = pipe.predict_proba(sample)
        assert probs.shape == (2, 2)
        assert np.allclose(probs.sum(axis=1), 1.0)
        # Verify genuine continuous probabilities (not hard-coded clamped strings)
        assert np.all((probs > 0.0) & (probs < 1.0))


def test_evaluation_metrics_report_cv_mean_std_and_confusion_matrices():
    metrics_path = ARTIFACTS_DIR / "evaluation_metrics.json"
    assert metrics_path.exists()
    data = json.loads(metrics_path.read_text(encoding="utf-8"))

    for model_key in ("knn", "svm", "logistic_regression", "consensus"):
        m = data["cv_summary"][model_key]
        for metric_key in ("accuracy", "precision", "recall_sensitivity", "specificity", "f1", "roc_auc"):
            assert "mean" in m[metric_key]
            assert "std" in m[metric_key]
            assert 0.0 < m[metric_key]["mean"] < 1.0
        cm = data["confusion_matrices"][model_key]
        assert cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"] == 302
