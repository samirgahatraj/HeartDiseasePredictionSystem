import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Doctor.css";

function PatientList() {
  const navigate = useNavigate();
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");

  const loadPatients = useCallback(async (query = "") => {
    setLoading(true);
    try {
      const url = query
        ? `/api/doctor/patients?search=${encodeURIComponent(query)}`
        : "/api/doctor/patients";
      const res = await apiClient.get(url);
      setPatients(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error("Failed to load patients:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .get("/api/doctor/patients")
      .then((res) => {
        if (!cancelled) {
          setPatients(Array.isArray(res.data) ? res.data : []);
        }
      })
      .catch((err) => {
        console.error("Failed to load patients:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadPatients(searchTerm);
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return "Never assessed";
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
        <div className="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
          <div>
            <div className="d-flex align-items-center gap-2 mb-1">
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary rounded-pill px-3"
                onClick={() => navigate("/doctor/dashboard")}
              >
                ← Back to Dashboard
              </button>
              <span className="badge bg-primary-subtle text-primary">Assigned Patients</span>
            </div>
            <h1 className="h3 fw-bold text-dark mb-0">Patient Management Directory</h1>
            <p className="text-muted small mb-0">
              Review patients assigned to your care, cardiac screenings, and clinical notes
            </p>
          </div>

          <form onSubmit={handleSearchSubmit} className="d-flex gap-2">
            <input
              type="text"
              className="form-control form-control-sm"
              style={{ minWidth: "260px" }}
              placeholder="Search by name or email..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
            <button type="submit" className="btn btn-primary btn-sm px-3">
              Search
            </button>
            {searchTerm && (
              <button
                type="button"
                className="btn btn-outline-secondary btn-sm"
                onClick={() => {
                  setSearchTerm("");
                  loadPatients("");
                }}
              >
                Clear
              </button>
            )}
          </form>
        </div>

        <div className="doctor-card-panel">
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h2 className="doctor-card-title">
              Assigned Patients ({patients.length})
            </h2>
          </div>

          {loading ? (
            <div className="text-center py-5 text-muted">
              <span className="spinner-border spinner-border-sm me-2" role="status"></span>
              <span>Loading patient registry...</span>
            </div>
          ) : patients.length === 0 ? (
            <div className="text-center py-5 text-muted">
              <h5>No assigned patients found</h5>
              <p className="small">Contact a Clinic Administrator to assign patients to your care.</p>
            </div>
          ) : (
            <div className="table-responsive">
              <table className="table table-hover align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>#</th>
                    <th>Patient Name</th>
                    <th>Contact Email</th>
                    <th>Total Assessments</th>
                    <th>Latest Prediction</th>
                    <th>Last Active</th>
                    <th className="text-end">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {patients.map((p, idx) => {
                    const isHigh = (p.latest_prediction || "").toLowerCase().includes("high");
                    return (
                      <tr key={p.id}>
                        <td className="text-muted small">{idx + 1}</td>
                        <td>
                          <div className="fw-bold text-dark">{p.name || `Patient #${p.id}`}</div>
                          <div className="small text-muted">UID: {p.id}</div>
                        </td>
                        <td className="text-muted">{p.email}</td>
                        <td>
                          <span className="badge bg-secondary-subtle text-secondary px-2 py-1">
                            {p.total_assessments} {p.total_assessments === 1 ? "Record" : "Records"}
                          </span>
                        </td>
                        <td>
                          {p.latest_prediction ? (
                            <span
                              className={
                                isHigh
                                  ? "badge bg-danger text-white px-2 py-1"
                                  : "badge bg-success text-white px-2 py-1"
                              }
                            >
                              {isHigh ? "High Risk" : "Low Risk"}
                            </span>
                          ) : (
                            <span className="text-muted small">No assessments yet</span>
                          )}
                        </td>
                        <td className="text-muted small">
                          {formatDate(p.last_assessment_date || p.created_at)}
                        </td>
                        <td className="text-end">
                          <button
                            type="button"
                            className="btn btn-sm btn-primary rounded-3 px-3"
                            onClick={() => navigate(`/doctor/patients/${p.id}`)}
                          >
                            View Clinical Profile →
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
      </main>
    </div>
  );
}

export default PatientList;
