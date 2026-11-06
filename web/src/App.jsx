import { Navigate, Route, Routes } from "react-router-dom";
import { getToken } from "./api";
import { AuthPage } from "./pages/AuthPage";
import { Dashboard } from "./pages/Dashboard";

function RequireSession({ children }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return children;
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route
        path="/app/:section"
        element={
          <RequireSession>
            <Dashboard />
          </RequireSession>
        }
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
