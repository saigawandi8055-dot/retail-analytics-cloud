"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

export default function HistoryPage() {
  const [wsHistory, setWsHistory] = useState<any>(null);
  const [mlHistory, setMlHistory] = useState<any>(null);

  useEffect(() => {
    Promise.all([apiFetch("/api/workspace/history"), apiFetch("/api/ml/history")]).then(
      ([ws, ml]) => {
        setWsHistory(ws);
        setMlHistory(ml);
      }
    );
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-[#172554]">Analysis & Activity History</h1>

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-3">Saved Analysis Snapshots</h2>
            {!wsHistory?.saved_analyses?.length ? (
              <p className="text-sm text-slate-500">No saved analyses yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 text-sm">
                {wsHistory.saved_analyses.map((a: any) => (
                  <li key={a.id} className="py-2.5">
                    <p className="font-medium text-[#172554]">{a.title}</p>
                    <p className="text-xs text-slate-400">{new Date(a.created_at).toLocaleString()}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card-surface p-6">
            <h2 className="text-base font-semibold text-[#172554] mb-3">Forecast & Segmentation Runs</h2>
            {!mlHistory?.forecasts?.length && !mlHistory?.segmentations?.length ? (
              <p className="text-sm text-slate-500">No ML runs recorded yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 text-sm">
                {mlHistory.forecasts.map((f: any) => (
                  <li key={f.id} className="py-2.5">
                    <p className="font-medium text-[#172554]">
                      Forecast: {f.model_name} ({f.horizon_days}d)
                    </p>
                    <p className="text-xs text-slate-400">{new Date(f.created_at).toLocaleString()}</p>
                  </li>
                ))}
                {mlHistory.segmentations.map((s: any) => (
                  <li key={s.id} className="py-2.5">
                    <p className="font-medium text-[#168C83]">
                      Segmentation: {s.num_clusters} clusters (Silhouette {s.silhouette_score})
                    </p>
                    <p className="text-xs text-slate-400">{new Date(s.created_at).toLocaleString()}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
