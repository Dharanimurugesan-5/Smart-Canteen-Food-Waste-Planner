import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ClipboardCheck, PlusCircle, ShieldAlert } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function InventoryPage() {
  const { addToast } = useToast();
  const [items, setItems] = useState([]);
  const [records, setRecords] = useState([]);
  const [summary, setSummary] = useState(null);
  const [filterStatus, setFilterStatus] = useState("");
  const [loading, setLoading] = useState(true);

  const [form, setForm] = useState({
    service_date: "2026-11-19",
    meal_slot: "Lunch",
    item_id: "",
    units_prepared: "",
    units_sold: "",
    leftover_units: "",
    other_disposal_units: "0",
    disposal_notes: "",
  });

  const loadData = async (status = filterStatus) => {
    setLoading(true);
    try {
      const [itemsRes, invRes] = await Promise.all([
        apiRequest("/food-items"),
        apiRequest(`/inventory?limit=80${status ? `&status=${status}` : ""}`),
      ]);
      const list = itemsRes.items || [];
      setItems(list);
      if (list.length > 0 && !form.item_id) {
        setForm((prev) => ({ ...prev, item_id: String(list[0].id) }));
      }
      setRecords(invRes.records || []);
      setSummary(invRes.summary || null);
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleFilterChange = (val) => {
    setFilterStatus(val);
    loadData(val);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await apiRequest("/inventory", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          item_id: Number(form.item_id),
          units_prepared: Number(form.units_prepared),
          units_sold: Number(form.units_sold),
          leftover_units: Number(form.leftover_units),
          other_disposal_units: Number(form.other_disposal_units || 0),
        }),
      });
      const recon = res.reconciliation;
      if (recon.reconciliation_status === "MISMATCH") {
        addToast(recon.reconciliation_message, "error");
      } else {
        addToast(recon.reconciliation_message, "success");
      }
      setForm((prev) => ({
        ...prev,
        units_prepared: "",
        units_sold: "",
        leftover_units: "",
        other_disposal_units: "0",
        disposal_notes: "",
      }));
      await loadData();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="animate-panel space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-50">
          Inventory &amp; Reconciliation Audit
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Verifies <code className="text-cyan-300">Prepared = Sold + Leftover</code> when no other disposal is documented, and flags early stock-out censoring.
        </p>
      </div>

      {/* Audit Summary Cards */}
      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-800 bg-[#0F172A] p-4">
            <p className="text-xs uppercase text-slate-400">Total Records</p>
            <p className="mt-1 text-2xl font-bold text-slate-50 tabular-nums">{summary.total_records}</p>
          </div>
          <div className="rounded-2xl border border-teal-500/30 bg-teal-950/20 p-4">
            <p className="text-xs uppercase text-teal-300">Matched</p>
            <p className="mt-1 text-2xl font-bold text-teal-200 tabular-nums">{summary.matched_count}</p>
          </div>
          <div className="rounded-2xl border border-rose-500/40 bg-rose-950/30 p-4">
            <p className="text-xs uppercase text-rose-300">Reconciliation Mismatches</p>
            <p className="mt-1 text-2xl font-bold text-rose-200 tabular-nums">{summary.mismatch_count}</p>
          </div>
          <div className="rounded-2xl border border-amber-500/30 bg-amber-950/20 p-4">
            <p className="text-xs uppercase text-amber-300">Stock-Out Censored</p>
            <p className="mt-1 text-2xl font-bold text-amber-200 tabular-nums">{summary.stockout_censored_count}</p>
          </div>
        </div>
      )}

      {/* Entry Form */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
          <PlusCircle className="h-4 w-4 text-cyan-400" aria-hidden="true" />
          Record Service Inventory &amp; Check Reconciliation
        </h2>
        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="inv_date" className="mb-1 block text-xs font-medium text-slate-300">
              Service Date
            </label>
            <input
              id="inv_date"
              type="date"
              required
              value={form.service_date}
              onChange={(e) => setForm({ ...form, service_date: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="inv_slot" className="mb-1 block text-xs font-medium text-slate-300">
              Meal Slot
            </label>
            <select
              id="inv_slot"
              value={form.meal_slot}
              onChange={(e) => setForm({ ...form, meal_slot: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            >
              <option value="Breakfast">Breakfast</option>
              <option value="Lunch">Lunch</option>
              <option value="Snacks">Snacks</option>
              <option value="Dinner">Dinner</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="inv_item" className="mb-1 block text-xs font-medium text-slate-300">
              Food Item
            </label>
            <select
              id="inv_item"
              required
              value={form.item_id}
              onChange={(e) => setForm({ ...form, item_id: e.target.value })}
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
            <label htmlFor="inv_prep" className="mb-1 block text-xs font-medium text-slate-300">
              Units Prepared
            </label>
            <input
              id="inv_prep"
              type="number"
              min="0"
              required
              value={form.units_prepared}
              onChange={(e) => setForm({ ...form, units_prepared: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="inv_sold" className="mb-1 block text-xs font-medium text-slate-300">
              Units Sold
            </label>
            <input
              id="inv_sold"
              type="number"
              min="0"
              required
              value={form.units_sold}
              onChange={(e) => setForm({ ...form, units_sold: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="inv_left" className="mb-1 block text-xs font-medium text-slate-300">
              Leftover Units
            </label>
            <input
              id="inv_left"
              type="number"
              min="0"
              required
              value={form.leftover_units}
              onChange={(e) => setForm({ ...form, leftover_units: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div>
            <label htmlFor="inv_disp" className="mb-1 block text-xs font-medium text-slate-300">
              Other Documented Disposal
            </label>
            <input
              id="inv_disp"
              type="number"
              min="0"
              value={form.other_disposal_units}
              onChange={(e) => setForm({ ...form, other_disposal_units: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div className="sm:col-span-2 lg:col-span-3">
            <label htmlFor="inv_notes" className="mb-1 block text-xs font-medium text-slate-300">
              Disposal Documentation Notes (Required if Other Disposal &gt; 0)
            </label>
            <input
              id="inv_notes"
              type="text"
              value={form.disposal_notes}
              onChange={(e) => setForm({ ...form, disposal_notes: e.target.value })}
              placeholder="e.g. Spoiled batch discarded, staff meal allocation..."
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              className="w-full rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
            >
              Save &amp; Reconcile
            </button>
          </div>
        </form>
      </section>

      {/* Inventory Ledger Table */}
      <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-slate-100">Reconciled Inventory Ledger</h2>
          <div className="flex items-center gap-2">
            <label htmlFor="status_filter" className="text-xs text-slate-400">
              Filter Status:
            </label>
            <select
              id="status_filter"
              value={filterStatus}
              onChange={(e) => handleFilterChange(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100"
            >
              <option value="">All Records</option>
              <option value="MISMATCH">Mismatches Only</option>
              <option value="DOCUMENTED_DISPOSAL">Documented Disposal</option>
              <option value="MATCHED">Matched</option>
            </select>
          </div>
        </div>

        {loading ? (
          <p className="py-8 text-center text-sm text-slate-400">Loading inventory records...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Inventory reconciliation and stock-out censoring records</caption>
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                  <th scope="col" className="pb-3 pr-3">Date</th>
                  <th scope="col" className="pb-3 pr-3">Slot</th>
                  <th scope="col" className="pb-3 pr-3">Item</th>
                  <th scope="col" className="pb-3 pr-3">Prepared</th>
                  <th scope="col" className="pb-3 pr-3">Sold</th>
                  <th scope="col" className="pb-3 pr-3">Leftover</th>
                  <th scope="col" className="pb-3 pr-3">Disposal</th>
                  <th scope="col" className="pb-3 pr-3">Reconciliation</th>
                  <th scope="col" className="pb-3">Stock-Out</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 tabular-nums">
                {records.map((r) => (
                  <tr
                    key={r.id}
                    className={
                      r.reconciliation_status === "MISMATCH"
                        ? "bg-rose-950/25 hover:bg-rose-950/35"
                        : "hover:bg-slate-800/30"
                    }
                  >
                    <td className="py-3 pr-3 text-xs text-slate-300">{r.service_date}</td>
                    <td className="py-3 pr-3 text-xs text-slate-300">{r.meal_slot}</td>
                    <td className="py-3 pr-3 font-medium text-slate-100">{r.item_name}</td>
                    <td className="py-3 pr-3 text-slate-200">{r.units_prepared}</td>
                    <td className="py-3 pr-3 text-slate-200">{r.units_sold}</td>
                    <td className="py-3 pr-3 text-slate-200">{r.leftover_units}</td>
                    <td className="py-3 pr-3 text-slate-400">{r.other_disposal_units}</td>
                    <td className="py-3 pr-3">
                      {r.reconciliation_status === "MISMATCH" ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-0.5 text-xs font-semibold text-rose-300">
                          <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                          Mismatch ({r.reconciliation_diff > 0 ? `+${r.reconciliation_diff}` : r.reconciliation_diff})
                        </span>
                      ) : r.reconciliation_status === "DOCUMENTED_DISPOSAL" ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-0.5 text-xs font-semibold text-cyan-300">
                          <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" />
                          Disposal Logged
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full border border-teal-500/30 bg-teal-500/10 px-2.5 py-0.5 text-xs font-medium text-teal-300">
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                          Matched
                        </span>
                      )}
                    </td>
                    <td className="py-3">
                      {r.stockout_censored ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-xs text-amber-300">
                          <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                          Censored
                        </span>
                      ) : (
                        <span className="text-xs text-slate-500">Uncensored</span>
                      )}
                    </td>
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
