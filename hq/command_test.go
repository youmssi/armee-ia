package hq

import "testing"

func seedBoard(h *Hub) {
	h.SetCommand(CommandBoard{
		Threshold: "MANEUVER",
		Proposals: []CommandProposal{
			{ID: "c1", Action: "Isoler le point d'appui balisé", Level: "CONTAIN", Route: "auto", State: "done"},
			{ID: "c2", Action: "Isoler la zone compromise", Level: "MANEUVER", Route: "escalate", State: "pending"},
		},
	})
}

func TestCommandBoardSeedAndRead(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	board := h.Command()
	if len(board.Proposals) != 2 {
		t.Fatalf("want 2 proposals, got %d", len(board.Proposals))
	}
	if board.Autopilot != 1 || board.Awaiting != 1 {
		t.Fatalf("want 1 autopilot / 1 awaiting, got %d / %d", board.Autopilot, board.Awaiting)
	}
}

func TestAHumanApprovesAnEscalatedProposal(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	p, err := h.Decide("c2", true, "general-vincent", "")
	if err != nil {
		t.Fatalf("approve failed: %v", err)
	}
	if p.State != "approved" || p.Approver != "general-vincent" {
		t.Fatalf("want approved by general-vincent, got %q by %q", p.State, p.Approver)
	}
	if h.Command().Awaiting != 0 {
		t.Fatalf("want 0 awaiting after approval, got %d", h.Command().Awaiting)
	}
}

func TestTheAICanNeverApproveItsOwnDraft(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	for _, machine := range []string{"engine", "ai", "autopilot", ""} {
		if _, err := h.Decide("c2", true, machine, ""); err == nil {
			t.Fatalf("a machine approver %q must be refused", machine)
		}
	}
	if h.Command().Proposals[1].State != "pending" {
		t.Fatalf("the proposal must stay pending after refused machine approvals")
	}
}

func TestAnAutopilotProposalIsNotDecidedByHand(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	if _, err := h.Decide("c1", false, "general-vincent", "déjà fait"); err == nil {
		t.Fatalf("an autopilot proposal is not the général's to decide")
	}
}

func TestRejectRecordsTheReason(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	p, err := h.Decide("c2", false, "general-vincent", "trésor intact, trop coûteux")
	if err != nil {
		t.Fatalf("reject failed: %v", err)
	}
	if p.State != "rejected" || p.Note != "trésor intact, trop coûteux" {
		t.Fatalf("want rejected with reason, got %q / %q", p.State, p.Note)
	}
}
