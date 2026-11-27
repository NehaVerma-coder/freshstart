"use client";

export type TraceEvent = {
  run_id?: string;
  email_id?: string;
  node: string;
  status: string;
  tier_used: string | null;
  tool?: string | null;
  ms: number;
  verdict?: string | null;
  error?: string;
};

const tierStyle: Record<string, string> = {
  groq: "bg-orange-100 text-orange-900",
  gemini: "bg-blue-100 text-blue-900",
  local: "bg-emerald-100 text-emerald-900",
  mock: "bg-slate-200 text-slate-800",
};

export default function TracePanel({ events }: { events: TraceEvent[] }) {
  return (
    <aside
      aria-labelledby="trace-title"
      className="w-full shrink-0 rounded-lg border bg-white p-4 text-sm md:w-80"
    >
      <h2 id="trace-title" className="mb-2 font-semibold text-slate-900">
        Agent trace
      </h2>
      {events.length === 0 && <p className="text-slate-600">No run yet.</p>}
      <ol aria-live="polite" aria-relevant="additions" className="space-y-1.5 font-mono text-xs">
        {events.map((ev, idx) => (
          <li key={`${ev.node}-${idx}`} className="flex items-center gap-2">
            <span className="w-20 truncate font-medium text-slate-900">{ev.node}</span>
            <span className={ev.status === "error" ? "text-red-700" : "text-slate-700"}>
              {ev.status}
            </span>
            {ev.tool && <span className="text-purple-800">{ev.tool}</span>}
            {ev.tier_used && (
              <span className={`rounded px-1.5 py-0.5 ${tierStyle[ev.tier_used] ?? "bg-slate-100"}`}>
                {ev.tier_used}
              </span>
            )}
            {ev.ms > 0 && <span className="ml-auto text-slate-600">{ev.ms} ms</span>}
            {ev.error && <span className="sr-only">: {ev.error}</span>}
          </li>
        ))}
      </ol>
    </aside>
  );
}
