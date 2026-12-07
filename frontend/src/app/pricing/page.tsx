import Link from "next/link";
import { Check } from "lucide-react";
import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function PricingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-5xl mx-auto px-4 py-14 w-full">
        <div className="text-center mb-12">
          <h1 className="text-3xl font-bold text-[#172554]">Workspaces & Usage Limits</h1>
          <p className="mt-2 text-[#40577F]">
            Configurable application-level starting limits for Guest and Registered workspaces.
          </p>
        </div>
        <div className="grid md:grid-cols-2 gap-6">
          <div className="card-surface p-8 flex flex-col justify-between">
            <div>
              <h2 className="text-xl font-bold text-[#172554]">Guest Workspace</h2>
              <p className="text-sm text-slate-500 mt-1">Explore immediately without registration</p>
              <ul className="mt-6 space-y-3 text-sm text-slate-700">
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 10 MB per upload</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 100,000 rows per dataset</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 3 isolated datasets</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> 24-hour automatic workspace retention</li>
              </ul>
            </div>
            <Link
              href="/workspace"
              className="mt-8 block text-center py-2.5 rounded-lg border border-[#172554] text-[#172554] font-semibold hover:bg-[#E9EEF6]"
            >
              Start as Guest
            </Link>
          </div>

          <div className="card-surface p-8 border-[#168C83] border-2 flex flex-col justify-between">
            <div>
              <h2 className="text-xl font-bold text-[#172554]">Registered Workspace</h2>
              <p className="text-sm text-slate-500 mt-1">Persistent private workspace & history</p>
              <ul className="mt-6 space-y-3 text-sm text-slate-700">
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 50 MB per upload</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 500,000 rows per dataset</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Up to 20 private datasets</li>
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-[#168C83]" /> Saved analyses, forecasts, AI & report history</li>
              </ul>
            </div>
            <Link
              href="/register"
              className="mt-8 block text-center py-2.5 rounded-lg bg-[#168C83] text-white font-semibold hover:bg-[#12736b]"
            >
              Create Free Account
            </Link>
          </div>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
