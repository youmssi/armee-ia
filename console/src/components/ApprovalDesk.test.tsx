import { fireEvent, render, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApprovalDesk } from "@/components/ApprovalDesk";
import type { CommandBoard } from "@/lib/competency";
import type { HqCommandBoard } from "@/lib/live";

function board(partial: Partial<CommandBoard> = {}): CommandBoard {
  return {
    threshold: "MANEUVER",
    autopilot: 1,
    awaiting: 1,
    proposals: [
      {
        action: "Isoler le point d'appui balisé",
        level: "CONTAIN",
        rationale: "RR6-spy : balise C2",
        route: "auto",
        state: "done",
        approver: null,
        scenario: "RR6-spy",
        tier: "sentinel",
      },
      {
        action: "Isoler la zone compromise",
        level: "MANEUVER",
        rationale: "R3-pivot : l'intrus a percé",
        route: "escalate",
        state: "pending",
        approver: null,
        scenario: "R3-pivot",
        tier: "none",
      },
    ],
    ...partial,
  };
}

describe("ApprovalDesk", () => {
  it("splits what runs on autopilot from what awaits the général", () => {
    const { container } = render(<ApprovalDesk board={board()} />);
    const auto = container.querySelector('[data-col="auto"]');
    const awaiting = container.querySelector('[data-col="awaiting"]');
    expect(auto?.querySelector('[data-route="auto"]')).not.toBeNull();
    expect(auto?.querySelector('[data-route="escalate"]')).toBeNull();
    expect(awaiting?.querySelector('[data-route="escalate"]')).not.toBeNull();
    // The escalated maneuver reads as waiting, never as executed.
    expect(awaiting?.textContent).toContain("en attente");
  });

  it("names the autonomy threshold", () => {
    const { container } = render(<ApprovalDesk board={board()} />);
    // The threshold is shown in the desk's intro, emphasised.
    expect(container.querySelector(".approval > p strong")?.textContent).toBe("manœuvre");
  });

  it("has an empty state when there is no board", () => {
    const { getByText } = render(<ApprovalDesk board={null} />);
    expect(getByText(/Aucune décision/)).toBeTruthy();
  });

  it("shows no decision buttons when hq is absent (read-only fallback)", () => {
    const { queryByText } = render(<ApprovalDesk board={board()} />);
    expect(queryByText("Approuver")).toBeNull();
    expect(queryByText("Rejeter")).toBeNull();
  });

  it("lets the général approve an escalated proposal, sending the decision to hq", async () => {
    const liveBoard: HqCommandBoard = {
      threshold: "MANEUVER",
      autopilot: 0,
      awaiting: 1,
      proposals: [
        {
          id: "c2",
          action: "Isoler la zone compromise",
          level: "MANEUVER",
          rationale: "R3-pivot : l'intrus a percé",
          route: "escalate",
          state: "pending",
          approver: "",
          scenario: "R3-pivot",
          tier: "none",
        },
      ],
    };
    const fetcher = vi.fn().mockResolvedValue(liveBoard);
    const poster = vi
      .fn()
      .mockResolvedValue({ ...liveBoard.proposals[0], state: "approved", approver: "general-console" });

    const { findByText } = render(
      <ApprovalDesk board={null} hqUrl="http://hq" fetcher={fetcher} poster={poster} />,
    );

    // The live board arrives from hq, so the général's buttons appear.
    const approve = await findByText("Approuver");
    fireEvent.click(approve);

    // The decision goes to hq as a human approval (never a machine id).
    await waitFor(() =>
      expect(poster).toHaveBeenCalledWith("http://hq", "c2", "approve", "general-console"),
    );
  });
});
