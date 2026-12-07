"use client";

import { useEffect, useState } from "react";
import { Users } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import KpiCard from "@/components/KpiCard";
import { apiFetch } from "@/lib/api";

export default function CustomerAnalyticsPage() {
  const [datasetId, setDatasetId] = useState("");
  const [data, setData] = useState<any>(null);

  const load = async (id: string) => {
    if (!id) return;
    setData(await apiFetch(`/api/analytics/${id}/customers`));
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
        <div className="card-surface p-8 text-sm text-slate-500">Loading customer analytics...</div>
      ) : (
        <div className="space-y-6">
          <h1 className="text-2xl font-bold text-[#172554]">Customer Analytics</h1>

          {data.limitations?.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800">
              {data.limitations.join(" ")}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard title="Unique Customers" value={`${data.summary.total_customers ?? 0}`} icon={<Users className="w-4 h-4" />} />
            <KpiCard title="Repeat Customers" value={`${data.summary.repeat_customers ?? 0}`} subtitle={`${data.summary.repeat_rate_pct ?? 0}% repeat rate`} />
            <KpiCard title="Avg Customer Value" value={`$${(data.summary.avg_customer_value ?? 0).toLocaleString()}`} />
            <KpiCard title="Avg Purchase Frequency" value={`${data.summary.avg_purchase_frequency ?? 0}`} subtitle="orders / customer" />
          </div>

          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-4">Top Customers by Revenue</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2 pr-4">Customer</th>
                    <th className="py-2 pr-4">Total Revenue</th>
                    <th className="py-2">Orders</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.top_customers.map((c: any, i: number) => (
                    <tr key={i}>
                      <td className="py-2.5 pr-4 font-medium text-[#172554]">{c.customer}</td>
                      <td className="py-2.5 pr-4">${c.revenue.toLocaleString()}</td>
                      <td className="py-2.5">{c.orders}</td>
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
