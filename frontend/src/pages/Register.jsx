import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import apiClient, { API_BASE_URL } from "../api/client";
import "./Login.css";

function Register() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: ""
  });

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
    if (errorMsg) setErrorMsg("");
  };

  const registerUser = async (e) => {
    e.preventDefault();

    if (!form.name.trim() || !form.email.trim() || !form.password) {
      setErrorMsg("Please fill in all registration fields.");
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
      const response = await apiClient.post("/api/register", {
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password
      });
      setSuccessMsg(response.data.message || "Registration successful! Redirecting to sign in...");
      setTimeout(() => {
        navigate("/");
      }, 1500);
    } catch (error) {
      console.error("Registration error:", error);
      let msg = "Registration failed. Email may already be in use.";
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
            ❤️
          </div>
          <h1 className="login-title">Create Patient Account</h1>
          <p className="login-subtitle">
            Sign up to track and evaluate cardiovascular risk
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

        <form onSubmit={registerUser}>
          <div className="login-form-group">
            <label className="login-label" htmlFor="reg-name">Full Name</label>
            <input
              id="reg-name"
              className="login-input"
              name="name"
              type="text"
              placeholder="e.g. Samir Sharma"
              value={form.name}
              onChange={handleChange}
              minLength={2}
              maxLength={100}
              required
              autoComplete="name"
            />
          </div>

          <div className="login-form-group">
            <label className="login-label" htmlFor="reg-email">Email Address</label>
            <input
              id="reg-email"
              className="login-input"
              name="email"
              type="email"
              placeholder="name@example.com"
              value={form.email}
              onChange={handleChange}
              required
              autoComplete="email"
            />
          </div>

          <div className="login-form-group">
            <label className="login-label" htmlFor="reg-password">
              Password <span className="text-muted fw-normal">(minimum 8 characters)</span>
            </label>
            <input
              id="reg-password"
              className="login-input"
              name="password"
              type="password"
              placeholder="Create a password (8+ chars)"
              value={form.password}
              onChange={handleChange}
              minLength={8}
              maxLength={128}
              required
              autoComplete="new-password"
            />
          </div>

          <button
            type="submit"
            className="btn-login-submit"
            disabled={loading}
          >
            {loading ? "Creating Account..." : "Create Account"}
          </button>
        </form>

        <div className="text-center mt-3 pt-3 border-top">
          <span className="text-muted small">
            Already have an account?{" "}
            <Link to="/" className="fw-semibold text-primary">
              Sign In
            </Link>
          </span>
          <div className="mt-2 text-muted small">
            Clinicians: Doctor accounts are provisioned by your Clinic Administrator.
          </div>
        </div>
      </div>
    </div>
  );
}

export default Register;
