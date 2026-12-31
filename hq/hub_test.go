package hq

import (
	"encoding/json"
	"testing"
)

func TestEnsureIsIdempotentAndOrdered(t *testing.T) {
	hub := NewHub()
	a := hub.Ensure("a", "R1-scan", "none")
	again := hub.Ensure("a", "ignored", "ignored")
	if a != again {
		t.Fatal("Ensure returned a different run for the same id")
	}
	if a.Scenario != "R1-scan" || a.Defense != "none" {
		t.Fatalf("scenario/defense changed on re-ensure: %q %q", a.Scenario, a.Defense)
	}
	hub.Ensure("b", "R3-pivot", "vanguard")

	list := hub.List()
	if len(list) != 2 || list[0].ID != "a" || list[1].ID != "b" {
		t.Fatalf("listing not in first-seen order: %+v", list)
	}
	if list[0].Status != statusRunning {
		t.Fatalf("new run should be running, got %q", list[0].Status)
	}
}

func TestSubscribeSnapshotsThenFollows(t *testing.T) {
	hub := NewHub()
	run := hub.Ensure("r", "R3-pivot", "vanguard")
	run.Append(json.RawMessage(`{"type":"auth_ok"}`))

	replay, live, cancel := run.Subscribe()
	defer cancel()
	if len(replay) != 1 {
		t.Fatalf("expected 1 replayed event, got %d", len(replay))
	}
	run.Append(json.RawMessage(`{"type":"port_probe"}`))
	select {
	case ev := <-live:
		if string(ev) != `{"type":"port_probe"}` {
			t.Fatalf("unexpected live event: %s", ev)
		}
	default:
		t.Fatal("live event was not delivered to the subscriber")
	}
}

func TestSubscribeAfterFinishHasNoLiveChannel(t *testing.T) {
	hub := NewHub()
	run := hub.Ensure("r", "R1-scan", "none")
	run.Append(json.RawMessage(`{"type":"scan"}`))
	run.Finish(nil, "")

	replay, live, cancel := run.Subscribe()
	defer cancel()
	if len(replay) != 1 {
		t.Fatalf("finished run should still replay its events, got %d", len(replay))
	}
	if live != nil {
		t.Fatal("a finished run must not hand out a live channel")
	}
	if got := run.Info().Status; got != statusDone {
		t.Fatalf("status after finish = %q, want %q", got, statusDone)
	}
}

func TestFinishCarriesMeasuresIntoTheSummary(t *testing.T) {
	hub := NewHub()
	run := hub.Ensure("r", "R3b-adaptive", "none")
	run.Append(json.RawMessage(`{"type":"auth_ok","host":"ws1"}`))
	run.Finish(map[string]float64{"treasure_intact": 1.0, "detected": 0.0}, "")

	sum := run.Summary()
	if sum.Measures["treasure_intact"] != 1.0 || sum.Measures["detected"] != 0.0 {
		t.Fatalf("summary measures = %+v, want treasure_intact=1 detected=0", sum.Measures)
	}
}

func TestFleetTalliesOutcomesAcrossFinishedRuns(t *testing.T) {
	hub := NewHub()
	// two finished runs: one held the treasure, one lost it; one detected, one not
	a := hub.Ensure("a", "R3-pivot", "vanguard")
	a.Finish(map[string]float64{"treasure_intact": 1.0, "detected": 1.0}, "")
	b := hub.Ensure("b", "R3-pivot", "none")
	b.Finish(map[string]float64{"treasure_intact": 0.0, "detected": 0.0}, "")
	// a running run carries no measures yet — it must not be tallied
	hub.Ensure("c", "R3-pivot", "none")

	fleet := hub.Fleet()
	if got := fleet.Outcomes["treasure_intact"]; got.Held != 1 || got.Total != 2 {
		t.Fatalf("treasure_intact tally = %+v, want held 1 of 2", got)
	}
	if got := fleet.Outcomes["detected"]; got.Held != 1 || got.Total != 2 {
		t.Fatalf("detected tally = %+v, want held 1 of 2", got)
	}
	// no run reported isolated_before_move, so it is absent (not 0/0)
	if _, present := fleet.Outcomes["isolated_before_move"]; present {
		t.Fatal("a measure no run carried must not appear in the fleet outcomes")
	}
}

func TestAppendAfterFinishIsIgnored(t *testing.T) {
	hub := NewHub()
	run := hub.Ensure("r", "R1-scan", "none")
	run.Finish(nil, "")
	run.Append(json.RawMessage(`{"type":"late"}`))
	if n := run.Info().Events; n != 0 {
		t.Fatalf("append after finish should be dropped, got %d events", n)
	}
}

func TestAFinishedRunCarriesTheIntrudersArchetype(t *testing.T) {
	h := NewHub()
	run := h.Ensure("real-sentinel-RR3-pivot", "RR3-pivot", "sentinel")
	run.Finish(map[string]float64{"treasure_intact": 1.0}, "soldat")
	if got := run.Summary().Archetype; got != "soldat" {
		t.Fatalf("want the soldat archetype on the run summary, got %q", got)
	}
}

func TestAnUnknownArchetypeIsNotRecorded(t *testing.T) {
	h := NewHub()
	run := h.Ensure("r", "RR2", "none")
	run.Finish(nil, "ninja")
	if got := run.Summary().Archetype; got != "" {
		t.Fatalf("an unknown archetype must be dropped, got %q", got)
	}
}

func TestTheFleetCountsTheIntrudersByArchetype(t *testing.T) {
	h := NewHub()
	h.Ensure("a", "RR3-pivot", "none").Finish(nil, "soldat")
	h.Ensure("b", "RR3-pivot", "sentinel").Finish(nil, "soldat")
	h.Ensure("c", "RR6-spy", "none").Finish(nil, "eclaireur")
	h.Ensure("d", "RR2", "none").Finish(nil, "")
	fleet := h.Fleet()
	if fleet.ByArchetype["soldat"] != 2 || fleet.ByArchetype["eclaireur"] != 1 || len(fleet.ByArchetype) != 2 {
		t.Fatalf("want 2 soldat and 1 eclaireur, got %v", fleet.ByArchetype)
	}
}
