import React, { useEffect, useState } from "react";
import { AlertOctagon, Flame, IndianRupee, Percent, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import KpiCard from "../components/KpiCard";
import { useToast } from "../context/ToastContext";

export default function WasteAnalyticsPage() {
  const { addToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest("/analytics/waste")
      .then((res) => setData(res))
      .catch((err) => addToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="py-12 text-center text-slate-400">Loading waste analytics...</p>;
  if (!data) return null;

  const { summary, daily_waste, weekly_waste, item_waste, assumptions } = data;

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">Food Waste Analytics</h1>
        <p className="mt-1 text-sm text-slate-400">
          Daily, weekly, and item-wise waste rates and estimated financial cost ({assumptions.currency} · {assumptions.time_horizon}).
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Overall Waste %" value={`${summary.overall_waste_pct}%`} icon={Percent} accent="amber" />
        <KpiCard title="Total Leftover Units" value={summary.total_leftover_units.toLocaleString()} icon={Trash2} accent="rose" />
        <KpiCard title="Estimated Waste Cost" value={`₹${summary.total_waste_cost.toLocaleString()}`} icon={IndianRupee} accent="rose" />
        <KpiCard
          title="High-Wastage Items"
          value={summary.high_wastage_items_count}
          subtitle={assumptions.high_wastage_rule}
          icon={Flame}
          accent="amber"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-3 text-base font-semibold text-slate-100">Daily Waste % &amp; Cost</h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={daily_waste}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="service_date" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0B1120", borderColor: "#334155", borderRadius: "12px" }}
                />
                <Legend />
                <Line type="monotone" dataKey="waste_pct" name="Waste %" stroke="#F59E0B" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="leftover" name="Leftover Units" stroke="#F43F5E" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-3 text-base font-semibold text-slate-100">Weekly Waste Cost (₹)</h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={weekly_waste}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="week" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0B1120", borderColor: "#334155", borderRadius: "12px" }}
                />
                <Legend />
                <Bar dataKey="waste_cost" name="Waste Cost (₹)" fill="#F43F5E" radius={[6, 6, 0, 0]} />
                <Bar dataKey="leftover" name="Leftover Units" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <h2 className="mb-3 text-base font-semibold text-slate-100">Item-Wise Waste Breakdown</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Item-wise food waste percentage and cost</caption>
            <thead>
              <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                <th scope="col" className="pb-3 pr-4">Item</th>
                <th scope="col" className="pb-3 pr-4">Perishability</th>
                <th scope="col" className="pb-3 pr-4">Prepared</th>
                <th scope="col" className="pb-3 pr-4">Sold</th>
                <th scope="col" className="pb-3 pr-4">Leftover</th>
                <th scope="col" className="pb-3 pr-4">Waste %</th>
                <th scope="col" className="pb-3 pr-4">Waste Cost</th>
                <th scope="col" className="pb-3">Alert</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 tabular-nums">
              {item_waste.map((item) => (
                <tr key={item.item_id} className={item.high_wastage ? "bg-rose-950/20" : ""}>
                  <td className="py-3 pr-4 font-medium text-slate-100">
                    {item.item_code} — {item.item_name}
                  </td>
                  <td className="py-3 pr-4 text-slate-300">{item.perishability}</td>
                  <td className="py-3 pr-4 text-slate-300">{item.prepared.toLocaleString()}</td>
                  <td className="py-3 pr-4 text-slate-300">{item.sold.toLocaleString()}</td>
                  <td className="py-3 pr-4 text-amber-300">{item.leftover.toLocaleString()}</td>
                  <td className="py-3 pr-4 font-semibold text-slate-100">{item.waste_pct}%</td>
                  <td className="py-3 pr-4 font-semibold text-rose-300">₹{item.waste_cost.toLocaleString()}</td>
                  <td className="py-3">
                    {item.high_wastage ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-0.5 text-xs font-semibold text-rose-300">
                        <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
                        High Wastage
                      </span>
                    ) : (
                      <span className="text-xs text-teal-400">Normal</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
