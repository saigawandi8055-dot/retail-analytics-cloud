"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiFetch } from "@/lib/api";

export default function SalesForecastingPage() {
  const [datasetId, setDatasetId] = useState("");
  const [horizon, setHorizon] = useState(30);
  const [granularity, setGranularity] = useState("daily");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runForecast = async (id: string, h = horizon, g = granularity) => {
    if (!id) return;
    setLoading(true);
    try {
      const res = await apiFetch(`/api/ml/${id}/forecast?horizon_days=${h}&granularity=${g}`, {
        method: "POST",
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    if (id) runForecast(id);
    const handler = (e: any) => {
      setDatasetId(e.detail);
      runForecast(e.detail);
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-[#172554]">Sales Forecasting</h1>
              <p className="text-sm text-[#40577F]">
                Chronological train/test evaluation comparing Baseline, Statsmodels, and XGBoost.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <select
                value={granularity}
                onChange={(e) => {
                  setGranularity(e.target.value);
                  runForecast(datasetId, horizon, e.target.value);
                }}
                className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
              >
                <option value="daily">Daily</option>
                <option value="monthly">Monthly</option>
              </select>
              <select
                value={horizon}
                onChange={(e) => {
                  const h = Number(e.target.value);
                  setHorizon(h);
                  runForecast(datasetId, h, granularity);
                }}
                className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
              >
                {(result?.supported_horizons || [7, 30, 90, 180]).map((h: number) => (
                  <option key={h} value={h}>{h} Days Horizon</option>
                ))}
              </select>
            </div>
          </div>

          {loading ? (
            <div className="card-surface p-8 text-sm text-slate-500">Training & evaluating forecasting models...</div>
          ) : result && !result.supported ? (
            <div className="card-surface p-6 text-sm text-amber-800 bg-amber-50 border-amber-200">
              {result.reason}
            </div>
          ) : result ? (
            <>
              <div className="p-3 rounded-lg bg-[#E9EEF6] text-xs text-[#172554]">
                Best performing model: <strong>{result.best_model}</strong> • {result.evaluation_note}
              </div>

              <div className="card-surface p-6">
                <h2 className="text-base font-semibold text-[#172554] mb-4">
                  Historical Sales vs Predicted Sales ({result.horizon_days} days)
                </h2>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={result.series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="actual" stroke="#172554" strokeWidth={2} dot={false} name="Historical Actual" />
                      <Line type="monotone" dataKey="forecast" stroke="#168C83" strokeWidth={2.5} strokeDasharray="5 5" dot={false} name="Forecasted Sales" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="card-surface p-6 overflow-x-auto">
                <h2 className="text-base font-semibold text-[#172554] mb-4">Model Evaluation Comparison</h2>
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-4">Model</th>
                      <th className="py-2 pr-4">MAE</th>
                      <th className="py-2 pr-4">RMSE</th>
                      <th className="py-2">MAPE</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {result.models_comparison.map((m: any) => (
                      <tr key={m.model} className={m.model === result.best_model ? "bg-emerald-50/50" : ""}>
                        <td className="py-2.5 pr-4 font-semibold text-[#172554]">
                          {m.model} {m.model === result.best_model && <span className="text-xs text-[#168C83]">(Selected)</span>}
                        </td>
                        <td className="py-2.5 pr-4">${m.mae.toLocaleString()}</td>
                        <td className="py-2.5 pr-4">${m.rmse.toLocaleString()}</td>
                        <td className="py-2.5">{m.mape !== null ? `${m.mape}%` : "N/A"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}
        </div>
      )}
    </AppShell>
  );
}
