import React, { useEffect, useState } from "react";
import { ChefHat, Edit3, ShieldCheck, Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function RecommendationsPage() {
  const { addToast } = useToast();
  const [serviceDate, setServiceDate] = useState("2026-11-19");
  const [mealSlot, setMealSlot] = useState("Lunch");
  const [policy, setPolicy] = useState("balanced");
  const [results, setResults] = useState([]);
  const [overrides, setOverrides] = useState([]);
  const [loading, setLoading] = useState(false);

  const [overrideTarget, setOverrideTarget] = useState(null);
  const [overrideQty, setOverrideQty] = useState("");
  const [overrideReason, setOverrideReason] = useState("");

  const loadOverrides = async () => {
    try {
      const res = await apiRequest("/recommendations/overrides");
      setOverrides(res.overrides || []);
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const generatePlan = async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/recommendations/generate", {
        method: "POST",
        body: JSON.stringify({
          service_date: serviceDate,
          meal_slot: mealSlot,
          policy,
          persist: true,
        }),
      });
      setResults(res.items || []);
      await loadOverrides();
      addToast("Preparation recommendations generated with shelf-life safety checks.", "success");
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    generatePlan();
  }, []);

  const openOverride = (entry) => {
    setOverrideTarget(entry);
    setOverrideQty(String(entry.recommendation.recommended_qty));
    setOverrideReason("");
  };

  const submitOverride = async (e) => {
    e.preventDefault();
    if (!overrideTarget) return;
    try {
      await apiRequest("/recommendations/override", {
        method: "POST",
        body: JSON.stringify({
          recommendation_id: overrideTarget.recommendation_id,
          item_id: overrideTarget.forecast.item_id,
          service_date: serviceDate,
          meal_slot: mealSlot,
          original_recommended_qty: overrideTarget.recommendation.recommended_qty,
          override_qty: Number(overrideQty),
          override_reason: overrideReason,
        }),
      });
      addToast("Manager override saved to MySQL audit log.", "success");
      setOverrideTarget(null);
      await loadOverrides();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">
          Preparation Recommendations &amp; Manager Override
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Balances ML demand uncertainty, unit cost, shortage penalty, and strict shelf-life caps. Managers can override any quantity with an audit reason.
        </p>
      </div>

      {/* Controls */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="rec_date" className="mb-1 block text-xs font-medium text-slate-300">
              Service Date
            </label>
            <input
              id="rec_date"
              type="date"
              value={serviceDate}
              onChange={(e) => setServiceDate(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="rec_slot" className="mb-1 block text-xs font-medium text-slate-300">
              Meal Slot
            </label>
            <select
              id="rec_slot"
              value={mealSlot}
              onChange={(e) => setMealSlot(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="Lunch">Lunch</option>
              <option value="Snacks">Snacks</option>
              <option value="Breakfast">Breakfast</option>
              <option value="Dinner">Dinner</option>
            </select>
          </div>
          <div>
            <label htmlFor="rec_policy" className="mb-1 block text-xs font-medium text-slate-300">
              Decision Policy
            </label>
            <select
              id="rec_policy"
              value={policy}
              onChange={(e) => setPolicy(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="conservative">Conservative (Minimize Waste)</option>
              <option value="balanced">Balanced (Cost Optimal)</option>
              <option value="high_service">High Service (Minimize Stock-Out)</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              type="button"
              onClick={generatePlan}
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:from-cyan-400 hover:to-teal-400 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {loading ? "Computing..." : "Generate Plan"}
            </button>
          </div>
        </div>
      </section>

      {/* Recommendations Cards */}
      <div className="grid gap-4 lg:grid-cols-2">
        {results.map((entry) => {
          const fc = entry.forecast;
          const rec = entry.recommendation;
          return (
            <article
              key={fc.item_id}
              className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5 shadow-lg"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="font-mono text-xs text-cyan-300">{fc.item_code}</span>
                  <h2 className="text-lg font-bold text-slate-50">{fc.item_name}</h2>
                  <p className="text-xs text-slate-400">
                    Forecast: {fc.predicted_demand} units (90% CI: {fc.ci_lower}–{fc.ci_upper})
                  </p>
                </div>
                <div className="rounded-xl border border-teal-500/30 bg-teal-500/10 px-4 py-2 text-right">
                  <p className="text-[11px] uppercase tracking-wider text-teal-300">Recommended Prep</p>
                  <p className="text-2xl font-bold text-teal-200 tabular-nums">
                    {rec.recommended_qty} <span className="text-xs font-normal">units</span>
                  </p>
                </div>
              </div>

              <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl border border-slate-800 bg-slate-900/70 p-3 text-xs tabular-nums">
                <div>
                  <span className="text-slate-400">Exp. Waste</span>
                  <p className="font-semibold text-amber-300">
                    {rec.expected_waste_units} u (₹{rec.expected_waste_cost})
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Exp. Shortage</span>
                  <p className="font-semibold text-rose-300">
                    {rec.expected_shortage_units} u (₹{rec.expected_lost_sales_cost})
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Total Exp. Cost</span>
                  <p className="font-semibold text-cyan-300">₹{rec.total_expected_cost}</p>
                </div>
              </div>

              <p className="mt-3 text-xs leading-relaxed text-slate-300">{rec.explanation}</p>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-3">
                <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
                  <ShieldCheck className="h-4 w-4 text-teal-400" aria-hidden="true" />
                  {rec.shelf_life_capped
                    ? `Shelf-life capped at ${rec.max_safe_qty} units`
                    : `Safe within ${rec.assumptions.shelf_life_hours}h shelf life`}
                </span>
                <button
                  type="button"
                  onClick={() => openOverride(entry)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20"
                >
                  <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                  Override Quantity
                </button>
              </div>
            </article>
          );
        })}
      </div>

      {/* Override Modal */}
      {overrideTarget && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="override-title"
        >
          <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-[#0F172A] p-6 shadow-2xl">
            <h2 id="override-title" className="text-lg font-bold text-slate-50">
              Manager Override — {overrideTarget.forecast.item_name}
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              System recommended: <strong className="text-teal-300">{overrideTarget.recommendation.recommended_qty} units</strong>
            </p>
            <form onSubmit={submitOverride} className="mt-4 space-y-4">
              <div>
                <label htmlFor="ov_qty" className="mb-1 block text-xs font-medium text-slate-300">
                  Override Preparation Quantity
                </label>
                <input
                  id="ov_qty"
                  type="number"
                  min="0"
                  required
                  value={overrideQty}
                  onChange={(e) => setOverrideQty(e.target.value)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="ov_reason" className="mb-1 block text-xs font-medium text-slate-300">
                  Override Justification
                </label>
                <textarea
                  id="ov_reason"
                  rows="3"
                  required
                  minLength={3}
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="e.g., Campus seminar guests arriving for Lunch..."
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div className="flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setOverrideTarget(null)}
                  className="rounded-xl border border-slate-700 bg-slate-900 px-4 py-2 text-sm text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
                >
                  Save Override
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Override Audit Log */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <h2 className="mb-3 flex items-center gap-2 text-base font-semibold text-slate-100">
          <ChefHat className="h-4 w-4 text-cyan-400" aria-hidden="true" />
          Saved Manager Overrides Audit Log
        </h2>
        {overrides.length === 0 ? (
          <p className="text-sm text-slate-400">No manager overrides recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Manager override audit history</caption>
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                  <th scope="col" className="pb-2.5 pr-4">Date &amp; Slot</th>
                  <th scope="col" className="pb-2.5 pr-4">Item</th>
                  <th scope="col" className="pb-2.5 pr-4">Original</th>
                  <th scope="col" className="pb-2.5 pr-4">Override</th>
                  <th scope="col" className="pb-2.5 pr-4">Reason</th>
                  <th scope="col" className="pb-2.5">Manager</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 tabular-nums">
                {overrides.map((o) => (
                  <tr key={o.id}>
                    <td className="py-2.5 pr-4 text-xs text-slate-300">
                      {o.service_date} · {o.meal_slot}
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-slate-100">{o.item_name}</td>
                    <td className="py-2.5 pr-4 text-slate-400">{o.original_recommended_qty}</td>
                    <td className="py-2.5 pr-4 font-semibold text-cyan-300">{o.override_qty}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{o.override_reason}</td>
                    <td className="py-2.5 text-xs text-teal-300">{o.username}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
