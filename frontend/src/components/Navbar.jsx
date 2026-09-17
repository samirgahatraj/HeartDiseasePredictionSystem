import { useNavigate, useLocation, Link } from "react-router-dom";
import "./Navbar.css";

function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();

  const role = (localStorage.getItem("role") || "patient").toLowerCase();
  const userName = localStorage.getItem("name") || (role === "doctor" ? "Doctor" : role === "admin" ? "Admin" : "Patient");
  const isDoctor = role === "doctor";
  const isAdmin = role === "admin";

  const handleLogout = () => {
    localStorage.clear();
    navigate("/");
  };

  const isActive = (path) => location.pathname === path;

  return (
    <header className="med-navbar">
      <div className="med-navbar-container">
        {/* Brand Logo */}
        <Link
          to={isAdmin ? "/admin/dashboard" : isDoctor ? "/doctor/dashboard" : "/dashboard"}
          className="med-nav-brand"
        >
          <div className="med-nav-logo-icon">
            ❤️
          </div>
          <span className="med-nav-title">
            Heart Disease Prediction System
          </span>
        </Link>

        {/* Menu Links */}
        <nav className="med-nav-links">
          {isAdmin ? (
            <>
              <Link
                to="/admin/dashboard"
                className={`med-nav-link ${isActive("/admin/dashboard") ? "active" : ""}`}
              >
                Admin Console
              </Link>
            </>
          ) : isDoctor ? (
            <>
              <Link
                to="/doctor/dashboard"
                className={`med-nav-link ${isActive("/doctor/dashboard") ? "active" : ""}`}
              >
                Dashboard
              </Link>
              <Link
                to="/doctor/patients"
                className={`med-nav-link ${isActive("/doctor/patients") ? "active" : ""}`}
              >
                Patients
              </Link>
              <Link
                to="/doctor/reports"
                className={`med-nav-link ${isActive("/doctor/reports") ? "active" : ""}`}
              >
                Reports
              </Link>
            </>
          ) : (
            <>
              <Link
                to="/dashboard"
                className={`med-nav-link ${isActive("/dashboard") ? "active" : ""}`}
              >
                Dashboard
              </Link>
              <Link
                to="/prediction"
                className={`med-nav-link ${isActive("/prediction") ? "active" : ""}`}
              >
                Prediction
              </Link>
              <Link
                to="/history"
                className={`med-nav-link ${isActive("/history") ? "active" : ""}`}
              >
                History
              </Link>
              <Link
                to="/feedback"
                className={`med-nav-link ${isActive("/feedback") ? "active" : ""}`}
              >
                Feedback
              </Link>
            </>
          )}

          {/* Profile pill */}
          <span className="med-nav-user-pill d-none d-sm-inline-flex">
            <span>{isAdmin ? "🛡️" : isDoctor ? "👨‍⚕️" : "👤"}</span>
            <span>
              {isAdmin
                ? `Admin: ${userName}`
                : isDoctor
                ? `Dr. ${userName.replace(/^dr\.?\s*/i, "")}`
                : userName}
            </span>
          </span>

          {/* Logout button */}
          <button
            type="button"
            className="med-nav-logout-btn"
            onClick={handleLogout}
            title="Log out of system"
          >
            Logout
          </button>
        </nav>
      </div>
    </header>
  );
}

export default Navbar;