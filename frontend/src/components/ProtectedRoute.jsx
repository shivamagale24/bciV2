import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ allowedRoles, children }) {
  const { user, token } = useAuth();

  if (!token || !user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-6 max-w-xl mx-auto mt-8">
        <h2 className="text-lg font-semibold text-amber-900">Access Restricted</h2>
        <p className="text-sm text-amber-800 mt-1">
          Your role (<span className="font-mono font-medium">{user.role}</span>) does not have
          permission to access this module. Required role:{" "}
          <span className="font-mono">{allowedRoles.join(", ")}</span>.
        </p>
      </div>
    );
  }

  return children;
}
