"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiFetch } from "@/lib/api";

export default function RegionalAnalyticsPage() {
  const [datasetId, setDatasetId] = useState("");
  const [data, setData] = useState<any>(null);

  const load = async (id: string) => {
    if (!id) return;
    setData(await apiFetch(`/api/analytics/${id}/regional`));
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    if (id) load(id);
    const handler = (e: any) => {
      setDatasetId(e.detail);
      load(e.detail);
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : !data ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading regional analytics...</div>
      ) : (
        <div className="space-y-6">
          <h1 className="text-2xl font-bold text-[#172554]">Regional Analytics</h1>

          {data.limitations?.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800">
              {data.limitations.join(" ")}
            </div>
          )}

          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-4">Revenue & Profit by Region</h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.by_region}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#172554" radius={[4, 4, 0, 0]} name="Revenue" />
                  <Bar dataKey="profit" fill="#168C83" radius={[4, 4, 0, 0]} name="Profit" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-3">State Performance</h2>
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2">State</th>
                    <th className="py-2">Revenue</th>
                    <th className="py-2">Margin</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.by_state.slice(0, 12).map((s: any, i: number) => (
                    <tr key={i}>
                      <td className="py-2 font-medium text-[#172554]">{s.name}</td>
                      <td className="py-2">${s.revenue.toLocaleString()}</td>
                      <td className="py-2">{s.margin_pct !== null ? `${s.margin_pct}%` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-3">City Performance</h2>
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2">City</th>
                    <th className="py-2">Revenue</th>
                    <th className="py-2">Margin</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.by_city.slice(0, 12).map((c: any, i: number) => (
                    <tr key={i}>
                      <td className="py-2 font-medium text-[#172554]">{c.name}</td>
                      <td className="py-2">${c.revenue.toLocaleString()}</td>
                      <td className="py-2">{c.margin_pct !== null ? `${c.margin_pct}%` : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
