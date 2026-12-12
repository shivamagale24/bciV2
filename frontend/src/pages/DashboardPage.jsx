import React, { useEffect, useState } from "react";
import { BedDouble, Brain, CalendarDays, CreditCard, Users } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";

function StatCard({ title, value, subtitle, icon: Icon, accent }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{title}</p>
        <p className="text-2xl font-bold text-slate-900 mt-1">{value}</p>
        {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
      </div>
      <div className={`p-2.5 rounded-lg ${accent}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    apiClient
      .get("/dashboard/summary")
      .then((res) => setSummary(res.data))
      .catch((err) => setError(extractErrorMessage(err, "Failed to load dashboard summary.")))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500 py-8">Loading dashboard summary...</div>;
  }

  if (error) {
    return <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-4 text-sm">{error}</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Hospital & BCI Overview</h1>
        <p className="text-sm text-slate-600 mt-1">
          Welcome back, <strong>{user?.username}</strong>. Summary of hospital operations and offline BCI runs.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="Patients"
          value={summary.total_patients}
          subtitle="Registered records"
          icon={Users}
          accent="bg-blue-50 text-blue-600"
        />
        <StatCard
          title="Appointments"
          value={summary.scheduled_appointments}
          subtitle={`${summary.total_appointments} total scheduled/past`}
          icon={CalendarDays}
          accent="bg-indigo-50 text-indigo-600"
        />
        <StatCard
          title="ICU Available"
          value={`${summary.icu_available_beds} / ${summary.icu_total_beds}`}
          subtitle={`${summary.icu_occupied_beds} occupied · ${summary.icu_maintenance_beds} maint.`}
          icon={BedDouble}
          accent="bg-emerald-50 text-emerald-600"
        />
        <StatCard
          title="Pending Bills"
          value={summary.pending_bills}
          subtitle={`${summary.total_bills} total billing records`}
          icon={CreditCard}
          accent="bg-amber-50 text-amber-600"
        />
        <StatCard
          title="BCI Runs"
          value={summary.total_bci_runs}
          subtitle="Offline EEG classifications"
          icon={Brain}
          accent="bg-cyan-50 text-cyan-600"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {(user?.role === "staff" || user?.role === "admin") && (
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900 mb-3">Recent Appointments</h2>
            {summary.recent_appointments?.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-3">Patient</th>
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">Time</th>
                      <th className="py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {summary.recent_appointments.map((appt) => (
                      <tr key={appt.appointment_id}>
                        <td className="py-2.5 pr-3 font-medium text-slate-800">
                          {appt.patient_name || `Patient #${appt.patient_id}`}
                        </td>
                        <td className="py-2.5 pr-3 text-slate-600">{appt.appointment_date}</td>
                        <td className="py-2.5 pr-3 text-slate-600">{appt.appointment_time}</td>
                        <td className="py-2.5">
                          <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700 capitalize">
                            {appt.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-slate-500">No appointments recorded yet.</p>
            )}
          </div>
        )}

        {(user?.role === "technical_operator" || user?.role === "admin") && (
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900 mb-3">Recent BCI Classifications</h2>
            {summary.recent_bci_results?.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-3">Dataset ID</th>
                      <th className="py-2 pr-3">Predicted Class</th>
                      <th className="py-2">Confidence</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {summary.recent_bci_results.map((r) => (
                      <tr key={r.result_id}>
                        <td className="py-2.5 pr-3 font-mono text-xs text-slate-800">{r.dataset_id}</td>
                        <td className="py-2.5 pr-3">
                          <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-cyan-50 text-cyan-800">
                            {r.predicted_label}
                          </span>
                        </td>
                        <td className="py-2.5 text-slate-600">{(r.confidence * 100).toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-slate-500">No EEG processing runs recorded yet.</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
