// Package hq is the headquarters' live surface: it holds the runs the army is
// executing and streams their events to clients as they happen. This first cut
// keeps everything in memory (persistence and NATS come later, per ADR-025); the
// console still has the committed snapshot and episodes as its offline fallback.
package hq

import (
	"encoding/json"
	"log"
	"sync"
)

// subBuffer is how many events a subscriber may fall behind before it is treated
// as a slow consumer and its events are dropped (never blocks a producer).
const subBuffer = 256

// Event is one run event, passed through verbatim — it mirrors the JSON the bench
// writes into an episode (host, src, ts, type, ...), so hq never has to know the
// shape of every event kind.
type Event = json.RawMessage

// RunInfo is the run-level summary the listing returns.
type RunInfo struct {
	ID       string `json:"id"`
	Scenario string `json:"scenario"`
	Defense  string `json:"defense"`
	Status   string `json:"status"`
	Events   int    `json:"events"`
}

// Run is a single execution: its identity, the events seen so far, and the set of
// live subscribers to fan new events out to.
type Run struct {
	ID       string
	Scenario string
	Defense  string

	mu       sync.Mutex
	status   string
	events   []Event
	measures map[string]float64 // the run's outcome, set at finish (treasure_intact, detected, ...)
	// archetype is the intruder the run faced, as the bench named it from the attacker's
	// footprint (ARM-79): "soldat", "eclaireur", or empty for no implant.
	archetype string
	subs      map[chan Event]struct{}
	store     Store // optional; persists events and finish write-through
}

// Info returns a point-in-time summary of the run.
func (r *Run) Info() RunInfo {
	r.mu.Lock()
	defer r.mu.Unlock()
	return RunInfo{
		ID:       r.ID,
		Scenario: r.Scenario,
		Defense:  r.Defense,
		Status:   r.status,
		Events:   len(r.events),
	}
}

// RunSummary is the général's roll-up of a run: its RunInfo plus the events broken
// down by type (auth_ok, auth_fail, ...) and by host — the shape of a run at a glance,
// so an operator sees where the activity landed without reading every event.
type RunSummary struct {
	RunInfo
	ByType   map[string]int     `json:"byType"`
	ByHost   map[string]int     `json:"byHost"`
	Measures map[string]float64 `json:"measures,omitempty"`
	// Archetype is the intruder the run faced (ARM-79): soldat, eclaireur, or omitted.
	Archetype string `json:"archetype,omitempty"`
}

// Archetypes hq records. The bench names them (bench/implant.py); hq only keeps a known one.
var archetypes = map[string]bool{"soldat": true, "eclaireur": true}

// Summary rolls the run's events up by type and by host. Events that do not parse, or
// carry no type/host, are counted only in the total (Events), not in the breakdowns.
func (r *Run) Summary() RunSummary {
	r.mu.Lock()
	defer r.mu.Unlock()
	byType := make(map[string]int)
	byHost := make(map[string]int)
	for _, ev := range r.events {
		var f struct {
			Type string `json:"type"`
			Host string `json:"host"`
		}
		if err := json.Unmarshal(ev, &f); err != nil {
			continue
		}
		if f.Type != "" {
			byType[f.Type]++
		}
		if f.Host != "" {
			byHost[f.Host]++
		}
	}
	return RunSummary{
		RunInfo: RunInfo{
			ID:       r.ID,
			Scenario: r.Scenario,
			Defense:  r.Defense,
			Status:   r.status,
			Events:   len(r.events),
		},
		ByType:    byType,
		ByHost:    byHost,
		Measures:  r.measures,
		Archetype: r.archetype,
	}
}

// Append records an event and fans it out to every live subscriber. A subscriber
// that has fallen behind by more than subBuffer events drops this one rather than
// blocking the producer.
func (r *Run) Append(ev Event) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.status != statusRunning {
		return
	}
	r.events = append(r.events, ev)
	if r.store != nil {
		if err := r.store.AppendEvent(r.ID, ev); err != nil {
			log.Printf("hq: persist event for run %s: %v", r.ID, err)
		}
	}
	for ch := range r.subs {
		select {
		case ch <- ev:
		default:
		}
	}
}

