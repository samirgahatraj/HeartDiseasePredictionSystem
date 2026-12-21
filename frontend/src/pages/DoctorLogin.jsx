import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import apiClient, { API_BASE_URL } from "../api/client";
import "./Login.css";

function DoctorLogin() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    identifier: "",
    password: ""
  });
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    if (errorMsg) setErrorMsg("");
  };

  const demoAutofillEnabled = import.meta.env.VITE_ENABLE_DEMO_AUTOFILL === "true";

  const handleQuickFill = () => {
    setForm({
      identifier: "dr.samir@cardio.org",
      password: "doctorPassword123"
    });
    setErrorMsg("");
  };

  const handleLogin = async (e) => {
    e.preventDefault();

    if (!form.identifier || !form.password) {
      setErrorMsg("Please enter your Doctor ID or Email and password.");
      return;
    }

    setLoading(true);
    setErrorMsg("");

    try {
      const response = await apiClient.post("/api/doctor/login", {
        email: form.identifier,
        password: form.password
      });

      const doc = response.data;
      if (doc.token) {
        localStorage.setItem("token", doc.token);
      }
      localStorage.setItem("user_id", doc.id);
      localStorage.setItem("id", doc.id);
      localStorage.setItem("doctor_id", doc.doctor_id);
      localStorage.setItem("name", doc.name);
      localStorage.setItem("email", doc.email);
      localStorage.setItem("role", "doctor");
      localStorage.setItem("specialization", doc.specialization);
      localStorage.setItem("clinic_hospital", doc.clinic_hospital);

      navigate("/doctor/dashboard");
    } catch (error) {
      console.error("Doctor login failed:", error);
      let msg = "Invalid Doctor ID/Email or password.";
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
      <div className="login-card-container">
        <div className="login-header">
          <div className="login-brand-icon">
            👨‍⚕️
          </div>
          <h1 className="login-title">Doctor & Clinic Portal</h1>
          <p className="login-subtitle">
            Sign in with your accredited Doctor ID or Clinic Email
          </p>
        </div>

        {errorMsg && (
          <div className="alert alert-danger py-2 px-3 small mb-3 rounded-2" role="alert">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleLogin}>
          <div className="login-form-group">
            <label className="login-label" htmlFor="doc-login-id">Doctor ID or Email</label>
            <input
              id="doc-login-id"
              className="login-input"
              name="identifier"
              type="text"
              placeholder="e.g. DOC-2026-01 or dr.samir@cardio.org"
              value={form.identifier}
              onChange={handleChange}
              required
              autoComplete="username"
            />
          </div>

          <div className="login-form-group">
            <label className="login-label" htmlFor="doc-login-pw">Password</label>
            <input
              id="doc-login-pw"
              className="login-input"
              name="password"
              type="password"
              placeholder="Enter your password"
              value={form.password}
              onChange={handleChange}
              required
              autoComplete="current-password"
            />
          </div>

          <button
            type="submit"
            className="btn-login-submit"
            disabled={loading}
          >
            {loading ? "Authenticating Doctor..." : "Sign In to Clinic Console"}
          </button>
        </form>

        {demoAutofillEnabled && (
          <div className="demo-credentials-box">
            <div>
              <span>Demo: </span>
              <strong>dr.samir@cardio.org</strong>
            </div>
            <button
              type="button"
              className="btn-quick-fill"
              onClick={handleQuickFill}
            >
              Autofill
            </button>
          </div>
        )}

        <div className="text-center mt-3 pt-3 border-top">
          <div className="text-muted small mb-2">
            Doctor accounts are created by Clinic Administrators.
          </div>
          <Link to="/" className="text-muted small text-decoration-none">
            ← Return to Main Portal
          </Link>
        </div>
      </div>
    </div>
  );
}

export default DoctorLogin;
