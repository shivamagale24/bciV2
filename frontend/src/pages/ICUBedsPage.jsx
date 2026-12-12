import React, { useEffect, useState } from "react";
import { BedDouble } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";

const STATUS_STYLE = {
  available: "border-emerald-200 bg-emerald-50/70 text-emerald-900",
  occupied: "border-rose-200 bg-rose-50/70 text-rose-900",
  maintenance: "border-amber-200 bg-amber-50/70 text-amber-900",
};

const BADGE_STYLE = {
  available: "bg-emerald-100 text-emerald-800",
  occupied: "bg-rose-100 text-rose-800",
  maintenance: "bg-amber-100 text-amber-800",
};

export default function ICUBedsPage() {
  const [beds, setBeds] = useState([]);
  const [patients, setPatients] = useState([]);
  const [selectedPatientByBed, setSelectedPatientByBed] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyBedId, setBusyBedId] = useState(null);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [bedsRes, patRes] = await Promise.all([
        apiClient.get("/icu/beds"),
        apiClient.get("/patients"),
      ]);
      setBeds(bedsRes.data);
      setPatients(patRes.data);
      const map = {};
      bedsRes.data.forEach((b) => {
        map[b.bed_id] = b.patient_id ? String(b.patient_id) : (patRes.data[0]?.patient_id ? String(patRes.data[0].patient_id) : "");
      });
      setSelectedPatientByBed(map);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load ICU beds."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const updateBed = async (bedId, status) => {
    setError("");
    setBusyBedId(bedId);
    try {
      const payload = {
        status,
        patient_id: status === "occupied" ? Number(selectedPatientByBed[bedId]) || null : null,
      };
      await apiClient.put(`/icu/beds/${bedId}`, payload);
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to update ICU bed."));
    } finally {
      setBusyBedId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">ICU Beds</h1>
        <p className="text-sm text-slate-600">Visual ICU bed occupancy grid and allocation controls.</p>
      </div>

      {error && <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{error}</div>}

      {loading ? (
        <div className="text-sm text-slate-500">Loading ICU bed status...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {beds.map((bed) => (
            <div
              key={bed.bed_id}
              className={`rounded-xl border-2 p-5 shadow-sm transition ${STATUS_STYLE[bed.status] || "bg-white border-slate-200"}`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <BedDouble className="w-5 h-5" />
                  <span className="font-bold text-lg">{bed.bed_number}</span>
                </div>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize ${BADGE_STYLE[bed.status]}`}>
                  {bed.status}
                </span>
              </div>

              <div className="mt-3 text-sm">
                <span className="text-slate-600">Assigned Patient: </span>
                <strong className="text-slate-900">
                  {bed.patient_name ? `${bed.patient_name} (#${bed.patient_id})` : "Unassigned"}
                </strong>
              </div>

              <div className="mt-4 pt-4 border-t border-slate-200/70 space-y-2.5">
                <select
                  aria-label={`Select patient for ${bed.bed_number}`}
                  value={selectedPatientByBed[bed.bed_id] || ""}
                  onChange={(e) =>
                    setSelectedPatientByBed((prev) => ({ ...prev, [bed.bed_id]: e.target.value }))
                  }
                  className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-900 text-xs"
                >
                  <option value="">Select patient to assign...</option>
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      #{p.patient_id} — {p.name}
                    </option>
                  ))}
                </select>

                <div className="flex flex-wrap gap-1.5">
                  <button
                    disabled={busyBedId === bed.bed_id}
                    onClick={() => updateBed(bed.bed_id, "occupied")}
                    className="flex-1 px-2.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-medium disabled:opacity-50"
                  >
                    Assign / Occupy
                  </button>
                  <button
                    disabled={busyBedId === bed.bed_id}
                    onClick={() => updateBed(bed.bed_id, "available")}
                    className="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium disabled:opacity-50"
                  >
                    Free Bed
                  </button>
                  <button
                    disabled={busyBedId === bed.bed_id}
                    onClick={() => updateBed(bed.bed_id, "maintenance")}
                    className="px-2.5 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium disabled:opacity-50"
                  >
                    Maint.
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
