import { useState } from "react";
import axios from "axios";
import { useNavigate, Link } from "react-router-dom";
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

    if (!form.name || !form.email || !form.password) {
      setErrorMsg("Please fill in all registration fields.");
      return;
    }

    setLoading(true);
    setErrorMsg("");
    setSuccessMsg("");

    try {
      const response = await axios.post("http://127.0.0.1:5000/register", form);
      setSuccessMsg(response.data.message || "Registration successful! Redirecting to sign in...");
      setTimeout(() => {
        navigate("/");
      }, 1500);
    } catch (error) {
      console.error("Registration error:", error);
      const msg =
        error.response?.data?.error ||
        error.response?.data?.message ||
        "Registration failed. Email may already be in use.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page-wrapper">
      <div className="login-card-container">
        {/* Header */}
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
          <div className="alert alert-success py-2 px-3 small mb-3 rounded-2" role="alert">
            {successMsg}
          </div>
        )}

        <form onSubmit={registerUser}>
          <div className="login-form-group">
            <label className="login-label">Full Name</label>
            <input
              className="login-input"
              name="name"
              type="text"
              placeholder="e.g. Samir Sharma"
              value={form.name}
              onChange={handleChange}
              required
              autoComplete="name"
            />
          </div>

          <div className="login-form-group">
            <label className="login-label">Email Address</label>
            <input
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
            <label className="login-label">Password</label>
            <input
              className="login-input"
              name="password"
              type="password"
              placeholder="Create a password"
              value={form.password}
              onChange={handleChange}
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
          <div className="mt-2">
            <Link to="/doctor/register" className="text-muted small text-decoration-none">
              Are you a physician? Register Doctor Profile →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Register;