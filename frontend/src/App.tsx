import { Routes, Route } from "react-router-dom";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import JoinHospital from "./pages/JoinHospital";
import RegisterHospital from "./pages/RegisterHospital";
import ForgotPassword from "./pages/ForgotPassword";
import ResetPassword from "./pages/ResetPassword";
import Dashboard from "./pages/Dashboard";
import Patients from "./pages/Patients";
import MultiAgentCenter from "./pages/MultiAgentCenter";
import XAICenter from "./pages/XAICenter";
import DataIntegration from "./pages/DataIntegration";
import RLEngine from "./pages/RLEngine";
import Safety from "./pages/Safety";
import Profile from "./pages/Profile";
import NotFound from "./pages/NotFound";
import Forbidden from "./pages/Forbidden";
import ProtectedRoute from "./routes/ProtectedRoute";
import RoleGuard from "./routes/RoleGuard";
import DashboardLayout from "./layouts/DashboardLayout";

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/signup/join" element={<JoinHospital />} />
      <Route path="/register-hospital" element={<RegisterHospital />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/403" element={<Forbidden />} />

      {/* Protected */}
      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/patients" element={<Patients />} />
          <Route path="/multi-agent-center" element={<MultiAgentCenter />} />
          <Route path="/xai" element={<XAICenter />} />
          <Route element={<RoleGuard allow={["HOSPITAL_ADMIN", "DATA_MANAGER"]} />}>
            <Route path="/data-integration" element={<DataIntegration />} />
          </Route>
          <Route path="/rl-engine" element={<RLEngine />} />
          <Route path="/safety" element={<Safety />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
