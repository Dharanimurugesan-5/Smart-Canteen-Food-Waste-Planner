import React, { useEffect, useState } from "react";
import { CalendarOff, CalendarPlus, Database, Save, SlidersHorizontal, XCircle } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function SettingsPage() {
  const { addToast } = useToast();
  const [costs, setCosts] = useState(null);
  const [events, setEvents] = useState([]);
  const [closures, setClosures] = useState([]);
  const [datasetStatus, setDatasetStatus] = useState(null);

  const [newEvent, setNewEvent] = useState({
    event_date: "2026-12-20",
    event_name: "",
    event_type: "Campus Event",
    expected_boost_pct: 25,
  });

  const [newClosure, setNewClosure] = useState({
    closure_date: "2026-12-25",
    reason: "",
  });

  const loadAll = async () => {
    try {
      const [c, e, cl, ds] = await Promise.all([
        apiRequest("/settings/costs"),
        apiRequest("/settings/events"),
        apiRequest("/settings/closures"),
        apiRequest("/settings/dataset-status"),
      ]);
      setCosts(c.cost_settings);
      setEvents(e.events || []);
      setClosures(cl.closures || []);
      setDatasetStatus(ds);
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveCosts = async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/settings/costs", {
        method: "PUT",
        body: JSON.stringify(costs),
      });
      setCosts(res.cost_settings);
      addToast("Cost & shelf-life assumptions saved.", "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const addEvent = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/settings/events", {
        method: "POST",
        body: JSON.stringify(newEvent),
      });
      setNewEvent({ event_date: "2026-12-20", event_name: "", event_type: "Campus Event", expected_boost_pct: 25 });
      addToast("Event added to calendar.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const toggleCancelEvent = async (ev) => {
    try {
      await apiRequest(`/settings/events/${ev.id}`, {
        method: "PUT",
        body: JSON.stringify({ is_cancelled: !ev.is_cancelled, is_active: ev.is_cancelled }),
      });
      addToast(
        !ev.is_cancelled
          ? `Event '${ev.event_name}' cancelled — forecasts will adapt.`
          : `Event '${ev.event_name}' reactivated.`,
        "info"
      );
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const addClosure = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/settings/closures", {
        method: "POST",
        body: JSON.stringify({ ...newClosure, is_closed: true }),
      });
      setNewClosure({ closure_date: "2026-12-25", reason: "" });
      addToast("Unusual closure day recorded.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const removeClosure = async (id) => {
    try {
      await apiRequest(`/settings/closures/${id}`, { method: "DELETE" });
      addToast("Closure day removed.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">System Settings &amp; Calendar</h1>
        <p className="mt-1 text-sm text-slate-400">
          Configure cost multipliers, shelf-life overproduction limits, unusual closure corrections, and campus events.
        </p>
      </div>

      {/* Cost & Shelf-Life Assumptions */}
      {costs && (
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
            <SlidersHorizontal className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            Cost &amp; Shelf-Life Policy Assumptions
          </h2>
          <form onSubmit={saveCosts} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label htmlFor="shortage_mult" className="mb-1 block text-xs font-medium text-slate-300">
                Shortage Penalty Multiplier (× Margin)
              </label>
              <input
                id="shortage_mult"
                type="number"
                step="0.1"
                min="0.1"
                value={costs.shortage_penalty_multiplier}
                onChange={(e) => setCosts({ ...costs, shortage_penalty_multiplier: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <div>
              <label htmlFor="waste_mult" className="mb-1 block text-xs font-medium text-slate-300">
                Waste Penalty Multiplier (× Unit Cost)
              </label>
              <input
                id="waste_mult"
                type="number"
                step="0.1"
                min="0.1"
                value={costs.waste_penalty_multiplier}
                onChange={(e) => setCosts({ ...costs, waste_penalty_multiplier: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <div>
              <label htmlFor="high_cap" className="mb-1 block text-xs font-medium text-slate-300">
                High-Perishability Max Buffer (%)
              </label>
              <input
                id="high_cap"
                type="number"
                step="1"
                min="1"
                value={costs.high_perishability_max_overprep_pct}
                onChange={(e) => setCosts({ ...costs, high_perishability_max_overprep_pct: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <div>
              <label htmlFor="currency_sym" className="mb-1 block text-xs font-medium text-slate-300">
                Currency Code
              </label>
              <input
                id="currency_sym"
                value={costs.currency_symbol}
                onChange={(e) => setCosts({ ...costs, currency_symbol: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <div>
              <label htmlFor="horizon_lbl" className="mb-1 block text-xs font-medium text-slate-300">
                Savings Time Horizon
              </label>
              <input
                id="horizon_lbl"
                value={costs.time_horizon_label}
                onChange={(e) => setCosts({ ...costs, time_horizon_label: e.target.value })}
                className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
              >
                <Save className="h-4 w-4" aria-hidden="true" />
                Save Assumptions
              </button>
            </div>
          </form>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Events Calendar */}
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
            <CalendarPlus className="h-4 w-4 text-teal-400" aria-hidden="true" />
            Campus Events Calendar
          </h2>
          <form onSubmit={addEvent} className="mb-4 grid gap-3 sm:grid-cols-3">
            <input
              type="date"
              required
              aria-label="Event date"
              value={newEvent.event_date}
              onChange={(e) => setNewEvent({ ...newEvent, event_date: e.target.value })}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100"
            />
            <input
              type="text"
              required
              aria-label="Event name"
              placeholder="Event name"
              value={newEvent.event_name}
              onChange={(e) => setNewEvent({ ...newEvent, event_name: e.target.value })}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100"
            />
            <button
              type="submit"
              className="rounded-xl bg-teal-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-teal-400"
            >
              Add Event
            </button>
          </form>
          <div className="space-y-2 max-h-72 scroller-region">
            {events.map((ev) => (
              <div
                key={ev.id}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2.5 text-xs"
              >
                <div>
                  <p className={`font-semibold ${ev.is_cancelled ? "line-through text-slate-500" : "text-slate-100"}`}>
                    {ev.event_name}
                  </p>
                  <p className="text-slate-400">
                    {ev.event_date} · {ev.event_type} (+{ev.expected_boost_pct}%)
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => toggleCancelEvent(ev)}
                  className={`rounded-lg border px-2.5 py-1 font-medium ${
                    ev.is_cancelled
                      ? "border-teal-500/40 text-teal-300 hover:bg-teal-500/10"
                      : "border-rose-500/40 text-rose-300 hover:bg-rose-500/10"
                  }`}
                >
                  {ev.is_cancelled ? "Reactivate" : "Cancel Event"}
                </button>
              </div>
            ))}
          </div>
        </section>

        {/* Closure Days Correction */}
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
            <CalendarOff className="h-4 w-4 text-amber-400" aria-hidden="true" />
            Unusual Closure Days Correction
          </h2>
          <form onSubmit={addClosure} className="mb-4 grid gap-3 sm:grid-cols-3">
            <input
              type="date"
              required
              aria-label="Closure date"
              value={newClosure.closure_date}
              onChange={(e) => setNewClosure({ ...newClosure, closure_date: e.target.value })}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100"
            />
            <input
              type="text"
              required
              aria-label="Closure reason"
              placeholder="Reason (e.g., Strike / Holiday)"
              value={newClosure.reason}
              onChange={(e) => setNewClosure({ ...newClosure, reason: e.target.value })}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100"
            />
            <button
              type="submit"
              className="rounded-xl bg-amber-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400"
            >
              Mark Closed
            </button>
          </form>
          <div className="space-y-2 max-h-72 scroller-region">
            {closures.map((cl) => (
              <div
                key={cl.id}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-3.5 py-2.5 text-xs"
              >
                <div>
                  <p className="font-semibold text-slate-100">{cl.closure_date}</p>
                  <p className="text-slate-400">{cl.reason}</p>
                </div>
                <button
                  type="button"
                  onClick={() => removeClosure(cl.id)}
                  aria-label={`Remove closure ${cl.closure_date}`}
                  className="rounded-lg p-1.5 text-rose-400 hover:bg-rose-500/10"
                >
                  <XCircle className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Dataset Status */}
      {datasetStatus && (
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-2 flex items-center gap-2 text-base font-semibold text-slate-100">
            <Database className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            Dataset &amp; Integration Status
          </h2>
          <div className="grid gap-3 text-xs text-slate-300 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
              <p className="text-slate-400">Dataset Mode</p>
              <p className="mt-1 font-semibold text-teal-300">
                Active Canteen Dataset
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
              <p className="text-slate-400">Demand Records in DB</p>
              <p className="mt-1 font-semibold text-cyan-300 tabular-nums">
                {datasetStatus.total_demand_records}
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
              <p className="text-slate-400">External CSVs in data/raw/</p>
              <p className="mt-1 font-semibold text-slate-200">
                {datasetStatus.raw_csv_files.length > 0
                  ? datasetStatus.raw_csv_files.join(", ")
                  : "None placed yet (using active baseline dataset)"}
              </p>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
