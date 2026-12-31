import RetailPreview from "@/lib/RetailPreview";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Bot,
  FileText,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

const CAPABILITIES = [
  {
    icon: ShieldCheck,
    title: "Automated Data Quality & Cleaning",
    desc: "Detect missing values, duplicates, invalid dates, and outliers with transparent quality scoring and non-destructive undoable cleaning.",
  },
  {
    icon: BarChart3,
    title: "Interactive Retail BI Dashboards",
    desc: "Explore sales trends, product margins, customer cohorts, and regional performance with real-time filters.",
  },
  {
    icon: Sparkles,
    title: "RFM & K-Means Segmentation",
    desc: "Discover Champions, Loyalists, and At-Risk customers using StandardScaler, Elbow method, and Silhouette validation.",
  },
  {
    icon: TrendingUp,
    title: "Chronological Sales Forecasting",
    desc: "Compare Baseline, Statsmodels Exponential Smoothing, and XGBoost models with strict chronological evaluation.",
  },
  {
    icon: Bot,
    title: "Verified-Context AI Assistant",
    desc: "Ask natural-language questions backed by verified backend statistics, with a deterministic engine when no API key is set.",
  },
  {
    icon: FileText,
    title: "Executive PDF & Excel Reports",
    desc: "Export multi-sheet Excel workbooks, sanitized CSVs, and board-ready PDF executive summaries in one click.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />

      <main className="flex-1">
        {/* Hero */}
        <section className="bg-white border-b border-slate-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16 text-center">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-[#E9EEF6] text-[#172554] mb-6">
              Cloud Retail Intelligence & Predictive Analytics
            </span>
            <h1 className="text-4xl sm:text-5xl font-bold text-[#172554] tracking-tight max-w-3xl mx-auto leading-tight">
              Turn Raw Retail Sales Data Into Verified Decisions
            </h1>
            <p className="mt-5 text-lg text-[#40577F] max-w-2xl mx-auto">
              Upload CSV or Excel datasets, clean data quality issues, uncover customer segments,
              forecast future revenue, and generate executive reports in a secure cloud workspace.
            </p>
            <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-4">
              <a href="#preview" className="rounded-lg bg-[#172554] px-6 py-3 font-semibold text-white hover:bg-[#40577F]">
                Try interactive sample
              </a>
              <Link
                href="/workspace"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-[#168C83] text-white font-semibold hover:bg-[#12736b] transition-colors"
              >
                Explore as Guest
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/register"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-lg border border-slate-300 bg-white text-[#172554] font-semibold hover:bg-slate-50 transition-colors"
              >
                Create Private Workspace
              </Link>
            </div>
          </div>
        </section>

        <RetailPreview />

        {/* Capabilities Grid */}
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="text-center mb-12">
            <h2 className="text-2xl font-bold text-[#172554]">End-to-End Analytics Pipeline</h2>
            <p className="mt-2 text-[#40577F]">
              Every metric, forecast, and segment is calculated directly from your uploaded data.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {CAPABILITIES.map((cap) => {
              const Icon = cap.icon;
              return (
                <div key={cap.title} className="card-surface p-6">
                  <div className="w-10 h-10 rounded-lg bg-[#E9EEF6] text-[#172554] flex items-center justify-center mb-4">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-base font-semibold text-[#172554] mb-2">{cap.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{cap.desc}</p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      <PublicFooter />
    </div>
  );
}
