package hq

import (
	"encoding/json"
	"fmt"
	"net/http"
)

// NewServer returns the hq HTTP handler backed by the given hub. Routes (all under
// /v1): healthz, the run listing, event ingest, finish, and the SSE stream.
func NewServer(hub *Hub) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /v1/healthz", handleHealthz)
	mux.HandleFunc("GET /v1/runs", handleList(hub))
	mux.HandleFunc("POST /v1/runs/{id}/events", handleIngest(hub))
	mux.HandleFunc("POST /v1/runs/{id}/finish", handleFinish(hub))
	mux.HandleFunc("GET /v1/runs/{id}/stream", handleStream(hub))
	return mux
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
		run.Finish()
		writeJSON(w, http.StatusOK, run.Info())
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
			return
		}

		ctx := r.Context()
		for {
			select {
			case ev, ok := <-live:
				if !ok {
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
