package hq

import (
	"encoding/json"
	"testing"
)

func TestFileStoreRoundTrip(t *testing.T) {
	dir := t.TempDir()
	store, err := NewFileStore(dir)
	if err != nil {
		t.Fatal(err)
	}
	if err := store.CreateRun("r1", "R3-pivot", "vanguard"); err != nil {
		t.Fatal(err)
	}
	_ = store.AppendEvent("r1", json.RawMessage(`{"type":"auth_ok"}`))
	_ = store.AppendEvent("r1", json.RawMessage(`{"type":"port_probe"}`))
	_ = store.FinishRun("r1")

	// A fresh store over the same directory reads the run back.
	reopened, err := NewFileStore(dir)
	if err != nil {
		t.Fatal(err)
	}
	runs, err := reopened.LoadAll()
	if err != nil {
		t.Fatal(err)
	}
	if len(runs) != 1 {
		t.Fatalf("expected 1 run, got %d", len(runs))
	}
	got := runs[0]
	if got.ID != "r1" || got.Scenario != "R3-pivot" || got.Defense != "vanguard" {
		t.Fatalf("meta not restored: %+v", got)
	}
	if got.Status != statusDone {
		t.Fatalf("status = %q, want done", got.Status)
	}
	if len(got.Events) != 2 || string(got.Events[0]) != `{"type":"auth_ok"}` {
		t.Fatalf("events not restored verbatim: %v", got.Events)
	}
}

func TestFileStoreRejectsUnsafeIDs(t *testing.T) {
	store, _ := NewFileStore(t.TempDir())
	for _, bad := range []string{"", "../escape", "a/b", `a\b`} {
		if err := store.CreateRun(bad, "s", "d"); err == nil {
			t.Fatalf("expected an error for unsafe id %q", bad)
		}
	}
}

func TestHubReloadsPersistedRuns(t *testing.T) {
	dir := t.TempDir()
	store, _ := NewFileStore(dir)
	hub, err := NewHubWithStore(store)
	if err != nil {
		t.Fatal(err)
	}
	run := hub.Ensure("live-demo", "R1-scan", "none")
	run.Append(json.RawMessage(`{"type":"scan"}`))
	run.Finish()

	// A new hub over the same store sees the run with its event and done status.
	store2, _ := NewFileStore(dir)
	hub2, err := NewHubWithStore(store2)
	if err != nil {
		t.Fatal(err)
	}
	list := hub2.List()
	if len(list) != 1 {
		t.Fatalf("expected 1 reloaded run, got %d", len(list))
	}
	if list[0].ID != "live-demo" || list[0].Events != 1 || list[0].Status != statusDone {
		t.Fatalf("reloaded run wrong: %+v", list[0])
	}
	// A reloaded run still replays its events to a subscriber.
	r2, _ := hub2.Get("live-demo")
	replay, live, cancel := r2.Subscribe()
	defer cancel()
	if len(replay) != 1 || live != nil {
		t.Fatalf("reloaded finished run should replay 1 event and no live channel: %d %v",
			len(replay), live != nil)
	}
}
