import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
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
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await axios.get("http://127.0.0.1:5000/api/doctor/dashboard-stats");
        setStats(res.data);
      } catch (err) {
        console.warn("Could not load doctor stats:", err);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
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

  return (
    <div className="doctor-page-wrapper">
      <Navbar />

      <main className="doctor-container">
        {/* Clinic Header */}
        <section className="doctor-hero-banner">
          <div>
            <div className="d-flex align-items-center gap-2 mb-2">
              <span className="doctor-clinic-chip">
                {clinic}
              </span>
            </div>
            <h1 className="doctor-hero-title">Welcome, Dr. {doctorName.replace(/^dr\.?\s*/i, "")}</h1>
            <p className="doctor-hero-subtitle">
              {specialization} · ID: <strong>{doctorId}</strong> · Dual ML Diagnostics
            </p>
          </div>

          <div className="d-flex gap-2 flex-wrap">
            <button
              type="button"
              className="med-btn-outline"
              onClick={() => navigate("/doctor/patients")}
            >
              Patient Directory
            </button>
            <button
              type="button"
              className="med-btn-primary"
              onClick={() => navigate("/prediction")}
            >
              + New Assessment
            </button>
          </div>
        </section>

        {/* Quick Summary KPI Cards */}
        <section className="doctor-kpi-grid">
          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #0284c7" }}>
            <p className="kpi-lbl">Total Patients</p>
            <div className="kpi-val">{stats.total_patients}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #64748b" }}>
            <p className="kpi-lbl">Total Predictions</p>
            <div className="kpi-val">{stats.total_predictions}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #dc2626" }}>
            <p className="kpi-lbl">High-Risk Cases</p>
            <div className="kpi-val" style={{ color: "#dc2626" }}>{stats.high_risk_patients}</div>
          </div>

          <div className="doctor-kpi-card" style={{ borderLeft: "3px solid #16a34a" }}>
            <p className="kpi-lbl">Low-Risk Assessments</p>
            <div className="kpi-val" style={{ color: "#16a34a" }}>{stats.low_risk_predictions}</div>
          </div>
        </section>

        {/* Doctor Menu Navigation Tabs */}
        <nav className="doctor-nav-menu">
          <button
            type="button"
            className={`doctor-nav-tab ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            Overview & Monitoring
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

        {/* Tab 1: Overview & Recent Records */}
        {activeTab === "overview" && (
          <div className="doctor-card-panel">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <div>
                <h3 className="doctor-card-title">Recent Patient Records</h3>
                <p className="text-muted small mb-0">Cross-validated cardiovascular predictions</p>
              </div>
            </div>

            {loading ? (
              <div className="text-center py-4 text-muted">
                <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                <span>Loading patient data...</span>
              </div>
            ) : stats.recent_records.length === 0 ? (
              <div className="text-center py-4 text-muted">No prediction records available.</div>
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
                      const isKnnHigh = (r.knn_prediction || "").toLowerCase().includes("heart disease") || (r.knn_prediction || "").toLowerCase().includes("high");
                      const isSvmHigh = (r.svm_prediction || "").toLowerCase().includes("heart disease") || (r.svm_prediction || "").toLowerCase().includes("high");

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

        {/* Tab 2: Model Comparison (KNN vs SVM) */}
        {activeTab === "riskAnalysis" && (
          <div className="doctor-card-panel">
            <h3 className="doctor-card-title mb-2">Machine Learning Diagnostic Architecture</h3>
            <p className="text-muted small mb-4">
              Dual-model consensus evaluation utilizing K-Nearest Neighbors (KNN, k=5) and Support Vector Machines (Linear SVM).
            </p>

            <div className="row g-3 mb-4">
              <div className="col-md-6">
                <div className="p-3 border rounded-3 bg-light">
                  <div className="d-flex align-items-center gap-2 mb-2">
                    <span className="badge bg-primary">KNN Model</span>
                    <strong>K-Nearest Neighbors Classifier</strong>
                  </div>
                  <p className="small text-muted mb-0">
                    Evaluates local feature proximity (k=5 neighbors) across 13 clinical biomarkers.
                  </p>
                </div>
              </div>

              <div className="col-md-6">
                <div className="p-3 border rounded-3 bg-light">
                  <div className="d-flex align-items-center gap-2 mb-2">
                    <span className="badge bg-secondary">SVM Model</span>
                    <strong>Support Vector Classifier (Linear)</strong>
                  </div>
                  <p className="small text-muted mb-0">
                    Constructs an optimal separating hyperplane to delineate disease boundaries.
                  </p>
                </div>
              </div>
            </div>

            <button
              type="button"
              className="med-btn-primary"
              onClick={() => navigate("/doctor/reports")}
            >
              Generate Patient Diagnostic Report →
            </button>
          </div>
        )}

        {/* Tab 3: Doctor Profile */}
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
