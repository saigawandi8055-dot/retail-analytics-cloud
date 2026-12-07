"use client";

import { useState } from "react";
import Link from "next/link";
import { API_BASE } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch(`${API_BASE}/api/auth/forgot-password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    const data = await res.json();
    setMessage(data.message || "Reset instructions queued.");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F8FC] px-4">
      <div className="card-surface p-8 w-full max-w-md">
        <h1 className="text-xl font-bold text-[#172554] mb-2">Reset your password</h1>
        <p className="text-sm text-slate-500 mb-6">
          Enter your email address and we will send password reset instructions.
        </p>
        {message ? (
          <div className="p-4 rounded-lg bg-emerald-50 text-emerald-700 text-sm mb-4">{message}</div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <input
              type="email"
              required
              placeholder="you@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full py-2.5 rounded-lg bg-[#172554] text-white text-sm font-semibold"
            >
              Send Reset Link
            </button>
          </form>
        )}
        <Link href="/login" className="block text-center mt-4 text-sm text-[#40577F] hover:underline">
          Back to Sign In
        </Link>
      </div>
    </div>
  );
}
