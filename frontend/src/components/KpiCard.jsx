import React from "react";

export default function KpiCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "cyan",
  badge,
}) {
  const accentStyles = {
    cyan: "border-cyan-500/25 bg-cyan-500/10 text-cyan-300",
    teal: "border-teal-500/25 bg-teal-500/10 text-teal-300",
    amber: "border-amber-500/25 bg-amber-500/10 text-amber-300",
    rose: "border-rose-500/25 bg-rose-500/10 text-rose-300",
    violet: "border-violet-500/25 bg-violet-500/10 text-violet-300",
  };

  return (
    <div className="rounded-2xl border border-slate-800/90 bg-[#0F172A]/90 p-5 shadow-lg transition-colors hover:border-cyan-500/40">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <p className="mt-2 truncate text-2xl font-bold tracking-tight text-slate-50 tabular-nums">
            {value}
          </p>
        </div>
        {Icon && (
          <div className={`rounded-xl border p-2.5 ${accentStyles[accent] || accentStyles.cyan}`}>
            <Icon className="h-5 w-5" aria-hidden="true" />
          </div>
        )}
      </div>
      {(subtitle || badge) && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
          <span>{subtitle}</span>
          {badge && (
            <span className="rounded-full border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-medium text-slate-200">
              {badge}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
