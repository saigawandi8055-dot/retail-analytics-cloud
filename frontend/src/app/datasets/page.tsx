"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Download, Eye, ShieldCheck, Trash2, UploadCloud } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiDownload, apiFetch } from "@/lib/api";

export default function DatasetLibraryPage() {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const data = await apiFetch("/api/datasets");
      setDatasets(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this dataset permanently?")) return;
    await apiFetch(`/api/datasets/${id}`, { method: "DELETE" });
    if (localStorage.getItem("rac_active_dataset") === id) {
      localStorage.removeItem("rac_active_dataset");
    }
    load();
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">Dataset Library</h1>
            <p className="text-sm text-[#40577F]">
              Manage uploaded retail datasets, inspect column mappings, or export cleaned data.
            </p>
          </div>
          <Link
            href="/datasets/upload"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#168C83] text-white text-sm font-semibold"
          >
            <UploadCloud className="w-4 h-4" />
            Upload Dataset
          </Link>
        </div>

        {loading ? (
          <div className="card-surface p-8 text-sm text-slate-500">Loading datasets...</div>
        ) : datasets.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="card-surface overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-[#F7F8FC] text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Dataset</th>
                  <th className="px-5 py-3">Format</th>
                  <th className="px-5 py-3">Rows</th>
                  <th className="px-5 py-3">Quality</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {datasets.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5 font-semibold text-[#172554]">
                      {d.name}
                      <div className="text-xs font-normal text-slate-400">{d.original_filename}</div>
                    </td>
                    <td className="px-5 py-3.5 uppercase text-xs">{d.file_format}</td>
                    <td className="px-5 py-3.5">{d.row_count.toLocaleString()}</td>
                    <td className="px-5 py-3.5 font-medium text-[#168C83]">
                      {d.quality_score ?? "—"}/100
                    </td>
                    <td className="px-5 py-3.5 capitalize">{d.status}</td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <Link
                        href={`/datasets/${d.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-xs font-medium text-[#172554] hover:bg-slate-100"
                      >
                        <Eye className="w-3.5 h-3.5" /> Preview
                      </Link>
                      <Link
                        href="/datasets/quality"
                        onClick={() => localStorage.setItem("rac_active_dataset", d.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-xs font-medium text-[#168C83] hover:bg-slate-100"
                      >
                        <ShieldCheck className="w-3.5 h-3.5" /> Clean
                      </Link>
                      <button
                        onClick={() => apiDownload(`/api/datasets/${d.id}/download`, `${d.name}.csv`)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Download className="w-3.5 h-3.5" /> CSV
                      </button>
                      <button
                        onClick={() => handleDelete(d.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-rose-200 text-xs font-medium text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
