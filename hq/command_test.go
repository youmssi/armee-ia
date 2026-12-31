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

func TestAddedProposalsGetFreshIDsAlongsideTheSeed(t *testing.T) {
	h := NewHub()
	seedBoard(h)
	a, err := h.AddProposal(CommandProposal{Action: "Signaler le contact avec le leurre", Level: "OBSERVE", Route: "auto"})
	if err != nil {
		t.Fatal(err)
	}
	b, err := h.AddProposal(CommandProposal{Action: "Isoler la zone compromise", Level: "MANEUVER", Route: "escalate"})
	if err != nil {
		t.Fatal(err)
	}
	if a.ID == "" || a.ID == b.ID || a.ID == "c1" || a.ID == "c2" || b.ID == "c1" || b.ID == "c2" {
		t.Fatalf("want fresh, distinct ids, got %q and %q", a.ID, b.ID)
	}
	board := h.Command()
	if len(board.Proposals) != 4 || board.Autopilot != 2 || board.Awaiting != 2 {
		t.Fatalf("want 4 proposals, 2 autopilot / 2 awaiting, got %d, %d / %d",
			len(board.Proposals), board.Autopilot, board.Awaiting)
	}
}

func TestAnAddedProposalCannotArriveAlreadyDecided(t *testing.T) {
	h := NewHub()
	p, err := h.AddProposal(CommandProposal{
		Action: "Isoler la zone compromise", Level: "MANEUVER", Route: "escalate",
		State: "approved", Approver: "general-vincent",
	})
	if err != nil {
		t.Fatal(err)
	}
	if p.State != "pending" || p.Approver != "" {
		t.Fatalf("an escalated proposal must start pending with no approver, got %q / %q", p.State, p.Approver)
	}
	auto, err := h.AddProposal(CommandProposal{Action: "Isoler le point d'appui compromis", Level: "CONTAIN", Route: "auto", Approver: "general-vincent"})
	if err != nil {
		t.Fatal(err)
	}
	if auto.State != "done" || auto.Approver != "" {
		t.Fatalf("an autopilot proposal is done with no approver, got %q / %q", auto.State, auto.Approver)
	}
}

func TestAnAddedProposalNeedsAKnownRoute(t *testing.T) {
	h := NewHub()
	if _, err := h.AddProposal(CommandProposal{Action: "x", Level: "MANEUVER", Route: "whenever"}); err == nil {
		t.Fatal("an unknown route must be refused")
	}
}
