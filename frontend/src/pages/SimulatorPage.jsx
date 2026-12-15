import React, { useEffect, useState } from "react";
import { Play, ShieldAlert, Sliders } from "lucide-react";
import {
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
import { useToast } from "../context/ToastContext";

export default function SimulatorPage() {
  const { addToast } = useToast();
  const [items, setItems] = useState([]);
  const [itemId, setItemId] = useState("");
  const [serviceDate, setServiceDate] = useState("2026-11-19");
  const [mealSlot, setMealSlot] = useState("Lunch");
  const [shortagePenalty, setShortagePenalty] = useState(55);
  const [wastePenalty, setWastePenalty] = useState(42);
  const [eventFlag, setEventFlag] = useState(0);
  const [perishability, setPerishability] = useState("High");
  const [simResult, setSimResult] = useState(null);
  const [running, setRunning] = useState(false);

  const runSimulation = async (overrideParams = null) => {
    setRunning(true);
    try {
      const p = overrideParams || {
        item_id: Number(itemId),
        service_date: serviceDate,
        meal_slot: mealSlot,
        shortage_penalty: Number(shortagePenalty),
        waste_penalty: Number(wastePenalty),
        event_flag: Number(eventFlag),
        perishability,
      };
      const res = await apiRequest("/simulator/run", {
        method: "POST",
        body: JSON.stringify(p),
      });
      setSimResult(res);
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    apiRequest("/food-items")
      .then((res) => {
        const list = res.items || [];
        setItems(list);
        if (list.length > 0) {
          const first = list[0];
          setItemId(String(first.id));
          setWastePenalty(first.unit_cost);
          setShortagePenalty(Math.round((first.selling_price - first.unit_cost) * 1.5));
          setPerishability(first.perishability);
          runSimulation({
            item_id: first.id,
            service_date: serviceDate,
            meal_slot: mealSlot,
            shortage_penalty: Math.round((first.selling_price - first.unit_cost) * 1.5),
            waste_penalty: first.unit_cost,
            event_flag: 0,
            perishability: first.perishability,
          });
        }
      })
      .catch((err) => addToast(err.message, "error"));
  }, []);

  const handleItemChange = (newId) => {
    setItemId(newId);
    const chosen = items.find((i) => String(i.id) === String(newId));
    if (chosen) {
      setWastePenalty(chosen.unit_cost);
      setShortagePenalty(Math.round((chosen.selling_price - chosen.unit_cost) * 1.5));
      setPerishability(chosen.perishability);
    }
  };

  const chartData = (simResult?.policies || []).map((p) => ({
    policy: p.policy_label.replace(" Policy", ""),
    recommended_qty: p.recommended_qty,
    expected_waste_cost: p.expected_waste_cost,
    expected_lost_sales_cost: p.expected_lost_sales_cost,
    total_expected_cost: p.total_expected_cost,
  }));

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">
          Three-Policy Scenario Simulator
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Vary shortage penalty, waste penalty, event status, and perishability to compare Conservative, Balanced, and High-Service policies side-by-side.
        </p>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
          <Sliders className="h-4 w-4 text-cyan-400" aria-hidden="true" />
          Simulation Assumptions
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="sim_item" className="mb-1 block text-xs font-medium text-slate-300">
              Menu Item
            </label>
            <select
              id="sim_item"
              value={itemId}
              onChange={(e) => handleItemChange(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              {items.map((it) => (
                <option key={it.id} value={it.id}>
                  {it.item_code} — {it.item_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="sim_date" className="mb-1 block text-xs font-medium text-slate-300">
              Service Date
            </label>
            <input
              id="sim_date"
              type="date"
              value={serviceDate}
              onChange={(e) => setServiceDate(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="sim_slot" className="mb-1 block text-xs font-medium text-slate-300">
              Meal Slot
            </label>
            <select
              id="sim_slot"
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
            <label htmlFor="sim_event" className="mb-1 block text-xs font-medium text-slate-300">
              Planned Event Status
            </label>
            <select
              id="sim_event"
              value={eventFlag}
              onChange={(e) => setEventFlag(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value={0}>No Event / Cancelled (0)</option>
              <option value={1}>Active Campus Event (1)</option>
            </select>
          </div>

          <div>
            <label htmlFor="sim_shortage" className="mb-1 block text-xs font-medium text-slate-300">
              Shortage Penalty (₹/unit): <strong className="text-cyan-300">₹{shortagePenalty}</strong>
            </label>
            <input
              id="sim_shortage"
              type="range"
              min="10"
              max="250"
              step="5"
              value={shortagePenalty}
              onChange={(e) => setShortagePenalty(Number(e.target.value))}
              className="w-full"
            />
          </div>
          <div>
            <label htmlFor="sim_waste" className="mb-1 block text-xs font-medium text-slate-300">
              Waste Penalty (₹/unit): <strong className="text-amber-300">₹{wastePenalty}</strong>
            </label>
            <input
              id="sim_waste"
              type="range"
              min="5"
              max="150"
              step="1"
              value={wastePenalty}
              onChange={(e) => setWastePenalty(Number(e.target.value))}
              className="w-full"
            />
          </div>
          <div>
            <label htmlFor="sim_perish" className="mb-1 block text-xs font-medium text-slate-300">
              Perishability Assumption
            </label>
            <select
              id="sim_perish"
              value={perishability}
              onChange={(e) => setPerishability(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="High">High (Max +12% Safety Cap)</option>
              <option value="Medium">Medium (Max +25% Safety Cap)</option>
              <option value="Low">Low (Max +40% Safety Cap)</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              type="button"
              onClick={() => runSimulation()}
              disabled={running}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:from-cyan-400 hover:to-teal-400 disabled:opacity-60"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              {running ? "Simulating..." : "Run Simulation"}
            </button>
          </div>
        </div>
      </section>

      {simResult && (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            {simResult.policies.map((p) => (
              <article
                key={p.policy}
                className={`rounded-2xl border p-5 ${
                  p.policy === "balanced"
                    ? "border-cyan-500/50 bg-[#0F172A]"
                    : "border-slate-800 bg-[#0F172A]/85"
                }`}
              >
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-slate-50">{p.policy_label}</h3>
                  {p.shelf_life_capped && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-300">
                      <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                      Safety Capped
                    </span>
                  )}
                </div>
                <p className="mt-2 text-3xl font-extrabold text-cyan-300 tabular-nums">
                  {p.recommended_qty} <span className="text-sm font-normal text-slate-400">units</span>
                </p>
                <dl className="mt-4 space-y-2 text-xs tabular-nums">
                  <div className="flex justify-between">
                    <dt className="text-slate-400">Expected Wastage</dt>
                    <dd className="text-amber-300">{p.expected_waste_units} units</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-400">Expected Shortage</dt>
                    <dd className="text-rose-300">{p.expected_shortage_units} units</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-400">Expected Waste Cost</dt>
                    <dd className="text-slate-200">₹{p.expected_waste_cost}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-400">Expected Lost-Sales Cost</dt>
                    <dd className="text-slate-200">₹{p.expected_lost_sales_cost}</dd>
                  </div>
                  <div className="flex justify-between border-t border-slate-800 pt-2 text-sm font-bold">
                    <dt className="text-slate-200">Total Expected Cost</dt>
                    <dd className="text-teal-300">₹{p.total_expected_cost}</dd>
                  </div>
                </dl>
              </article>
            ))}
          </div>

          <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
            <h2 className="mb-3 text-base font-semibold text-slate-100">
              Policy Cost Trade-Off Comparison (Predicted Demand: {simResult.forecast.predicted_demand} units)
            </h2>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="policy" stroke="#94A3B8" fontSize={12} />
                  <YAxis stroke="#94A3B8" fontSize={12} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0B1120", borderColor: "#334155", borderRadius: "12px" }}
                  />
                  <Legend />
                  <Bar dataKey="expected_waste_cost" name="Expected Waste Cost (₹)" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="expected_lost_sales_cost" name="Expected Lost-Sales Cost (₹)" fill="#F43F5E" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="total_expected_cost" name="Total Expected Cost (₹)" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
