package hq

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
)

// NewServer returns the hq HTTP handler backed by the given hub. Routes (all under
// /v1): healthz, the run listing, event ingest, finish, and the SSE stream.
func NewServer(hub *Hub) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /v1/healthz", handleHealthz)
	mux.HandleFunc("GET /v1/runs", handleList(hub))
	mux.HandleFunc("GET /v1/summary", handleFleet(hub))
	mux.HandleFunc("POST /v1/runs/{id}/events", handleIngest(hub))
	mux.HandleFunc("POST /v1/runs/{id}/finish", handleFinish(hub))
	mux.HandleFunc("GET /v1/runs/{id}/summary", handleSummary(hub))
	mux.HandleFunc("GET /v1/runs/{id}/stream", handleStream(hub))
	mux.HandleFunc("GET /v1/command", handleCommand(hub))
	mux.HandleFunc("POST /v1/command", handleSeedCommand(hub))
	mux.HandleFunc("POST /v1/command/proposals", handleAddProposal(hub))
	mux.HandleFunc("POST /v1/command/{id}/approve", handleDecide(hub, true))
	mux.HandleFunc("POST /v1/command/{id}/reject", handleDecide(hub, false))
	return withCORS(mux)
}

// withCORS allows the console (served from another origin) to reach hq's endpoints,
// including the EventSource stream and the général's approve/reject calls. A permissive
// origin is fine for a local control surface; preflight is answered for the POSTs.
func withCORS(h http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusNoContent)
			return
		}
		h.ServeHTTP(w, r)
	})
}

// handleCommand serves the général's approval board.
func handleCommand(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, hub.Command())
	}
}

// handleSeedCommand replaces the board with the proposals the bench drafted.
func handleSeedCommand(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var board CommandBoard
		if err := json.NewDecoder(r.Body).Decode(&board); err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid board"})
			return
		}
		hub.SetCommand(board)
		writeJSON(w, http.StatusOK, hub.Command())
	}
}

// handleAddProposal appends one proposal to the board and answers it with its fresh id.
func handleAddProposal(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var p CommandProposal
		if err := json.NewDecoder(r.Body).Decode(&p); err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid proposal"})
			return
		}
		added, err := hub.AddProposal(p)
		if err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]string{"error": err.Error()})
			return
		}
		writeJSON(w, http.StatusCreated, added)
	}
}

// handleDecide records a human général's approval or rejection of an escalated proposal.
func handleDecide(hub *Hub, approve bool) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var body struct {
			Approver string `json:"approver"`
			Note     string `json:"note"`
		}
		if b, err := io.ReadAll(r.Body); err == nil && len(b) > 0 {
			_ = json.Unmarshal(b, &body)
		}
		p, err := hub.Decide(r.PathValue("id"), approve, body.Approver, body.Note)
		if err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]string{"error": err.Error()})
			return
		}
		writeJSON(w, http.StatusOK, p)
	}
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func handleHealthz(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func handleList(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, hub.List())
	}
}

// handleFleet returns the général's battlefield-wide roll-up across every run.
func handleFleet(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, hub.Fleet())
	}
}

// handleIngest appends one JSON event to a run, creating the run on first sight.
// scenario and defense come from the query string and are recorded only when the
// run is created.
func handleIngest(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		id := r.PathValue("id")
		var ev json.RawMessage
		if err := json.NewDecoder(r.Body).Decode(&ev); err != nil {
			writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid JSON event"})
			return
		}
		run := hub.Ensure(id, r.URL.Query().Get("scenario"), r.URL.Query().Get("defense"))
		run.Append(ev)
		writeJSON(w, http.StatusAccepted, run.Info())
	}
}

func handleFinish(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		run, ok := hub.Get(r.PathValue("id"))
		if !ok {
			writeJSON(w, http.StatusNotFound, map[string]string{"error": "no such run"})
			return
		}
		// The finish body optionally carries the run's outcome measures (treasure_intact,
		// detected, ...) and the intruder's archetype (ARM-89), so the général's roll-up shows
		// how the run ended and whom it faced. An empty or
		// unparseable body just finishes the run with no measures.
		var body struct {
			Measures  map[string]float64 `json:"measures"`
			Archetype string             `json:"archetype"`
		}
		if b, err := io.ReadAll(r.Body); err == nil && len(b) > 0 {
			_ = json.Unmarshal(b, &body)
		}
		run.Finish(body.Measures, body.Archetype)
		writeJSON(w, http.StatusOK, run.Info())
	}
}

// handleSummary returns the général's roll-up of one run: its info plus the events
// broken down by type and by host.
func handleSummary(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		run, ok := hub.Get(r.PathValue("id"))
		if !ok {
			writeJSON(w, http.StatusNotFound, map[string]string{"error": "no such run"})
			return
		}
		writeJSON(w, http.StatusOK, run.Summary())
	}
}

// handleStream is the live surface: Server-Sent Events, the events seen so far
// first, then each new one as it arrives, until the run finishes or the client
// disconnects.
func handleStream(hub *Hub) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		run, ok := hub.Get(r.PathValue("id"))
		if !ok {
			writeJSON(w, http.StatusNotFound, map[string]string{"error": "no such run"})
			return
		}
		flusher, ok := w.(http.Flusher)
		if !ok {
			writeJSON(w, http.StatusInternalServerError, map[string]string{
				"error": "streaming unsupported",
			})
			return
		}

		w.Header().Set("Content-Type", "text/event-stream")
		w.Header().Set("Cache-Control", "no-cache")
		w.Header().Set("Connection", "keep-alive")
		w.WriteHeader(http.StatusOK)

		replay, live, cancel := run.Subscribe()
		defer cancel()

		for _, ev := range replay {
			sendSSE(w, ev)
		}
		flusher.Flush()
		if live == nil {
			sendEnd(w) // already finished: tell the client so it stops, not reconnects
			flusher.Flush()
			return
		}

		ctx := r.Context()
		for {
			select {
			case ev, ok := <-live:
				if !ok {
					sendEnd(w) // the run finished: an explicit end, so EventSource closes
					flusher.Flush()
					return
				}
				sendSSE(w, ev)
				flusher.Flush()
			case <-ctx.Done():
				return
			}
		}
	}
}

func sendSSE(w http.ResponseWriter, ev Event) {
	fmt.Fprintf(w, "data: %s\n\n", ev)
}

// sendEnd emits the named "end" event that marks a run done, so a browser's
// EventSource closes instead of auto-reconnecting and replaying the whole run again.
func sendEnd(w http.ResponseWriter) {
	fmt.Fprint(w, "event: end\ndata: {}\n\n")
}
