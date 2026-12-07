"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  Bot,
  Database,
  FileSpreadsheet,
  FileText,
  HelpCircle,
  History,
  Home,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Package,
  Settings,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  UploadCloud,
  User,
  Users,
  X,
} from "lucide-react";
import { apiFetch, clearStoredSession, ensureGuestOrUserSession } from "@/lib/api";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Workspace",
    items: [
      { label: "Workspace Home", href: "/workspace", icon: Home },
      { label: "Upload Dataset", href: "/datasets/upload", icon: UploadCloud },
      { label: "Dataset Library", href: "/datasets", icon: Database },
      { label: "Data Quality & Clean", href: "/datasets/quality", icon: ShieldCheck },
    ],
  },
  {
    title: "Business Intelligence",
    items: [
      { label: "Overview Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { label: "Sales Analytics", href: "/analytics/sales", icon: BarChart3 },
      { label: "Product Analytics", href: "/analytics/products", icon: Package },
      { label: "Customer Analytics", href: "/analytics/customers", icon: Users },
      { label: "Regional Analytics", href: "/analytics/regional", icon: MapPin },
    ],
  },
  {
    title: "Machine Learning & AI",
    items: [
      { label: "Customer Segmentation", href: "/ml/segmentation", icon: Sparkles },
      { label: "Sales Forecasting", href: "/ml/forecasting", icon: TrendingUp },
      { label: "AI Analytics Assistant", href: "/assistant", icon: Bot },
    ],
  },
  {
    title: "Outputs & Account",
    items: [
      { label: "Reports & Exports", href: "/reports", icon: FileText },
      { label: "Analysis History", href: "/history", icon: History },
      { label: "Notifications", href: "/notifications", icon: Bell },
      { label: "Profile", href: "/profile", icon: User },
      { label: "Settings", href: "/settings", icon: Settings },
      { label: "Help & Docs", href: "/help", icon: HelpCircle },
    ],
  },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sessionInfo, setSessionInfo] = useState<any>(null);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [activeDatasetId, setActiveDatasetId] = useState<string>("");

  useEffect(() => {
    let mounted = true;
    async function init() {
      try {
        await ensureGuestOrUserSession();
        const [me, dsList] = await Promise.all([
          apiFetch("/api/auth/me"),
          apiFetch("/api/datasets"),
        ]);
        if (!mounted) return;
        setSessionInfo(me);
        setDatasets(dsList);
        const saved = localStorage.getItem("rac_active_dataset");
        if (saved && dsList.some((d: any) => d.id === saved)) {
          setActiveDatasetId(saved);
        } else if (dsList.length > 0) {
          setActiveDatasetId(dsList[0].id);
          localStorage.setItem("rac_active_dataset", dsList[0].id);
        }
      } catch {
        // Handled by individual pages
      }
    }
    init();
    return () => {
      mounted = false;
    };
  }, [pathname]);

  const handleDatasetChange = (id: string) => {
    setActiveDatasetId(id);
    localStorage.setItem("rac_active_dataset", id);
    window.dispatchEvent(new CustomEvent("rac-dataset-changed", { detail: id }));
  };

  const handleLogout = () => {
    clearStoredSession();
    router.push("/login");
  };

  return (
    <div className="min-h-screen flex bg-[#F7F8FC]">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#172554] text-white flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-white/10">
          <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight">
            <div className="w-8 h-8 rounded-lg bg-[#168C83] flex items-center justify-center">
              <FileSpreadsheet className="w-4 h-4 text-white" />
            </div>
            <span className="text-sm font-bold">Retail Analytics Cloud</span>
          </Link>
          <button
            className="lg:hidden text-slate-300 hover:text-white"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {NAV_GROUPS.map((group) => (
            <div key={group.title}>
              <p className="px-3 mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.title}
              </p>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setSidebarOpen(false)}
                      className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                        active
                          ? "bg-[#168C83] text-white"
                          : "text-slate-200 hover:bg-white/10 hover:text-white"
                      }`}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-4 border-t border-white/10 text-xs text-slate-300">
          {sessionInfo?.is_guest ? (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-200 font-medium">
                  Guest Mode
                </span>
                <span>24h TTL</span>
              </div>
              <Link
                href="/register"
                className="block w-full text-center py-1.5 rounded bg-white text-[#172554] font-semibold hover:bg-slate-100"
              >
                Create Free Account
              </Link>
            </div>
          ) : (
            <div className="flex items-center justify-between">
              <div className="truncate">
                <p className="font-semibold text-white truncate">
                  {sessionInfo?.user?.full_name || "Account"}
                </p>
                <p className="text-slate-400 truncate">{sessionInfo?.user?.email}</p>
              </div>
              <button
                onClick={handleLogout}
                title="Log out"
                className="p-1.5 rounded hover:bg-white/10 text-slate-300 hover:text-white"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-16 bg-white border-b border-slate-200 px-4 lg:px-8 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-600"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-slate-500 hidden sm:inline">
                Active Dataset:
              </span>
              <select
                value={activeDatasetId}
                onChange={(e) => handleDatasetChange(e.target.value)}
                className="text-sm border border-slate-200 rounded-lg px-3 py-1.5 bg-[#F7F8FC] text-[#172554] font-medium focus:outline-none focus:ring-2 focus:ring-[#168C83]"
              >
                {datasets.length === 0 ? (
                  <option value="">No datasets uploaded</option>
                ) : (
                  datasets.map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.name} ({ds.row_count.toLocaleString()} rows)
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/datasets/upload"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#168C83] text-white text-sm font-medium hover:bg-[#12736b] transition-colors"
            >
              <UploadCloud className="w-4 h-4" />
              <span className="hidden sm:inline">Upload Data</span>
            </Link>
            {sessionInfo?.is_guest && (
              <Link
                href="/login"
                className="text-sm font-medium text-[#40577F] hover:text-[#172554]"
              >
                Sign In
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
