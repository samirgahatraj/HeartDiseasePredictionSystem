import { BrowserRouter, Routes, Route } from "react-router-dom";

import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Prediction from "./pages/Prediction.jsx";
import History from "./pages/History.jsx";
import Feedback from "./pages/Feedback.jsx";

function App() {

  return (

    <BrowserRouter>

      <Routes>

        <Route path="/" element={<Login />} />

        <Route path="/register" element={<Register />} />

        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/prediction" element={<Prediction />} />

        <Route path="/history" element={<History />} />

        <Route path="/feedback" element={<Feedback />} />

      </Routes>

    </BrowserRouter>

  );

}


export default App;