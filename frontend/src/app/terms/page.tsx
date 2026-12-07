import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function TermsPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-4xl mx-auto px-4 py-14 w-full space-y-4">
        <h1 className="text-3xl font-bold text-[#172554]">Terms & Conditions</h1>
        <div className="card-surface p-6 space-y-3 text-sm text-slate-700 leading-relaxed">
          <p>
            Retail Analytics Cloud is provided for business intelligence, exploratory data analysis,
            and predictive modeling. Forecasts are statistical estimates based on historical data and
            do not guarantee future business outcomes.
          </p>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
