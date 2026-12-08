import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { LoginPage, RequireAuth } from "@/features/auth";
import { IncidentDetailPage, IncidentListPage } from "@/features/incidents";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="/incidents" replace />} />
        <Route path="incidents" element={<IncidentListPage />} />
        <Route path="incidents/:incidentId" element={<IncidentDetailPage />} />
        <Route path="*" element={<Navigate to="/incidents" replace />} />
      </Route>
    </Routes>
  );
}
