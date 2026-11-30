import { Navigate, Outlet } from "react-router-dom";
import { useAuthStore } from "../stores/authStore";
import type { Role } from "../types";

export default function RoleGuard({ allow }: { allow: Role[] }) {
  const role = useAuthStore((s) => s.role);
  if (!role || !allow.includes(role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <Outlet />;
}
