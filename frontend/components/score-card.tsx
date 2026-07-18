"use client";
import { motion } from "framer-motion";
export function ScoreCard({ label, value, detail, tone = "cyan" }: { label: string; value: number; detail: string; tone?: "cyan" | "mint" | "amber" | "rose" }) {
  const color = { cyan: "text-cyan", mint: "text-mint", amber: "text-amber-300", rose: "text-rose-300" }[tone];
  return <motion.article initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} className="glass rounded-2xl p-5 shadow-glow"><p className="text-xs uppercase tracking-[.17em] text-slate-400">{label}</p><div className="mt-4 flex items-end justify-between"><strong className={`text-4xl ${color}`}>{value.toFixed(1)}</strong><span className="mb-1 text-xs text-slate-500">/ 100</span></div><div className="mt-4 h-1.5 overflow-hidden rounded bg-slate-700"><motion.div initial={{ width: 0 }} animate={{ width: `${Math.min(value, 100)}%` }} className={`h-full rounded ${tone === "rose" ? "bg-rose-400" : tone === "amber" ? "bg-amber-300" : "bg-cyan"}`} /></div><p className="mt-3 text-xs text-slate-400">{detail}</p></motion.article>;
}
