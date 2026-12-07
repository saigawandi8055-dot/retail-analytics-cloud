import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-4xl mx-auto px-4 py-14 w-full space-y-4">
        <h1 className="text-3xl font-bold text-[#172554]">Privacy Policy</h1>
        <div className="card-surface p-6 space-y-3 text-sm text-slate-700 leading-relaxed">
          <p>
            All uploaded datasets, analyses, forecasts, and AI conversations are strictly isolated per
            workspace. No user can access another user&apos;s workspace data.
          </p>
          <p>
            Guest workspaces automatically expire after 24 hours. Registered users may delete individual
            datasets or their entire account and associated data at any time from Settings.
          </p>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
