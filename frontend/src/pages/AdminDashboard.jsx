import { useState, useEffect, useCallback } from "react";
import apiClient from "../api/client";
import Navbar from "../components/Navbar.jsx";
import "./Dashboard.css";

function AdminDashboard() {
  const [users, setUsers] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [searchTerm, setSearchTerm] = useState("");

  // Provision Doctor state
  const [docForm, setDocForm] = useState({
    doctor_id: "",
    name: "",
    email: "",
    password: "",
    specialization: "",
    clinic_hospital: "",
    phone: ""
  });
  const [docStatus, setDocStatus] = useState(null);
  const [creatingDoc, setCreatingDoc] = useState(false);

  // Doctor-Patient Assignment state
  const [assignDoctorId, setAssignDoctorId] = useState("");
  const [assignPatientId, setAssignPatientId] = useState("");
  const [assignStatus, setAssignStatus] = useState(null);
  const [creatingAssign, setCreatingAssign] = useState(false);

  const loadAdminData = useCallback(async () => {
    const response = await apiClient.get("/api/admin/users");
    setUsers(response.data.users || []);
    setDoctors(response.data.doctors || []);
    setAssignments(response.data.assignments || []);
  }, []);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .get("/api/admin/users")
      .then((response) => {
        if (!cancelled) {
          setUsers(response.data.users || []);
          setDoctors(response.data.doctors || []);
          setAssignments(response.data.assignments || []);
          setErrorMsg("");
        }
      })
      .catch((err) => {
        if (!cancelled) {
          console.error("Failed to load admin data:", err);
          setErrorMsg(
            err.response?.data?.message ||
            err.response?.data?.error ||
            "Could not load administration records. Please verify administrator permissions."
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleRefresh = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      await loadAdminData();
    } catch (err) {
      setErrorMsg(
        err.response?.data?.message ||
        err.response?.data?.error ||
        "Could not refresh administration records."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDoctor = async (e) => {
    e.preventDefault();
    setDocStatus(null);
    setCreatingDoc(true);
    try {
      const res = await apiClient.post("/api/doctor/register", docForm);
      setDocStatus({ type: "success", text: res.data.message || "Doctor provisioned." });
      setDocForm({
        doctor_id: "",
        name: "",
        email: "",
        password: "",
        specialization: "",
        clinic_hospital: "",
        phone: ""
      });
      await loadAdminData();
    } catch (err) {
      setDocStatus({
        type: "danger",
        text: err.response?.data?.error || err.response?.data?.message || "Failed to provision doctor."
      });
    } finally {
      setCreatingDoc(false);
    }
  };

  const handleAssignPatient = async (e) => {
    e.preventDefault();
    setAssignStatus(null);
    if (!assignDoctorId || !assignPatientId) {
      setAssignStatus({ type: "danger", text: "Please select both a doctor and a patient." });
      return;
    }
    setCreatingAssign(true);
    try {
      const res = await apiClient.post("/api/admin/assignments", {
        doctor_id: Number(assignDoctorId),
        patient_id: Number(assignPatientId)
      });
      setAssignStatus({ type: "success", text: res.data.message || "Patient assigned." });
      setAssignDoctorId("");
      setAssignPatientId("");
      await loadAdminData();
    } catch (err) {
      setAssignStatus({
        type: "danger",
        text: err.response?.data?.error || err.response?.data?.message || "Failed to assign patient."
      });
    } finally {
      setCreatingAssign(false);
    }
  };

  const handleDeleteAssignment = async (assignmentId) => {
    setAssignStatus(null);
    try {
      await apiClient.delete(`/api/admin/assignments/${assignmentId}`);
      setAssignStatus({ type: "success", text: "Assignment removed." });
      await loadAdminData();
    } catch (err) {
      setAssignStatus({
        type: "danger",
        text: err.response?.data?.error || "Failed to remove assignment."
      });
    }
  };

  const patientsOnly = users.filter((u) => u.role === "patient");

  const filteredUsers = users.filter(
    (u) =>
      u.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      u.email?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const filteredDoctors = doctors.filter(
    (d) =>
      d.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      d.email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      d.doctor_id?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="dash-page-wrapper">
      <Navbar />

      <main className="dash-main-container">
        <div className="dash-welcome-header">
          <div>
            <span className="dash-welcome-badge">🛡️ Clinic Administration</span>
            <h1 className="dash-welcome-title">Security &amp; User Management Console</h1>
            <p className="dash-welcome-subtitle">
              Provision accredited doctors, assign patients to clinicians, and audit system access.
            </p>
          </div>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 px-3 small mb-4 rounded-3" role="alert">
            {errorMsg}
          </div>
        )}

        <div className="row g-3 mb-4">
          <div className="col-12 col-sm-6 col-lg-3">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <div className="d-flex justify-content-between align-items-center mb-1">
                <span className="text-muted small fw-medium">Registered Patients</span>
                <span className="fs-5">👤</span>
              </div>
              <h2 className="fs-3 fw-bold mb-0 text-dark">
                {patientsOnly.length}
              </h2>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-lg-3">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <div className="d-flex justify-content-between align-items-center mb-1">
                <span className="text-muted small fw-medium">Attending Doctors</span>
                <span className="fs-5">👨‍⚕️</span>
              </div>
              <h2 className="fs-3 fw-bold mb-0 text-primary">
                {doctors.length}
              </h2>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-lg-3">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <div className="d-flex justify-content-between align-items-center mb-1">
                <span className="text-muted small fw-medium">Care Assignments</span>
                <span className="fs-5">🔗</span>
              </div>
              <h2 className="fs-3 fw-bold mb-0 text-secondary">
                {assignments.length}
              </h2>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-lg-3">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <div className="d-flex justify-content-between align-items-center mb-1">
                <span className="text-muted small fw-medium">Security Status</span>
                <span className="fs-5">🔒</span>
              </div>
              <span className="badge bg-success-subtle text-success border border-success-subtle px-2 py-1 align-self-start mt-2">
                JWT RBAC &amp; Scoped Care
              </span>
            </div>
          </div>
        </div>

        {/* Admin Provisioning & Assignment Panels */}
        <div className="row g-4 mb-4">
          <div className="col-lg-6">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <h2 className="fs-5 fw-bold mb-3 text-dark">Provision Accredited Doctor</h2>
              {docStatus && (
                <div className={`alert alert-${docStatus.type} py-2 px-3 small mb-3`} role="status">
                  {docStatus.text}
                </div>
              )}
              <form onSubmit={handleCreateDoctor}>
                <div className="row g-2">
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-id">Doctor ID *</label>
                    <input
                      id="adm-doc-id"
                      className="form-control form-control-sm"
                      placeholder="DOC-2026-02"
                      value={docForm.doctor_id}
                      onChange={(e) => setDocForm({ ...docForm, doctor_id: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-name">Full Name *</label>
                    <input
                      id="adm-doc-name"
                      className="form-control form-control-sm"
                      placeholder="Dr. Anita Rao"
                      value={docForm.name}
                      onChange={(e) => setDocForm({ ...docForm, name: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-email">Official Email *</label>
                    <input
                      id="adm-doc-email"
                      type="email"
                      className="form-control form-control-sm"
                      placeholder="doctor@cardio.org"
                      value={docForm.email}
                      onChange={(e) => setDocForm({ ...docForm, email: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-pw">Password (8+ chars) *</label>
                    <input
                      id="adm-doc-pw"
                      type="password"
                      minLength={8}
                      className="form-control form-control-sm"
                      placeholder="Minimum 8 chars"
                      value={docForm.password}
                      onChange={(e) => setDocForm({ ...docForm, password: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-spec">Specialization *</label>
                    <input
                      id="adm-doc-spec"
                      className="form-control form-control-sm"
                      placeholder="Cardiologist"
                      value={docForm.specialization}
                      onChange={(e) => setDocForm({ ...docForm, specialization: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-sm-6">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-clinic">Clinic / Hospital *</label>
                    <input
                      id="adm-doc-clinic"
                      className="form-control form-control-sm"
                      placeholder="Heart Care Center"
                      value={docForm.clinic_hospital}
                      onChange={(e) => setDocForm({ ...docForm, clinic_hospital: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-12">
                    <label className="form-label small fw-semibold" htmlFor="adm-doc-phone">Contact Phone *</label>
                    <input
                      id="adm-doc-phone"
                      className="form-control form-control-sm"
                      placeholder="+977-9800000002"
                      value={docForm.phone}
                      onChange={(e) => setDocForm({ ...docForm, phone: e.target.value })}
                      required
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  className="btn btn-primary btn-sm mt-3"
                  disabled={creatingDoc}
                >
                  {creatingDoc ? "Provisioning..." : "Create Doctor Account"}
                </button>
              </form>
            </div>
          </div>

          <div className="col-lg-6">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <h2 className="fs-5 fw-bold mb-3 text-dark">Assign Patient to Doctor</h2>
              {assignStatus && (
                <div className={`alert alert-${assignStatus.type} py-2 px-3 small mb-3`} role="status">
                  {assignStatus.text}
                </div>
              )}
              <form onSubmit={handleAssignPatient} className="row g-2 align-items-end mb-3">
                <div className="col-sm-5">
                  <label className="form-label small fw-semibold" htmlFor="assign-doc">Doctor</label>
                  <select
                    id="assign-doc"
                    className="form-select form-select-sm"
                    value={assignDoctorId}
                    onChange={(e) => setAssignDoctorId(e.target.value)}
                    required
                  >
                    <option value="">Select Doctor</option>
                    {doctors.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name} ({d.doctor_id})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="col-sm-5">
                  <label className="form-label small fw-semibold" htmlFor="assign-pat">Patient</label>
                  <select
                    id="assign-pat"
                    className="form-select form-select-sm"
                    value={assignPatientId}
                    onChange={(e) => setAssignPatientId(e.target.value)}
                    required
                  >
                    <option value="">Select Patient</option>
                    {patientsOnly.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} (#{p.id})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="col-sm-2">
                  <button
                    type="submit"
                    className="btn btn-primary btn-sm w-100"
                    disabled={creatingAssign}
                  >
                    {creatingAssign ? "..." : "Assign"}
                  </button>
                </div>
              </form>

              <div className="table-responsive" style={{ maxHeight: "220px", overflowY: "auto" }}>
                <table className="table table-sm table-hover align-middle mb-0 small">
                  <thead className="table-light">
                    <tr>
                      <th>Doctor</th>
                      <th>Assigned Patient</th>
                      <th className="text-end">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {assignments.length > 0 ? (
                      assignments.map((a) => (
                        <tr key={a.id}>
                          <td className="fw-semibold">{a.doctor_name} ({a.doctor_code})</td>
                          <td>{a.patient_name} ({a.patient_email})</td>
                          <td className="text-end">
                            <button
                              type="button"
                              className="btn btn-outline-danger btn-sm py-0 px-2"
                              onClick={() => handleDeleteAssignment(a.id)}
                            >
                              Unassign
                            </button>
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan="3" className="text-center text-muted py-2">
                          No doctor-patient assignments yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>

        <div className="card border-0 shadow-sm rounded-3 p-3 bg-white mb-4">
          <div className="row g-2 align-items-center">
            <div className="col-md-6">
              <input
                type="text"
                className="form-control form-control-sm"
                placeholder="Search accounts by name, email, or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <div className="col-md-6 text-md-end">
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary"
                onClick={handleRefresh}
                disabled={loading}
              >
                {loading ? "Refreshing..." : "🔄 Refresh User Directory"}
              </button>
            </div>
          </div>
        </div>

        <div className="card border-0 shadow-sm rounded-3 p-3 bg-white mb-4">
          <h2 className="fs-5 fw-bold mb-3 text-dark">Clinicians &amp; Medical Staff</h2>
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>Doctor ID</th>
                  <th>Name</th>
                  <th>Official Email</th>
                  <th>Specialization</th>
                  <th>Hospital / Clinic</th>
                  <th>Contact</th>
                  <th>Role</th>
                </tr>
              </thead>
              <tbody>
                {filteredDoctors.length > 0 ? (
                  filteredDoctors.map((doc) => (
                    <tr key={`doc-${doc.id}`}>
                      <td className="fw-semibold text-primary">{doc.doctor_id}</td>
                      <td className="fw-semibold">{doc.name}</td>
                      <td className="text-muted">{doc.email}</td>
                      <td>{doc.specialization}</td>
                      <td>{doc.clinic_hospital}</td>
                      <td className="text-muted">{doc.phone}</td>
                      <td>
                        <span className="badge bg-primary-subtle text-primary border border-primary-subtle">
                          Doctor
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="7" className="text-center text-muted py-3">
                      No clinician records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card border-0 shadow-sm rounded-3 p-3 bg-white">
          <h2 className="fs-5 fw-bold mb-3 text-dark">Registered Patients &amp; Administrators</h2>
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0 small">
              <thead className="table-light">
                <tr>
                  <th>User ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Account Created</th>
                </tr>
              </thead>
              <tbody>
                {filteredUsers.length > 0 ? (
                  filteredUsers.map((u) => (
                    <tr key={`user-${u.id}`}>
                      <td className="text-muted">#{u.id}</td>
                      <td className="fw-semibold">{u.name}</td>
                      <td className="text-muted">{u.email}</td>
                      <td>
                        <span
                          className={`badge ${
                            u.role === "admin"
                              ? "bg-dark text-white"
                              : "bg-success-subtle text-success border border-success-subtle"
                          }`}
                        >
                          {u.role ? u.role.toUpperCase() : "PATIENT"}
                        </span>
                      </td>
                      <td className="text-muted">
                        {u.created_at ? new Date(u.created_at).toLocaleDateString() : "—"}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="5" className="text-center text-muted py-3">
                      No user records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}

export default AdminDashboard;
