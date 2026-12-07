import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function AboutPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-4xl mx-auto px-4 py-14 w-full space-y-6">
        <h1 className="text-3xl font-bold text-[#172554]">About Retail Analytics Cloud</h1>
        <div className="card-surface p-6 space-y-4 text-sm text-slate-700 leading-relaxed">
          <p>
            Retail Analytics Cloud is a cloud-based business intelligence, data quality, and predictive
            analytics SaaS platform engineered for modern retail teams.
          </p>
          <p>
            Unlike static dashboard templates, every KPI, chart, customer segment, and sales forecast
            is computed dynamically from your actual uploaded datasets using Python, Pandas, Scikit-learn,
            Statsmodels, and XGBoost.
          </p>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
