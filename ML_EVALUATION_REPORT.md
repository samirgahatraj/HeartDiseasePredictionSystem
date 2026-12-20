# Machine Learning Evaluation Report

**Dataset:** `ml_model/dataset/heart.csv`  
**Training & Evaluation Script:** [train.py](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/train.py)  
**Saved Canonical Artifacts:**
- [knn_pipeline.joblib](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/artifacts/knn_pipeline.joblib)
- [svm_pipeline.joblib](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/artifacts/svm_pipeline.joblib)
- [evaluation_metrics.json](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/artifacts/evaluation_metrics.json)  
**Scikit-learn Version:** `1.9.1`

---

## 1. Dataset Audit, Cleaning & Label Coding

### Raw vs. Cleaned Audit
- **Raw dataset size:** 303 rows, 14 columns (13 predictors + `target`).
- **Exact duplicates removed:** 1 duplicate record (`index 163–164`: age `38`, sex `1`, cp `2`, trestbps `138`, chol `175`, fbs `0`, restecg `1`, thalach `173`, exang `0`, oldpeak `0.0`, slope `2`, ca `4`, thal `2`, target `1`) → **302 unique records**.
- **Missing-value codes converted to `NaN`:**
  - `ca = 4`: 4 records after deduplication (5 raw).
  - `thal = 0`: 2 records.
- **Class distribution (`n = 302`):**
  - `target = 0` (**Heart Disease**, positive screening class): **138** records (45.7%).
  - `target = 1` (**No Heart Disease**, negative screening class): **164** records (54.3%).

### Verified Feature Encoding in `heart.csv`
- `sex`: `0` = Female, `1` = Male
- `cp` (Chest Pain Type): `0`–`3` (categorical; `cp=0` accounts for 104/138 disease cases)
- `fbs` (Fasting Blood Sugar > 120 mg/dl): `0` = False, `1` = True
- `restecg` (Resting ECG): `0`–`2` (categorical)
- `exang` (Exercise Induced Angina): `0` = No, `1` = Yes
- `slope` (Slope of Peak Exercise ST): `0` = Downsloping, `1` = Flat, `2` = Upsloping
- `ca` (Major Vessels): `0`–`3` (`4` treated as missing)
- `thal` (Thalassemia): `1` = Fixed Defect, `2` = Normal, `3` = Reversible Defect (`0` treated as missing)

---

## 2. Leakage-Free Preprocessing & Calibration Architecture

All preprocessing is encapsulated inside a scikit-learn `ColumnTransformer` within each `Pipeline` so statistics (medians, modes, scaling means/variances, one-hot categories) are learned strictly on training folds:

- **Numerical (`age`, `trestbps`, `chol`, `thalach`, `oldpeak`):** `SimpleImputer(strategy="median")` → `StandardScaler()`
- **Binary (`sex`, `fbs`, `exang`):** `SimpleImputer(strategy="most_frequent")`
- **Multi-class Categorical (`cp`, `restecg`, `slope`, `ca`, `thal`):** `SimpleImputer(strategy="most_frequent")` → `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`

### Hyperparameter Tuning & Probability Calibration
- **Validation scheme:** Stratified 10-Fold Nested Cross-Validation (`StratifiedKFold(n_splits=10, shuffle=True, random_state=42)` outer loop; `GridSearchCV` with 5-fold `StratifiedKFold` optimizing `roc_auc` inside each outer training fold only).
- **Probability calibration:** Each tuned pipeline is wrapped with `CalibratedClassifierCV(cv=5, method="sigmoid")` (Platt scaling) so predicted probabilities reflect empirical disease frequencies instead of hard-coded/clamped percentages.
- **Production tuned hyperparameters (full cleaned dataset):**
  - **KNN:** `metric="manhattan"`, `n_neighbors=15`, `weights="uniform"` (inner CV ROC-AUC: `0.9123`)
  - **SVM:** `C=5.0`, `gamma="auto"`, `kernel="rbf"` (inner CV ROC-AUC: `0.9131`)

---

## 3. Nested 10-Fold Cross-Validation Results (Mean ± SD)

All classification metrics treat `target = 0` (**Heart Disease**) as the positive class (`Recall` = disease sensitivity, `Specificity` = healthy true-negative rate).

| Model | Accuracy | Precision | Recall (Sensitivity) | Specificity | F1-Score | ROC-AUC | Brier Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| **KNN (Calibrated)** | `0.8309 ± 0.0539` | `0.8532 ± 0.0928` | `0.7758 ± 0.1180` | `0.8787 ± 0.0816` | `0.8048 ± 0.0673` | `0.9172 ± 0.0550` | `0.1183 ± 0.0345` |
| **SVM (Calibrated)** | `0.8440 ± 0.0595` | `0.8718 ± 0.0829` | `0.7835 ± 0.1247` | `0.8967 ± 0.0710` | `0.8181 ± 0.0761` | `0.9068 ± 0.0688` | `0.1173 ± 0.0395` |
| **Logistic Regression (Baseline)** | `0.8571 ± 0.0653` | `0.8884 ± 0.0715` | `0.7907 ± 0.1176` | `0.9147 ± 0.0589` | `0.8322 ± 0.0827` | `0.9109 ± 0.0638` | `0.1138 ± 0.0377` |
| **Dual Consensus (`KNN OR SVM`)** | `0.8309 ± 0.0661` | `0.8341 ± 0.1041` | `0.8049 ± 0.1159` | `0.8540 ± 0.1014` | `0.8119 ± 0.0752` | `0.9171 ± 0.0611` | `0.1155 ± 0.0364` |

### Out-of-Fold Confusion Matrices (`n = 302`)

| Model | True Negatives (TN) | False Positives (FP) | False Negatives (FN) | True Positives (TP) |
|---|---:|---:|---:|---:|
| **KNN (Calibrated)** | 144 | 20 | 31 | 107 |
| **SVM (Calibrated)** | 147 | 17 | 30 | 108 |
| **Logistic Regression (Baseline)** | 150 | 14 | 29 | 109 |
| **Dual Consensus (`KNN OR SVM`)** | 140 | 24 | 27 | 111 |

### Clinical Interpretation
1. **Honest Benchmark vs. Prior Over-Claims:** Replacing the single 61-row split (formerly reported as 90.16% / 86.88%) with leakage-free nested 10-fold CV yields realistic accuracies of **83.1%** (KNN) and **84.4%** (SVM), with Logistic Regression remaining slightly higher in accuracy (**85.7%**) as expected on a 302-row tabular clinical dataset.
2. **Safety-First Consensus Trade-off:** Flagging `High Risk` whenever either KNN or SVM detects heart disease increases disease recall/sensitivity from `0.7758` (KNN) / `0.7835` (SVM) to **`0.8049`** (reducing missed disease cases from 30–31 down to 27), at the expected trade-off of slightly lower specificity (`0.8540`, 24 false positives).
3. **Clinical Disclaimer:** Output probabilities and risk flags are strictly a **screening aid only, not a medical diagnosis**.

---

## 4. Generated Evaluation Charts

- [model_cv_comparison.png](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/reports/model_cv_comparison.png) — 10-Fold Nested CV metrics (Mean ± SD)
- [roc_curves_comparison.png](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/reports/roc_curves_comparison.png) — Out-of-fold ROC curves
- [confusion_matrices.png](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/reports/confusion_matrices.png) — Out-of-fold confusion matrices
- [calibration_curves.png](file:///c:/Users/sahil/Desktop/HeartDiseasePredictionSystem/ml_model/reports/calibration_curves.png) — Probability calibration reliability diagrams
