import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { EvidenceCard, EvidenceItem } from "./EvidenceCard";

describe("EvidenceCard", () => {
  const sampleEvidence: EvidenceItem[] = [
    {
      id: "ev-1",
      check_name: "auth_results",
      status: "pass",
      summary: "SPF and DKIM passed",
      simulated: true,
    },
    {
      id: "ev-2",
      check_name: "lookalike",
      status: "fail",
      summary: "Lookalike domain detected",
      simulated: false,
    },
  ];

  it("renders email card with verdict badge and chips", () => {
    render(
      <EvidenceCard
        id="msg-101"
        subject="Offer Letter - Systems Engineer"
        sender="hr@infosys.com"
        date="Fri, 27 Nov 2026"
        folder="INBOX"
        verdict="scam"
        policyHit="policy_fee_and_untrusted_domain"
        actions={[{ action_type: "quarantine", status: "applied" }]}
        evidence={sampleEvidence}
      />
    );

    expect(screen.getByRole("heading", { level: 3, name: /offer letter - systems engineer/i })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(/scam/i);
    expect(screen.getByText(/policy_fee_and_untrusted_domain/i)).toBeInTheDocument();
    expect(screen.getByText(/quarantine \(applied\)/i)).toBeInTheDocument();

    // Check evidence chips
    expect(screen.getByText(/auth_results:/i)).toBeInTheDocument();
    expect(screen.getByText(/lookalike:/i)).toBeInTheDocument();

    // Check simulated badge
    const simBadge = screen.getByLabelText(/simulated evidence result in sandbox mode/i);
    expect(simBadge).toBeInTheDocument();
    expect(simBadge).toHaveTextContent(/simulated/i);
  });
});
