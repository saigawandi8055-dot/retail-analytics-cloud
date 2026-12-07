import React from "react";
import Link from "next/link";
import { UploadCloud } from "lucide-react";

export default function EmptyState({
  title = "No dataset selected",
  description = "Upload a CSV or Excel retail dataset to unlock analytics, segmentation, forecasting, and AI insights.",
  ctaHref = "/datasets/upload",
  ctaLabel = "Upload Dataset",
}: {
  title?: string;
  description?: string;
  ctaHref?: string;
  ctaLabel?: string;
}) {
  return (
    <div className="card-surface p-10 text-center max-w-lg mx-auto my-8">
      <div className="w-12 h-12 rounded-xl bg-[#E9EEF6] text-[#172554] flex items-center justify-center mx-auto mb-4">
        <UploadCloud className="w-6 h-6" />
      </div>
      <h3 className="text-lg font-semibold text-[#172554] mb-2">{title}</h3>
      <p className="text-sm text-slate-600 mb-6">{description}</p>
      <Link
        href={ctaHref}
        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#168C83] text-white text-sm font-medium hover:bg-[#12736b] transition-colors"
      >
        <UploadCloud className="w-4 h-4" />
        {ctaLabel}
      </Link>
    </div>
  );
}
