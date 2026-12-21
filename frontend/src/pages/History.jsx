import { useEffect, useState, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./History.css";

function History() {
  const navigate = useNavigate();
  const userId = localStorage.getItem("user_id");

  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(Boolean(userId));

  const [searchTerm, setSearchTerm] = useState("");
  const [filterRisk, setFilterRisk] = useState("all");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 8;

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;

    const fetchHistory = async () => {
      try {
        const response = await apiClient.get(`/api/history/${userId}`);
        if (!cancelled && Array.isArray(response.data)) {
          setHistory(response.data);
        }
      } catch (error) {
        console.error("Error fetching history:", error);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    fetchHistory();
    return () => {
      cancelled = true;
    };
  }, [userId]);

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

  const filteredData = useMemo(() => {
    return history.filter((item) => {
      const pred = (item.prediction || "").toLowerCase();
      const matchesFilter =
        filterRisk === "all" ||
        (filterRisk === "high" && pred.includes("high")) ||
        (filterRisk === "low" && pred.includes("low"));

      if (!matchesFilter) return false;

      if (!searchTerm) return true;
      const search = searchTerm.toLowerCase();
      const dateText = formatDate(item.created_at).toLowerCase();
      const ageText = item.age ? item.age.toString() : "";
      const knnText = (item.knn_prediction || "").toLowerCase();
      const svmText = (item.svm_prediction || "").toLowerCase();

      return (
        dateText.includes(search) ||
        ageText.includes(search) ||
        pred.includes(search) ||
        knnText.includes(search) ||
        svmText.includes(search)
      );
    });
  }, [history, filterRisk, searchTerm]);

  const totalPages = Math.max(1, Math.ceil(filteredData.length / itemsPerPage));
  const paginatedData = useMemo(() => {
    const start = (currentPage - 1) * itemsPerPage;
    return filteredData.slice(start, start + itemsPerPage);
  }, [filteredData, currentPage, itemsPerPage]);

  const handleFilterChange = (val) => {
    setFilterRisk(val);
    setCurrentPage(1);
  };

  const handleSearchChange = (e) => {
    setSearchTerm(e.target.value);
    setCurrentPage(1);
  };

  return (
    <div className="history-page">
      <Navbar />

      <main className="history-container">
        <div className="history-header">
          <div>
            <h1 className="history-title">Prediction History</h1>
            <p className="history-subtitle">
              Chronological records of previous heart disease screening assessments and dual ML model outputs.
            </p>
          </div>

          <button
            type="button"
            className="med-btn-primary"
            onClick={() => navigate("/prediction")}
          >
            + New Assessment
          </button>
        </div>

        <div className="history-controls-card">
          <input
            type="text"
            className="history-search-input"
            placeholder="Search by date, risk, or age..."
            value={searchTerm}
            onChange={handleSearchChange}
          />

          <div className="history-filters">
            <button
              type="button"
              className={`history-filter-btn ${filterRisk === "all" ? "active" : ""}`}
              onClick={() => handleFilterChange("all")}
            >
              All Records ({history.length})
            </button>
            <button
              type="button"
              className={`history-filter-btn ${filterRisk === "low" ? "active" : ""}`}
              onClick={() => handleFilterChange("low")}
            >
              Low Risk
            </button>
            <button
              type="button"
              className={`history-filter-btn ${filterRisk === "high" ? "active" : ""}`}
              onClick={() => handleFilterChange("high")}
            >
              High Risk
            </button>
          </div>
        </div>

        <div className="history-table-card">
          {loading ? (
            <div className="text-center py-5 text-muted">
              <span className="spinner-border spinner-border-sm me-2" role="status"></span>
              <span>Loading assessment records...</span>
            </div>
          ) : paginatedData.length === 0 ? (
            <div className="text-center py-5 text-muted">
              <p className="mb-2">No matching prediction records found.</p>
              {searchTerm && (
                <button
                  type="button"
                  className="med-btn-outline"
                  onClick={() => setSearchTerm("")}
                >
                  Clear Search
                </button>
              )}
            </div>
          ) : (
            <>
              <div className="table-responsive">
                <table className="history-data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Patient</th>
                      <th>Vitals (BP/Chol/HR)</th>
                      <th>KNN Model</th>
                      <th>SVM Model</th>
                      <th>Calibrated P(Disease)</th>
                      <th>Final Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {paginatedData.map((item) => {
                      const isHigh = (item.prediction || "")
                        .toLowerCase()
                        .includes("high");
                      const hasCalibrated =
                        typeof item.knn_probability === "number" &&
                        typeof item.svm_probability === "number";
                      const probLabel = hasCalibrated
                        ? `KNN: ${(item.knn_probability * 100).toFixed(1)}% · SVM: ${(item.svm_probability * 100).toFixed(1)}%`
                        : "Legacy (pre-calibration)";

                      return (
                        <tr key={item.id}>
                          <td className="fw-medium text-secondary">
                            {formatDate(item.created_at)}
                          </td>
                          <td>
                            {item.age ? `${item.age} yrs` : "N/A"} ({item.sex === 1 ? "M" : "F"})
                          </td>
                          <td className="small text-muted">
                            BP: {item.trestbps || "-"} · Chol: {item.chol || "-"} · HR: {item.thalach || "-"}
                          </td>
                          <td>
                            <span className="small fw-semibold">
                              {item.knn_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                            </span>
                          </td>
                          <td>
                            <span className="small fw-semibold">
                              {item.svm_prediction || (isHigh ? "Heart Disease" : "No Heart Disease")}
                            </span>
                          </td>
                          <td>
                            <span className="badge bg-light text-dark border">
                              {probLabel}
                            </span>
                          </td>
                          <td>
                            <span className={isHigh ? "med-badge-danger" : "med-badge-success"}>
                              {isHigh ? "High Risk" : "Low Risk"}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="history-pagination">
                <div>
                  Showing {paginatedData.length} of {filteredData.length} records (Page {currentPage} of {totalPages})
                </div>

                <div className="d-flex gap-2">
                  <button
                    type="button"
                    className="pagination-btn"
                    disabled={currentPage === 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    className="pagination-btn"
                    disabled={currentPage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}

export default History;
