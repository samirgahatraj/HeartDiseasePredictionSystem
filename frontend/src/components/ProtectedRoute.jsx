import { Navigate, useLocation } from "react-router-dom";

/**
 * ProtectedRoute Component
 * Guards routes by checking authentication status and verifying user role.
 * 
 * @param {Array} allowedRoles - List of authorized roles, e.g. ['patient'], ['doctor'], ['admin']
 * @param {JSX.Element} children - Child component to render if authorized
 */
function ProtectedRoute({ allowedRoles = [], children }) {
  const location = useLocation();

  const token = localStorage.getItem("token");
  const role = (localStorage.getItem("role") || "").toLowerCase().trim();

  // 1. If not authenticated, redirect to Login
  if (!token) {
    return <Navigate to="/" state={{ from: location }} replace />;
  }

  // 2. If roles are specified and user's role does not match
  if (allowedRoles.length > 0 && !allowedRoles.map((r) => r.toLowerCase()).includes(role)) {
    // Redirect to the user's appropriate authorized home
    if (role === "doctor") {
      return <Navigate to="/doctor/dashboard" replace />;
    }
    if (role === "admin") {
      return <Navigate to="/admin/dashboard" replace />;
    }
    return <Navigate to="/dashboard" replace />;
  }

  // 3. User is authorized
  return children;
}

export default ProtectedRoute;
