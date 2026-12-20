"""Heart Disease Prediction ML Training & Nested 10-Fold Evaluation Pipeline.

Dataset coding (`ml_model/dataset/heart.csv`):
- target = 0 : Heart Disease (positive screening class)
- target = 1 : No Heart Disease (negative screening class)
- ca = 4 and thal = 0 are missing-value encodings and are converted to NaN
  prior to fold-isolated imputation inside the scikit-learn Pipeline.
"""

import json
import os
from pathlib import Path
import warnings

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC

warnings.filterwarnings("ignore", category=FutureWarning)

ML_DIR = Path(__file__).resolve().parent
DATASET_PATH = ML_DIR / "dataset" / "heart.csv"
ARTIFACTS_DIR = ML_DIR / "artifacts"
REPORTS_DIR = ML_DIR / "reports"

NUMERIC_FEATURES = ["age", "trestbps", "chol", "thalach", "oldpeak"]
BINARY_FEATURES = ["sex", "fbs", "exang"]
CATEGORICAL_FEATURES = ["cp", "restecg", "slope", "ca", "thal"]
ALL_FEATURES = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES

RANDOM_STATE = 42


def load_and_clean_dataset(csv_path: Path = DATASET_PATH) -> tuple[pd.DataFrame, pd.Series, dict]:
    """Load heart.csv, remove exact duplicates, and convert missing-value codes to NaN."""
    raw_df = pd.read_csv(csv_path)
    raw_rows = int(len(raw_df))
    duplicate_count = int(raw_df.duplicated().sum())

    df = raw_df.drop_duplicates().reset_index(drop=True)
    cleaned_rows = int(len(df))

    ca_missing_count = int((df["ca"] == 4).sum())
    thal_missing_count = int((df["thal"] == 0).sum())

    df["ca"] = df["ca"].replace(4, np.nan)
    df["thal"] = df["thal"].replace(0, np.nan)

    X = df[ALL_FEATURES].copy()
    y = df["target"].astype(int).copy()

    audit = {
        "raw_rows": raw_rows,
        "duplicate_rows_removed": duplicate_count,
        "cleaned_rows": cleaned_rows,
        "ca_missing_code_4_converted_to_nan": ca_missing_count,
        "thal_missing_code_0_converted_to_nan": thal_missing_count,
        "target_distribution": {
            "heart_disease_0": int((y == 0).sum()),
            "no_heart_disease_1": int((y == 1).sum()),
        },
    }
    return X, y, audit


