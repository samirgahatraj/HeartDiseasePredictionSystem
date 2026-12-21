import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import apiClient, { API_BASE_URL } from "../api/client";
import "./Login.css";

function Login() {
  const navigate = useNavigate();

  const [role, setRole] = useState("patient");
  const [form, setForm] = useState({
    email: "",
    password: ""
  });

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
    if (errorMessage) setErrorMessage("");
  };

  const demoAutofillEnabled = import.meta.env.VITE_ENABLE_DEMO_AUTOFILL === "true";

  const handleQuickFill = () => {
    if (role === "doctor") {
      setForm({
        email: "dr.samir@cardio.org",
        password: "doctorPassword123"
      });
    } else if (role === "admin") {
      setForm({
        email: "admin@cardio.org",
        password: "adminPassword123"
      });
    } else {
      setForm({
        email: "samir@gmail.com",
        password: "Patient@123"
      });
    }
    setErrorMessage("");
  };

  const loginUser = async (e) => {
    if (e) e.preventDefault();

    if (!form.email || !form.password) {
      setErrorMessage("Please enter both email/ID and password.");
      return;
    }

    setLoading(true);
    setErrorMessage("");

    try {
      if (role === "doctor") {
        const response = await apiClient.post("/api/doctor/login", {
          email: form.email,
          password: form.password
        });

        const data = response.data;
        localStorage.setItem("token", data.token);
        localStorage.setItem("user_id", data.id || data.user_id);
        localStorage.setItem("id", data.id || data.user_id);
        localStorage.setItem("doctor_id", data.doctor_id);
        localStorage.setItem("name", data.name);
        localStorage.setItem("email", data.email);
        localStorage.setItem("specialization", data.specialization);
        localStorage.setItem("clinic_hospital", data.clinic_hospital || "");
        localStorage.setItem("role", "doctor");

        navigate("/doctor/dashboard");
      } else if (role === "admin") {
        const response = await apiClient.post("/api/login", {
          email: form.email,
          password: form.password,
          role: "admin"
        });

        const data = response.data;
        localStorage.setItem("token", data.token);
        localStorage.setItem("user_id", data.user_id);
        localStorage.setItem("name", data.name);
        localStorage.setItem("email", data.email);
        localStorage.setItem("role", "admin");

        navigate("/admin/dashboard");
      } else {
        const response = await apiClient.post("/api/login", {
          email: form.email,
          password: form.password,
          role: "patient"
        });

        const data = response.data;
        localStorage.setItem("token", data.token);
        localStorage.setItem("user_id", data.user_id);
        localStorage.setItem("name", data.name);
        localStorage.setItem("email", data.email);
        localStorage.setItem("role", data.role || "patient");

        if (data.role === "admin") {
          navigate("/admin/dashboard");
        } else if (data.role === "doctor") {
          navigate("/doctor/dashboard");
        } else {
          navigate("/dashboard");
        }
      }
    } catch (error) {
      console.error("Login failed:", error);
      let msg = "Invalid credentials. Please check your details and try again.";
      if (!error.response) {
        msg = `Cannot connect to server (${API_BASE_URL}). Please ensure the Flask backend is running.`;
      } else {
        msg =
          error.response?.data?.message ||
          error.response?.data?.error ||
          msg;
      }
      setErrorMessage(msg);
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
          <h1 className="login-title">Heart Disease Prediction System</h1>
          <p className="login-subtitle">
            Clinical Decision Support & Risk Assessment
          </p>
        </div>

        <div className="role-toggle-container">
          <button
            type="button"
            className={`role-toggle-btn ${role === "patient" ? "active" : ""}`}
            onClick={() => {
              setRole("patient");
              setErrorMessage("");
            }}
          >
            Patient
          </button>
          <button
            type="button"
            className={`role-toggle-btn ${role === "doctor" ? "active" : ""}`}
            onClick={() => {
              setRole("doctor");
              setErrorMessage("");
            }}
          >
            Doctor
          </button>
          <button
            type="button"
            className={`role-toggle-btn ${role === "admin" ? "active" : ""}`}
            onClick={() => {
              setRole("admin");
              setErrorMessage("");
            }}
          >
            Admin
          </button>
        </div>

        {errorMessage && (
          <div className="alert alert-danger py-2 px-3 small mb-3 rounded-2" role="alert">
            {errorMessage}
          </div>
        )}

        <form onSubmit={loginUser}>
          <div className="login-form-group">
            <label className="login-label" htmlFor="login-identifier">
              {role === "doctor"
                ? "Doctor ID or Email"
                : role === "admin"
                ? "Administrator Email"
                : "Email Address"}
            </label>
            <input
              id="login-identifier"
              className="login-input"
              name="email"
              type="text"
              placeholder={
                role === "doctor"
                  ? "DOC-2026-01 or email@clinic.org"
                  : role === "admin"
                  ? "admin@cardio.org"
                  : "name@example.com"
              }
              value={form.email}
              onChange={handleChange}
              required
              autoComplete="username"
            />
          </div>

          <div className="login-form-group">
            <label className="login-label" htmlFor="login-password">Password</label>
            <input
              id="login-password"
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
            {loading
              ? "Authenticating..."
              : role === "doctor"
              ? "Sign In to Clinic Console"
              : role === "admin"
              ? "Sign In to Admin Console"
              : "Sign In to Dashboard"}
          </button>
        </form>

        {demoAutofillEnabled && (
          <div className="demo-credentials-box">
            <div>
              <span>Demo: </span>
              <strong>
                {role === "doctor"
                  ? "dr.samir@cardio.org"
                  : role === "admin"
                  ? "admin@cardio.org"
                  : "samir@gmail.com"}
              </strong>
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
          {role === "doctor" ? (
            <span className="text-muted small">
              Physician accounts are provisioned by Clinic Administrators.{" "}
              <Link to="/doctor/login" className="fw-semibold">
                Dedicated Doctor Sign In
              </Link>
            </span>
          ) : role === "admin" ? (
            <span className="text-muted small">
              Clinic Administration Portal &bull; Protected Access
            </span>
          ) : (
            <span className="text-muted small">
              Don&apos;t have an account?{" "}
              <Link to="/register" className="fw-semibold">
                Register as Patient
              </Link>
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

export default Login;
