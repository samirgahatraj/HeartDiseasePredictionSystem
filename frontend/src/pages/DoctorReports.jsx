import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Doctor.css";

function DoctorReports() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [selectedId, setSelectedId] = useState(id || null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [recentPredictions, setRecentPredictions] = useState([]);
  const [noteText, setNoteText] = useState("");
  const [savingNote, setSavingNote] = useState(false);
  const [noteErr, setNoteErr] = useState("");

  const currentDoctorName = localStorage.getItem("name") || "Attending Physician";
  const doctorSpecialization = localStorage.getItem("specialization") || "Cardiologist";
  const doctorClinic = localStorage.getItem("clinic_hospital") || "Cardiovascular Health Institute";

  useEffect(() => {
    let cancelled = false;
    apiClient
      .get("/api/doctor/predictions")
      .then((res) => {
        if (cancelled) return;
        const list = Array.isArray(res.data) ? res.data : [];
        setRecentPredictions(list);
        setSelectedId((prev) => prev || (list.length > 0 ? list[0].id : null));
      })
      .catch((err) => {
        console.error("Failed to load predictions list:", err);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    let cancelled = false;

    apiClient
      .get(`/api/doctor/reports/${selectedId}`)
      .then((res) => {
        if (!cancelled) {
          setReportData(res.data);
          setError("");
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err.response?.data?.message ||
            err.response?.data?.error ||
            "Failed to load clinical report"
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const handlePrint = () => {
    window.print();
  };

  const handleAddNoteToReport = async (e) => {
    e.preventDefault();
    if (!noteText.trim() || !reportData?.prediction?.user_id) return;

    try {
      setSavingNote(true);
      setNoteErr("");
      await apiClient.post("/api/doctor/notes", {
        patient_id: reportData.prediction.user_id,
        notes: noteText.trim()
      });
      setNoteText("");
      const res = await apiClient.get(`/api/doctor/reports/${selectedId}`);
      setReportData(res.data);
    } catch (err) {
      setNoteErr(
        err.response?.data?.message ||
        err.response?.data?.error ||
        "Failed to append remark"
      );
    } finally {
      setSavingNote(false);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return "N/A";
    try {
      return new Date(dateStr).toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric"
      });
    } catch {
      return dateStr;
    }
  };

  const getChestPainDesc = (cp) => {
    const map = {
      0: "Typical Angina (0)",
      1: "Atypical Angina (1)",
      2: "Non-anginal Pain (2)",
      3: "Asymptomatic (3)"
    };
    return map[cp] !== undefined ? map[cp] : `Type ${cp}`;
  };

  const getThalDesc = (thal) => {
    const map = {
      1: "Fixed Defect (1)",
      2: "Normal (2)",
      3: "Reversible Defect (3)"
    };
    return map[thal] !== undefined ? map[thal] : `Type ${thal}`;
  };

  const getSlopeDesc = (slope) => {
    const map = {
      0: "Downsloping (0)",
      1: "Flat (1)",
      2: "Upsloping (2)"
    };
    return map[slope] !== undefined ? map[slope] : `Type ${slope}`;
  };

  const p = reportData?.prediction;
  const isHighRisk = (p?.prediction || "").toLowerCase().includes("high");
  const isKnnHigh =
    (p?.knn_prediction || "").toLowerCase().includes("heart disease") ||
    (p?.knn_prediction || "").toLowerCase().includes("high");
  const isSvmHigh =
    (p?.svm_prediction || "").toLowerCase().includes("heart disease") ||
    (p?.svm_prediction || "").toLowerCase().includes("high");

  const formatProb = (val) => {
    if (typeof val !== "number" || Number.isNaN(val)) return null;
    return `${(val * 100).toFixed(1)}%`;
  };

  return (
    <div className="doctor-page-wrapper">
      <Navbar />

      <main className="doctor-container">
        <div className="no-print d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
          <div>
            <button
              type="button"
              className="btn btn-sm btn-outline-secondary rounded-pill px-3 mb-1"
              onClick={() => navigate("/doctor/dashboard")}
            >
              ← Back to Dashboard
            </button>
            <h1 className="h4 fw-bold text-dark mb-0">Clinical Diagnostic Report Generator</h1>
          </div>

          <div className="d-flex align-items-center gap-2 flex-wrap">
            {recentPredictions.length > 0 && (
              <select
                className="form-select form-select-sm"
                style={{ width: "auto", minWidth: "220px" }}
                value={selectedId || ""}
                onChange={(e) => {
                  setLoading(true);
                  setSelectedId(Number(e.target.value));
                }}
              >
                {recentPredictions.map((rec) => (
                  <option key={rec.id} value={rec.id}>
                    Report #{rec.id} - {rec.patient_name} ({formatDate(rec.created_at)})
                  </option>
                ))}
              </select>
            )}

            <button
              type="button"
              className="btn btn-success btn-sm fw-bold px-3 py-2 rounded-3 d-flex align-items-center gap-2"
              onClick={handlePrint}
              disabled={!reportData}
            >
              <span>🖨️</span> Print / Save PDF
            </button>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-5 text-muted no-print">
            <span className="spinner-border spinner-border-sm me-2" role="status"></span>
            <span>Compiling cardiovascular clinical report...</span>
          </div>
        ) : error ? (
          <div className="alert alert-danger no-print" role="alert">{error}</div>
        ) : !reportData || !p ? (
          <div className="text-center py-5 text-muted no-print">
            No prediction report selected for your assigned patients.
          </div>
        ) : (
          <div className="report-paper">
            <div className="report-clinic-header">
              <div>
                <h2 className="h4 fw-bold text-primary mb-1">
                  🏥 {reportData.latest_note?.clinic_hospital || doctorClinic}
                </h2>
                <div className="small text-muted">
                  Department of Cardiovascular Medicine &amp; Machine Learning Screening
                </div>
                <div className="small text-muted">
                  Screening Aid Report — Not a Standalone Medical Diagnosis
                </div>
              </div>
              <div className="text-end">
                <div className="badge bg-secondary text-white px-2 py-1 mb-1">
                  REF ID: CR-{p.id.toString().padStart(6, "0")}
                </div>
                <div className="small text-muted">Date: {formatDate(p.created_at)}</div>
              </div>
            </div>

            <div className="report-section-title">1. Patient Information</div>
            <div className="row g-2 mb-3 small">
              <div className="col-sm-4">
                <span className="text-muted">Full Name:</span>{" "}
                <strong className="text-dark">{p.patient_name}</strong>
              </div>
              <div className="col-sm-4">
                <span className="text-muted">Age / Sex:</span>{" "}
                <strong className="text-dark">
                  {p.age} years / {p.sex === 1 ? "Male" : "Female"}
                </strong>
              </div>
              <div className="col-sm-4">
                <span className="text-muted">Patient ID:</span>{" "}
                <strong className="text-dark">#{p.user_id}</strong>
              </div>
              <div className="col-sm-6">
                <span className="text-muted">Email Contact:</span>{" "}
                <strong className="text-dark">{p.patient_email || "N/A"}</strong>
              </div>
              <div className="col-sm-6">
                <span className="text-muted">Assessment Timestamp:</span>{" "}
                <strong className="text-dark">{formatDate(p.created_at)}</strong>
              </div>
            </div>

            <div className="report-section-title">2. Cardiovascular Biomarkers</div>
            <table className="table table-bordered table-sm mb-4 small align-middle">
              <thead className="table-light">
                <tr>
                  <th>Biomarker / Clinical Parameter</th>
                  <th>Observed Value</th>
                  <th>Normal / Reference Range</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Resting Blood Pressure (trestbps)</td>
                  <td><strong>{p.trestbps} mm Hg</strong></td>
                  <td className="text-muted">&lt; 120 mm Hg</td>
                </tr>
                <tr>
                  <td>Serum Cholesterol (chol)</td>
                  <td><strong>{p.chol} mg/dl</strong></td>
                  <td className="text-muted">&lt; 200 mg/dl</td>
                </tr>
                <tr>
                  <td>Maximum Heart Rate (thalach)</td>
                  <td><strong>{p.thalach} bpm</strong></td>
                  <td className="text-muted">60 – 100 bpm resting / 140+ peak</td>
                </tr>
                <tr>
                  <td>Chest Pain Type (cp)</td>
                  <td><strong>{getChestPainDesc(p.cp)}</strong></td>
                  <td className="text-muted">Non-anginal / Asymptomatic</td>
                </tr>
                <tr>
                  <td>Fasting Blood Sugar &gt; 120 mg/dl (fbs)</td>
                  <td><strong>{p.fbs === 1 ? "True (>120)" : "False (≤120)"}</strong></td>
                  <td className="text-muted">&le; 100 mg/dl fasting</td>
                </tr>
                <tr>
                  <td>Resting ECG (restecg)</td>
                  <td><strong>Type {p.restecg}</strong></td>
                  <td className="text-muted">Normal (0)</td>
                </tr>
                <tr>
                  <td>Exercise Induced Angina (exang)</td>
                  <td><strong>{p.exang === 1 ? "Yes (Positive)" : "No (Negative)"}</strong></td>
                  <td className="text-muted">No (0)</td>
                </tr>
                <tr>
                  <td>ST Depression induced by exercise (oldpeak)</td>
                  <td><strong>{p.oldpeak}</strong></td>
                  <td className="text-muted">&lt; 1.0</td>
                </tr>
                <tr>
                  <td>Slope of Peak Exercise ST (slope)</td>
                  <td><strong>{getSlopeDesc(p.slope)}</strong></td>
                  <td className="text-muted">Upsloping (2)</td>
                </tr>
                <tr>
                  <td>Number of Major Fluoroscopy Vessels (ca)</td>
                  <td><strong>{p.ca}</strong></td>
                  <td className="text-muted">0 vessels</td>
                </tr>
                <tr>
                  <td>Thalassemia (thal)</td>
                  <td><strong>{getThalDesc(p.thal)}</strong></td>
                  <td className="text-muted">Normal (2)</td>
                </tr>
              </tbody>
            </table>

            <div className="report-section-title">3. Machine Learning Predictive Analysis</div>
            <div className="row g-3 mb-4">
              <div className="col-sm-4">
                <div className="p-3 border rounded-3 bg-light text-center">
                  <div className="small text-muted fw-semibold mb-1">KNN Pipeline (Calibrated)</div>
                  <div className={isKnnHigh ? "fw-bold text-danger fs-5" : "fw-bold text-success fs-5"}>
                    {p.knn_prediction || (isHighRisk ? "High Risk" : "Low Risk")}
                  </div>
                  <div className="text-muted" style={{ fontSize: "11px" }}>
                    {formatProb(p.knn_probability)
                      ? `P(Disease): ${formatProb(p.knn_probability)}`
                      : "Manhattan weighted proximity"}
                  </div>
                </div>
              </div>

              <div className="col-sm-4">
                <div className="p-3 border rounded-3 bg-light text-center">
                  <div className="small text-muted fw-semibold mb-1">SVM Pipeline (Calibrated)</div>
                  <div className={isSvmHigh ? "fw-bold text-danger fs-5" : "fw-bold text-success fs-5"}>
                    {p.svm_prediction || (isHighRisk ? "High Risk" : "Low Risk")}
                  </div>
                  <div className="text-muted" style={{ fontSize: "11px" }}>
                    {formatProb(p.svm_probability)
                      ? `P(Disease): ${formatProb(p.svm_probability)}`
                      : "RBF kernel hyperplane"}
                  </div>
                </div>
              </div>

              <div className="col-sm-4">
                <div
                  className={`p-3 border rounded-3 text-center ${
                    isHighRisk ? "bg-danger-subtle border-danger" : "bg-success-subtle border-success"
                  }`}
                >
                  <div className="small fw-semibold text-dark mb-1">Final Screening Consensus</div>
                  <div className={`fw-bolder fs-5 ${isHighRisk ? "text-danger" : "text-success"}`}>
                    {isHighRisk ? "HIGH RISK" : "LOW RISK"}
                  </div>
                  <div className="text-muted" style={{ fontSize: "11px" }}>
                    {formatProb(p.consensus_probability)
                      ? `Mean P(Disease): ${formatProb(p.consensus_probability)}`
                      : "Safety consensus rule"}
                  </div>
                </div>
              </div>
            </div>

            <div className="report-section-title">4. Attending Physician Remarks &amp; Prescription</div>
            <div className="p-3 border rounded-3 bg-white mb-4">
              {reportData.latest_note ? (
                <div>
                  <div className="small text-muted mb-2">
                    Recorded by <strong>👨‍⚕️ {reportData.latest_note.doctor_name}</strong> (
                    {reportData.latest_note.specialization || "Cardiologist"}) on{" "}
                    {formatDate(reportData.latest_note.date)}:
                  </div>
                  <p className="fw-semibold text-dark mb-0" style={{ whiteSpace: "pre-line" }}>
                    {reportData.latest_note.notes}
                  </p>
                </div>
              ) : (
                <p className="text-muted small fst-italic mb-0">
                  No physician remarks recorded yet for this patient.
                </p>
              )}
            </div>

            <div className="no-print mb-4 p-3 bg-light border rounded-3">
              <label className="form-label small fw-bold text-muted" htmlFor="report-note-input">
                Add / Append Physician Remarks to this Report:
              </label>
              {noteErr && (
                <div className="alert alert-danger py-1 px-2 small mb-2" role="alert">{noteErr}</div>
              )}
              <form onSubmit={handleAddNoteToReport} className="d-flex gap-2">
                <input
                  id="report-note-input"
                  type="text"
                  className="form-control form-control-sm"
                  placeholder="e.g. Advise follow-up echocardiogram in 3 months..."
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                />
                <button
                  type="submit"
                  className="btn btn-primary btn-sm px-3"
                  disabled={savingNote}
                >
                  {savingNote ? "Saving..." : "Append Remark"}
                </button>
              </form>
            </div>

            <div className="pt-4 mt-4 border-top d-flex justify-content-between align-items-end">
              <div>
                <div className="small text-muted">Diagnostic System:</div>
                <div className="small fw-semibold text-dark">
                  Heart Disease Screening Support System
                </div>
                <div className="text-muted" style={{ fontSize: "11px" }}>
                  Screening aid only, not a medical diagnosis.
                </div>
              </div>
              <div className="text-center" style={{ minWidth: "220px" }}>
                <div
                  style={{
                    fontFamily: "cursive",
                    fontSize: "20px",
                    color: "#1e3a8a",
                    borderBottom: "1px solid #94a3b8",
                    paddingBottom: "4px"
                  }}
                >
                  {reportData.latest_note?.doctor_name || currentDoctorName}
                </div>
                <div className="small fw-bold text-dark mt-1">
                  {reportData.latest_note?.doctor_name || currentDoctorName}
                </div>
                <div className="text-muted" style={{ fontSize: "11.5px" }}>
                  {reportData.latest_note?.specialization || doctorSpecialization}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default DoctorReports;
