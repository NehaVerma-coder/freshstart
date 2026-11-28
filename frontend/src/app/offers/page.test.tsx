import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import OffersPage from "./page";

describe("OffersPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders verified offers page with empty state", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      json: async () => ({
        success: true,
        data: { offers: [] },
      }),
    } as unknown as Response);

    render(<OffersPage />);

    expect(screen.getByRole("heading", { name: /verified offers & deadlines/i })).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/no verified offers recorded yet/i)).toBeInTheDocument();
    });
  });

  it("renders verified offers cards when offers exist", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      json: async () => ({
        success: true,
        data: {
          offers: [
            {
              id: "off-1",
              email_id: "s3-tcs@tcs.com",
              employer: "Tata Consultancy Services",
              role: "Assistant System Engineer",
              stage: "offer",
              last_mail_at: "2026-11-27T10:00:00Z",
              created_at: "2026-11-27T10:00:00Z",
            },
          ],
        },
      }),
    } as unknown as Response);

    render(<OffersPage />);

    await waitFor(() => {
      expect(screen.getByText("Tata Consultancy Services")).toBeInTheDocument();
      expect(screen.getByText("Assistant System Engineer")).toBeInTheDocument();
    });
  });
});