// Finish marks the run done and closes every live subscriber's channel, so their
// streams end cleanly.
func (r *Run) Finish(measures map[string]float64, archetype string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.status != statusRunning {
		return
	}
	r.status = statusDone
	r.measures = measures
	if !archetypes[archetype] {
		archetype = ""
	}
	r.archetype = archetype
	if r.store != nil {
		if err := r.store.FinishRun(r.ID, measures, archetype); err != nil {
			log.Printf("hq: persist finish for run %s: %v", r.ID, err)
		}
	}
	for ch := range r.subs {
		close(ch)
		delete(r.subs, ch)
	}
}

// Archetype returns the intruder the run faced, or "" for none or not yet finished.
func (r *Run) Archetype() string {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.archetype
}

// Measures returns a copy of the run's outcome measures, or nil until it finishes with some.
func (r *Run) Measures() map[string]float64 {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.measures == nil {
		return nil
	}
	out := make(map[string]float64, len(r.measures))
	for k, v := range r.measures {
		out[k] = v
	}
	return out
}

// Subscribe atomically snapshots the events seen so far and registers for the ones
// to come, so a subscriber neither misses nor duplicates an event across the seam.
// The returned channel is nil when the run has already finished (the replay is all
// there is). cancel removes the subscription and must be called when done.
func (r *Run) Subscribe() (replay []Event, live <-chan Event, cancel func()) {
	r.mu.Lock()
	defer r.mu.Unlock()

	replay = make([]Event, len(r.events))
	copy(replay, r.events)

	if r.status != statusRunning {
		return replay, nil, func() {}
	}

	ch := make(chan Event, subBuffer)
	r.subs[ch] = struct{}{}
	cancel = func() {
		r.mu.Lock()
		defer r.mu.Unlock()
		if _, ok := r.subs[ch]; ok {
			delete(r.subs, ch)
			close(ch)
		}
	}
	return replay, ch, cancel
}

const (
	statusRunning = "running"
	statusDone    = "done"
)

// Hub holds every run hq knows about, newest last.
type Hub struct {
	mu      sync.Mutex
	runs    map[string]*Run
	order   []string
	store   Store         // optional; nil means in-memory only
	maxRuns int           // retention: keep at most this many runs (0 = unlimited)
	cmd     *commandState // the général's approval board (ARM-82); lazily initialised
}

// HubOption configures a hub.
type HubOption func(*Hub)

// WithMaxRuns keeps at most n runs, evicting the oldest (and deleting its stored file)
// when a new run pushes past the cap. n <= 0 means unlimited.
func WithMaxRuns(n int) HubOption {
	return func(h *Hub) { h.maxRuns = n }
}

// NewHub returns an empty, in-memory hub.
func NewHub(opts ...HubOption) *Hub {
	h := &Hub{runs: make(map[string]*Run)}
	for _, o := range opts {
		o(h)
	}
	return h
}

// NewHubWithStore returns a hub backed by store, preloaded with the runs the store
// holds (so hq's history survives a restart). New runs and events are persisted
// write-through. Retention is enforced on load, so lowering the cap prunes old files.
func NewHubWithStore(store Store, opts ...HubOption) (*Hub, error) {
	h := NewHub(opts...)
	h.store = store
	loaded, err := store.LoadAll()
	if err != nil {
		return nil, err
	}
	for _, sr := range loaded {
		status := sr.Status
		if status == "" {
			status = statusRunning
		}
		h.runs[sr.ID] = &Run{
			ID:        sr.ID,
			Scenario:  sr.Scenario,
			Defense:   sr.Defense,
			status:    status,
			events:    sr.Events,
			measures:  sr.Measures,
			archetype: sr.Archetype,
			subs:      make(map[chan Event]struct{}),
			store:     store,
		}
		h.order = append(h.order, sr.ID)
	}
	h.enforceRetentionLocked()
	return h, nil
}

