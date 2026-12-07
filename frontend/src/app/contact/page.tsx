"use client";

import { useState } from "react";
import { PublicFooter, PublicHeader } from "@/components/PublicChrome";

export default function ContactPage() {
  const [submitted, setSubmitted] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8FC]">
      <PublicHeader />
      <main className="flex-1 max-w-xl mx-auto px-4 py-14 w-full">
        <h1 className="text-3xl font-bold text-[#172554] mb-2">Contact Us</h1>
        <p className="text-sm text-[#40577F] mb-8">
          Questions about deployment, enterprise limits, or academic evaluation? Send us a note.
        </p>
        <div className="card-surface p-6">
          {submitted ? (
            <div className="text-sm text-emerald-700 bg-emerald-50 p-4 rounded-lg">
              Thank you! Your inquiry has been recorded.
            </div>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setSubmitted(true);
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Name</label>
                <input required className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Email</label>
                <input type="email" required className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#172554] mb-1">Message</label>
                <textarea rows={4} required className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm" />
              </div>
              <button
                type="submit"
                className="w-full py-2.5 rounded-lg bg-[#172554] text-white text-sm font-semibold hover:bg-[#1e3170]"
              >
                Send Message
              </button>
            </form>
          )}
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
