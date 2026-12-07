"use client";

import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiDownload, apiFetch } from "@/lib/api";

export default function ReportsPage() {
  const [datasetId, setDatasetId] = useState("");
  const [reports, setReports] = useState<any[]>([]);
  const [generating, setGenerating] = useState(false);

  const loadReports = async () => {
    const list = await apiFetch("/api/reports");
    setReports(list);
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    loadReports();
    const handler = (e: any) => setDatasetId(e.detail);
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  const handleGenerate = async (fmt: "pdf" | "xlsx" | "csv") => {
    if (!datasetId) return;
    setGenerating(true);
    try {
      const token = localStorage.getItem("rac_token");
      const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${base}/api/reports/${datasetId}/generate?report_format=${fmt}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Failed to generate report");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `retail_analytics_report.${fmt}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      loadReports();
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : (
        <div className="space-y-6">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">Reports & Exports</h1>
            <p className="text-sm text-[#40577F]">
              Generate executive PDF reports, multi-sheet Excel workbooks, and sanitized CSV exports.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            <button
              disabled={generating}
              onClick={() => handleGenerate("pdf")}
              className="card-surface p-6 text-left hover:border-[#168C83] transition-colors"
            >
              <FileText className="w-6 h-6 text-[#172554] mb-3" />
              <h3 className="font-semibold text-[#172554]">Executive PDF Report</h3>
              <p className="text-xs text-slate-500 mt-1">
                KPIs, category & regional tables, top products, methodology & limitations.
              </p>
            </button>

            <button
              disabled={generating}
              onClick={() => handleGenerate("xlsx")}
              className="card-surface p-6 text-left hover:border-[#168C83] transition-colors"
            >
              <FileSpreadsheet className="w-6 h-6 text-[#168C83] mb-3" />
              <h3 className="font-semibold text-[#172554]">Multi-Sheet Excel (.xlsx)</h3>
              <p className="text-xs text-slate-500 mt-1">
                Dedicated sheets for KPIs, Sales Trends, Categories, Regions, Products & Customers.
              </p>
            </button>

            <button
              disabled={generating}
              onClick={() => handleGenerate("csv")}
              className="card-surface p-6 text-left hover:border-[#168C83] transition-colors"
            >
              <Download className="w-6 h-6 text-[#40577F] mb-3" />
              <h3 className="font-semibold text-[#172554]">Sanitized CSV Export</h3>
              <p className="text-xs text-slate-500 mt-1">
                Formula-injection protected active dataset export.
              </p>
            </button>
          </div>

          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-4">Report History</h2>
            {reports.length === 0 ? (
              <p className="text-sm text-slate-500">No reports generated yet.</p>
            ) : (
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2 pr-4">Title</th>
                    <th className="py-2 pr-4">Format</th>
                    <th className="py-2 pr-4">Created</th>
                    <th className="py-2 text-right">Download</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reports.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2.5 pr-4 font-medium text-[#172554]">{r.title}</td>
                      <td className="py-2.5 pr-4 uppercase text-xs">{r.report_format}</td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">
                        {new Date(r.created_at).toLocaleString()}
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          onClick={() =>
                            apiDownload(`/api/reports/${r.id}/download`, `report_${r.id}.${r.report_format}`)
                          }
                          className="text-xs font-semibold text-[#168C83] hover:underline"
                        >
                          Download
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
