import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function FeaturesPage() {
  const sections = [
    {
      title: "Data Ingestion & Automatic Column Mapping",
      points: [
        "Supports CSV, XLSX, and XLS with magic-byte validation and macro/external-link blocking.",
        "Confidence-scored retail field recognition (Order ID, Order Date, Sales, Profit, Customer, Product, Category, Region).",
        "Explicit user confirmation required for low-confidence mappings.",
      ],
    },
    {
      title: "Data Quality & Non-Destructive Cleaning",
      points: [
        "Transparent 0–100 quality score with documented penalty methodology.",
        "Detects missing values, duplicate rows, invalid dates, negative sales, and IQR outliers.",
        "Preview cleaning impacts before applying; restore original dataset anytime.",
      ],
    },
    {
      title: "Machine Learning & AI Analytics",
      points: [
        "RFM + K-Means customer segmentation with Elbow curve and Silhouette validation.",
        "Chronological sales forecasting comparing Baseline, Statsmodels, and XGBoost.",
        "AI Analytics Assistant grounded in verified backend statistics with deterministic fallback.",
      ],
    },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-5xl mx-auto px-4 py-14 w-full">
        <h1 className="text-3xl font-bold text-[#172554] mb-3">Platform Features</h1>
        <p className="text-[#40577F] mb-10">
          Built with strict data integrity, workspace isolation, and production-grade ML pipelines.
        </p>
        <div className="space-y-6">
          {sections.map((s) => (
            <div key={s.title} className="card-surface p-6">
              <h2 className="text-lg font-semibold text-[#172554] mb-3">{s.title}</h2>
              <ul className="list-disc pl-5 space-y-2 text-sm text-slate-600">
                {s.points.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
