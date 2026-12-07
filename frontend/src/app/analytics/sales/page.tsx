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
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiFetch } from "@/lib/api";

export default function SalesAnalyticsPage() {
  const [datasetId, setDatasetId] = useState("");
  const [granularity, setGranularity] = useState("monthly");
  const [data, setData] = useState<any>(null);

  const load = async (id: string, gran = granularity) => {
    if (!id) return;
    const res = await apiFetch(`/api/analytics/${id}/sales?granularity=${gran}`);
    setData(res);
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
        <div className="card-surface p-8 text-sm text-slate-500">Loading sales analytics...</div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold text-[#172554]">Sales Analytics</h1>
            <select
              value={granularity}
              onChange={(e) => {
                setGranularity(e.target.value);
                load(datasetId, e.target.value);
              }}
              className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
            >
              <option value="daily">Daily</option>
              <option value="monthly">Monthly</option>
              <option value="quarterly">Quarterly</option>
              <option value="yearly">Yearly</option>
            </select>
          </div>

          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-4">Revenue & Profit Trend ({granularity})</h2>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="revenue" stroke="#172554" strokeWidth={2} />
                  <Line type="monotone" dataKey="profit" stroke="#168C83" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Top Sub-Categories</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_sub_category}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="revenue" fill="#40577F" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Discount Impact Analysis</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.discount_analysis}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="revenue" fill="#168C83" radius={[4, 4, 0, 0]} name="Revenue" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
