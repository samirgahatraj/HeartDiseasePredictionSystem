import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Doctor.css";

function DoctorDashboard() {
  const navigate = useNavigate();

  const doctorName = localStorage.getItem("name") || "Physician";
  const doctorId = localStorage.getItem("doctor_id") || "N/A";
  const specialization = localStorage.getItem("specialization") || "Cardiologist";
  const clinic = localStorage.getItem("clinic_hospital") || "Cardio Clinic";

  const [stats, setStats] = useState({
    total_patients: 0,
    total_predictions: 0,
    high_risk_patients: 0,
    low_risk_predictions: 0,
    recent_records: []
  });
  const [modelMetrics, setModelMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");

  useEffect(() => {
    let cancelled = false;

    const fetchDashboard = async () => {
      try {
        const [statsRes, metricsRes] = await Promise.all([
          apiClient.get("/api/doctor/dashboard-stats"),
          apiClient.get("/api/model-metrics").catch(() => ({ data: null }))
        ]);
        if (!cancelled) {
          setStats(statsRes.data);
          setModelMetrics(metricsRes?.data || null);
        }
      } catch (err) {
        console.warn("Could not load doctor stats:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    fetchDashboard();
    return () => {
      cancelled = true;
    };
  }, []);

  const formatDate = (dateStr) => {
    if (!dateStr) return "N/A";
    try {
      return new Date(dateStr).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric"
      });
    } catch {
      return dateStr;
    }
  };

  const formatMetric = (obj) => {
    if (!obj || typeof obj.mean !== "number") return "—";
    return `${(obj.mean * 100).toFixed(1)}% ± ${(obj.std * 100).toFixed(1)}%`;
  };

  return (
    <div className="doctor-page-wrapper">
      <Navbar />

      <main className="doctor-container">
        <section className="doctor-hero-banner">
          <div>
            <div className="d-flex align-items-center gap-2 mb-2">
              <span className="doctor-clinic-chip">
                {clinic}
              </span>
            </div>
            <h1 className="doctor-hero-title">Welcome, Dr. {doctorName.replace(/^dr\.?\s*/i, "")}</h1>
            <p className="doctor-hero-subtitle">
              {specialization} · ID: <strong>{doctorId}</strong> · Scoped Assigned-Patient Care
            </p>
          </div>

          <div className="d-flex gap-2 flex-wrap">
            <button
              type="button"
              className="med-btn-outline"
              onClick={() => navigate("/doctor/patients")}
            >
              Assigned Patients
            </button>
            <button
              type="button"
              className="med-btn-primary"
              onClick={() => navigate("/doctor/reports")}
            >
              Clinical Reports
            </button>
          </div>
        </section>

        <section className="doctor-kpi-grid">
          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #0284c7" }}>
            <p className="kpi-lbl">Assigned Patients</p>
            <div className="kpi-val">{stats.total_patients}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #64748b" }}>
            <p className="kpi-lbl">Total Predictions</p>
            <div className="kpi-val">{stats.total_predictions}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #dc2626" }}>
            <p className="kpi-lbl">High-Risk Patients</p>
            <div className="kpi-val" style={{ color: "#dc2626" }}>{stats.high_risk_patients}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #16a34a" }}>
            <p className="kpi-lbl">Low-Risk Assessments</p>
            <div className="kpi-val" style={{ color: "#16a34a" }}>{stats.low_risk_predictions}</div>
          </div>
        </section>

        <nav className="doctor-nav-menu">
          <button
            type="button"
            className={`doctor-nav-tab ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            Overview &amp; Monitoring
          </button>
          <button
            type="button"
            className="doctor-nav-tab"
            onClick={() => navigate("/doctor/patients")}
          >
            Patient Management
          </button>
          <button
            type="button"
            className={`doctor-nav-tab ${activeTab === "riskAnalysis" ? "active" : ""}`}
            onClick={() => setActiveTab("riskAnalysis")}
          >
            Model Comparison (KNN vs SVM)
          </button>
          <button
            type="button"
            className="doctor-nav-tab"
            onClick={() => navigate("/doctor/reports")}
          >
            Generate Reports
          </button>
          <button
            type="button"
            className={`doctor-nav-tab ${activeTab === "profile" ? "active" : ""}`}
            onClick={() => setActiveTab("profile")}
          >
            Doctor Profile
          </button>
        </nav>

        {activeTab === "overview" && (
          <div className="doctor-card-panel">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <div>
                <h3 className="doctor-card-title">Recent Assigned Patient Records</h3>
                <p className="text-muted small mb-0">
                  Calibrated cardiovascular screening records for your assigned patients
                </p>
              </div>
            </div>

            {loading ? (
              <div className="text-center py-4 text-muted">
                <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                <span>Loading patient data...</span>
              </div>
            ) : stats.recent_records.length === 0 ? (
              <div className="text-center py-4 text-muted">
                No prediction records available for your assigned patients yet.
              </div>
            ) : (
              <div className="table-responsive">
                <table className="table table-hover align-middle mb-0" style={{ fontSize: "13.5px" }}>
                  <thead className="table-light">
                    <tr>
                      <th>Patient Name</th>
                      <th>Age / Gender</th>
                      <th>Vitals (BP / Chol / HR)</th>
                      <th>KNN Result</th>
                      <th>SVM Result</th>
                      <th>Final Result</th>
                      <th>Date</th>
                      <th className="text-end">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.recent_records.map((r) => {
                      const isHigh = (r.prediction || "").toLowerCase().includes("high");
                      const isKnnHigh =
                        (r.knn_prediction || "").toLowerCase().includes("heart disease") ||
                        (r.knn_prediction || "").toLowerCase().includes("high");
                      const isSvmHigh =
                        (r.svm_prediction || "").toLowerCase().includes("heart disease") ||
                        (r.svm_prediction || "").toLowerCase().includes("high");

                      return (
                        <tr key={r.id}>
                          <td>
                            <strong className="text-dark">{r.patient_name}</strong>
                            <div className="small text-muted">{r.patient_email}</div>
                          </td>
                          <td>
                            {r.age} yrs ({r.sex === 1 ? "M" : "F"})
                          </td>
                          <td className="small text-muted">
                            BP: {r.trestbps} · Chol: {r.chol} · HR: {r.thalach}
                          </td>
                          <td>
                            <span className={isKnnHigh ? "med-badge-danger" : "med-badge-success"}>
                              {r.knn_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                            </span>
                          </td>
                          <td>
                            <span className={isSvmHigh ? "med-badge-danger" : "med-badge-success"}>
                              {r.svm_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                            </span>
                          </td>
                          <td>
                            <span className={isHigh ? "med-badge-danger" : "med-badge-success"}>
                              {isHigh ? "High Risk" : "Low Risk"}
                            </span>
                          </td>
                          <td className="small text-muted">{formatDate(r.created_at)}</td>
                          <td className="text-end">
                            <button
                              type="button"
                              className="med-btn-outline"
                              style={{ padding: "4px 10px", fontSize: "12px" }}
                              onClick={() => navigate(`/doctor/patients/${r.user_id}`)}
                            >
                              Details →
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {activeTab === "riskAnalysis" && (
          <div className="doctor-card-panel">
            <h3 className="doctor-card-title mb-2">Nested 10-Fold Cross-Validation Performance</h3>
            <p className="text-muted small mb-4">
              Evaluated with leakage-free preprocessing (StandardScaler + OneHotEncoder inside ColumnTransformer) and Platt probability calibration on n={modelMetrics?.dataset_audit?.cleaned_rows || 302} cleaned records.
            </p>

            {modelMetrics?.cv_summary ? (
              <div className="table-responsive mb-4">
                <table className="table table-bordered table-sm small align-middle mb-0">
                  <thead className="table-light">
                    <tr>
                      <th>Model</th>
                      <th>Accuracy</th>
                      <th>Recall (Sensitivity)</th>
                      <th>Specificity</th>
                      <th>F1-Score</th>
                      <th>ROC-AUC</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      ["knn", "KNN (Calibrated)"],
                      ["svm", "SVM (Calibrated)"],
                      ["logistic_regression", "Logistic Regression (Baseline)"],
                      ["consensus", "Dual-Model Safety Consensus"]
                    ].map(([key, label]) => {
                      const row = modelMetrics.cv_summary[key];
                      if (!row) return null;
                      return (
                        <tr key={key}>
                          <td className="fw-semibold">{label}</td>
                          <td>{formatMetric(row.accuracy)}</td>
                          <td>{formatMetric(row.recall_sensitivity)}</td>
                          <td>{formatMetric(row.specificity)}</td>
                          <td>{formatMetric(row.f1)}</td>
                          <td>{formatMetric(row.roc_auc)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-muted small mb-4">Evaluation metrics unavailable.</div>
            )}

            <button
              type="button"
              className="med-btn-primary"
              onClick={() => navigate("/doctor/reports")}
            >
              Generate Patient Diagnostic Report →
            </button>
          </div>
        )}

        {activeTab === "profile" && (
          <div className="doctor-card-panel" style={{ maxWidth: "680px" }}>
            <h3 className="doctor-card-title mb-3">Attending Physician Profile</h3>
            <div className="p-3 bg-light rounded-3 mb-4">
              <h4 className="fw-bold mb-1 text-dark">Dr. {doctorName.replace(/^dr\.?\s*/i, "")}</h4>
              <div className="text-primary fw-semibold">{specialization}</div>
              <div className="text-muted small">{clinic}</div>
            </div>

            <div className="row g-3">
              <div className="col-sm-6">
                <label className="text-muted small fw-semibold">Doctor ID</label>
                <div className="fw-bold text-dark">{doctorId}</div>
              </div>
              <div className="col-sm-6">
                <label className="text-muted small fw-semibold">Email</label>
                <div className="fw-bold text-dark">{localStorage.getItem("email") || "doctor@clinic.org"}</div>
              </div>
              <div className="col-sm-6">
                <label className="text-muted small fw-semibold">Hospital / Practice</label>
                <div className="fw-bold text-dark">{clinic}</div>
              </div>
              <div className="col-sm-6">
                <label className="text-muted small fw-semibold">Access Level</label>
                <div><span className="badge bg-success">Verified Physician</span></div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default DoctorDashboard;
