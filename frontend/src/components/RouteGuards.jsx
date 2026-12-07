import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

function Loading() {
  return <p className="page">Učitavanje...</p>;
}

export function RequireAuth({ children, club = "required" }) {
  const { manager, loading } = useAuth();

  if (loading) {
    return <Loading />;
  }
  if (!manager) {
    return <Navigate to="/prijava" replace />;
  }
  if (club === "required" && !manager.club) {
    return <Navigate to="/izbor-kluba" replace />;
  }
  if (club === "none" && manager.club) {
    return <Navigate to="/" replace />;
  }
  return children;
}

export function GuestOnly({ children }) {
  const { manager, loading } = useAuth();

  if (loading) {
    return <Loading />;
  }
  if (manager) {
    return <Navigate to="/" replace />;
  }
  return children;
}