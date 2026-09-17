import { useState } from "react";
import axios from "axios";
import { useNavigate, Link } from "react-router-dom";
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

    setLoading(true);
    setErrorMsg("");
    setSuccessMsg("");

    try {
      await axios.post("http://127.0.0.1:5000/api/doctor/register", form);
      setSuccessMsg("Doctor profile created successfully! Redirecting to doctor sign in...");
      setTimeout(() => {
        navigate("/doctor/login");
      }, 1500);
    } catch (error) {
      console.error("Doctor registration failed:", error);
      setErrorMsg(
        error.response?.data?.error ||
          "Registration failed. A doctor with this ID or Email may already exist."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page-wrapper">
      <div className="register-card-container">
        {/* Header */}
        <div className="login-header">
          <div className="login-brand-icon">
            🏥
          </div>
          <h1 className="login-title">Doctor & Clinic Registration</h1>
          <p className="login-subtitle">
            Register your clinical profile to access patient risk monitoring & reports
          </p>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 px-3 small mb-3 rounded-2" role="alert">
            {errorMsg}
          </div>
        )}

        {successMsg && (
          <div className="alert alert-success py-2 px-3 small mb-3 rounded-2" role="alert">
            {successMsg}
          </div>
        )}

        <form onSubmit={handleRegister}>
          <div className="row g-3">
            <div className="col-md-6">
              <label className="login-label">Doctor ID / Medical License *</label>
              <input
                className="login-input"
                name="doctor_id"
                placeholder="e.g. DOC-2026-02"
                value={form.doctor_id}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label">Full Name *</label>
              <input
                className="login-input"
                name="name"
                placeholder="e.g. Dr. Samir Sharma"
                value={form.name}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label">Official Email *</label>
              <input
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
              <label className="login-label">Password *</label>
              <input
                className="login-input"
                name="password"
                type="password"
                placeholder="Create secure password"
                value={form.password}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label">Medical Specialization *</label>
              <input
                className="login-input"
                name="specialization"
                placeholder="e.g. Cardiologist"
                value={form.specialization}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-md-6">
              <label className="login-label">Clinic / Hospital Name *</label>
              <input
                className="login-input"
                name="clinic_hospital"
                placeholder="e.g. Heart Care Hospital"
                value={form.clinic_hospital}
                onChange={handleChange}
                required
              />
            </div>

            <div className="col-12">
              <label className="login-label">Contact Phone Number *</label>
              <input
                className="login-input"
                name="phone"
                placeholder="+977-XXXXXXXXXX"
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
            {loading ? "Registering Doctor..." : "Complete Doctor Registration"}
          </button>
        </form>

        <div className="text-center mt-3 pt-3 border-top">
          <span className="text-muted small">
            Already registered?{" "}
            <Link to="/doctor/login" className="fw-semibold text-primary">
              Sign In to Doctor Console
            </Link>
          </span>
          <div className="mt-2">
            <Link to="/" className="text-muted small text-decoration-none">
              ← Return to Patient Portal
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DoctorRegister;