def build_preprocessor() -> ColumnTransformer:
    """Build leakage-free ColumnTransformer with fold-level imputation, scaling, and OHE."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    binary_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("bin", binary_transformer, BINARY_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


def disease_probability(estimator, X_data: pd.DataFrame) -> np.ndarray:
    """Return calibrated probability for Heart Disease class (target == 0)."""
    probs = estimator.predict_proba(X_data)
    classes = list(estimator.classes_)
    disease_idx = classes.index(0)
    return probs[:, disease_idx]


def compute_binary_metrics(y_true_raw: np.ndarray, y_pred_raw: np.ndarray, p_disease: np.ndarray) -> dict:
    """Compute clinical metrics treating target == 0 as positive (Heart Disease)."""
    y_true = (y_true_raw == 0).astype(int)
    y_pred = (y_pred_raw == 0).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall_sensitivity": float(recall_score(y_true, y_pred, zero_division=0)),
        "specificity": specificity,
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, p_disease)),
        "brier": float(brier_score_loss(y_true, p_disease)),
    }


def summarize_fold_metrics(fold_list: list[dict]) -> dict:
    """Compute mean and standard deviation across CV folds."""
    keys = list(fold_list[0].keys())
    summary = {}
    for k in keys:
        vals = [f[k] for f in fold_list]
        summary[k] = {
            "mean": round(float(np.mean(vals)), 4),
            "std": round(float(np.std(vals, ddof=1)), 4),
        }
    return summary


def run_nested_cv_evaluation(X: pd.DataFrame, y: pd.Series) -> dict:
    """Run Stratified 10-Fold nested CV with inner 5-fold GridSearchCV (zero leakage)."""
    outer_cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=RANDOM_STATE)
    inner_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    # Note: scoring uses roc_auc on binary y_disease via custom make_scorer or y mapping;
    # roc_auc_score in GridSearchCV works consistently regardless of class sign when
    # pos_label is 0, or we use `y_disease = (y == 0).astype(int)`? Wait: to keep the
    # saved models predicting original labels (0 = Heart Disease, 1 = No Heart Disease),
    # GridSearchCV('roc_auc') on binary y automatically treats the larger label (1) as pos,
    # which produces the exact symmetric ROC-AUC (AUC(0 vs 1) == AUC(1 vs 0))!
    knn_base = Pipeline([("prep", build_preprocessor()), ("clf", KNeighborsClassifier())])
    knn_grid = {
        "clf__n_neighbors": [5, 7, 9, 11, 15],
        "clf__weights": ["uniform", "distance"],
        "clf__metric": ["euclidean", "manhattan"],
    }

    svm_base = Pipeline([("prep", build_preprocessor()), ("clf", SVC(probability=True, random_state=RANDOM_STATE))])
    svm_grid = {
        "clf__C": [0.1, 0.5, 1.0, 5.0, 10.0],
        "clf__kernel": ["linear", "rbf"],
        "clf__gamma": ["scale", "auto"],
    }

    lr_base = Pipeline(
        [("prep", build_preprocessor()), ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE))]
    )
    lr_grid = {"clf__C": [0.05, 0.1, 0.5, 1.0, 5.0, 10.0]}

    fold_metrics = {"knn": [], "svm": [], "logistic_regression": [], "consensus": []}
    oof_y_true = np.zeros(len(y), dtype=int)
    oof_preds = {"knn": np.zeros(len(y), dtype=int), "svm": np.zeros(len(y), dtype=int),
                 "logistic_regression": np.zeros(len(y), dtype=int), "consensus": np.zeros(len(y), dtype=int)}
    oof_probs = {"knn": np.zeros(len(y), dtype=float), "svm": np.zeros(len(y), dtype=float),
                 "logistic_regression": np.zeros(len(y), dtype=float), "consensus": np.zeros(len(y), dtype=float)}

    for fold_idx, (train_idx, test_idx) in enumerate(outer_cv.split(X, y), start=1):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

        # Inner tuning for KNN + probability calibration
        gs_knn = GridSearchCV(knn_base, knn_grid, cv=inner_cv, scoring="roc_auc", n_jobs=-1)
        gs_knn.fit(X_train, y_train)
        cal_knn = CalibratedClassifierCV(gs_knn.best_estimator_, cv=5, method="sigmoid")
        cal_knn.fit(X_train, y_train)

        # Inner tuning for SVM + probability calibration
        gs_svm = GridSearchCV(svm_base, svm_grid, cv=inner_cv, scoring="roc_auc", n_jobs=-1)
        gs_svm.fit(X_train, y_train)
        cal_svm = CalibratedClassifierCV(gs_svm.best_estimator_, cv=5, method="sigmoid")
        cal_svm.fit(X_train, y_train)

        # Inner tuning for Logistic Regression baseline
        gs_lr = GridSearchCV(lr_base, lr_grid, cv=inner_cv, scoring="roc_auc", n_jobs=-1)
        gs_lr.fit(X_train, y_train)
        cal_lr = CalibratedClassifierCV(gs_lr.best_estimator_, cv=5, method="sigmoid")
        cal_lr.fit(X_train, y_train)

        p_knn = disease_probability(cal_knn, X_test)
        p_svm = disease_probability(cal_svm, X_test)
        p_lr = disease_probability(cal_lr, X_test)

        pred_knn = cal_knn.predict(X_test)
        pred_svm = cal_svm.predict(X_test)
        pred_lr = cal_lr.predict(X_test)

        # Safety-first clinical consensus rule: flag disease (0) if EITHER model predicts disease (0)
        pred_cons = np.where((pred_knn == 0) | (pred_svm == 0), 0, 1)
        p_cons = 0.5 * (p_knn + p_svm)

        y_test_arr = y_test.to_numpy()
        oof_y_true[test_idx] = y_test_arr
        oof_preds["knn"][test_idx] = pred_knn
        oof_preds["svm"][test_idx] = pred_svm
        oof_preds["logistic_regression"][test_idx] = pred_lr
        oof_preds["consensus"][test_idx] = pred_cons

        oof_probs["knn"][test_idx] = p_knn
        oof_probs["svm"][test_idx] = p_svm
        oof_probs["logistic_regression"][test_idx] = p_lr
        oof_probs["consensus"][test_idx] = p_cons

        fold_metrics["knn"].append(compute_binary_metrics(y_test_arr, pred_knn, p_knn))
        fold_metrics["svm"].append(compute_binary_metrics(y_test_arr, pred_svm, p_svm))
        fold_metrics["logistic_regression"].append(compute_binary_metrics(y_test_arr, pred_lr, p_lr))
        fold_metrics["consensus"].append(compute_binary_metrics(y_test_arr, pred_cons, p_cons))

        print(
            f"Fold {fold_idx:02d}/10 | "
            f"KNN Acc={fold_metrics['knn'][-1]['accuracy']:.3f} AUC={fold_metrics['knn'][-1]['roc_auc']:.3f} | "
            f"SVM Acc={fold_metrics['svm'][-1]['accuracy']:.3f} AUC={fold_metrics['svm'][-1]['roc_auc']:.3f} | "
            f"LR AUC={fold_metrics['logistic_regression'][-1]['roc_auc']:.3f}"
        )

    summary = {model: summarize_fold_metrics(folds) for model, folds in fold_metrics.items()}

    # Out-of-fold confusion matrices (positive = Heart Disease (1 after inversion), negative = Healthy (0))
    y_true_dis = (oof_y_true == 0).astype(int)
    conf_matrices = {}
    for model, preds in oof_preds.items():
        y_pred_dis = (preds == 0).astype(int)
        cm = confusion_matrix(y_true_dis, y_pred_dis, labels=[0, 1])
        # labels=[0, 1] -> [[TN, FP], [FN, TP]]
        conf_matrices[model] = {
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        }

    return {
        "cv_summary": summary,
        "confusion_matrices": conf_matrices,
        "oof_y_disease": y_true_dis,
        "oof_probs": oof_probs,
    }


def generate_charts(eval_results: dict) -> None:
    """Generate real evaluation comparison charts under ml_model/reports/."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = eval_results["cv_summary"]
    conf_matrices = eval_results["confusion_matrices"]
    y_true_dis = eval_results["oof_y_disease"]
    oof_probs = eval_results["oof_probs"]

    # 1. CV Metrics Bar Chart (Mean +/- Std)
    models = ["knn", "svm", "logistic_regression", "consensus"]
    labels = ["KNN (Calibrated)", "SVM (Calibrated)", "Logistic Regression", "Dual Consensus"]
    metrics = ["accuracy", "recall_sensitivity", "specificity", "f1", "roc_auc"]
    metric_names = ["Accuracy", "Recall (Disease)", "Specificity", "F1-Score", "ROC-AUC"]

    x = np.arange(len(metric_names))
    width = 0.2
    fig, ax = plt.subplots(figsize=(11, 5.5))
    colors = ["#2563eb", "#0d9488", "#64748b", "#dc2626"]

    for i, (m, lbl) in enumerate(zip(models, labels)):
        means = [summary[m][k]["mean"] for k in metrics]
        stds = [summary[m][k]["std"] for k in metrics]
        ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=lbl, color=colors[i], alpha=0.9)

    ax.set_ylabel("Score (0.0 – 1.0)")
    ax.set_title("Stratified 10-Fold Nested CV Performance (Mean ± SD)")
    ax.set_xticks(x)
    ax.set_xticklabels(metric_names)
    ax.set_ylim(0, 1.08)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "model_cv_comparison.png", dpi=150)
    plt.close(fig)

    # 2. Out-of-Fold ROC Curves
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for m, lbl, col in zip(models, labels, colors):
        fpr, tpr, _ = roc_curve(y_true_dis, oof_probs[m])
        auc_val = roc_auc_score(y_true_dis, oof_probs[m])
        ax.plot(fpr, tpr, lw=2, color=col, label=f"{lbl} (OOF AUC = {auc_val:.3f})")

    ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6, label="Random Baseline")
    ax.set_xlabel("False Positive Rate (1 - Specificity)")
    ax.set_ylabel("True Positive Rate (Sensitivity / Recall)")
    ax.set_title("Out-of-Fold ROC Curve Comparison (10-Fold Nested CV)")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "roc_curves_comparison.png", dpi=150)
    plt.close(fig)

    # 3. Confusion Matrices (KNN, SVM, Dual Consensus)
    cm_models = [("knn", "KNN (Calibrated)"), ("svm", "SVM (Calibrated)"), ("consensus", "Dual-Model Consensus")]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    for ax, (m, title) in zip(axes, cm_models):
        c = conf_matrices[m]
        mat = np.array([[c["tn"], c["fp"]], [c["fn"], c["tp"]]])
        im = ax.imshow(mat, cmap="Blues")
        ax.set_title(title)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred Low Risk", "Pred High Risk"])
        ax.set_yticklabels(["Actual Healthy", "Actual Disease"])
        for r in range(2):
            for col_i in range(2):
                val = mat[r, col_i]
                ax.text(
                    col_i,
                    r,
                    str(val),
                    ha="center",
                    va="center",
                    color="white" if val > mat.max() * 0.55 else "black",
                    fontsize=13,
                    fontweight="bold",
                )
    fig.suptitle("Out-of-Fold Confusion Matrices (n = 302 cleaned records)", y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "confusion_matrices.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 4. Probability Calibration Curves
    fig, ax = plt.subplots(figsize=(7, 5.5))
    for m, lbl, col in [("knn", "KNN (Calibrated)", "#2563eb"), ("svm", "SVM (Calibrated)", "#0d9488")]:
        prob_true, prob_pred = calibration_curve(y_true_dis, oof_probs[m], n_bins=8, strategy="quantile")
        brier = brier_score_loss(y_true_dis, oof_probs[m])
        ax.plot(prob_pred, prob_true, "s-", color=col, label=f"{lbl} (Brier = {brier:.3f})")
    ax.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")
    ax.set_xlabel("Mean Predicted Disease Probability")
    ax.set_ylabel("Observed Disease Fraction")
    ax.set_title("Reliability Diagram (Calibrated Probabilities)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "calibration_curves.png", dpi=150)
    plt.close(fig)


def fit_and_save_production_pipelines(X: pd.DataFrame, y: pd.Series) -> dict:
    """Tune via 10-fold CV on cleaned data, calibrate probabilities, and save pipelines."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=RANDOM_STATE)

    knn_base = Pipeline([("prep", build_preprocessor()), ("clf", KNeighborsClassifier())])
    knn_grid = {
        "clf__n_neighbors": [5, 7, 9, 11, 15],
        "clf__weights": ["uniform", "distance"],
        "clf__metric": ["euclidean", "manhattan"],
    }
    gs_knn = GridSearchCV(knn_base, knn_grid, cv=cv, scoring="roc_auc", n_jobs=-1)
    gs_knn.fit(X, y)
    knn_calibrated = CalibratedClassifierCV(gs_knn.best_estimator_, cv=5, method="sigmoid")
    knn_calibrated.fit(X, y)

    svm_base = Pipeline([("prep", build_preprocessor()), ("clf", SVC(probability=True, random_state=RANDOM_STATE))])
    svm_grid = {
        "clf__C": [0.1, 0.5, 1.0, 5.0, 10.0],
        "clf__kernel": ["linear", "rbf"],
        "clf__gamma": ["scale", "auto"],
    }
    gs_svm = GridSearchCV(svm_base, svm_grid, cv=cv, scoring="roc_auc", n_jobs=-1)
    gs_svm.fit(X, y)
    svm_calibrated = CalibratedClassifierCV(gs_svm.best_estimator_, cv=5, method="sigmoid")
    svm_calibrated.fit(X, y)

    joblib.dump(knn_calibrated, ARTIFACTS_DIR / "knn_pipeline.joblib")
    joblib.dump(svm_calibrated, ARTIFACTS_DIR / "svm_pipeline.joblib")

    return {
        "knn_best_params": gs_knn.best_params_,
        "knn_inner_cv_roc_auc": round(float(gs_knn.best_score_), 4),
        "svm_best_params": gs_svm.best_params_,
        "svm_inner_cv_roc_auc": round(float(gs_svm.best_score_), 4),
    }


def main() -> None:
    X, y, audit = load_and_clean_dataset()
    print("=== DATASET AUDIT ===")
    print(json.dumps(audit, indent=2))

    print("\n=== NESTED 10-FOLD CROSS-VALIDATION ===")
    eval_results = run_nested_cv_evaluation(X, y)

    print("\n=== GENERATING CHARTS ===")
    generate_charts(eval_results)

    print("\n=== TRAINING & SAVING PRODUCTION PIPELINES ===")
    prod_info = fit_and_save_production_pipelines(X, y)

    report_payload = {
        "scikit_learn_version": sklearn.__version__,
        "dataset_audit": audit,
        "cv_summary": eval_results["cv_summary"],
        "confusion_matrices": eval_results["confusion_matrices"],
        "production_tuning": prod_info,
    }
    with open(ARTIFACTS_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(report_payload, fh, indent=2)

    print("\n=== FINAL EVALUATION SUMMARY ===")
    print(json.dumps(report_payload, indent=2))


if __name__ == "__main__":
    main()
