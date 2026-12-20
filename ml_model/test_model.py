"""Quick CLI verification script for the saved calibrated ML pipelines.

Dataset label coding:
- target = 0 -> Heart Disease (High Risk)
- target = 1 -> No Heart Disease (Low Risk)
"""

from pathlib import Path
import joblib
import pandas as pd

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"

knn_pipeline = joblib.load(ARTIFACTS_DIR / "knn_pipeline.joblib")
svm_pipeline = joblib.load(ARTIFACTS_DIR / "svm_pipeline.joblib")

sample_patient = pd.DataFrame([{
    "age": 63,
    "sex": 1,
    "cp": 0,
    "trestbps": 145,
    "chol": 233,
    "fbs": 1,
    "restecg": 0,
    "thalach": 150,
    "exang": 0,
    "oldpeak": 2.3,
    "slope": 0,
    "ca": 0,
    "thal": 2,
}])

knn_pred = int(knn_pipeline.predict(sample_patient)[0])
svm_pred = int(svm_pipeline.predict(sample_patient)[0])

knn_disease_idx = list(knn_pipeline.classes_).index(0)
svm_disease_idx = list(svm_pipeline.classes_).index(0)

knn_prob = float(knn_pipeline.predict_proba(sample_patient)[0][knn_disease_idx])
svm_prob = float(svm_pipeline.predict_proba(sample_patient)[0][svm_disease_idx])

print(f"KNN: {'Heart Disease' if knn_pred == 0 else 'No Heart Disease'} (P(disease)={knn_prob:.3f})")
print(f"SVM: {'Heart Disease' if svm_pred == 0 else 'No Heart Disease'} (P(disease)={svm_prob:.3f})")
print(f"Consensus: {'High Risk' if (knn_pred == 0 or svm_pred == 0) else 'Low Risk'}")
