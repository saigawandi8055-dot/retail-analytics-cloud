"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  BarChart3,
  Bot,
  Database,
  FileText,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  UploadCloud,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import KpiCard from "@/components/KpiCard";
import { apiFetch } from "@/lib/api";

export default function WorkspaceHomePage() {
  const [me, setMe] = useState<any>(null);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [m, ds, rep] = await Promise.all([
          apiFetch("/api/auth/me"),
          apiFetch("/api/datasets"),
          apiFetch("/api/reports"),
        ]);
        setMe(m);
        setDatasets(ds);
        setReports(rep);
      } catch {
        setFailed(true);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  return (
    <AppShell>
      {(loading || failed || !datasets.length) && <div role="status" className="mb-5 rounded-xl border border-slate-200 p-4 text-sm text-[#172554]">
        {loading ? "Connecting to your workspace. First visits can take a minute or two. " : failed ? "Workspace failed to load. " : "No sales file handy? "}
        {failed && <button onClick={()=>window.location.reload()} className="mr-3 underline">Retry</button>}
        <Link href="/#preview" className="font-semibold underline">Explore the instant sample</Link>
      </div>}
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">
              {me?.is_guest ? "Guest Analytics Workspace" : `Welcome, ${me?.user?.full_name || "Analyst"}`}
            </h1>
            <p className="text-sm text-[#40577F]">
              {me?.is_guest
                ? `Temporary isolated workspace (up to ${me?.limits?.max_datasets || 3} datasets, ${me?.limits?.retention_hours || 24}h retention).`
                : `Private workspace with up to ${me?.limits?.max_datasets || 20} datasets.`}
            </p>
          </div>
          <Link
            href="/datasets/upload"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b]"
          >
            <UploadCloud className="w-4 h-4" />
            Upload New Dataset
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard
            title="Datasets"
            value={loading ? "..." : `${datasets.length}`}
            subtitle={`Max ${me?.limits?.max_datasets || 3}`}
            icon={<Database className="w-4 h-4" />}
          />
          <KpiCard
            title="Total Rows Stored"
            value={loading ? "..." : datasets.reduce((s, d) => s + (d.row_count || 0), 0).toLocaleString()}
            subtitle="Across workspace"
            icon={<BarChart3 className="w-4 h-4" />}
          />
          <KpiCard
            title="Avg Quality Score"
            value={
              loading || datasets.length === 0
                ? "—"
                : `${(
                    datasets.reduce((s, d) => s + (d.quality_score || 0), 0) / datasets.length
                  ).toFixed(1)}/100`
            }
            subtitle="Automated audit"
            icon={<ShieldCheck className="w-4 h-4" />}
          />
          <KpiCard
            title="Generated Reports"
            value={loading ? "..." : `${reports.length}`}
            subtitle="PDF, Excel & CSV"
            icon={<FileText className="w-4 h-4" />}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link href="/dashboard" className="card-surface p-5 hover:border-[#168C83] transition-colors">
            <BarChart3 className="w-5 h-5 text-[#168C83] mb-3" />
            <h3 className="font-semibold text-[#172554]">Overview & BI Dashboards</h3>
            <p className="text-xs text-slate-600 mt-1">
              Explore revenue, profit margins, product rankings, and regional breakdowns.
            </p>
          </Link>
          <Link href="/ml/segmentation" className="card-surface p-5 hover:border-[#168C83] transition-colors">
            <Sparkles className="w-5 h-5 text-[#168C83] mb-3" />
            <h3 className="font-semibold text-[#172554]">RFM Customer Segmentation</h3>
            <p className="text-xs text-slate-600 mt-1">
              Run K-Means clustering with Silhouette validation to identify Champions & At-Risk customers.
            </p>
          </Link>
          <Link href="/ml/forecasting" className="card-surface p-5 hover:border-[#168C83] transition-colors">
            <TrendingUp className="w-5 h-5 text-[#168C83] mb-3" />
            <h3 className="font-semibold text-[#172554]">Sales Forecasting</h3>
            <p className="text-xs text-slate-600 mt-1">
              Compare Baseline, Statsmodels, and XGBoost chronologically for 7–180 day horizons.
            </p>
          </Link>
        </div>

        <div className="card-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-[#172554]">Recent Datasets</h2>
            <Link href="/datasets" className="text-xs font-semibold text-[#168C83] hover:underline">
              View All
            </Link>
          </div>
          {datasets.length === 0 ? (
            <p className="text-sm text-slate-500 py-4">
              No datasets uploaded yet. Upload a CSV or Excel file to begin.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Rows</th>
                    <th className="py-2 pr-4">Columns</th>
                    <th className="py-2 pr-4">Quality</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {datasets.slice(0, 5).map((ds) => (
                    <tr key={ds.id}>
                      <td className="py-2.5 pr-4 font-medium text-[#172554]">{ds.name}</td>
                      <td className="py-2.5 pr-4">{ds.row_count.toLocaleString()}</td>
                      <td className="py-2.5 pr-4">{ds.column_count}</td>
                      <td className="py-2.5 pr-4">{ds.quality_score ?? "—"}/100</td>
                      <td className="py-2.5 pr-4 capitalize">{ds.status}</td>
                      <td className="py-2.5">
                        <Link
                          href={`/datasets/${ds.id}`}
                          className="text-xs font-semibold text-[#168C83] hover:underline"
                        >
                          Preview & Map
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
