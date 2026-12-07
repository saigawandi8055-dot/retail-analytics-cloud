"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, Sparkles } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiDownload, apiFetch } from "@/lib/api";

export default function CustomerSegmentationPage() {
  const [datasetId, setDatasetId] = useState("");
  const [clusters, setClusters] = useState<string>("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runSegmentation = async (id: string, k = clusters) => {
    if (!id) return;
    setLoading(true);
    try {
      const qs = k ? `?n_clusters=${k}` : "";
      const res = await apiFetch(`/api/ml/${id}/segmentation${qs}`, { method: "POST" });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    if (id) runSegmentation(id);
    const handler = (e: any) => {
      setDatasetId(e.detail);
      runSegmentation(e.detail);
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
              <h1 className="text-2xl font-bold text-[#172554]">Customer Segmentation (RFM + K-Means)</h1>
              <p className="text-sm text-[#40577F]">
                StandardScaler + K-Means clustering evaluated via Elbow Inertia and Silhouette Score.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <select
                value={clusters}
                onChange={(e) => {
                  setClusters(e.target.value);
                  runSegmentation(datasetId, e.target.value);
                }}
                className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
              >
                <option value="">Auto (Best Silhouette)</option>
                {[2, 3, 4, 5, 6].map((k) => (
                  <option key={k} value={k}>{k} Clusters</option>
                ))}
              </select>
              {result?.supported && (
                <button
                  onClick={() => apiDownload(`/api/ml/${datasetId}/segmentation/export`, "customer_segments.csv")}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#172554] text-white text-sm font-medium"
                >
                  <Download className="w-4 h-4" /> Export CSV
                </button>
              )}
            </div>
          </div>

          {loading ? (
            <div className="card-surface p-8 text-sm text-slate-500">Running RFM & K-Means clustering...</div>
          ) : result && !result.supported ? (
            <div className="card-surface p-6 text-sm text-amber-800 bg-amber-50 border-amber-200">
              {result.reason}
            </div>
          ) : result ? (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="card-surface p-5">
                  <p className="text-xs font-semibold uppercase text-[#40577F]">Customers Segmented</p>
                  <p className="text-2xl font-bold text-[#172554] mt-1">{result.total_customers_segmented}</p>
                </div>
                <div className="card-surface p-5">
                  <p className="text-xs font-semibold uppercase text-[#40577F]">Clusters (K)</p>
                  <p className="text-2xl font-bold text-[#172554] mt-1">
                    {result.num_clusters} <span className="text-xs font-normal text-slate-500">(rec: {result.recommended_k})</span>
                  </p>
                </div>
                <div className="card-surface p-5">
                  <p className="text-xs font-semibold uppercase text-[#40577F]">Silhouette Score</p>
                  <p className="text-2xl font-bold text-[#168C83] mt-1">{result.silhouette_score}</p>
                </div>
              </div>

              <div className="grid lg:grid-cols-2 gap-6">
                <div className="card-surface p-6">
                  <h2 className="text-base font-semibold text-[#172554] mb-4">Revenue by Segment</h2>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={result.segments}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="segment_name" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="total_revenue" fill="#168C83" radius={[4, 4, 0, 0]} name="Revenue" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="card-surface p-6">
                  <h2 className="text-base font-semibold text-[#172554] mb-4">Elbow Method (Inertia vs K)</h2>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={result.elbow_curve}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="k" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Line type="monotone" dataKey="inertia" stroke="#172554" strokeWidth={2.5} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              <div className="card-surface p-6 overflow-x-auto">
                <h2 className="text-base font-semibold text-[#172554] mb-4 flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-[#168C83]" /> Segment Profiles
                </h2>
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-4">Segment</th>
                      <th className="py-2 pr-4">Customers</th>
                      <th className="py-2 pr-4">Revenue Share</th>
                      <th className="py-2 pr-4">Avg Recency</th>
                      <th className="py-2 pr-4">Avg Frequency</th>
                      <th className="py-2">Avg Monetary</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {result.segments.map((s: any) => (
                      <tr key={s.cluster_id}>
                        <td className="py-2.5 pr-4 font-semibold text-[#172554]">{s.segment_name}</td>
                        <td className="py-2.5 pr-4">{s.customer_count} ({s.pct_customers}%)</td>
                        <td className="py-2.5 pr-4">${s.total_revenue.toLocaleString()} ({s.revenue_share_pct}%)</td>
                        <td className="py-2.5 pr-4">{s.avg_recency_days} days</td>
                        <td className="py-2.5 pr-4">{s.avg_frequency}</td>
                        <td className="py-2.5">${s.avg_monetary.toLocaleString()}</td>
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
