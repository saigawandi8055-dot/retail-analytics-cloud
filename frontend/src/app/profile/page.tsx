"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

export default function ProfilePage() {
  const [me, setMe] = useState<any>(null);
  const [fullName, setFullName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    apiFetch("/api/auth/me").then((res) => {
      setMe(res);
      setFullName(res.user?.full_name || "");
      setCompanyName(res.user?.company_name || "");
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, company_name: companyName }),
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <AppShell>
      <div className="max-w-xl space-y-6">
        <h1 className="text-2xl font-bold text-[#172554]">Profile</h1>
        <div className="card-surface p-6">
          {me?.is_guest ? (
            <p className="text-sm text-slate-600">
              You are currently in Guest Mode. Register a free account to customize your profile and
              persist your workspace permanently.
            </p>
          ) : (
            <form onSubmit={handleSave} className="space-y-4">
              {saved && (
                <div className="p-3 rounded bg-emerald-50 text-emerald-700 text-sm">Profile updated!</div>
              )}
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Email</label>
                <input
                  disabled
                  value={me?.user?.email || ""}
                  className="w-full border border-slate-200 bg-slate-50 rounded-lg px-3 py-2 text-sm text-slate-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Full Name</label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Company Name</label>
                <input
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                className="px-5 py-2 rounded-lg bg-[#168C83] text-white text-sm font-semibold"
              >
                Save Changes
              </button>
            </form>
          )}
        </div>
      </div>
    </AppShell>
  );
}
