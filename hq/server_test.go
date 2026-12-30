package hq

import (
	"bufio"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func readFrames(body io.Reader, out chan<- string) {
	sc := bufio.NewScanner(body)
	for sc.Scan() {
		if line := sc.Text(); strings.HasPrefix(line, "data: ") {
			out <- strings.TrimPrefix(line, "data: ")
		}
	}
	close(out)
}

func recv(t *testing.T, ch <-chan string) string {
	t.Helper()
	select {
	case v, ok := <-ch:
		if !ok {
			t.Fatal("stream closed before an expected frame")
		}
		return v
	case <-time.After(2 * time.Second):
		t.Fatal("timed out waiting for an SSE frame")
		return ""
	}
}

func TestIngestCreatesRunAndLists(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	body := strings.NewReader(`{"type":"scan","host":"ws1"}`)
	resp, err := http.Post(ts.URL+"/v1/runs/r9/events?scenario=R1-scan&defense=none",
		"application/json", body)
	if err != nil {
		t.Fatal(err)
	}
	if resp.StatusCode != http.StatusAccepted {
		t.Fatalf("ingest status = %d, want 202", resp.StatusCode)
	}
	resp.Body.Close()

	resp, err = http.Get(ts.URL + "/v1/runs")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	var runs []RunInfo
	if err := json.NewDecoder(resp.Body).Decode(&runs); err != nil {
		t.Fatal(err)
	}
	if len(runs) != 1 {
		t.Fatalf("expected 1 run, got %d", len(runs))
	}
	got := runs[0]
	if got.ID != "r9" || got.Scenario != "R1-scan" || got.Defense != "none" ||
		got.Status != "running" || got.Events != 1 {
		t.Fatalf("unexpected run info: %+v", got)
	}
}

func TestStreamReplaysThenStreamsLiveThenEnds(t *testing.T) {
	hub := NewHub()
	run := hub.Ensure("r1", "R3-pivot", "vanguard")
	run.Append(json.RawMessage(`{"type":"auth_ok"}`))

	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	resp, err := http.Get(ts.URL + "/v1/runs/r1/stream")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if ct := resp.Header.Get("Content-Type"); ct != "text/event-stream" {
		t.Fatalf("content-type = %q, want text/event-stream", ct)
	}

	frames := make(chan string, 8)
	go readFrames(resp.Body, frames)

	if got := recv(t, frames); got != `{"type":"auth_ok"}` {
		t.Fatalf("replay frame = %s", got)
	}

	run.Append(json.RawMessage(`{"type":"port_probe"}`))
	if got := recv(t, frames); got != `{"type":"port_probe"}` {
		t.Fatalf("live frame = %s", got)
	}

	// Finishing the run closes the stream.
	run.Finish()
	select {
	case _, ok := <-frames:
		if ok {
			t.Fatal("expected the stream to end after finish")
		}
	case <-time.After(2 * time.Second):
		t.Fatal("stream did not end after the run finished")
	}
}

func TestStreamUnknownRunIs404(t *testing.T) {
	ts := httptest.NewServer(NewServer(NewHub()))
	defer ts.Close()
	resp, err := http.Get(ts.URL + "/v1/runs/nope/stream")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusNotFound {
		t.Fatalf("status = %d, want 404", resp.StatusCode)
	}
}
