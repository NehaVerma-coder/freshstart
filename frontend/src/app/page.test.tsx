import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import RunPage from "./page";

describe("RunPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders dashboard header and controls", () => {
    render(<RunPage />);

    expect(screen.getByRole("heading", { name: /freshstart/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /start fixture verification run/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /emergency kill switch/i })).toBeInTheDocument();
  });

  it("starts a verification run on button click", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      json: async () => ({
        success: true,
        data: { run_id: "run-test-123", status: "started" },
      }),
    } as unknown as Response);

    render(<RunPage />);

    const startBtn = screen.getByRole("button", { name: /start fixture verification run/i });
    fireEvent.click(startBtn);

    await waitFor(() => {
      expect(screen.getByText(/active run:/i)).toBeInTheDocument();
      expect(screen.getByText("run-test-123")).toBeInTheDocument();
    });
  });
});
