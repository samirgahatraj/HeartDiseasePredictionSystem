import { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Doctor.css";

function PatientDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [newNote, setNewNote] = useState("");
  const [submittingNote, setSubmittingNote] = useState(false);
  const [noteSuccess, setNoteSuccess] = useState("");
  const [noteError, setNoteError] = useState("");

  const doctorName = localStorage.getItem("name") || "Attending Physician";

  const refreshPatientDetails = useCallback(async () => {
    const res = await apiClient.get(`/api/doctor/patients/${id}`);
    setData(res.data);
  }, [id]);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .get(`/api/doctor/patients/${id}`)
      .then((res) => {
        if (!cancelled) {
          setData(res.data);
          setError("");
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err.response?.data?.message ||
            err.response?.data?.error ||
            "Failed to load patient records"
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!newNote.trim() || newNote.trim().length < 2) {
      setNoteError("Clinical remark must be at least 2 characters.");
      return;
    }

    try {
      setSubmittingNote(true);
      setNoteSuccess("");
      setNoteError("");
      await apiClient.post("/api/doctor/notes", {
        patient_id: Number(id),
        notes: newNote.trim()
      });
      setNewNote("");
      setNoteSuccess("Clinical remark recorded successfully.");
      await refreshPatientDetails();
    } catch (err) {
      setNoteError(
        err.response?.data?.message ||
        err.response?.data?.error ||
        "Failed to save clinical note"
      );
    } finally {
      setSubmittingNote(false);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return "N/A";
    try {
      return new Date(dateStr).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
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
                onClick={() => navigate("/doctor/patients")}
              >
                ← Back to Patient List
              </button>
              <span className="badge bg-primary-subtle text-primary">Patient Profile</span>
            </div>
            <h1 className="h3 fw-bold text-dark mb-0">
              {data?.patient ? data.patient.name : `Patient Record #${id}`}
            </h1>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-5 text-muted">
            <span className="spinner-border spinner-border-sm me-2" role="status"></span>
            <span>Fetching comprehensive clinical chart...</span>
          </div>
        ) : error ? (
          <div className="alert alert-danger" role="alert">{error}</div>
        ) : !data ? null : (
          <>
            <div className="doctor-card-panel mb-4">
              <div className="row g-3 align-items-center">
                <div className="col-auto">
                  <div
                    style={{
                      width: "60px",
                      height: "60px",
                      borderRadius: "50%",
                      background: "#e0e7ff",
                      color: "#3730a3",
                      fontSize: "24px",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontWeight: "bold"
                    }}
                  >
                    {(data.patient.name || "P").charAt(0).toUpperCase()}
                  </div>
                </div>
                <div className="col">
                  <h4 className="fw-bold mb-1 text-dark">{data.patient.name}</h4>
                  <div className="text-muted small">
                    Email: <strong>{data.patient.email}</strong> · Patient ID:{" "}
                    <strong>#{data.patient.id}</strong>
                  </div>
                </div>
                <div className="col-auto text-end">
                  <div className="text-muted small">Total Assessments</div>
                  <div className="fs-4 fw-bold text-primary">
                    {data.predictions ? data.predictions.length : 0}
                  </div>
                </div>
              </div>
            </div>

            <div className="doctor-card-panel mb-4">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <div>
                  <h3 className="doctor-card-title">Cardiovascular Prediction Timeline</h3>
                  <p className="text-muted small mb-0">
                    Dual ML Model Evaluation (Calibrated KNN vs SVM)
                  </p>
                </div>
              </div>

              {data.predictions.length === 0 ? (
                <div className="text-center py-4 text-muted">
                  No previous cardiovascular assessments found for this patient.
                </div>
              ) : (
                <div className="table-responsive">
                  <table className="table table-hover align-middle mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>Date</th>
                        <th>Age / Sex</th>
                        <th>Resting BP</th>
                        <th>Cholesterol</th>
                        <th>Max Heart Rate</th>
                        <th>KNN Result</th>
                        <th>SVM Result</th>
                        <th>Final Risk</th>
                        <th className="text-end">Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.predictions.map((p) => {
                        const isFinalHigh = (p.prediction || "").toLowerCase().includes("high");
                        const knnStr = (p.knn_prediction || "").toLowerCase();
                        const svmStr = (p.svm_prediction || "").toLowerCase();
                        const isKnnHigh = knnStr.includes("heart disease") || knnStr.includes("high");
                        const isSvmHigh = svmStr.includes("heart disease") || svmStr.includes("high");

                        return (
                          <tr key={p.id}>
                            <td className="small text-muted">{formatDate(p.created_at)}</td>
                            <td>
                              {p.age} yrs ({p.sex === 1 ? "M" : "F"})
                            </td>
                            <td>{p.trestbps} mmHg</td>
                            <td>{p.chol} mg/dl</td>
                            <td>{p.thalach} bpm</td>
                            <td>
                              <span
                                className={
                                  isKnnHigh
                                    ? "model-badge model-badge-high"
                                    : "model-badge model-badge-low"
                                }
                              >
                                {p.knn_prediction ? (isKnnHigh ? "High" : "Low") : "N/A"}
                              </span>
                            </td>
                            <td>
                              <span
                                className={
                                  isSvmHigh
                                    ? "model-badge model-badge-high"
                                    : "model-badge model-badge-low"
                                }
                              >
                                {p.svm_prediction ? (isSvmHigh ? "High" : "Low") : "N/A"}
                              </span>
                            </td>
                            <td>
                              <span
                                className={
                                  isFinalHigh
                                    ? "badge bg-danger text-white px-2 py-1"
                                    : "badge bg-success text-white px-2 py-1"
                                }
                              >
                                {isFinalHigh ? "High Risk" : "Low Risk"}
                              </span>
                            </td>
                            <td className="text-end">
                              <button
                                type="button"
                                className="btn btn-sm btn-outline-primary rounded-3 px-2 py-1"
                                onClick={() => navigate(`/doctor/reports/${p.id}`)}
                              >
                                View Report 📄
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

            <div className="doctor-card-panel">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <div>
                  <h3 className="doctor-card-title">Clinical Remarks &amp; Doctor Notes</h3>
                  <p className="text-muted small mb-0">
                    Physician consultation feedback, prescribed lifestyle modifications, and directives
                  </p>
                </div>
              </div>

              <form onSubmit={handleAddNote} className="mb-4">
                <div className="mb-2">
                  <label className="form-label fw-semibold small text-muted" htmlFor="patient-note-input">
                    Add Clinical Note / Prescription Recommendation (as {doctorName}):
                  </label>
                  <textarea
                    id="patient-note-input"
                    className="form-control"
                    rows="3"
                    placeholder="e.g., Patient shows borderline hypertension. Monitor cholesterol and recommend 30 minutes daily cardiovascular exercise."
                    value={newNote}
                    onChange={(e) => setNewNote(e.target.value)}
                    required
                  ></textarea>
                </div>
                {noteError && (
                  <div className="alert alert-danger py-2 small mb-2" role="alert">{noteError}</div>
                )}
                {noteSuccess && (
                  <div className="alert alert-success py-2 small mb-2" role="status">{noteSuccess}</div>
                )}
                <button
                  type="submit"
                  className="btn btn-primary btn-sm px-3 rounded-3"
                  disabled={submittingNote}
                >
                  {submittingNote ? "Saving Remark..." : "Save Clinical Remark"}
                </button>
              </form>

              <div>
                <h6 className="fw-bold text-dark mb-3">
                  Historical Physician Remarks ({data.notes?.length || 0})
                </h6>

                {(!data.notes || data.notes.length === 0) ? (
                  <div className="text-muted small fst-italic">
                    No clinical remarks recorded yet for this patient.
                  </div>
                ) : (
                  data.notes.map((n) => (
                    <div key={n.id} className="doctor-note-item">
                      <div className="doctor-note-header">
                        <strong>
                          👨‍⚕️ {n.doctor_name}
                          {n.specialization ? ` (${n.specialization})` : ""}
                          {n.clinic_hospital ? ` · ${n.clinic_hospital}` : ""}
                        </strong>
                        <span>{formatDate(n.date)}</span>
                      </div>
                      <p className="doctor-note-body">{n.notes}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}

export default PatientDetails;
