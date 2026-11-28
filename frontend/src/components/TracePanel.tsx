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
  groq: "bg-orange-950 text-orange-200 border border-orange-800",
  gemini: "bg-blue-950 text-blue-200 border border-blue-800",
  local: "bg-emerald-950 text-emerald-200 border border-emerald-800",
  mock: "bg-zinc-800 text-zinc-200 border border-zinc-700",
  code: "bg-zinc-800 text-zinc-200 border border-zinc-700",
  policy: "bg-purple-950 text-purple-200 border border-purple-800",
};

export default function TracePanel({ events }: { events: TraceEvent[] }) {
  return (
    <aside
      aria-labelledby="trace-title"
      aria-live="polite"
      className="w-full shrink-0 rounded-lg border border-zinc-800 bg-zinc-900/90 p-4 text-sm text-zinc-100 md:w-80"
    >
      <h2 id="trace-title" className="mb-2 font-semibold text-zinc-100">
        Agent trace
      </h2>
      {events.length === 0 && <p className="text-zinc-300">No run yet.</p>}
      <ol aria-live="polite" aria-relevant="additions" className="space-y-1.5 font-mono text-xs">
        {events.map((ev, idx) => (
          <li key={`${ev.node}-${idx}`} className="flex items-center gap-2">
            <span className="w-20 truncate font-medium text-zinc-100">{ev.node}</span>
            <span className={ev.status === "error" ? "text-rose-400 font-bold" : "text-zinc-300"}>
              {ev.status}
            </span>
            {ev.tool && <span className="text-purple-300">{ev.tool}</span>}
            {ev.tier_used && (
              <span className={`rounded px-1.5 py-0.5 text-[10px] ${tierStyle[ev.tier_used] ?? "bg-zinc-800 text-zinc-200"}`}>
                {ev.tier_used}
              </span>
            )}
            {ev.ms > 0 && <span className="ml-auto text-zinc-400">{ev.ms} ms</span>}
            {ev.error && <span className="sr-only">: {ev.error}</span>}
          </li>
        ))}
      </ol>
    </aside>
  );
}
