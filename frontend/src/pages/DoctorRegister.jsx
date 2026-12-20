import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import apiClient, { API_BASE_URL } from "../api/client";
import "./Login.css";

function DoctorRegister() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    doctor_id: "",
    name: "",
    email: "",
    password: "",
    specialization: "",
    clinic_hospital: "",
    phone: ""
  });

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    if (errorMsg) setErrorMsg("");
  };

  const handleRegister = async (e) => {
    e.preventDefault();

    if (
      !form.doctor_id ||
      !form.name ||
      !form.email ||
      !form.password ||
      !form.specialization ||
      !form.clinic_hospital ||
      !form.phone
    ) {
      setErrorMsg("Please fill in all clinical registration fields.");
      return;
    }

    if (form.password.length < 8) {
      setErrorMsg("Password must be at least 8 characters long.");
      return;
    }

    setLoading(true);
    setErrorMsg("");
    setSuccessMsg("");

    try {
      await apiClient.post("/api/doctor/register", form);
      setSuccessMsg("Doctor profile provisioned successfully! Returning to Admin Console...");
      setTimeout(() => {
        navigate("/admin/dashboard");
      }, 1500);
    } catch (error) {
      console.error("Doctor registration failed:", error);
      let msg = "Registration failed. A doctor with this ID or Email may already exist.";
      if (!error.response) {
        msg = `Cannot connect to server (${API_BASE_URL}). Please ensure the Flask backend is running.`;
      } else {
        msg = error.response?.data?.error || error.response?.data?.message || msg;
      }
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page-wrapper">
      <div className="register-card-container">
        <div className="login-header">
          <div className="login-brand-icon">
            🏥
          </div>
          <h1 className="login-title">Provision Doctor Account</h1>
          <p className="login-subtitle">
            Administrator-authorized physician onboarding
          </p>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 px-3 small mb-3 rounded-2" role="alert">
            {errorMsg}
          </div>
        )}

        {successMsg && (
          <div className="alert alert-success py-2 px-3 small mb-3 rounded-2" role="status">
            {successMsg}
          </div>
        )}

        <form onSubmit={handleRegister}>
          <div className="row g-3">
            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-id">Doctor ID / Medical License *</label>
              <input
                id="doc-id"
                className="login-input"
                name="doctor_id"
                placeholder="e.g. DOC-2026-02"
                value={form.doctor_id}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-name">Full Name *</label>
              <input
                id="doc-name"
                className="login-input"
                name="name"
                placeholder="e.g. Dr. Samir Sharma"
                value={form.name}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-email">Official Email *</label>
              <input
                id="doc-email"
                className="login-input"
                name="email"
                type="email"
                placeholder="doctor@cardio.org"
                value={form.email}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-pw">Password (min 8 chars) *</label>
              <input
                id="doc-pw"
                className="login-input"
                name="password"
                type="password"
                placeholder="Minimum 8 characters"
                minLength={8}
                value={form.password}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-spec">Medical Specialization *</label>
              <input
                id="doc-spec"
                className="login-input"
                name="specialization"
                placeholder="e.g. Cardiologist"
                value={form.specialization}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label" htmlFor="doc-clinic">Clinic / Hospital Name *</label>
              <input
                id="doc-clinic"
                className="login-input"
                name="clinic_hospital"
                placeholder="e.g. Heart Care Hospital"
                value={form.clinic_hospital}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-12">
              <label className="login-label" htmlFor="doc-phone">Contact Phone Number *</label>
              <input
                id="doc-phone"
                className="login-input"
                name="phone"
                placeholder="+977-9800000000"
                value={form.phone}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <button
            type="submit"
            className="btn-login-submit mt-3"
            disabled={loading}
          >
            {loading ? "Provisioning Doctor..." : "Provision Doctor Account"}
          </button>
        </form>

        <div className="text-center mt-3 pt-3 border-top">
          <Link to="/admin/dashboard" className="text-muted small text-decoration-none">
            ← Return to Admin Console
          </Link>
        </div>
      </div>
    </div>
  );
}

export default DoctorRegister;
