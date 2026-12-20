import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Prediction from "./pages/Prediction.jsx";
import History from "./pages/History.jsx";
import Feedback from "./pages/Feedback.jsx";

// Doctor / Clinic Module Pages
import DoctorLogin from "./pages/DoctorLogin.jsx";
import DoctorRegister from "./pages/DoctorRegister.jsx";
import DoctorDashboard from "./pages/DoctorDashboard.jsx";
import PatientList from "./pages/PatientList.jsx";
import PatientDetails from "./pages/PatientDetails.jsx";
import DoctorReports from "./pages/DoctorReports.jsx";

// Admin Module Page
import AdminDashboard from "./pages/AdminDashboard.jsx";

// Protected Route Guard
import ProtectedRoute from "./components/ProtectedRoute.jsx";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public Authentication Routes */}
        <Route path="/" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/doctor/login" element={<DoctorLogin />} />

        {/* Admin-only Doctor Provisioning Route */}
        <Route
          path="/doctor/register"
          element={
            <ProtectedRoute allowedRoles={["admin"]}>
              <DoctorRegister />
            </ProtectedRoute>
          }
        />

        {/* Patient Protected Routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute allowedRoles={["patient"]}>
              <Dashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/prediction"
          element={
            <ProtectedRoute allowedRoles={["patient"]}>
              <Prediction />
            </ProtectedRoute>
          }
        />
        <Route
          path="/history"
          element={
            <ProtectedRoute allowedRoles={["patient"]}>
              <History />
            </ProtectedRoute>
          }
        />
        <Route
          path="/feedback"
          element={
            <ProtectedRoute allowedRoles={["patient"]}>
              <Feedback />
            </ProtectedRoute>
          }
        />

        {/* Doctor & Clinic Protected Routes */}
        <Route
          path="/doctor/dashboard"
          element={
            <ProtectedRoute allowedRoles={["doctor"]}>
              <DoctorDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/doctor/patients"
          element={
            <ProtectedRoute allowedRoles={["doctor"]}>
              <PatientList />
            </ProtectedRoute>
          }
        />
        <Route
          path="/doctor/patients/:id"
          element={
            <ProtectedRoute allowedRoles={["doctor"]}>
              <PatientDetails />
            </ProtectedRoute>
          }
        />
        <Route
          path="/doctor/reports"
          element={
            <ProtectedRoute allowedRoles={["doctor"]}>
              <DoctorReports />
            </ProtectedRoute>
          }
        />
        <Route
          path="/doctor/reports/:id"
          element={
            <ProtectedRoute allowedRoles={["doctor"]}>
              <DoctorReports />
            </ProtectedRoute>
          }
        />

        {/* Clinic Admin Protected Route */}
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute allowedRoles={["admin"]}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />

        {/* Fallback Route */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
