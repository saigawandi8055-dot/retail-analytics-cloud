"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiFetch } from "@/lib/api";

export default function ProductAnalyticsPage() {
  const [datasetId, setDatasetId] = useState("");
  const [data, setData] = useState<any>(null);

  const load = async (id: string) => {
    if (!id) return;
    setData(await apiFetch(`/api/analytics/${id}/products`));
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
        <div className="card-surface p-8 text-sm text-slate-500">Loading product analytics...</div>
      ) : (
        <div className="space-y-6">
          <h1 className="text-2xl font-bold text-[#172554]">Product Analytics</h1>

          {data.limitations?.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800">
              {data.limitations.join(" ")}
            </div>
          )}

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Top Performing Products</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Revenue</th>
                      <th className="py-2 pr-3">Profit</th>
                      <th className="py-2">Units</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.top_products.map((p: any, i: number) => (
                      <tr key={i}>
                        <td className="py-2 pr-3 font-medium text-[#172554]">{p.product}</td>
                        <td className="py-2 pr-3">${p.revenue.toLocaleString()}</td>
                        <td className="py-2 pr-3">{p.profit !== null ? `$${p.profit.toLocaleString()}` : "—"}</td>
                        <td className="py-2">{p.units_sold ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="card-surface p-6">
              <h2 className="text-base font-semibold text-[#172554] mb-4">Lowest Performing Products</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Revenue</th>
                      <th className="py-2 pr-3">Profit</th>
                      <th className="py-2">Margin</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.bottom_products.map((p: any, i: number) => (
                      <tr key={i}>
                        <td className="py-2 pr-3 font-medium text-[#172554]">{p.product}</td>
                        <td className="py-2 pr-3">${p.revenue.toLocaleString()}</td>
                        <td className="py-2 pr-3">{p.profit !== null ? `$${p.profit.toLocaleString()}` : "—"}</td>
                        <td className="py-2">{p.margin_pct !== null ? `${p.margin_pct}%` : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
