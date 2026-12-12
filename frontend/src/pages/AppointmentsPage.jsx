import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";

export default function AppointmentsPage() {
  const [appointments, setAppointments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState({
    patient_id: "",
    appointment_date: new Date().toISOString().slice(0, 10),
    appointment_time: "10:00",
    status: "scheduled",
  });
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [apptRes, patRes] = await Promise.all([
        apiClient.get("/appointments"),
        apiClient.get("/patients"),
      ]);
      setAppointments(apptRes.data);
      setPatients(patRes.data);
      if (!form.patient_id && patRes.data.length > 0) {
        setForm((prev) => ({ ...prev, patient_id: String(patRes.data[0].patient_id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load appointments."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setFormError("");
    if (!form.patient_id || !form.appointment_date || !form.appointment_time) {
      setFormError("Please select a patient, date, and time.");
      return;
    }
    setSaving(true);
    try {
      await apiClient.post("/appointments", {
        patient_id: Number(form.patient_id),
        appointment_date: form.appointment_date,
        appointment_time: form.appointment_time,
        status: form.status,
      });
      await loadData();
    } catch (err) {
      setFormError(extractErrorMessage(err, "Failed to create appointment."));
    } finally {
      setSaving(false);
    }
  };

  const updateStatus = async (id, status) => {
    try {
      await apiClient.put(`/appointments/${id}`, { status });
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to update appointment."));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Appointments</h1>
        <p className="text-sm text-slate-600">Schedule patient visits and manage appointment statuses.</p>
      </div>

      {error && <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{error}</div>}

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Schedule New Appointment</h2>
        {formError && (
          <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{formError}</div>
        )}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Patient *</label>
            <select
              value={form.patient_id}
              onChange={(e) => setForm({ ...form, patient_id: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
              required
            >
              <option value="">Select patient...</option>
              {patients.map((p) => (
                <option key={p.patient_id} value={p.patient_id}>
                  #{p.patient_id} — {p.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Date *</label>
            <input
              type="date"
              value={form.appointment_date}
              onChange={(e) => setForm({ ...form, appointment_date: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Time *</label>
            <input
              type="time"
              value={form.appointment_time}
              onChange={(e) => setForm({ ...form, appointment_time: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              required
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-700 text-white text-sm font-medium transition disabled:opacity-60"
          >
            <Plus className="w-4 h-4" />
            {saving ? "Scheduling..." : "Create Appointment"}
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading appointments...</div>
        ) : appointments.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">No appointments found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Patient</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Time</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Update Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {appointments.map((a) => (
                  <tr key={a.appointment_id}>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">#{a.appointment_id}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {a.patient_name || `Patient #${a.patient_id}`}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{a.appointment_date}</td>
                    <td className="px-4 py-3 text-slate-600">{a.appointment_time}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${
                          a.status === "completed"
                            ? "bg-emerald-50 text-emerald-700"
                            : a.status === "cancelled"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-indigo-50 text-indigo-700"
                        }`}
                      >
                        {a.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right space-x-1.5">
                      {["scheduled", "completed", "cancelled"].map((st) => (
                        <button
                          key={st}
                          disabled={a.status === st}
                          onClick={() => updateStatus(a.appointment_id, st)}
                          className="px-2 py-1 rounded border border-slate-200 text-xs capitalize hover:bg-slate-100 disabled:opacity-40"
                        >
                          {st}
                        </button>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
