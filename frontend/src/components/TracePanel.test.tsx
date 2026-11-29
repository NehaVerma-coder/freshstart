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

const verdictConfig = {
  verified: {
    label: "Verified",
    icon: "✓",
    style: "bg-emerald-500/10 text-emerald-300 border-emerald-500/40",
    description: "This email passed verification checks.",
  },
  suspicious: {
    label: "Suspicious",
    icon: "!",
    style: "bg-amber-500/10 text-amber-300 border-amber-500/40",
    description: "This email requires further attention.",
  },
  scam: {
    label: "Scam",
    icon: "×",
    style: "bg-rose-500/10 text-rose-300 border-rose-500/40",
    description: "This email was identified as a scam.",
  },
};

const statusConfig = {
  pass: {
    icon: "✓",
    style: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  },
  fail: {
    icon: "×",
    style: "bg-rose-500/10 text-rose-300 border-rose-500/30",
  },
  suspicious: {
    icon: "!",
    style: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  },
  unknown: {
    icon: "?",
    style: "bg-zinc-800 text-zinc-300 border-zinc-700",
  },
};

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
  const config = verdict ? verdictConfig[verdict] : null;

  return (
    <article
      aria-labelledby={`email-title-${id}`}
      className="rounded-xl border border-zinc-700/80 bg-zinc-900/80 p-5 flex flex-col gap-4 shadow-sm hover:border-zinc-600 transition-colors"
    >
      {/* Email heading */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs text-zinc-400 uppercase tracking-wider font-semibold">
              Email #{id.slice(0, 8)}
            </span>
            <span className="text-zinc-600">•</span>
            <span className="text-xs text-zinc-400">{folder}</span>
          </div>

          <h3
            id={`email-title-${id}`}
            className="font-bold text-base text-white break-words"
          >
            {subject}
          </h3>

          <p className="text-sm text-zinc-400 mt-2 break-all">
            From: <span className="text-zinc-200 font-medium">{sender}</span>
          </p>

          <p className="text-xs text-zinc-500 mt-1">
            Received: {date}
          </p>
        </div>

        {/* Email verdict */}
        {config && (
          <div
            role="status"
            aria-label={`${config.label}. ${config.description}`}
            className={`inline-flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-bold uppercase tracking-wide shrink-0 ${config.style}`}
          >
            <span
              aria-hidden="true"
              className="flex items-center justify-center w-5 h-5 rounded-full border border-current text-sm"
            >
              {config.icon}
            </span>
            {config.label}
          </div>
        )}
      </div>

      {/* Policy information */}
      {policyHit && (
        <div className="rounded-lg bg-zinc-950/60 border border-zinc-800 p-3">
          <p className="text-xs text-zinc-400">
            Policy applied
          </p>
          <p className="text-sm text-zinc-200 font-mono mt-1">
            {policyHit}
          </p>
        </div>
      )}

      {/* Actions */}
      {actions.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-zinc-400">
            Actions:
          </span>

          {actions.map((act, idx) => (
            <span
              key={`${act.action_type}-${idx}`}
              className="px-2.5 py-1 rounded-md text-xs bg-blue-500/10 text-blue-300 border border-blue-500/30"
            >
              {act.action_type} ({act.status})
            </span>
          ))}
        </div>
      )}

      {/* Evidence section */}
      {evidence.length > 0 && (
        <section
          aria-label="Verification evidence"
          className="border-t border-zinc-700/70 pt-4"
        >
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-xs font-bold text-zinc-300 uppercase tracking-wider">
              Verification Evidence
            </h4>

            <span className="text-xs text-zinc-500">
              {evidence.length} checks
            </span>
          </div>

          <ul className="flex flex-col gap-2">
            {evidence.map((ev) => {
              const status = statusConfig[ev.status];

              return (
                <li
                  key={ev.id}
                  className="flex flex-wrap items-start gap-3 rounded-lg bg-zinc-950/50 border border-zinc-800 p-3"
                >
                  <span
                    aria-hidden="true"
                    className={`flex items-center justify-center w-6 h-6 rounded-full border text-xs font-bold shrink-0 ${status.style}`}
                  >
                    {status.icon}
                  </span>

                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold text-zinc-200">
                      {ev.check_name}
                    </p>

                    <p className="text-xs text-zinc-400 mt-1 leading-relaxed">
                      {ev.summary}
                    </p>
                  </div>

                  <span
                    className={`text-[10px] font-bold uppercase px-2 py-1 rounded border shrink-0 ${status.style}`}
                  >
                    {ev.status}
                  </span>

                  {ev.simulated && (
                    <span
                      aria-label="Simulated evidence result in sandbox mode"
                      className="text-[10px] font-bold uppercase px-2 py-1 rounded bg-purple-500/10 text-purple-300 border border-purple-500/30"
                    >
                      Simulated
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </article>
  );
}