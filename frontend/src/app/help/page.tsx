import AppShell from "@/components/AppShell";

export default function HelpPage() {
  return (
    <AppShell>
      <div className="max-w-3xl space-y-6">
        <h1 className="text-2xl font-bold text-[#172554]">Help & Documentation</h1>
        <div className="card-surface p-6 space-y-4 text-sm text-slate-700 leading-relaxed">
          <div>
            <h2 className="font-semibold text-[#172554]">1. Uploading & Mapping Data</h2>
            <p className="mt-1">
              Upload CSV, XLSX, or XLS files. Retail Analytics Cloud automatically detects retail
              fields such as Order Date, Sales, Profit, Customer ID, Product Name, Category, and Region.
              Review any field below 75% confidence in Dataset Preview.
            </p>
          </div>
          <div>
            <h2 className="font-semibold text-[#172554]">2. Data Quality & Non-Destructive Cleaning</h2>
            <p className="mt-1">
              Your original file is never overwritten. Cleaning operations create a cleaned snapshot
              that can be previewed beforehand and reverted anytime.
            </p>
          </div>
          <div>
            <h2 className="font-semibold text-[#172554]">3. Machine Learning & Forecasting</h2>
            <p className="mt-1">
              Customer Segmentation uses RFM + StandardScaler + K-Means. Sales Forecasting uses strict
              chronological 80/20 evaluation across Baseline, Statsmodels, and XGBoost.
            </p>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
