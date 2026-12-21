import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Dashboard.css";

function Dashboard() {
  const navigate = useNavigate();
  const name = localStorage.getItem("name") || "Patient";
  const userId = localStorage.getItem("user_id");

  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(Boolean(userId));

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;

    const fetchRecentHistory = async () => {
      try {
        const response = await apiClient.get(`/api/history/${userId}`);
        if (!cancelled && Array.isArray(response.data)) {
          setHistory(response.data);
        }
      } catch (err) {
        console.warn("Could not load dashboard history:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    fetchRecentHistory();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const totalPredictions = history.length;
  const highRiskCases = history.filter((item) =>
    (item.prediction || "").toLowerCase().includes("high")
  ).length;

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

  const lastPredictionDate = history[0] ? formatDate(history[0].created_at) : "None yet";
  const recentRecords = history.slice(0, 5);

  return (
    <div className="dashboard-page">
      <Navbar />

      <main className="dashboard-container">
        <section className="dashboard-header">
          <div>
            <h1 className="dashboard-welcome-title">Welcome, {name}</h1>
            <p className="dashboard-welcome-subtitle">
              Personal Cardiovascular Health Overview
            </p>
          </div>

          <button
            type="button"
            className="med-btn-primary"
            onClick={() => navigate("/prediction")}
          >
            + New Assessment
          </button>
        </section>

        <section className="summary-section">
          <h2 className="summary-section-title">Quick Summary</h2>
          <div className="summary-metrics-grid">
            <div className="summary-metric-item">
              <div className="summary-metric-label">Total Predictions</div>
              <div className="summary-metric-value">{totalPredictions}</div>
            </div>

            <div className="summary-metric-item danger-border">
              <div className="summary-metric-label">High Risk Cases</div>
              <div className="summary-metric-value text-danger">{highRiskCases}</div>
            </div>

            <div className="summary-metric-item">
              <div className="summary-metric-label">Last Prediction</div>
              <div className="summary-metric-value" style={{ fontSize: "19px" }}>
                {lastPredictionDate}
              </div>
            </div>
          </div>
        </section>

        <section className="activity-section">
          <div className="activity-section-header">
            <h2 className="activity-section-title">Recent Activity</h2>
            {history.length > 0 && (
              <button
                type="button"
                className="med-btn-outline"
                style={{ fontSize: "12.5px", padding: "5px 12px" }}
                onClick={() => navigate("/history")}
              >
                View Full History →
              </button>
            )}
          </div>

          {loading ? (
            <div className="text-center py-4 text-muted">
              <span className="spinner-border spinner-border-sm me-2" role="status"></span>
              <span>Loading recent assessments...</span>
            </div>
          ) : recentRecords.length === 0 ? (
            <div className="text-center py-5 text-muted">
              <p className="mb-3">No cardiac assessments recorded yet.</p>
              <button
                type="button"
                className="med-btn-primary"
                onClick={() => navigate("/prediction")}
              >
                Perform Your First Assessment
              </button>
            </div>
          ) : (
            <div className="table-responsive">
              <table className="activity-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Patient</th>
                    <th>Vitals (BP / Chol / HR)</th>
                    <th>KNN Model</th>
                    <th>SVM Model</th>
                    <th>Result</th>
                  </tr>
                </thead>
                <tbody>
                  {recentRecords.map((rec) => {
                    const isHigh = (rec.prediction || "").toLowerCase().includes("high");
                    return (
                      <tr key={rec.id}>
                        <td>{formatDate(rec.created_at)}</td>
                        <td>
                          {rec.age ? `${rec.age} yrs` : "-"} ({rec.sex === 1 ? "M" : "F"})
                        </td>
                        <td>
                          BP: {rec.trestbps || "-"} · Chol: {rec.chol || "-"} · HR: {rec.thalach || "-"}
                        </td>
                        <td>
                          <span className="small fw-semibold text-secondary">
                            {rec.knn_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                          </span>
                        </td>
                        <td>
                          <span className="small fw-semibold text-secondary">
                            {rec.svm_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                          </span>
                        </td>
                        <td>
                          <span className={isHigh ? "status-badge-high" : "status-badge-low"}>
                            {isHigh ? "High Risk" : "Low Risk"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default Dashboard;
