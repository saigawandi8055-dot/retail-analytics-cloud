"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, FileSpreadsheet, UploadCloud } from "lucide-react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

export default function UploadDatasetPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<any>(null);

  const handleUpload = async () => {
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const data = await apiFetch("/api/datasets/upload", {
        method: "POST",
        body: formData,
      });
      localStorage.setItem("rac_active_dataset", data.id);
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#172554]">Upload Retail Dataset</h1>
          <p className="text-sm text-[#40577F]">
            Supports CSV, XLSX, and XLS. Files are validated for structure, size, and security.
          </p>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            if (e.dataTransfer.files?.[0]) setFile(e.dataTransfer.files[0]);
          }}
          className={`card-surface p-10 text-center border-2 border-dashed transition-colors ${
            dragging ? "border-[#168C83] bg-[#E9EEF6]/50" : "border-slate-300"
          }`}
        >
          <UploadCloud className="w-10 h-10 text-[#168C83] mx-auto mb-3" />
          <p className="text-sm font-medium text-[#172554]">
            Drag and drop your retail sales file here, or click to browse
          </p>
          <p className="text-xs text-slate-500 mt-1 mb-4">CSV, XLSX, or XLS</p>
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-[#E9EEF6] file:text-[#172554] hover:file:bg-slate-200"
          />

          {file && (
            <div className="mt-5 p-3 rounded-lg bg-[#F7F8FC] border border-slate-200 flex items-center justify-between text-sm">
              <div className="flex items-center gap-2 text-[#172554] font-medium">
                <FileSpreadsheet className="w-4 h-4 text-[#168C83]" />
                <span>{file.name}</span>
              </div>
              <span className="text-xs text-slate-500">
                {(file.size / (1024 * 1024)).toFixed(2)} MB
              </span>
            </div>
          )}

          <button
            disabled={!file || uploading}
            onClick={handleUpload}
            className="mt-6 px-6 py-2.5 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b] disabled:opacity-50"
          >
            {uploading ? "Validating & Processing..." : "Upload & Analyze"}
          </button>
        </div>

        {error && (
          <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-700 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <div className="card-surface p-6 space-y-4 border-emerald-200 bg-emerald-50/40">
            <div className="flex items-center gap-2 text-emerald-700 font-semibold">
              <CheckCircle2 className="w-5 h-5" />
              <span>Dataset uploaded and profiled!</span>
            </div>
            {result.duplicate_warning && (
              <p className="text-xs text-amber-700 bg-amber-50 p-2 rounded">
                {result.duplicate_warning}
              </p>
            )}
            <div className="grid grid-cols-3 gap-4 text-sm">
              <div>
                <p className="text-slate-500 text-xs">Rows</p>
                <p className="font-bold text-[#172554]">{result.row_count.toLocaleString()}</p>
              </div>
              <div>
                <p className="text-slate-500 text-xs">Columns</p>
                <p className="font-bold text-[#172554]">{result.column_count}</p>
              </div>
              <div>
                <p className="text-slate-500 text-xs">Quality Score</p>
                <p className="font-bold text-[#168C83]">{result.quality_score}/100</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-3 pt-2">
              <button
                onClick={() => router.push(`/datasets/${result.id}`)}
                className="px-4 py-2 rounded-lg bg-[#172554] text-white text-sm font-medium"
              >
                Review Column Mapping
              </button>
              <button
                onClick={() => router.push("/dashboard")}
                className="px-4 py-2 rounded-lg bg-[#168C83] text-white text-sm font-medium"
              >
                Open Analytics Dashboard
              </button>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
