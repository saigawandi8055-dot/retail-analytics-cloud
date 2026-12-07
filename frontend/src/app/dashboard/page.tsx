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
import { BookmarkPlus, DollarSign, Package, ShoppingCart, TrendingUp, Users } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import KpiCard from "@/components/KpiCard";
import { apiFetch } from "@/lib/api";

export default function OverviewDashboardPage() {
  const [datasetId, setDatasetId] = useState("");
  const [overview, setOverview] = useState<any>(null);
  const [sales, setSales] = useState<any>(null);
  const [category, setCategory] = useState("");
  const [region, setRegion] = useState("");
  const [savedNotice, setSavedNotice] = useState("");

  const loadData = async (id: string, cat = category, reg = region) => {
    if (!id) return;
    const qs = new URLSearchParams();
    if (cat) qs.set("category", cat);
    if (reg) qs.set("region", reg);
    const [ov, sl] = await Promise.all([
      apiFetch(`/api/analytics/${id}/overview?${qs.toString()}`),
      apiFetch(`/api/analytics/${id}/sales?granularity=monthly&${qs.toString()}`),
    ]);
    setOverview(ov);
    setSales(sl);
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    if (id) loadData(id, "", "");
    const handler = (e: any) => {
      setDatasetId(e.detail);
      setCategory("");
      setRegion("");
      loadData(e.detail, "", "");
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  const handleFilterChange = (newCat: string, newReg: string) => {
    setCategory(newCat);
    setRegion(newReg);
    loadData(datasetId, newCat, newReg);
  };

  const handleSaveAnalysis = async () => {
    if (!datasetId || !overview) return;
    await apiFetch("/api/analytics/save", {
      method: "POST",
      body: JSON.stringify({
        dataset_id: datasetId,
        title: `Overview Snapshot (${category || "All Categories"} / ${region || "All Regions"})`,
        analysis_type: "overview",
        filters: { category, region },
        results: overview.kpis,
      }),
    });
    setSavedNotice("Analysis snapshot saved to History!");
    setTimeout(() => setSavedNotice(""), 3000);
  };

  const kpis = overview?.kpis;

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : !overview ? (
        <div className="card-surface p-8 text-sm text-slate-500">Calculating real-time analytics...</div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-[#172554]">Overview Dashboard</h1>
              <p className="text-sm text-[#40577F]">
                Calculated live from {overview.row_count.toLocaleString()} filtered records.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <select
                value={category}
                onChange={(e) => handleFilterChange(e.target.value, region)}
                className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
              >
                <option value="">All Categories</option>
                {overview.filter_options.categories.map((c: string) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
              <select
                value={region}
                onChange={(e) => handleFilterChange(category, e.target.value)}
                className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white"
              >
                <option value="">All Regions</option>
                {overview.filter_options.regions.map((r: string) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
              <button
                onClick={handleSaveAnalysis}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#172554] text-white text-sm font-medium hover:bg-[#1e3170]"
              >
                <BookmarkPlus className="w-4 h-4" /> Save Snapshot
              </button>
            </div>
          </div>

          {savedNotice && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-700">
              {savedNotice}
            </div>
          )}

          {overview.limitations?.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800 space-y-1">
              {overview.limitations.map((l: string, i: number) => (
                <p key={i}>• {l}</p>
              ))}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard
              title="Total Revenue"
              value={kpis.total_revenue !== null ? `$${kpis.total_revenue.toLocaleString()}` : "N/A"}
              trend={kpis.revenue_growth_pct}
              subtitle="vs prior half"
              icon={<DollarSign className="w-4 h-4" />}
            />
            <KpiCard
              title="Total Profit"
              value={kpis.total_profit !== null ? `$${kpis.total_profit.toLocaleString()}` : "N/A"}
              trend={kpis.profit_growth_pct}
              subtitle={kpis.profit_margin !== null ? `${kpis.profit_margin}% margin` : undefined}
              icon={<TrendingUp className="w-4 h-4" />}
            />
            <KpiCard
              title="Total Orders"
              value={kpis.total_orders !== null ? kpis.total_orders.toLocaleString() : "N/A"}
              subtitle={kpis.avg_order_value !== null ? `AOV: $${kpis.avg_order_value.toLocaleString()}` : undefined}
              icon={<ShoppingCart className="w-4 h-4" />}
            />
            <KpiCard
              title="Customers & Units"
              value={kpis.total_customers !== null ? kpis.total_customers.toLocaleString() : "N/A"}
              subtitle={kpis.units_sold !== null ? `${kpis.units_sold.toLocaleString()} units sold` : undefined}
              icon={<Users className="w-4 h-4" />}
            />
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Monthly Revenue & Profit Trend</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={sales?.trends || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="revenue" stroke="#172554" strokeWidth={2.5} name="Revenue" />
                    <Line type="monotone" dataKey="profit" stroke="#168C83" strokeWidth={2.5} name="Profit" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Revenue by Category</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sales?.by_category || []}>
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
          </div>
        </div>
      )}
    </AppShell>
  );
}
