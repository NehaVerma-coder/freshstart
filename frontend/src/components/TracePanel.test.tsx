
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import TracePanel from "./TracePanel";

describe("TracePanel", () => {
  it("displays No run yet when there are no events", () => {
    render(<TracePanel events={[]} />);

    expect(screen.getByText("Agent trace")).toBeTruthy();
    expect(screen.getByText("No run yet.")).toBeTruthy();
  });

  it("displays trace event details", () => {
    render(
      <TracePanel
        events={[
          {
            node: "email_check",
            status: "completed",
            tier_used: "groq",
            tool: "email_scanner",
            ms: 120,
          },
        ]}
      />
    );

    expect(screen.getByText("email_check")).toBeTruthy();
    expect(screen.getByText("completed")).toBeTruthy();
    expect(screen.getByText("groq")).toBeTruthy();
    expect(screen.getByText("email_scanner")).toBeTruthy();
    expect(screen.getByText("120 ms")).toBeTruthy();
  });

  it("displays error status and error message accessibly", () => {
    render(
      <TracePanel
        events={[
          {
            node: "verification",
            status: "error",
            tier_used: null,
            ms: 0,
            error: "Verification failed",
          },
        ]}
      />
    );

    expect(screen.getByText("error")).toBeTruthy();
    expect(
      screen.getByText(": Verification failed")
    ).toBeTruthy();
  });
});
