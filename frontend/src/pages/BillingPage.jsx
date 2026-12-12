import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";

export default function BillingPage() {
  const [bills, setBills] = useState([]);
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState({ patient_id: "", amount: "", payment_status: "pending" });
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [billRes, patRes] = await Promise.all([
        apiClient.get("/billing"),
        apiClient.get("/patients"),
      ]);
      setBills(billRes.data);
      setPatients(patRes.data);
      if (!form.patient_id && patRes.data.length > 0) {
        setForm((prev) => ({ ...prev, patient_id: String(patRes.data[0].patient_id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load billing records."));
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
    const amt = Number(form.amount);
    if (!form.patient_id || !Number.isFinite(amt) || amt <= 0) {
      setFormError("Select a patient and enter a positive billing amount.");
      return;
    }
    setSaving(true);
    try {
      await apiClient.post("/billing", {
        patient_id: Number(form.patient_id),
        amount: amt.toFixed(2),
        payment_status: form.payment_status,
      });
      setForm((prev) => ({ ...prev, amount: "" }));
      await loadData();
    } catch (err) {
      setFormError(extractErrorMessage(err, "Failed to create billing record."));
    } finally {
      setSaving(false);
    }
  };

  const updatePaymentStatus = async (billId, payment_status) => {
    try {
      await apiClient.put(`/billing/${billId}`, { payment_status });
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to update payment status."));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Billing</h1>
        <p className="text-sm text-slate-600">Create patient billing records and track payment status.</p>
      </div>

      {error && <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{error}</div>}

      <form onSubmit={handleCreate} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Create Billing Record</h2>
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
            <label className="block text-xs font-medium text-slate-700 mb-1">Amount (INR) *</label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              placeholder="1500.00"
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Initial Status</label>
            <select
              value={form.payment_status}
              onChange={(e) => setForm({ ...form, payment_status: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              <option value="pending">pending</option>
              <option value="paid">paid</option>
            </select>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-700 text-white text-sm font-medium transition disabled:opacity-60"
          >
            <Plus className="w-4 h-4" />
            {saving ? "Saving..." : "Create Bill"}
          </button>
        </div>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading billing records...</div>
        ) : bills.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">No billing records found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Bill ID</th>
                  <th className="px-4 py-3">Patient</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Created</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {bills.map((b) => (
                  <tr key={b.bill_id}>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">#{b.bill_id}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {b.patient_name || `Patient #${b.patient_id}`}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-800">₹{Number(b.amount).toFixed(2)}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${
                          b.payment_status === "paid"
                            ? "bg-emerald-50 text-emerald-700"
                            : b.payment_status === "cancelled"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                      >
                        {b.payment_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {new Date(b.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right space-x-1.5">
                      {["paid", "pending", "cancelled"].map((st) => (
                        <button
                          key={st}
                          disabled={b.payment_status === st}
                          onClick={() => updatePaymentStatus(b.bill_id, st)}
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
