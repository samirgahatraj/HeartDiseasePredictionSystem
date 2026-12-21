import { useState } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Prediction.css";

function Prediction() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    age: "",
    sex: "",
    cp: "",
    trestbps: "",
    chol: "",
    fbs: "",
    restecg: "",
    thalach: "",
    exang: "",
    oldpeak: "",
    slope: "",
    ca: "",
    thal: ""
  });

  const [predictionData, setPredictionData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  };

  const fillSampleData = (type = "normal") => {
    if (type === "highRisk") {
      setForm({
        age: "67",
        sex: "1",
        cp: "0",
        trestbps: "160",
        chol: "286",
        fbs: "0",
        restecg: "0",
        thalach: "108",
        exang: "1",
        oldpeak: "2.5",
        slope: "1",
        ca: "2",
        thal: "3"
      });
    } else {
      setForm({
        age: "35",
        sex: "0",
        cp: "2",
        trestbps: "110",
        chol: "170",
        fbs: "0",
        restecg: "0",
        thalach: "175",
        exang: "0",
        oldpeak: "0.0",
        slope: "2",
        ca: "0",
        thal: "2"
      });
    }
    setErrorMsg("");
    setPredictionData(null);
  };

  const predictDisease = async (e) => {
    if (e) e.preventDefault();
    setErrorMsg("");
    setPredictionData(null);

    const requiredKeys = [
      "age", "sex", "cp", "trestbps", "chol", "fbs",
      "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"
    ];
    const missing = requiredKeys.filter((k) => form[k] === "" || form[k] === null);
    if (missing.length > 0) {
      setErrorMsg("Please complete all 13 clinical parameters before submitting.");
      return;
    }

    setLoading(true);

    try {
      const response = await apiClient.post("/api/predict", form);

      if (response.data && response.data.error) {
        setErrorMsg(response.data.error);
      } else if (response.data && (response.data.final_prediction || response.data.prediction)) {
        setPredictionData(response.data);
        setTimeout(() => {
          document.getElementById("medical-assessment-report")?.scrollIntoView({ behavior: "smooth" });
        }, 150);
      } else {
        setErrorMsg("Received unexpected response from prediction server.");
      }
    } catch (error) {
      console.error("Prediction failed:", error);
      const serverErr =
        error.response?.data?.error ||
        error.response?.data?.message ||
        "Prediction failed. Please check your inputs and ensure the backend server is running.";
      setErrorMsg(serverErr);
    } finally {
      setLoading(false);
    }
  };

  const isHighRisk =
    predictionData &&
    ((predictionData.final_prediction || predictionData.prediction || "")
      .toLowerCase()
      .includes("high"));

  const isKnnHeartDisease =
    predictionData &&
    (predictionData.knn_prediction || "").toLowerCase().includes("heart disease");

  const isSvmHeartDisease =
    predictionData &&
    (predictionData.svm_prediction || "").toLowerCase().includes("heart disease");

  const formatProb = (val) => {
    if (typeof val !== "number" || Number.isNaN(val)) return "—";
    return `${(val * 100).toFixed(1)}%`;
  };

  return (
    <div className="prediction-page">
      <Navbar />

      <main className="prediction-container">
        <div className="prediction-header">
          <h1 className="prediction-title">Heart Disease Risk Prediction</h1>
          <p className="prediction-subtitle">
            Enter all 13 patient biomarkers to evaluate cardiovascular disease risk via calibrated KNN &amp; SVM pipelines.
          </p>
        </div>

        <div className="alert alert-warning py-2 px-3 small mb-3 rounded-3" role="note">
          <strong>Medical Disclaimer:</strong> This tool is a <strong>screening aid only, not a medical diagnosis</strong>. Always consult a qualified physician for clinical evaluation.
        </div>

        <div className="sample-data-links">
          <span>Quick Sample:</span>
          <button
            type="button"
            className="sample-link-btn"
            onClick={() => fillSampleData("normal")}
          >
            Load Low Risk Sample
          </button>
          <button
            type="button"
            className="sample-link-btn"
            onClick={() => fillSampleData("highRisk")}
          >
            Load High Risk Sample
          </button>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 mb-3" role="alert">
            {errorMsg}
          </div>
        )}

        <div className="prediction-card">
          <form onSubmit={predictDisease}>
            <div className="form-section-title">1. Patient Information</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-age">Age (years, 1–120) *</label>
                <input
                  id="pred-age"
                  className="med-form-control"
                  name="age"
                  type="number"
                  min="1"
                  max="120"
                  placeholder="e.g. 52"
                  value={form.age}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-sex">Gender *</label>
                <select
                  id="pred-sex"
                  className="med-form-control"
                  name="sex"
                  value={form.sex}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Gender</option>
                  <option value="1">1 - Male</option>
                  <option value="0">0 - Female</option>
                </select>
              </div>
            </div>

            <div className="form-section-title">2. Medical Information</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-trestbps">Resting Blood Pressure (50–300 mm Hg) *</label>
                <input
                  id="pred-trestbps"
                  className="med-form-control"
                  name="trestbps"
                  type="number"
                  min="50"
                  max="300"
                  placeholder="e.g. 120"
                  value={form.trestbps}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-chol">Serum Cholesterol (80–700 mg/dl) *</label>
                <input
                  id="pred-chol"
                  className="med-form-control"
                  name="chol"
                  type="number"
                  min="80"
                  max="700"
                  placeholder="e.g. 210"
                  value={form.chol}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-thalach">Maximum Heart Rate (40–250 bpm) *</label>
                <input
                  id="pred-thalach"
                  className="med-form-control"
                  name="thalach"
                  type="number"
                  min="40"
                  max="250"
                  placeholder="e.g. 150"
                  value={form.thalach}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-fbs">Fasting Blood Sugar &gt; 120 mg/dl *</label>
                <select
                  id="pred-fbs"
                  className="med-form-control"
                  name="fbs"
                  value={form.fbs}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Option</option>
                  <option value="1">1 - True (&gt; 120 mg/dl)</option>
                  <option value="0">0 - False (&le; 120 mg/dl)</option>
                </select>
              </div>
            </div>

            <div className="form-section-title">3. Clinical Parameters</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-cp">Chest Pain Type *</label>
                <select
                  id="pred-cp"
                  className="med-form-control"
                  name="cp"
                  value={form.cp}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Chest Pain Type</option>
                  <option value="0">0 - Typical Angina</option>
                  <option value="1">1 - Atypical Angina</option>
                  <option value="2">2 - Non-anginal Pain</option>
                  <option value="3">3 - Asymptomatic</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-restecg">Resting ECG Results *</label>
                <select
                  id="pred-restecg"
                  className="med-form-control"
                  name="restecg"
                  value={form.restecg}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select ECG Result</option>
                  <option value="0">0 - Normal</option>
                  <option value="1">1 - ST-T Wave Abnormality</option>
                  <option value="2">2 - Left Ventricular Hypertrophy</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-exang">Exercise Induced Angina *</label>
                <select
                  id="pred-exang"
                  className="med-form-control"
                  name="exang"
                  value={form.exang}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Option</option>
                  <option value="1">1 - Yes (Angina Present)</option>
                  <option value="0">0 - No (Angina Absent)</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label" htmlFor="pred-oldpeak">ST Depression (oldpeak, 0.0–10.0) *</label>
                <input
                  id="pred-oldpeak"
                  className="med-form-control"
                  name="oldpeak"
                  type="number"
                  step="0.1"
                  min="0"
                  max="10"
                  placeholder="e.g. 1.2"
                  value={form.oldpeak}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-4">
                <label className="med-form-label" htmlFor="pred-slope">Slope of Peak ST *</label>
                <select
                  id="pred-slope"
                  className="med-form-control"
                  name="slope"
                  value={form.slope}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Slope</option>
                  <option value="0">0 - Downsloping</option>
                  <option value="1">1 - Flat</option>
                  <option value="2">2 - Upsloping</option>
                </select>
              </div>

              <div className="col-md-4">
                <label className="med-form-label" htmlFor="pred-ca">Major Vessels (ca: 0–3) *</label>
                <input
                  id="pred-ca"
                  className="med-form-control"
                  name="ca"
                  type="number"
                  min="0"
                  max="3"
                  placeholder="e.g. 0"
                  value={form.ca}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-4">
                <label className="med-form-label" htmlFor="pred-thal">Thalassemia (thal) *</label>
                <select
                  id="pred-thal"
                  className="med-form-control"
                  name="thal"
                  value={form.thal}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Thalassemia</option>
                  <option value="1">1 - Fixed Defect</option>
                  <option value="2">2 - Normal</option>
                  <option value="3">3 - Reversible Defect</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              className="med-btn-primary w-100 justify-content-center mt-4"
              style={{ padding: "12px", fontSize: "15px" }}
              disabled={loading}
            >
              {loading ? "Processing Clinical Assessment..." : "Evaluate Heart Disease Risk"}
            </button>
          </form>

          {predictionData && (
            <div id="medical-assessment-report" className="medical-report-box">
              <div className="report-header">
                <h2 className="report-main-title">Heart Disease Screening Assessment</h2>
                <span className="report-ref">Calibrated ML Output</span>
              </div>

              <div className="report-sub-title">Model Results</div>
              <div className="report-models-row">
                <div className="report-model-col">
                  <span className="report-model-label">KNN Prediction</span>
                  <div className="report-model-value">
                    <span
                      className={
                        isKnnHeartDisease ? "med-badge-danger" : "med-badge-success"
                      }
                      style={{ fontSize: "13.5px", padding: "5px 12px" }}
                    >
                      {predictionData.knn_prediction}
                    </span>
                  </div>
                  <div className="small text-muted mt-1">
                    P(Disease): {formatProb(predictionData.knn_probability)}
                  </div>
                </div>

                <div className="report-model-col">
                  <span className="report-model-label">SVM Prediction</span>
                  <div className="report-model-value">
                    <span
                      className={
                        isSvmHeartDisease ? "med-badge-danger" : "med-badge-success"
                      }
                      style={{ fontSize: "13.5px", padding: "5px 12px" }}
                    >
                      {predictionData.svm_prediction}
                    </span>
                  </div>
                  <div className="small text-muted mt-1">
                    P(Disease): {formatProb(predictionData.svm_probability)}
                  </div>
                </div>
              </div>

              <div className="report-sub-title">Final Assessment</div>
              <div
                className={`report-final-banner ${isHighRisk ? "report-final-high" : "report-final-low"
                  }`}
              >
                <div className="report-final-label">Consensus Outcome</div>
                <h3 className="report-final-status">
                  {isHighRisk ? "HIGH RISK" : "LOW RISK"}
                </h3>
                <p className="report-final-advice">
                  {isHighRisk
                    ? "Clinical parameters indicate elevated cardiovascular disease risk. Please schedule an evaluation with a certified physician."
                    : "Clinical parameters reflect low cardiovascular disease risk. Maintain regular health screenings and physical activity."}
                </p>
              </div>

              <div className="mt-3 p-3 bg-light border rounded-3 small">
                <div className="fw-semibold text-dark mb-1">Classification Rule</div>
                <div className="text-muted">
                  {predictionData.classification_rule ||
                    "Safety-first OR consensus: High Risk is flagged if either KNN or SVM predicts Heart Disease (P(Disease) >= 50%); Low Risk requires both models to predict No Heart Disease."}
                </div>
              </div>

              <p className="small text-muted mt-2 mb-0">
                <em>{predictionData.disclaimer || "Screening aid only, not a medical diagnosis."}</em>
              </p>

              <div className="d-flex justify-content-between align-items-center mt-3 pt-3 border-top">
                <button
                  type="button"
                  className="med-btn-outline"
                  onClick={() => fillSampleData("normal")}
                >
                  Clear / Reset
                </button>
                <button
                  type="button"
                  className="med-btn-primary"
                  onClick={() => navigate("/history")}
                >
                  View in History →
                </button>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default Prediction;
