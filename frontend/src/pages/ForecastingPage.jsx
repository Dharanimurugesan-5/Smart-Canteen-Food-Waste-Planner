import React, { useEffect, useState } from "react";
import { AlertTriangle, Cpu, Play, TrendingUp } from "lucide-react";
import {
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
import { useToast } from "../context/ToastContext";

export default function ForecastingPage() {
  const { addToast } = useToast();
  const [metrics, setMetrics] = useState(null);
  const [series, setSeries] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [serviceDate, setServiceDate] = useState("2026-11-19");
  const [mealSlot, setMealSlot] = useState("Lunch");
  const [eventFlag, setEventFlag] = useState("auto");
  const [dayType, setDayType] = useState("");
  const [running, setRunning] = useState(false);

  useEffect(() => {
    Promise.all([
      apiRequest("/forecasts/metrics"),
      apiRequest("/forecasts/actual-vs-predicted"),
    ])
      .then(([m, s]) => {
        setMetrics(m);
        setSeries(s.series || []);
      })
      .catch((err) => addToast(err.message, "error"));
  }, []);

  const runForecast = async (e) => {
    e.preventDefault();
    setRunning(true);
    try {
      const payload = {
        service_date: serviceDate,
        meal_slot: mealSlot,
        save: true,
      };
      if (eventFlag !== "auto") payload.event_flag = Number(eventFlag);
      if (dayType) payload.day_type = dayType;

      const res = await apiRequest("/forecasts/predict", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setPredictions(res.predictions || []);
      addToast("Live ML forecasts generated with 90% prediction intervals.", "success");
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">
          Demand Forecasting &amp; Model Evaluation
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Compares the seasonal/rolling baseline against Scikit-learn candidates on a chronological holdout split using censoring-aware demand targets.
        </p>
      </div>

      {/* Run Forecast Form */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
          <Cpu className="h-4 w-4 text-cyan-400" aria-hidden="true" />
          Generate Next-Service ML Forecast
        </h2>
        <form onSubmit={runForecast} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label htmlFor="fc_date" className="mb-1 block text-xs font-medium text-slate-300">
              Target Service Date
            </label>
            <input
              id="fc_date"
              type="date"
              required
              value={serviceDate}
              onChange={(e) => setServiceDate(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="fc_slot" className="mb-1 block text-xs font-medium text-slate-300">
              Meal Slot
            </label>
            <select
              id="fc_slot"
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
            <label htmlFor="fc_event" className="mb-1 block text-xs font-medium text-slate-300">
              Event Status
            </label>
            <select
              id="fc_event"
              value={eventFlag}
              onChange={(e) => setEventFlag(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="auto">Auto (From Events Calendar)</option>
              <option value="1">Event Planned (1)</option>
              <option value="0">No Event (0)</option>
            </select>
          </div>
          <div>
            <label htmlFor="fc_daytype" className="mb-1 block text-xs font-medium text-slate-300">
              Day Type Override
            </label>
            <select
              id="fc_daytype"
              value={dayType}
              onChange={(e) => setDayType(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="">Auto (Calendar)</option>
              <option value="Weekday">Weekday</option>
              <option value="Weekend">Weekend</option>
              <option value="Exam">Exam</option>
              <option value="Holiday">Holiday</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={running}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:from-cyan-400 hover:to-teal-400 disabled:opacity-60"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              {running ? "Predicting..." : "Run Forecast"}
            </button>
          </div>
        </form>

        {predictions.length > 0 && (
          <div className="mt-6 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Live ML predictions with 90% prediction intervals</caption>
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                  <th scope="col" className="pb-3 pr-4">Item</th>
                  <th scope="col" className="pb-3 pr-4">ML Predicted</th>
                  <th scope="col" className="pb-3 pr-4">Baseline</th>
                  <th scope="col" className="pb-3 pr-4">90% Uncertainty Interval</th>
                  <th scope="col" className="pb-3 pr-4">Event / Day Type</th>
                  <th scope="col" className="pb-3">Censoring Rate</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 tabular-nums">
                {predictions.map((p) => (
                  <tr key={p.item_id}>
                    <td className="py-3 pr-4 font-medium text-slate-100">
                      {p.item_code} — {p.item_name}
                    </td>
                    <td className="py-3 pr-4 font-bold text-cyan-300">{p.predicted_demand}</td>
                    <td className="py-3 pr-4 text-slate-400">{p.baseline_demand}</td>
                    <td className="py-3 pr-4 text-teal-300">
                      [{p.ci_lower}, {p.ci_upper}]
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-300">
                      {p.is_closed ? (
                        <span className="text-rose-300">CLOSED ({p.closure_reason})</span>
                      ) : (
                        `${p.day_type} · Event=${p.event_flag}`
                      )}
                    </td>
                    <td className="py-3 text-xs text-amber-300">
                      {Math.round((p.stockout_history_rate || 0) * 100)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Actual vs Predicted Chart */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
              <TrendingUp className="h-4 w-4 text-teal-400" aria-hidden="true" />
              Holdout Test: Unconstrained Demand vs ML Prediction vs Baseline
            </h2>
            <p className="text-xs text-slate-400">
              Winning model: <span className="font-semibold text-cyan-300">{metrics?.best_model_name}</span> ({metrics?.model_version})
            </p>
          </div>
        </div>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="service_date" stroke="#94A3B8" fontSize={11} />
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
              <Line type="monotone" dataKey="actual_demand" name="Unconstrained Demand" stroke="#14B8A6" strokeWidth={2.2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="predicted_demand" name="ML Predicted" stroke="#06B6D4" strokeWidth={2.2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="baseline_demand" name="Seasonal Baseline" stroke="#F59E0B" strokeDasharray="4 4" strokeWidth={1.8} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Model Comparison Table */}
      {metrics?.evaluation_table && (
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <h2 className="mb-3 text-base font-semibold text-slate-100">
            Model Benchmark Comparison (Chronological Split: {metrics.split_info?.train_rows} Train / {metrics.split_info?.test_rows} Test)
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Model evaluation metrics comparing baseline and ML models</caption>
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                  <th scope="col" className="pb-3 pr-4">Model</th>
                  <th scope="col" className="pb-3 pr-4">Train MAE</th>
                  <th scope="col" className="pb-3 pr-4">Test MAE</th>
                  <th scope="col" className="pb-3 pr-4">Test RMSE</th>
                  <th scope="col" className="pb-3 pr-4">Test R²</th>
                  <th scope="col" className="pb-3">Test MAPE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 tabular-nums">
                {metrics.evaluation_table.map((m) => (
                  <tr
                    key={m.model_name}
                    className={m.model_name === metrics.best_model_name ? "bg-cyan-500/10" : ""}
                  >
                    <td className="py-3 pr-4 font-medium text-slate-100">
                      {m.model_name}{" "}
                      {m.is_baseline && (
                        <span className="ml-2 rounded-full border border-slate-700 bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                          Baseline
                        </span>
                      )}
                      {m.model_name === metrics.best_model_name && (
                        <span className="ml-2 rounded-full border border-cyan-500/40 bg-cyan-500/15 px-2 py-0.5 text-[11px] text-cyan-300">
                          Selected
                        </span>
                      )}
                    </td>
                    <td className="py-3 pr-4 text-slate-300">{m.train_mae}</td>
                    <td className="py-3 pr-4 font-semibold text-slate-100">{m.test_mae}</td>
                    <td className="py-3 pr-4 font-semibold text-cyan-300">{m.test_rmse}</td>
                    <td className="py-3 pr-4 text-teal-300">{m.test_r2}</td>
                    <td className="py-3 text-slate-300">{m.test_mape_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-500/30 bg-amber-950/20 px-4 py-2.5 text-xs text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" aria-hidden="true" />
            <span>
              Conformal 90% error bound: ±{metrics.conformal_q90} units
            </span>
          </div>
        </section>
      )}
    </div>
  );
}
