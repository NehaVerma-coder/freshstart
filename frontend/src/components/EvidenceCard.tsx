import React from "react";

export interface EvidenceItem {
  id: string;
  check_name: string;
  status: "pass" | "fail" | "suspicious" | "unknown";
  summary: string;
  detail?: Record<string, unknown>;
  simulated?: boolean;
}

export interface EmailCardProps {
  id: string;
  subject: string;
  sender: string;
  date: string;
  folder: string;
  verdict?: "verified" | "suspicious" | "scam";
  policyHit?: string | null;
  actions?: Array<{ action_type: string; status: string }>;
  evidence?: EvidenceItem[];
}

export function EvidenceCard({
  id,
  subject,
  sender,
  date,
  folder,
  verdict,
  policyHit,
  actions = [],
  evidence = [],
}: EmailCardProps) {
  const verdictColors = {
    verified: "bg-emerald-900/60 text-emerald-200 border-emerald-700",
    suspicious: "bg-amber-900/60 text-amber-200 border-amber-700",
    scam: "bg-rose-900/60 text-rose-200 border-rose-700",
  };

  const statusColors = {
    pass: "bg-emerald-950/50 text-emerald-300 border-emerald-800",
    fail: "bg-rose-950/50 text-rose-300 border-rose-800",
    suspicious: "bg-amber-950/50 text-amber-300 border-amber-800",
    unknown: "bg-zinc-800 text-zinc-400 border-zinc-700",
  };

  return (
    <article
      aria-labelledby={`email-title-${id}`}
      className="p-4 rounded-lg border border-zinc-800 bg-zinc-900/70 text-zinc-100 flex flex-col gap-3"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 id={`email-title-${id}`} className="font-semibold text-base text-zinc-50">
            {subject}
          </h3>
          <p className="text-xs text-zinc-400">
            From: <span className="font-mono text-zinc-300">{sender}</span> · Folder:{" "}
            <span className="font-mono text-zinc-300">{folder}</span> · {date}
          </p>
        </div>

        {verdict && (
          <span
            className={`px-2.5 py-1 text-xs font-bold uppercase rounded border ${verdictColors[verdict]}`}
            role="status"
          >
            {verdict}
          </span>
        )}
      </div>

      {policyHit && (
        <p className="text-xs text-zinc-400 italic">
          Policy applied: <span className="font-mono text-zinc-300">{policyHit}</span>
        </p>
      )}

      {actions.length > 0 && (
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="text-xs text-zinc-400 font-medium">Actions:</span>
          {actions.map((act, idx) => (
            <span
              key={idx}
              className="px-2 py-0.5 text-xs font-mono rounded bg-blue-950/60 text-blue-300 border border-blue-800"
            >
              {act.action_type} ({act.status})
            </span>
          ))}
        </div>
      )}

      {evidence.length > 0 && (
        <div className="flex flex-col gap-2 pt-2 border-t border-zinc-800/80">
          <h4 className="text-xs font-semibold text-zinc-400 uppercase tracking-wide">
            Verification Evidence ({evidence.length} checks)
          </h4>
          <ul className="flex flex-col gap-1.5" aria-label="Evidence check results">
            {evidence.map((ev) => (
              <li
                key={ev.id}
                className="flex items-start gap-2 text-xs p-2 rounded bg-zinc-950/40 border border-zinc-800"
              >
                <span
                  className={`px-1.5 py-0.5 text-[10px] font-bold uppercase rounded border shrink-0 ${
                    statusColors[ev.status]
                  }`}
                >
                  {ev.status}
                </span>

                <div className="flex-1 min-w-0">
                  <span className="font-mono text-zinc-300 font-semibold mr-1.5">
                    {ev.check_name}:
                  </span>
                  <span className="text-zinc-300">{ev.summary}</span>
                </div>

                {ev.simulated && (
                  <span
                    className="px-1.5 py-0.5 text-[10px] font-bold uppercase rounded bg-purple-950/70 text-purple-300 border border-purple-800 shrink-0"
                    aria-label="Simulated evidence result in sandbox mode"
                  >
                    Simulated
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </article>
  );
}
