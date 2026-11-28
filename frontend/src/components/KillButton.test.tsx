import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { KillButton } from "./KillButton";

describe("KillButton", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders with armed state and triggers stop on click", async () => {
    const onKilled = vi.fn();
    global.fetch = vi.fn().mockResolvedValue({
      json: async () => ({
        success: true,
        data: { status: "stopped", token: "secret-token" },
        error: null,
      }),
    } as unknown as Response);

    render(<KillButton onKilled={onKilled} />);

    const btn = screen.getByRole("button", { name: /emergency kill switch/i });
    expect(btn).toBeInTheDocument();
    expect(btn).toHaveTextContent("Emergency Kill Switch");
    expect(btn).not.toBeDisabled();

    fireEvent.click(btn);

    await waitFor(() => {
      expect(btn).toHaveTextContent("STOPPED");
      expect(btn).toBeDisabled();
    });

    expect(onKilled).toHaveBeenCalledWith("secret-token");
  });

  it("fails safe to STOPPED even when network fails", async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error("Network failed"));

    render(<KillButton />);
    const btn = screen.getByRole("button", { name: /emergency kill switch/i });
    fireEvent.click(btn);

    await waitFor(() => {
      expect(btn).toHaveTextContent("STOPPED");
      expect(btn).toBeDisabled();
    });
  });
});
