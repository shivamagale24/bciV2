import React, { useEffect, useState } from "react";
import { Brain, Play } from "lucide-react";
import apiClient, { extractErrorMessage } from "../api/client";

export default function BCIPage() {
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState("");
  const [epochFilter, setEpochFilter] = useState("");
  const [results, setResults] = useState([]);
  const [latestOutput, setLatestOutput] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [dsRes, histRes] = await Promise.all([
        apiClient.get("/bci/datasets"),
        apiClient.get("/bci/results"),
      ]);
      setDatasets(dsRes.data);
      setResults(histRes.data);
      if (!selectedDataset && dsRes.data.length > 0) {
        setSelectedDataset(dsRes.data[0].dataset_id);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load BCI datasets or results."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRun = async (e) => {
    e.preventDefault();
    setError("");
    if (!selectedDataset) {
      setError("Please select an offline EEG subject/run dataset.");
      return;
    }
    const targetId =
      epochFilter.trim() !== ""
        ? `${selectedDataset}_epoch-${epochFilter.trim()}`
        : selectedDataset;

    setRunning(true);
    try {
      const res = await apiClient.post("/bci/process", {
        dataset_id: targetId,
        processing_mode: "offline",
      });
      setLatestOutput(res.data);
      const histRes = await apiClient.get("/bci/results");
      setResults(histRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to process EEG dataset."));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">BCI EEG Processing</h1>
        <p className="text-sm text-slate-600">
          Offline motor-execution EEG classification using NEMAR dataset{" "}
          <span className="font-mono">nm000141</span> (left tap, right tap, rest).
        </p>
      </div>

      {error && <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">{error}</div>}

      <form onSubmit={handleRun} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-slate-900 font-semibold">
          <Brain className="w-5 h-5 text-cyan-600" />
          <h2>Run Offline EEG Classification</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Subject / Run (NEMAR nm000141)
            </label>
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              {datasets.length === 0 && <option value="">No datasets found</option>}
              {datasets.map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.dataset_id} ({d.subject}, {d.run})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Optional Trial Epoch Index (blank = full run)
            </label>
            <input
              type="number"
              min="0"
              value={epochFilter}
              onChange={(e) => setEpochFilter(e.target.value)}
              placeholder="e.g. 0, 10, 45 (optional)"
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={running || datasets.length === 0}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-700 text-white text-sm font-medium transition disabled:opacity-60"
          >
            <Play className="w-4 h-4" />
            {running ? "Processing EEG..." : "Run EEG Classification"}
          </button>
        </div>
      </form>

      {latestOutput && (
        <div className="bg-cyan-50/60 border border-cyan-200 rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-xs uppercase font-semibold text-cyan-800 tracking-wider">
                Latest Classification Result (#{latestOutput.result_id})
              </span>
              <h3 className="text-xl font-bold text-slate-900 mt-1">
                Predicted Class:{" "}
                <span className="font-mono text-cyan-700">{latestOutput.result.label}</span>
              </h3>
            </div>
            <div className="text-right">
              <div className="text-xs text-slate-600">Confidence</div>
              <div className="text-2xl font-bold text-slate-900">
                {(latestOutput.result.confidence * 100).toFixed(2)}%
              </div>
            </div>
          </div>

          {latestOutput.result.class_probabilities && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {Object.entries(latestOutput.result.class_probabilities).map(([cls, prob]) => (
                <div key={cls} className="bg-white rounded-lg border border-cyan-100 p-3">
                  <div className="flex justify-between text-xs font-medium text-slate-700 mb-1">
                    <span className="font-mono">{cls}</span>
                    <span>{(prob * 100).toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-slate-100 rounded-full h-2">
                    <div
                      className="bg-cyan-600 h-2 rounded-full"
                      style={{ width: `${Math.min(100, Math.round(prob * 100))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}

          {latestOutput.result.signal_summary && (
            <div className="text-xs text-slate-600 flex flex-wrap gap-4">
              <span>Model: <strong>{latestOutput.result.model_name}</strong></span>
              <span>Epochs Processed: <strong>{latestOutput.result.epochs_processed}</strong></span>
              <span>Sampling Rate: <strong>{latestOutput.result.signal_summary.sfreq_hz} Hz</strong></span>
              <span>Channels: <strong>{latestOutput.result.signal_summary.n_channels}</strong></span>
              <span>Dropped Bad Epochs: <strong>{latestOutput.result.signal_summary.dropped_bad_epochs}</strong></span>
            </div>
          )}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200">
          <h2 className="text-base font-semibold text-slate-900">Stored BCI Results History</h2>
        </div>
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading history...</div>
        ) : results.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">No BCI runs recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Dataset ID</th>
                  <th className="px-4 py-3">Predicted Label</th>
                  <th className="px-4 py-3">Confidence</th>
                  <th className="px-4 py-3">Processed By</th>
                  <th className="px-4 py-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {results.map((r) => (
                  <tr key={r.result_id}>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">#{r.result_id}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-900">{r.dataset_id}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-cyan-50 text-cyan-800 font-mono">
                        {r.predicted_label}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-700">{(r.confidence * 100).toFixed(2)}%</td>
                    <td className="px-4 py-3 text-slate-600">
                      {r.processed_by_username || `user #${r.processed_by}`}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {new Date(r.created_at).toLocaleString()}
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
