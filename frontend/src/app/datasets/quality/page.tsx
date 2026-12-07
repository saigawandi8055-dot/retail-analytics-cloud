"use client";

import { useEffect, useState } from "react";
import { RotateCcw, ShieldCheck, Sparkles } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiDownload, apiFetch } from "@/lib/api";

const AVAILABLE_OPS = [
  { id: "remove_duplicates", label: "Remove Exact Duplicate Rows" },
  { id: "trim_whitespace", label: "Trim Whitespace in Text Columns" },
  { id: "fill_missing", label: "Impute Missing Values (Median / 'Unknown')" },
  { id: "standardize_numeric", label: "Standardize Numeric Currency Formats" },
  { id: "standardize_dates", label: "Standardize Date Formats (YYYY-MM-DD)" },
  { id: "remove_negative_sales", label: "Remove Negative Sales / Quantity Rows" },
];

export default function DataQualityPage() {
  const [datasetId, setDatasetId] = useState("");
  const [quality, setQuality] = useState<any>(null);
  const [selectedOps, setSelectedOps] = useState<string[]>([
    "remove_duplicates",
    "trim_whitespace",
  ]);
  const [preview, setPreview] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const loadQuality = async (id: string) => {
    if (!id) return;
    setLoading(true);
    try {
      const q = await apiFetch(`/api/datasets/${id}/quality`);
      setQuality(q);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    if (id) loadQuality(id);
    const handler = (e: any) => {
      setDatasetId(e.detail);
      loadQuality(e.detail);
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  const toggleOp = (op: string) => {
    setSelectedOps((prev) =>
      prev.includes(op) ? prev.filter((x) => x !== op) : [...prev, op]
    );
  };

  const handleClean = async (previewOnly: boolean) => {
    if (!datasetId || selectedOps.length === 0) return;
    const res = await apiFetch(`/api/datasets/${datasetId}/clean`, {
      method: "POST",
      body: JSON.stringify({ operations: selectedOps, preview_only: previewOnly }),
    });
    if (previewOnly) {
      setPreview(res);
    } else {
      setPreview(null);
      loadQuality(datasetId);
    }
  };

  const handleRestore = async () => {
    if (!datasetId) return;
    await apiFetch(`/api/datasets/${datasetId}/restore`, { method: "POST" });
    setPreview(null);
    loadQuality(datasetId);
  };

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : loading || !quality ? (
        <div className="card-surface p-8 text-sm text-slate-500">Analyzing data quality...</div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-[#172554]">Data Quality & Cleaning</h1>
              <p className="text-xs text-slate-500 mt-1">{quality.methodology}</p>
            </div>
            <div className="flex items-center gap-3">
              {quality.is_cleaned && (
                <button
                  onClick={handleRestore}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm font-medium text-[#172554] hover:bg-slate-50"
                >
                  <RotateCcw className="w-4 h-4" /> Restore Original
                </button>
              )}
              <button
                onClick={() => apiDownload(`/api/datasets/${datasetId}/download`, "cleaned_dataset.csv")}
                className="px-4 py-2 rounded-lg bg-[#172554] text-white text-sm font-semibold"
              >
                Download Active CSV
              </button>
            </div>
          </div>

          {/* Summary Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-[#40577F] uppercase">Quality Score</p>
              <p className="text-3xl font-bold text-[#168C83] mt-2">{quality.quality_score}/100</p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-[#40577F] uppercase">Total Rows</p>
              <p className="text-3xl font-bold text-[#172554] mt-2">
                {quality.total_rows.toLocaleString()}
              </p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-[#40577F] uppercase">Missing Cells</p>
              <p className="text-3xl font-bold text-[#172554] mt-2">
                {quality.missing_values_total.toLocaleString()}
              </p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-[#40577F] uppercase">Duplicate Rows</p>
              <p className="text-3xl font-bold text-[#172554] mt-2">
                {quality.duplicate_rows.toLocaleString()}
              </p>
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            {/* Cleaning Controls */}
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center gap-2 text-[#172554] font-semibold">
                <Sparkles className="w-4 h-4 text-[#168C83]" />
                <h2>Non-Destructive Cleaning Pipeline</h2>
              </div>
              <div className="space-y-2.5">
                {AVAILABLE_OPS.map((op) => (
                  <label
                    key={op.id}
                    className="flex items-center gap-3 p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50 cursor-pointer text-sm"
                  >
                    <input
                      type="checkbox"
                      checked={selectedOps.includes(op.id)}
                      onChange={() => toggleOp(op.id)}
                      className="rounded text-[#168C83]"
                    />
                    <span className="text-[#172554] font-medium">{op.label}</span>
                  </label>
                ))}
              </div>
              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => handleClean(true)}
                  className="px-4 py-2 rounded-lg border border-[#172554] text-[#172554] text-sm font-semibold hover:bg-[#E9EEF6]"
                >
                  Preview Impact
                </button>
                <button
                  onClick={() => handleClean(false)}
                  className="px-4 py-2 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b]"
                >
                  Apply Cleaning
                </button>
              </div>
              {preview && (
                <div className="p-4 rounded-lg bg-[#E9EEF6] text-sm text-[#172554] space-y-1">
                  <p className="font-semibold">Cleaning Preview</p>
                  <p>
                    Rows: {preview.rows_before.toLocaleString()} → {preview.rows_after.toLocaleString()} (
                    {preview.total_affected} cells/rows affected)
                  </p>
                  <p>
                    Projected Quality Score:{" "}
                    <span className="font-bold text-[#168C83]">{preview.projected_quality_score}/100</span>
                  </p>
                </div>
              )}
            </div>

            {/* Detected Issues & Recommendations */}
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center gap-2 text-[#172554] font-semibold">
                <ShieldCheck className="w-4 h-4 text-[#168C83]" />
                <h2>Detected Issues & Recommendations</h2>
              </div>
              {quality.issues.length === 0 && quality.recommendations.length === 0 ? (
                <p className="text-sm text-emerald-700 bg-emerald-50 p-4 rounded-lg">
                  No major data-quality issues detected in this dataset.
                </p>
              ) : (
                <div className="space-y-3 text-sm">
                  {quality.recommendations.map((rec: any) => (
                    <div key={rec.operation} className="p-3 rounded-lg bg-[#F7F8FC] border border-slate-200">
                      <p className="font-semibold text-[#172554]">{rec.title}</p>
                      <p className="text-xs text-slate-600 mt-0.5">{rec.description}</p>
                    </div>
                  ))}
                  {quality.issues.map((iss: any, i: number) => (
                    <div key={i} className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 text-xs">
                      {iss.message}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
