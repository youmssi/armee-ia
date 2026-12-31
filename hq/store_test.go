package hq

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
	"time"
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
	_ = store.FinishRun("r1", nil, "")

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

func TestMeasuresSurviveReload(t *testing.T) {
	dir := t.TempDir()
	store, err := NewFileStore(dir)
	if err != nil {
		t.Fatal(err)
	}
	_ = store.CreateRun("r1", "R3b-adaptive", "none")
	_ = store.AppendEvent("r1", json.RawMessage(`{"type":"auth_ok"}`))
	if err := store.FinishRun("r1", map[string]float64{"treasure_intact": 1.0, "detected": 0.0}, ""); err != nil {
		t.Fatal(err)
	}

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
	if got := runs[0].Measures; got["treasure_intact"] != 1.0 || got["detected"] != 0.0 {
		t.Fatalf("measures not restored: %+v", got)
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

func TestHubRetentionEvictsOldestRuns(t *testing.T) {
	dir := t.TempDir()
	store, _ := NewFileStore(dir)
	hub, err := NewHubWithStore(store, WithMaxRuns(2))
	if err != nil {
		t.Fatal(err)
	}
	hub.Ensure("a", "s", "d")
	hub.Ensure("b", "s", "d")
	hub.Ensure("c", "s", "d") // pushes "a" out

	list := hub.List()
	if len(list) != 2 || list[0].ID != "b" || list[1].ID != "c" {
		t.Fatalf("expected [b c], got %+v", list)
	}
	if _, ok := hub.Get("a"); ok {
		t.Fatal("run a should have been evicted")
	}

	// The evicted run's file is gone, and a fresh store sees only the kept runs.
	reloaded, _ := NewFileStore(dir)
	runs, _ := reloaded.LoadAll()
	if len(runs) != 2 {
		t.Fatalf("expected 2 files on disk, got %d", len(runs))
	}
	for _, r := range runs {
		if r.ID == "a" {
			t.Fatal("evicted run a should not be on disk")
		}
	}
}

func TestHubRetentionPrunesOnLoad(t *testing.T) {
	dir := t.TempDir()
	// Three runs already on disk from an earlier, uncapped process, with distinct
	// modification times so "oldest first" is unambiguous.
	store, _ := NewFileStore(dir)
	base := time.Now().Add(-time.Hour)
	for i, id := range []string{"old1", "old2", "keep"} {
		_ = store.CreateRun(id, "s", "d")
		ts := base.Add(time.Duration(i) * time.Minute)
		if err := os.Chtimes(filepath.Join(dir, id+".jsonl"), ts, ts); err != nil {
			t.Fatal(err)
		}
	}
	// A new process starts with a cap of 1: loading prunes the two oldest files.
	store2, _ := NewFileStore(dir)
	hub, err := NewHubWithStore(store2, WithMaxRuns(1))
	if err != nil {
		t.Fatal(err)
	}
	if list := hub.List(); len(list) != 1 || list[0].ID != "keep" {
		t.Fatalf("expected only [keep], got %+v", list)
	}
	store3, _ := NewFileStore(dir)
	if runs, _ := store3.LoadAll(); len(runs) != 1 {
		t.Fatalf("expected 1 file left on disk, got %d", len(runs))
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
	run.Finish(nil, "")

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

func TestTheArchetypeSurvivesARestart(t *testing.T) {
	dir := t.TempDir()
	store, err := NewFileStore(dir)
	if err != nil {
		t.Fatal(err)
	}
	h, err := NewHubWithStore(store)
	if err != nil {
		t.Fatal(err)
	}
	h.Ensure("r1", "RR6-spy", "none").Finish(nil, "eclaireur")

	reloaded, err := NewFileStore(dir)
	if err != nil {
		t.Fatal(err)
	}
	h2, err := NewHubWithStore(reloaded)
	if err != nil {
		t.Fatal(err)
	}
	run, ok := h2.Get("r1")
	if !ok || run.Summary().Archetype != "eclaireur" {
		t.Fatalf("want the eclaireur archetype after reload, got %+v", run)
	}
}
