"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Leaf, Recycle, RefreshCw, BarChart2, ShieldAlert } from "lucide-react";
import { fetchReturns, fetchStats } from "../lib/api";
import { ReturnRequest } from "../types";
import StatusBadge from "../components/StatusBadge";

export default function Home() {
  const [returns, setReturns] = useState<ReturnRequest[]>([]);
  const [stats, setStats] = useState({ total_returns: 0, products_recovered: 0, co2_saved: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const [returnsData, statsData] = await Promise.all([fetchReturns(), fetchStats()]);
        setReturns(returnsData);
        setStats(statsData);
      } catch (err: any) {
        console.error(err);
        setError("Could not connect to circular commerce API. Please ensure the backend is running.");
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  return (
    <div className="space-y-10 animate-fade-in">
      {/* Hero Section */}
      <div className="relative overflow-hidden rounded-3xl border border-slate-800/80 bg-gradient-to-br from-slate-900 to-[#0e1424] p-8 md:p-12 shadow-2xl">
        <div className="absolute top-0 right-0 w-80 h-80 bg-emerald-500/10 rounded-full blur-3xl -z-10" />
        <div className="absolute bottom-0 left-0 w-80 h-80 bg-cyan-500/10 rounded-full blur-3xl -z-10" />
        
        <div className="max-w-2xl space-y-4">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            Circular Economy Intelligence
          </span>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-slate-100 via-slate-100 to-emerald-400">
            Transform Waste into Value with AI
          </h1>
          <p className="text-slate-400 text-lg leading-relaxed">
            Validate returns using computer vision, dynamically evaluate optimal recovery paths (Resell, Refurbish, Donate, Recycle), and connect pre-owned products with buyers.
          </p>
          <div className="pt-4 flex flex-wrap gap-4">
            <Link
              href="/returns/new"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 font-bold hover:scale-[1.02] active:scale-95 transition-all shadow-lg shadow-emerald-500/20"
            >
              Start Return Pipeline
              <ArrowRight className="w-5 h-5" />
            </Link>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex items-start gap-3 text-rose-400">
          <ShieldAlert className="w-6 h-6 shrink-0 mt-0.5" />
          <div>
            <h4 className="font-bold">Backend Connection Failed</h4>
            <p className="text-sm opacity-90">{error}</p>
          </div>
        </div>
      )}

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="relative overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-900/40 backdrop-blur-md p-6 flex items-center justify-between group hover:border-slate-700/80 transition-all duration-300">
          <div className="space-y-1">
            <span className="text-sm text-slate-400">Total Returns Processed</span>
            <p className="text-3xl font-extrabold text-slate-100 font-mono">
              {loading ? "..." : stats.total_returns}
            </p>
          </div>
          <div className="w-12 h-12 rounded-xl bg-blue-500/10 text-blue-400 flex items-center justify-center border border-blue-500/20 group-hover:scale-110 transition-transform">
            <RefreshCw className="w-6 h-6" />
          </div>
        </div>

        <div className="relative overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-900/40 backdrop-blur-md p-6 flex items-center justify-between group hover:border-slate-700/80 transition-all duration-300">
          <div className="space-y-1">
            <span className="text-sm text-slate-400">Products Recovered</span>
            <p className="text-3xl font-extrabold text-slate-100 font-mono">
              {loading ? "..." : stats.products_recovered}
            </p>
          </div>
          <div className="w-12 h-12 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center border border-emerald-500/20 group-hover:scale-110 transition-transform">
            <Recycle className="w-6 h-6" />
          </div>
        </div>

        <div className="relative overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-900/40 backdrop-blur-md p-6 flex items-center justify-between group hover:border-slate-700/80 transition-all duration-300">
          <div className="space-y-1">
            <span className="text-sm text-slate-400">CO2 Equivalent Diverted</span>
            <p className="text-3xl font-extrabold text-slate-100 font-mono">
              {loading ? "..." : `${stats.co2_saved.toFixed(1)} kg`}
            </p>
          </div>
          <div className="w-12 h-12 rounded-xl bg-cyan-500/10 text-cyan-400 flex items-center justify-center border border-cyan-500/20 group-hover:scale-110 transition-transform">
            <Leaf className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Returns Request Table / Workspace */}
      <div className="rounded-2xl border border-slate-800/80 bg-slate-900/20 overflow-hidden shadow-xl">
        <div className="px-6 py-5 border-b border-slate-800/80 flex items-center justify-between flex-wrap gap-4">
          <div className="space-y-1">
            <h2 className="text-xl font-bold text-slate-100">Recent Return Pipelines</h2>
            <p className="text-sm text-slate-400">Track and advance circular commerce steps</p>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <BarChart2 className="w-4 h-4 text-slate-400" />
            <span>Active processing nodes</span>
          </div>
        </div>

        {loading ? (
          <div className="py-20 text-center text-slate-500 space-y-3">
            <div className="w-10 h-10 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto" />
            <p>Loading circular pipeline data...</p>
          </div>
        ) : returns.length === 0 ? (
          <div className="py-16 text-center text-slate-500">
            <p className="text-lg">No return requests found.</p>
            <p className="text-sm opacity-75">Click "Start Return Pipeline" to initiate a new request.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-800/60 bg-slate-900/40 text-slate-400 text-xs font-semibold uppercase tracking-wider">
                  <th className="px-6 py-4">Product Name</th>
                  <th className="px-6 py-4">Submission Date</th>
                  <th className="px-6 py-4">Reason Category</th>
                  <th className="px-6 py-4">Quality Score</th>
                  <th className="px-6 py-4">Pipeline Status</th>
                  <th className="px-6 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/40 text-sm">
                {returns.map((r) => (
                  <tr
                    key={r.id}
                    className="hover:bg-slate-900/30 transition-colors group/row"
                  >
                    <td className="px-6 py-4">
                      <div className="font-semibold text-slate-200">{r.product_name}</div>
                      <div className="text-xs text-slate-500 font-mono truncate max-w-[150px]">{r.id}</div>
                    </td>
                    <td className="px-6 py-4 text-slate-300">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4">
                      <span className="text-xs px-2 py-0.5 rounded bg-slate-800 border border-slate-700/40 text-slate-300 capitalize">
                        {r.reason_category.replace(/_/g, " ")}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono font-bold text-slate-300">
                      {r.quality_score !== null && r.quality_score !== undefined ? (
                        <span className={r.quality_score >= 70 ? "text-emerald-400" : "text-rose-400"}>
                          {r.quality_score}/100
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="px-6 py-4 text-right">
                      <Link
                        href={`/returns/${r.id}`}
                        className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-400 hover:text-emerald-300 group/link bg-emerald-500/5 hover:bg-emerald-500/10 border border-emerald-500/10 hover:border-emerald-500/20 px-3 py-1.5 rounded-lg transition-all"
                      >
                        {r.status === "completed" ? "View Report" : "Run Pipeline"}
                        <ArrowRight className="w-3.5 h-3.5 group-hover/link:translate-x-0.5 transition-transform" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
