import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { apiRequest, downloadReportFile } from "../api/client";
import { useToast } from "../context/ToastContext";

const REPORT_TYPES = [
  { key: "daily", label: "Daily Report" },
  { key: "weekly", label: "Weekly Report" },
  { key: "waste", label: "Food Waste Report" },
  { key: "forecast", label: "Demand Forecast Report" },
];

export default function ReportsPage() {
  const { addToast } = useToast();
  const [activeType, setActiveType] = useState("daily");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadReport = async (type) => {
    setLoading(true);
    try {
      const res = await apiRequest(`/reports/${type}?format=json`);
      setReport(res);
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReport(activeType);
  }, [activeType]);

  const handleExport = async (format) => {
    try {
      await downloadReportFile(activeType, format);
      addToast(`Exported ${activeType} report as ${format.toUpperCase()}.`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const columns = report?.records?.length
    ? Object.keys(report.records[0]).filter((col) => col !== "data_origin")
    : [];

  return (
    <div className="animate-panel space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-50">Operational &amp; Evidence Reports</h1>
          <p className="mt-1 text-sm text-slate-400">
            Generate daily, weekly, food waste, and demand forecasting reports with explicit assumptions and CSV/PDF export.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => handleExport("csv")}
            className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-sm font-semibold text-cyan-300 hover:bg-cyan-500/20"
          >
            <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => handleExport("pdf")}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:from-cyan-400 hover:to-teal-400"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Export PDF
          </button>
        </div>
      </div>

      {/* Report Tabs */}
      <div className="flex flex-wrap gap-2">
        {REPORT_TYPES.map((rt) => (
          <button
            key={rt.key}
            type="button"
            onClick={() => setActiveType(rt.key)}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
              activeType === rt.key
                ? "bg-cyan-500 text-slate-950 font-semibold"
                : "border border-slate-800 bg-[#0F172A] text-slate-300 hover:border-cyan-500/40"
            }`}
          >
            <FileText className="h-4 w-4" aria-hidden="true" />
            {rt.label}
          </button>
        ))}
      </div>

      {report && (
        <section className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div>
              <h2 className="text-base font-semibold text-slate-100">{report.title}</h2>
              <p className="text-xs text-slate-400">
                Currency: {report.assumptions.currency} · Horizon: {report.assumptions.time_horizon}
              </p>
            </div>
            <span className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-xs text-slate-300">
              {report.record_count} rows
            </span>
          </div>

          {loading ? (
            <p className="py-8 text-center text-sm text-slate-400">Generating report...</p>
          ) : report.records.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">No records found for this report.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <caption className="sr-only">{report.title}</caption>
                <thead>
                  <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                    {columns.map((col) => (
                      <th key={col} scope="col" className="pb-3 pr-4">
                        {col.replace(/_/g, " ")}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70 tabular-nums">
                  {report.records.map((row, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/30">
                      {columns.map((col) => (
                        <td key={col} className="py-2.5 pr-4 text-slate-200">
                          {String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