// enforceRetentionLocked evicts the oldest runs beyond maxRuns, deleting their stored
// files. The caller holds h.mu (or is the single-threaded constructor).
func (h *Hub) enforceRetentionLocked() {
	if h.maxRuns <= 0 {
		return
	}
	for len(h.order) > h.maxRuns {
		oldest := h.order[0]
		h.order = h.order[1:]
		delete(h.runs, oldest)
		if h.store != nil {
			if err := h.store.Delete(oldest); err != nil {
				log.Printf("hq: delete evicted run %s: %v", oldest, err)
			}
		}
	}
}

// Ensure returns the run with this id, creating it (running, no events) the first
// time it is seen. Scenario and defense are set on creation only.
func (h *Hub) Ensure(id, scenario, defense string) *Run {
	h.mu.Lock()
	defer h.mu.Unlock()
	if r, ok := h.runs[id]; ok {
		return r
	}
	r := &Run{
		ID:       id,
		Scenario: scenario,
		Defense:  defense,
		status:   statusRunning,
		subs:     make(map[chan Event]struct{}),
		store:    h.store,
	}
	if h.store != nil {
		if err := h.store.CreateRun(id, scenario, defense); err != nil {
			log.Printf("hq: persist new run %s: %v", id, err)
		}
	}
	h.runs[id] = r
	h.order = append(h.order, id)
	h.enforceRetentionLocked()
	return r
}

// Get returns the run with this id, if any.
func (h *Hub) Get(id string) (*Run, bool) {
	h.mu.Lock()
	defer h.mu.Unlock()
	r, ok := h.runs[id]
	return r, ok
}

// FleetSummary is the général's view of the whole battlefield: how many runs hq holds,
// how many are still running, the total events across them, and the runs broken down by
// scenario and by defense.
type FleetSummary struct {
	Runs       int                `json:"runs"`
	Running    int                `json:"running"`
	Done       int                `json:"done"`
	Events     int                `json:"events"`
	ByScenario map[string]int     `json:"byScenario"`
	ByDefense  map[string]int     `json:"byDefense"`
	Outcomes   map[string]Outcome `json:"outcomes"`
	// ByArchetype counts the finished runs by the intruder they faced (ARM-79): soldat, eclaireur.
	ByArchetype map[string]int `json:"byArchetype"`
}

// Outcome tallies one binary measure across the fleet's finished runs: how many held it
// (value >= 0.5) out of how many runs carried it, so the général reads "treasure held 3/4"
// without opening each run.
type Outcome struct {
	Held  int `json:"held"`
	Total int `json:"total"`
}

// fleetOutcomes are the binary measures the battlefield roll-up tallies, in display order —
// the same verdict the console shows per run (treasure held, intruder seen, move contained).
var fleetOutcomes = []string{"treasure_intact", "detected", "isolated_before_move"}

// Fleet aggregates every run hq knows about into one battlefield-wide roll-up.
func (h *Hub) Fleet() FleetSummary {
	h.mu.Lock()
	defer h.mu.Unlock()
	out := FleetSummary{
		ByScenario:  make(map[string]int),
		ByDefense:   make(map[string]int),
		Outcomes:    make(map[string]Outcome),
		ByArchetype: make(map[string]int),
	}
	for _, id := range h.order {
		run := h.runs[id]
		info := run.Info()
		out.Runs++
		out.Events += info.Events
		if info.Status == statusRunning {
			out.Running++
		} else {
			out.Done++
		}
		if info.Scenario != "" {
			out.ByScenario[info.Scenario]++
		}
		if info.Defense != "" {
			out.ByDefense[info.Defense]++
		}
		if a := run.Archetype(); a != "" {
			out.ByArchetype[a]++
		}
		// Tally the finished runs' verdicts; a measure is only present once a run reports it.
		measures := run.Measures()
		for _, key := range fleetOutcomes {
			if v, ok := measures[key]; ok {
				o := out.Outcomes[key]
				o.Total++
				if v >= 0.5 {
					o.Held++
				}
				out.Outcomes[key] = o
			}
		}
	}
	return out
}

// List returns a summary of every run, in the order it first appeared.
func (h *Hub) List() []RunInfo {
	h.mu.Lock()
	defer h.mu.Unlock()
	out := make([]RunInfo, 0, len(h.order))
	for _, id := range h.order {
		out = append(out, h.runs[id].Info())
	}
	return out
}
