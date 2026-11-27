import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import TracePanel from "./TracePanel";

describe("TracePanel", () => {
  it("renders empty state inside a labelled complementary landmark", () => {
    render(<TracePanel events={[]} />);
    expect(screen.getByRole("complementary", { name: "Agent trace" })).toBeInTheDocument();
    expect(screen.getByText("No run yet.")).toBeInTheDocument();
  });

  it("renders trace events with tier badge and timing", () => {
    render(
      <TracePanel
        events={[
          { node: "triage", status: "ok", tier_used: "groq", ms: 42 },
          { node: "verify", status: "ok", tier_used: null, tool: "rdap", ms: 120 },
        ]}
      />,
    );
    expect(screen.getByText("triage")).toBeInTheDocument();
    expect(screen.getByText("groq")).toBeInTheDocument();
    expect(screen.getByText("42 ms")).toBeInTheDocument();
    expect(screen.getByText("rdap")).toBeInTheDocument();
  });
});
