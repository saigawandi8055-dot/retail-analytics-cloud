"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

const RETAIL_FIELD_OPTIONS = [
  "",
  "order_id",
  "order_date",
  "ship_date",
  "customer_id",
  "customer_name",
  "product_id",
  "product_name",
  "category",
  "sub_category",
  "sales",
  "quantity",
  "discount",
  "profit",
  "region",
  "state",
  "city",
  "segment",
];

export default function DatasetPreviewAndMappingPage() {
  const params = useParams();
  const datasetId = params?.id as string;
  const [data, setData] = useState<any>(null);
  const [mappings, setMappings] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    if (!datasetId) return;
    localStorage.setItem("rac_active_dataset", datasetId);
    apiFetch(`/api/datasets/${datasetId}?page=${page}&page_size=25`).then((res) => {
      setData(res);
      const initial: Record<string, string> = {};
      res.columns.forEach((c: any) => {
        initial[c.column_name] = c.is_confirmed && c.mapped_field ? c.mapped_field : "";
      });
      setMappings(initial);
    });
  }, [datasetId, page]);

  const handleSaveMapping = async () => {
    setSaving(true);
    setSavedMsg("");
    try {
      const res = await apiFetch(`/api/datasets/${datasetId}/mapping`, {
        method: "PUT",
        body: JSON.stringify({ mappings }),
      });
      setSavedMsg(`Column mappings saved! Updated quality score: ${res.quality_score}/100`);
    } finally {
      setSaving(false);
    }
  };

  if (!data) {
    return (
      <AppShell>
        <div className="card-surface p-8 text-sm text-slate-500">Loading dataset preview...</div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">{data.dataset.name}</h1>
            <p className="text-sm text-[#40577F]">
              {data.dataset.row_count.toLocaleString()} rows • {data.dataset.column_count} columns • Quality{" "}
              <span className="font-semibold text-[#168C83]">{data.dataset.quality_score}/100</span>
            </p>
          </div>
          <button
            onClick={handleSaveMapping}
            disabled={saving}
            className="px-5 py-2 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b] disabled:opacity-50"
          >
            {saving ? "Saving..." : "Confirm Column Mappings"}
          </button>
        </div>

        {savedMsg && (
          <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-700">
            {savedMsg}
          </div>
        )}

        {/* Column Mapping Table */}
        <div className="card-surface p-6">
          <h2 className="text-base font-semibold text-[#172554] mb-1">Automatic Column Mapping</h2>
          <p className="text-xs text-slate-500 mb-4">
            Low-confidence mappings (&lt;75%) are never silently applied. Review and confirm below.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-4">Source Column</th>
                  <th className="py-2 pr-4">Type</th>
                  <th className="py-2 pr-4">Nulls</th>
                  <th className="py-2 pr-4">Confidence</th>
                  <th className="py-2">Mapped Retail Field</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.columns.map((col: any) => (
                  <tr key={col.id}>
                    <td className="py-2.5 pr-4 font-medium text-[#172554]">{col.column_name}</td>
                    <td className="py-2.5 pr-4 text-xs uppercase text-slate-500">{col.detected_dtype}</td>
                    <td className="py-2.5 pr-4">{col.null_count}</td>
                    <td className="py-2.5 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-medium ${
                          col.mapping_confidence >= 0.75
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                      >
                        {Math.round(col.mapping_confidence * 100)}%
                      </span>
                    </td>
                    <td className="py-2.5">
                      <select
                        value={mappings[col.column_name] || ""}
                        onChange={(e) =>
                          setMappings((prev) => ({ ...prev, [col.column_name]: e.target.value }))
                        }
                        className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm bg-white"
                      >
                        {RETAIL_FIELD_OPTIONS.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt || "— Unmapped —"}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Data Preview */}
        <div className="card-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-[#172554]">Dataset Preview</h2>
            <div className="flex items-center gap-2 text-xs">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40"
              >
                Prev
              </button>
              <span>Page {page}</span>
              <button
                disabled={page * 25 >= data.preview.total_rows}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1 rounded border border-slate-200 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-[#F7F8FC] text-slate-600 border-b border-slate-200">
                <tr>
                  {data.preview.columns.map((c: string) => (
                    <th key={c} className="px-3 py-2 whitespace-nowrap">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.preview.rows.map((row: any, idx: number) => (
                  <tr key={idx}>
                    {data.preview.columns.map((c: string) => (
                      <td key={c} className="px-3 py-2 whitespace-nowrap text-slate-700">
                        {String(row[c] ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
