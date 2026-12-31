package hq

import (
	"fmt"
	"sync"
)

// CommandProposal is one drafted action on the général's board, mirroring the shape the bench
// writes (bench/command_board.py) with an id hq decides against.
type CommandProposal struct {
	ID        string `json:"id"`
	Action    string `json:"action"`
	Level     string `json:"level"`
	Rationale string `json:"rationale"`
	Route     string `json:"route"`
	State     string `json:"state"`
	Approver  string `json:"approver"`
	Scenario  string `json:"scenario"`
	Tier      string `json:"tier"`
	Note      string `json:"note,omitempty"`
}

// CommandBoard is the général's approval board: the autonomy threshold, the proposals, and the
// autopilot/awaiting tallies (ADR-029).
type CommandBoard struct {
	Threshold string            `json:"threshold"`
	Proposals []CommandProposal `json:"proposals"`
	Autopilot int               `json:"autopilot"`
	Awaiting  int               `json:"awaiting"`
}

// defaultThreshold is the board's threshold before any seed (ADR-029).
const defaultThreshold = "MANEUVER"

// machineApprovers can never approve a proposal: the AI never authorises its own draft (ADR-029).
var machineApprovers = map[string]bool{"": true, "engine": true, "ai": true, "autopilot": true}

type commandState struct {
	mu        sync.Mutex
	threshold string
	proposals []CommandProposal
	added     int
}

func (c *commandState) board() CommandBoard {
	auto, awaiting := 0, 0
	out := make([]CommandProposal, len(c.proposals))
	copy(out, c.proposals)
	for _, p := range c.proposals {
		switch {
		case p.Route == "auto":
			auto++
		case p.State == "pending":
			// An escalated proposal still waiting for the général.
			awaiting++
		}
	}
	return CommandBoard{
		Threshold: c.threshold,
		Proposals: out,
		Autopilot: auto,
		Awaiting:  awaiting,
	}
}

func (h *Hub) command() *commandState {
	h.mu.Lock()
	defer h.mu.Unlock()
	if h.cmd == nil {
		h.cmd = &commandState{}
	}
	return h.cmd
}

// SetCommand seeds (or replaces) the board with the proposals the AI drafted. hq then owns their
// decision lifecycle.
func (h *Hub) SetCommand(board CommandBoard) {
	c := h.command()
	c.mu.Lock()
	defer c.mu.Unlock()
	c.threshold = board.Threshold
	c.proposals = append([]CommandProposal(nil), board.Proposals...)
}

// AddProposal appends one proposal to the board, as the terminal général does order by order
// (ARM-84), and returns it with a fresh id. hq owns the decision lifecycle, so a proposal never
// arrives decided: an escalated one starts pending with no approver, an autopilot one is done.
func (h *Hub) AddProposal(p CommandProposal) (CommandProposal, error) {
	switch p.Route {
	case "escalate":
		p.State = "pending"
	case "auto":
		p.State = "done"
	default:
		return CommandProposal{}, fmt.Errorf("unknown route: %q", p.Route)
	}
	p.Approver, p.Note = "", ""

	c := h.command()
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.threshold == "" {
		c.threshold = defaultThreshold
	}
	for {
		c.added++
		p.ID = fmt.Sprintf("t%d", c.added)
		if !c.has(p.ID) {
			break
		}
	}
	c.proposals = append(c.proposals, p)
	return p, nil
}

func (c *commandState) has(id string) bool {
	for _, p := range c.proposals {
		if p.ID == id {
			return true
		}
	}
	return false
}

// Command returns the current board.
func (h *Hub) Command() CommandBoard {
	c := h.command()
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.board()
}

// Decide records a human général's approval (approve=true) or rejection of an escalated proposal.
// It refuses a machine approver, an unknown id, and a proposal that is not the général's to decide
// (one on autopilot). The note is kept on a rejection.
func (h *Hub) Decide(id string, approve bool, approver, note string) (CommandProposal, error) {
	c := h.command()
	c.mu.Lock()
	defer c.mu.Unlock()
	if machineApprovers[approver] {
		return CommandProposal{}, fmt.Errorf("not a human approver: %q", approver)
	}
	for i := range c.proposals {
		p := &c.proposals[i]
		if p.ID != id {
			continue
		}
		if p.Route != "escalate" {
			return CommandProposal{}, fmt.Errorf("proposal %q is on autopilot, not the général's to decide", id)
		}
		if approve {
			p.State = "approved"
		} else {
			p.State = "rejected"
			p.Note = note
		}
		p.Approver = approver
		return *p, nil
	}
	return CommandProposal{}, fmt.Errorf("no such proposal: %q", id)
}
