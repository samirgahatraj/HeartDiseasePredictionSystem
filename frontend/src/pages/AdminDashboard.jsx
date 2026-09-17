import { useState, useEffect } from "react";
import axios from "axios";
import Navbar from "../components/Navbar.jsx";
import "./Dashboard.css";

function AdminDashboard() {
  const [users, setUsers] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [searchTerm, setSearchTerm] = useState("");

  const fetchAdminData = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const response = await axios.get("http://127.0.0.1:5000/api/admin/users");
      setUsers(response.data.users || []);
      setDoctors(response.data.doctors || []);
    } catch (err) {
      console.error("Failed to load admin data:", err);
      setErrorMsg(
        err.response?.data?.message ||
        err.response?.data?.error ||
        "Could not load administration records. Please verify administrator permissions."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAdminData();
  }, []);

  // Filter users by search term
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
        {/* Welcome Header */}
        <div className="dash-welcome-header">
          <div>
            <span className="dash-welcome-badge">🛡️ Clinic Administration</span>
            <h1 className="dash-welcome-title">Security & User Management Console</h1>
            <p className="dash-welcome-subtitle">
              Manage system access, review registered roles, and audit security compliance.
            </p>
          </div>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 px-3 small mb-4 rounded-3" role="alert">
            {errorMsg}
          </div>
        )}

        {/* Overview Stats */}
        <div className="row g-3 mb-4">
          <div className="col-12 col-sm-6 col-lg-3">
            <div className="card border-0 shadow-sm rounded-3 p-3 bg-white h-100">
              <div className="d-flex justify-content-between align-items-center mb-1">
                <span className="text-muted small fw-medium">Registered Patients</span>
                <span className="fs-5">👤</span>
              </div>
              <h2 className="fs-3 fw-bold mb-0 text-dark">
                {users.filter((u) => u.role === "patient").length}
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
                <span className="text-muted small fw-medium">Admin Accounts</span>
                <span className="fs-5">🛡️</span>
              </div>
              <h2 className="fs-3 fw-bold mb-0 text-secondary">
                {users.filter((u) => u.role === "admin").length}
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
                RBAC & Hashing Active
              </span>
            </div>
          </div>
        </div>

        {/* User Search & Filter */}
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
                onClick={fetchAdminData}
                disabled={loading}
              >
                {loading ? "Refreshing..." : "🔄 Refresh User Directory"}
              </button>
            </div>
          </div>
        </div>

        {/* Doctors Directory Table */}
        <div className="card border-0 shadow-sm rounded-3 p-3 bg-white mb-4">
          <h2 className="fs-5 fw-bold mb-3 text-dark">Clinicians & Medical Staff</h2>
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

        {/* Patients & Admins Directory Table */}
        <div className="card border-0 shadow-sm rounded-3 p-3 bg-white">
          <h2 className="fs-5 fw-bold mb-3 text-dark">Registered Patients & Administrators</h2>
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
