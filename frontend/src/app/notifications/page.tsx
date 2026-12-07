"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

export default function NotificationsPage() {
  const [items, setItems] = useState<any[]>([]);

  const load = async () => {
    setItems(await apiFetch("/api/workspace/notifications"));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    await apiFetch(`/api/workspace/notifications/${id}/read`, { method: "POST" });
    load();
  };

  return (
    <AppShell>
      <div className="max-w-3xl space-y-6">
        <h1 className="text-2xl font-bold text-[#172554]">Notifications</h1>
        <div className="card-surface divide-y divide-slate-100">
          {items.length === 0 ? (
            <p className="p-6 text-sm text-slate-500">No notifications.</p>
          ) : (
            items.map((n) => (
              <div key={n.id} className={`p-5 flex items-start justify-between gap-4 ${n.is_read ? "opacity-60" : ""}`}>
                <div>
                  <p className="text-sm font-semibold text-[#172554]">{n.title}</p>
                  <p className="text-sm text-slate-600 mt-0.5">{n.message}</p>
                  <p className="text-xs text-slate-400 mt-1">{new Date(n.created_at).toLocaleString()}</p>
                </div>
                {!n.is_read && (
                  <button
                    onClick={() => markRead(n.id)}
                    className="text-xs font-semibold text-[#168C83] hover:underline shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
