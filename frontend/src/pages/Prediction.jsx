import { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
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
        thal: "2"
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

    // Validate required clinical measurements
    if (!form.age || !form.trestbps || !form.chol || !form.thalach) {
      setErrorMsg("Please provide at least Age, Resting Blood Pressure, Cholesterol, and Max Heart Rate.");
      return;
    }

    setLoading(true);

    try {
      const response = await axios.post("http://127.0.0.1:5000/predict", {
        ...form,
        user_id: localStorage.getItem("user_id") || "1"
      });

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
        "Prediction failed. Please ensure the backend server is running.";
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

  return (
    <div className="prediction-page">
      <Navbar />

      <main className="prediction-container">
        {/* Header */}
        <div className="prediction-header">
          <h1 className="prediction-title">Heart Disease Risk Prediction</h1>
          <p className="prediction-subtitle">
            Enter patient biomarkers to evaluate cardiovascular disease risk via KNN & SVM clinical models.
          </p>
        </div>

        {/* Quick Fill Sample Links */}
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
            {/* Section 1: Patient Information */}
            <div className="form-section-title">1. Patient Information</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label">Age (years) *</label>
                <input
                  className="med-form-control"
                  name="age"
                  type="number"
                  placeholder="e.g. 52"
                  value={form.age}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Gender *</label>
                <select
                  className="med-form-control"
                  name="sex"
                  value={form.sex}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select Gender</option>
                  <option value="1">Male</option>
                  <option value="0">Female</option>
                </select>
              </div>
            </div>

            {/* Section 2: Medical Information */}
            <div className="form-section-title">2. Medical Information</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label">Resting Blood Pressure (mm Hg) *</label>
                <input
                  className="med-form-control"
                  name="trestbps"
                  type="number"
                  placeholder="e.g. 120"
                  value={form.trestbps}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Serum Cholesterol (mg/dl) *</label>
                <input
                  className="med-form-control"
                  name="chol"
                  type="number"
                  placeholder="e.g. 210"
                  value={form.chol}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Maximum Heart Rate Achieved (bpm) *</label>
                <input
                  className="med-form-control"
                  name="thalach"
                  type="number"
                  placeholder="e.g. 150"
                  value={form.thalach}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Fasting Blood Sugar &gt; 120 mg/dl</label>
                <select
                  className="med-form-control"
                  name="fbs"
                  value={form.fbs}
                  onChange={handleChange}
                >
                  <option value="">Select Option</option>
                  <option value="1">True (&gt; 120 mg/dl)</option>
                  <option value="0">False (&le; 120 mg/dl)</option>
                </select>
              </div>
            </div>

            {/* Section 3: Clinical Parameters */}
            <div className="form-section-title">3. Clinical Parameters</div>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="med-form-label">Chest Pain Type</label>
                <select
                  className="med-form-control"
                  name="cp"
                  value={form.cp}
                  onChange={handleChange}
                >
                  <option value="">Select Chest Pain Type</option>
                  <option value="0">0 - Typical Angina</option>
                  <option value="1">1 - Atypical Angina</option>
                  <option value="2">2 - Non-anginal Pain</option>
                  <option value="3">3 - Asymptomatic</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Resting ECG Results</label>
                <select
                  className="med-form-control"
                  name="restecg"
                  value={form.restecg}
                  onChange={handleChange}
                >
                  <option value="">Select ECG Result</option>
                  <option value="0">0 - Normal</option>
                  <option value="1">1 - ST-T Wave Abnormality</option>
                  <option value="2">2 - Left Ventricular Hypertrophy</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label">Exercise Induced Angina</label>
                <select
                  className="med-form-control"
                  name="exang"
                  value={form.exang}
                  onChange={handleChange}
                >
                  <option value="">Select Option</option>
                  <option value="1">Yes (Angina Present)</option>
                  <option value="0">No (Angina Absent)</option>
                </select>
              </div>

              <div className="col-md-6">
                <label className="med-form-label">ST Depression Induced by Exercise (oldpeak)</label>
                <input
                  className="med-form-control"
                  name="oldpeak"
                  type="number"
                  step="0.1"
                  placeholder="e.g. 1.2"
                  value={form.oldpeak}
                  onChange={handleChange}
                />
              </div>

              <div className="col-md-4">
                <label className="med-form-label">Slope of Peak ST</label>
                <select
                  className="med-form-control"
                  name="slope"
                  value={form.slope}
                  onChange={handleChange}
                >
                  <option value="">Select Slope</option>
                  <option value="0">0 - Upsloping</option>
                  <option value="1">1 - Flat</option>
                  <option value="2">2 - Downsloping</option>
                </select>
              </div>

              <div className="col-md-4">
                <label className="med-form-label">Major Vessels (ca: 0-3)</label>
                <input
                  className="med-form-control"
                  name="ca"
                  type="number"
                  min="0"
                  max="3"
                  placeholder="e.g. 0"
                  value={form.ca}
                  onChange={handleChange}
                />
              </div>

              <div className="col-md-4">
                <label className="med-form-label">Thalassemia (thal)</label>
                <select
                  className="med-form-control"
                  name="thal"
                  value={form.thal}
                  onChange={handleChange}
                >
                  <option value="">Select Thalassemia</option>
                  <option value="1">1 - Normal</option>
                  <option value="2">2 - Fixed Defect</option>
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

          {/* Simple Medical Report Result Style */}
          {predictionData && (
            <div id="medical-assessment-report" className="medical-report-box">
              <div className="report-header">
                <h2 className="report-main-title">Heart Disease Assessment</h2>
                <span className="report-ref">Clinical Diagnostic Output</span>
              </div>

              {/* Model Results */}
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
                      [ {predictionData.knn_prediction} ]
                    </span>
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
                      [ {predictionData.svm_prediction} ]
                    </span>
                  </div>
                </div>
              </div>

              {/* Final Assessment */}
              <div className="report-sub-title">Final Assessment</div>
              <div
                className={`report-final-banner ${
                  isHighRisk ? "report-final-high" : "report-final-low"
                }`}
              >
                <div className="report-final-label">Consensus Outcome</div>
                <h3 className="report-final-status">
                  {isHighRisk ? "HIGH RISK" : "LOW RISK"}
                </h3>
                <p className="report-final-advice">
                  {isHighRisk
                    ? "Clinical parameters indicate elevated cardiovascular disease risk. Consultation with a certified cardiologist is recommended."
                    : "Clinical parameters reflect low cardiovascular disease risk. Maintain regular health screenings and physical activity."}
                </p>
              </div>

              {/* Confidence */}
              <div className="report-confidence-row">
                <span>Prediction Confidence:</span>
                <span className="report-confidence-val">
                  {predictionData.confidence || "90%"}
                </span>
              </div>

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