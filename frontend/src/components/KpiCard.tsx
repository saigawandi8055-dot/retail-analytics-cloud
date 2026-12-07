import React from "react";

interface KpiCardProps {
  title: string;
  value: string;
  subtitle?: string;
  trend?: number | null;
  icon?: React.ReactNode;
}

export default function KpiCard({ title, value, subtitle, trend, icon }: KpiCardProps) {
  return (
    <div className="card-surface p-5 flex flex-col justify-between">
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-semibold uppercase tracking-wider text-[#40577F]">
          {title}
        </span>
        {icon && (
          <div className="w-8 h-8 rounded-lg bg-[#E9EEF6] text-[#172554] flex items-center justify-center">
            {icon}
          </div>
        )}
      </div>
      <div className="text-2xl font-bold text-[#172554] tracking-tight">{value}</div>
      <div className="mt-2 flex items-center gap-2 text-xs">
        {trend !== undefined && trend !== null && (
          <span
            className={`font-semibold px-1.5 py-0.5 rounded ${
              trend >= 0
                ? "bg-emerald-50 text-emerald-700"
                : "bg-rose-50 text-rose-700"
            }`}
          >
            {trend >= 0 ? "+" : ""}
            {trend}%
          </span>
        )}
        {subtitle && <span className="text-slate-500">{subtitle}</span>}
      </div>
    </div>
  );
}
