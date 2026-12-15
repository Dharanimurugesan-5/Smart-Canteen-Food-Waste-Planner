import React, { useEffect, useState } from "react";
import {
  ChefHat,
  IndianRupee,
  PackageCheck,
  Percent,
  ShoppingBag,
  Trash2,
  TrendingUp,
  UtensilsCrossed,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import KpiCard from "../components/KpiCard";

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest("/dashboard/summary")
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-400">
        Loading canteen dashboard metrics...
      </div>
    );
  }

  if (error) {
    return (
      <div role="alert" className="rounded-2xl border border-rose-500/40 bg-rose-950/40 p-6 text-rose-200">
        {error}
      </div>
    );
  }

  const { kpis, daily_series, weekly_series, next_service_date, next_service_items, assumptions } = data;

  return (
    <div className="animate-panel space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-50">Operations Overview</h1>
          <p className="mt-1 text-sm text-slate-400">
            Live summary across {assumptions.time_horizon} ({assumptions.currency}) &middot; Next forecast date:{" "}
            <span className="font-semibold text-cyan-300">{next_service_date}</span>
          </p>
        </div>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          title="Total Food Items"
          value={kpis.total_food_items}
          subtitle="Active menu items tracked"
          icon={UtensilsCrossed}
          accent="cyan"
        />
        <KpiCard
          title="Total Prepared Qty"
          value={kpis.total_prepared_qty.toLocaleString()}
          subtitle="Cumulative units prepared"
          icon={PackageCheck}
          accent="cyan"
        />
        <KpiCard
          title="Total Sold Qty"
          value={kpis.total_sold_qty.toLocaleString()}
          subtitle={`${kpis.stockout_censored_services} censored stock-outs`}
          icon={ShoppingBag}
          accent="teal"
        />
        <KpiCard
          title="Total Leftover Qty"
          value={kpis.total_leftover_qty.toLocaleString()}
          subtitle={`${kpis.reconciliation_mismatch_count} reconciliation mismatches`}
          icon={Trash2}
          accent="amber"
        />
        <KpiCard
          title="Food Waste %"
          value={`${kpis.food_waste_pct}%`}
          subtitle="Leftover / Prepared ratio"
          icon={Percent}
          accent={kpis.food_waste_pct > 12 ? "rose" : "teal"}
        />
        <KpiCard
          title="Predicted Demand (Next)"
          value={kpis.predicted_demand_next_service}
          subtitle="ML forecast (Lunch slot)"
          icon={TrendingUp}
          accent="cyan"
        />
        <KpiCard
          title="Recommended Prep (Next)"
          value={kpis.recommended_prep_next_service}
          subtitle="Shelf-life constrained qty"
          icon={ChefHat}
          accent="teal"
        />
        <KpiCard
          title="Estimated Waste Cost"
          value={`₹${kpis.estimated_waste_cost.toLocaleString()}`}
          subtitle={`Lost-sales est: ₹${kpis.estimated_lost_sales_cost.toLocaleString()}`}
          icon={IndianRupee}
          accent="rose"
        />
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="text-base font-semibold text-slate-100">
            Daily Prepared vs Sold &amp; Leftover (Last 14 Days)
          </h2>
          <p className="mb-4 text-xs text-slate-400">
            Tracks daily production alignment against observed sales.
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={daily_series}>
                <defs>
                  <linearGradient id="prepGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#06B6D4" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="soldGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#14B8A6" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#14B8A6" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="date" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0B1120",
                    borderColor: "#334155",
                    borderRadius: "12px",
                    color: "#F8FAFC",
                  }}
                />
                <Legend />
                <Area type="monotone" dataKey="prepared" name="Prepared" stroke="#06B6D4" fill="url(#prepGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="sold" name="Sold" stroke="#14B8A6" fill="url(#soldGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="leftover" name="Leftover" stroke="#F59E0B" fill="transparent" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="text-base font-semibold text-slate-100">
            Weekly Totals &amp; Waste Percentage
          </h2>
          <p className="mb-4 text-xs text-slate-400">
            Aggregated weekly kitchen output and waste rate.
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={weekly_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="week" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0B1120",
                    borderColor: "#334155",
                    borderRadius: "12px",
                    color: "#F8FAFC",
                  }}
                />
                <Legend />
                <Bar dataKey="prepared" name="Prepared" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                <Bar dataKey="sold" name="Sold" fill="#14B8A6" radius={[6, 6, 0, 0]} />
                <Bar dataKey="leftover" name="Leftover" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Next-Service Item Breakdown */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-100">
              Next-Service ML Forecast &amp; Safe Prep Summary ({next_service_date} &middot; Lunch)
            </h2>
            <p className="text-xs text-slate-400">
              Live predictions from trained Gradient Boosting model with 90% prediction intervals and shelf-life caps.
            </p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Next service item-level demand predictions and preparation quantities</caption>
            <thead>
              <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                <th scope="col" className="pb-3 pr-4">Code</th>
                <th scope="col" className="pb-3 pr-4">Menu Item</th>
                <th scope="col" className="pb-3 pr-4">Predicted Demand</th>
                <th scope="col" className="pb-3 pr-4">90% Interval</th>
                <th scope="col" className="pb-3">Recommended Prep</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 tabular-nums">
              {next_service_items.map((row) => (
                <tr key={row.item_id} className="hover:bg-slate-800/30">
                  <td className="py-3 pr-4 font-mono text-xs text-cyan-300">{row.item_code}</td>
                  <td className="py-3 pr-4 font-medium text-slate-100">{row.item_name}</td>
                  <td className="py-3 pr-4 text-slate-200">{row.predicted_demand}</td>
                  <td className="py-3 pr-4 text-slate-400">
                    {row.ci_lower} – {row.ci_upper}
                  </td>
                  <td className="py-3 font-semibold text-teal-300">{row.recommended_qty} units</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
