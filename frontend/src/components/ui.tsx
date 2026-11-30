import type { ButtonHTMLAttributes, ReactNode } from "react";

export function Panel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-line bg-white shadow-panel ${className}`}>{children}</section>;
}
export function SectionHeading({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return <div className="mb-4 flex items-start justify-between gap-3"><div><h2 className="text-[15px] font-bold tracking-tight text-ink">{title}</h2>{subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}</div>{action}</div>;
}
export function Button({ children, className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-xl px-3.5 text-sm font-semibold transition hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-50 ${className}`} {...props}>{children}</button>;
}
export function Verdict({ type, children }: { type: "scam" | "suspicious" | "verified"; children: ReactNode }) {
  const styles = {
    scam: "bg-red-50 text-red-700 ring-red-200",
    suspicious: "bg-amber-50 text-amber-800 ring-amber-200",
    verified: "bg-emerald-50 text-emerald-700 ring-emerald-200"
  };
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold ring-1 ring-inset ${styles[type]}`}>{children}</span>;
}
export function TinyLabel({ children }: { children: ReactNode }) {
  return <span className="text-[10px] font-bold uppercase tracking-[.13em] text-slate-400">{children}</span>;
}
