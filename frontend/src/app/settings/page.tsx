"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import AppShell from "@/components/AppShell";
import { apiFetch, clearStoredSession } from "@/lib/api";

export default function SettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<any>(null);

  useEffect(() => {
    apiFetch("/api/auth/me").then(setMe);
  }, []);

  const handleDeleteWorkspace = async () => {
    if (!confirm("Permanently delete your account/workspace and all datasets? This cannot be undone.")) {
      return;
    }
    await apiFetch("/api/auth/account", { method: "DELETE" });
    clearStoredSession();
    router.push("/");
  };

  return (
    <AppShell>
      <div className="max-w-2xl space-y-6">
        <h1 className="text-2xl font-bold text-[#172554]">Workspace Settings</h1>

        <div className="card-surface p-6 space-y-3 text-sm">
          <h2 className="text-base font-semibold text-[#172554]">Usage Limits</h2>
          <p className="text-slate-600">
            Max File Size: <strong>{me?.limits?.max_file_size_mb ?? "—"} MB</strong> • Max Rows:{" "}
            <strong>{me?.limits?.max_rows?.toLocaleString() ?? "—"}</strong> • Max Datasets:{" "}
            <strong>{me?.limits?.max_datasets ?? "—"}</strong>
          </p>
        </div>

        <div className="card-surface p-6 border-rose-200 space-y-3">
          <h2 className="text-base font-semibold text-rose-700">Danger Zone</h2>
          <p className="text-sm text-slate-600">
            Permanently delete your workspace, uploaded datasets, forecasts, and reports.
          </p>
          <button
            onClick={handleDeleteWorkspace}
            className="px-4 py-2 rounded-lg bg-rose-600 text-white text-sm font-semibold hover:bg-rose-700"
          >
            Delete Workspace & Data
          </button>
        </div>
      </div>
    </AppShell>
  );
}
