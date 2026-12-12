import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";

export default function UsersPage() {
  const [users, setUsers] = useState([]);
  const [health, setHealth] = useState(null);
  const [form, setForm] = useState({ username: "", password: "", role: "staff" });
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadAll = async () => {
    setError("");
    try {
      const [uRes, hRes] = await Promise.all([apiClient.get("/users"), apiClient.get("/health")]);
      setUsers(uRes.data);
      setHealth(hRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load system users."));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRegister = async (e) => {
    e.preventDefault();
    setFormError("");
    if (form.username.trim().length < 3 || form.password.length < 6) {
      setFormError("Username must be at least 3 chars and password at least 6 chars.");
      return;
    }
    setSaving(true);
    try {
      await apiClient.post("/auth/register", {
        username: form.username.trim(),
        password: form.password,
        role: form.role,
      });
      setForm({ username: "", password: "", role: "staff" });
      await loadAll();
    } catch (err) {
      setFormError(extractErrorMessage(err, "Failed to register user."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Users & System Info</h1>
        <p className="text-sm text-slate-600">Administrator access control and backend service status.</p>
      </div>

      {error && <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{error}</div>}

      {health && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <div className="text-xs text-slate-500">API Status</div>
            <div className="text-lg font-bold text-emerald-700 uppercase mt-1">{health.status}</div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <div className="text-xs text-slate-500">Database</div>
            <div className="text-lg font-bold text-slate-900 capitalize mt-1">{health.database}</div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <div className="text-xs text-slate-500">BCI Model Loaded</div>
            <div className="text-lg font-bold text-slate-900 mt-1">
              {health.bci_model_loaded ? "Ready" : "Missing"}
            </div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <div className="text-xs text-slate-500">Version</div>
            <div className="text-lg font-bold text-slate-900 mt-1">{health.version}</div>
          </div>
        </div>
      )}

      <form onSubmit={handleRegister} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Register Authorized User</h2>
        {formError && (
          <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{formError}</div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Username *</label>
            <input
              type="text"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Password *</label>
            <input
              type="password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Role *</label>
            <select
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              <option value="staff">staff</option>
              <option value="technical_operator">technical_operator</option>
              <option value="admin">admin</option>
            </select>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-700 text-white text-sm font-medium transition disabled:opacity-60"
          >
            <UserPlus className="w-4 h-4" />
            {saving ? "Creating..." : "Create User"}
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">User ID</th>
                <th className="px-4 py-3">Username</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Created At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.user_id}>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500">#{u.user_id}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">{u.username}</td>
                  <td className="px-4 py-3 font-mono text-xs text-cyan-800">{u.role}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(u.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
