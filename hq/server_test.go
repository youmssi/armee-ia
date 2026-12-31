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

// readLines pushes every non-blank SSE line (data and event lines) to out, so a
// test can assert both the data frames and the named end event.
func readLines(body io.Reader, out chan<- string) {
	sc := bufio.NewScanner(body)
	for sc.Scan() {
		if line := sc.Text(); line != "" {
			out <- line
		}
	}
	close(out)
}

func recv(t *testing.T, ch <-chan string) string {
	t.Helper()
	select {
	case v, ok := <-ch:
		if !ok {
			t.Fatal("stream closed before an expected line")
		}
		return v
	case <-time.After(2 * time.Second):
		t.Fatal("timed out waiting for an SSE line")
		return ""
	}
}

func TestSummaryRollsUpByTypeAndHost(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	events := []string{
		`{"type":"auth_fail","host":"ws2"}`,
		`{"type":"auth_fail","host":"ws2"}`,
		`{"type":"auth_ok","host":"ws2","user":"admin"}`,
		`{"type":"treasure_read","host":"backup"}`,
	}
	for _, e := range events {
		resp, err := http.Post(ts.URL+"/v1/runs/sum1/events?scenario=R2&defense=none",
			"application/json", strings.NewReader(e))
		if err != nil {
			t.Fatal(err)
		}
		resp.Body.Close()
	}

	resp, err := http.Get(ts.URL + "/v1/runs/sum1/summary")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("summary status = %d, want 200", resp.StatusCode)
	}
	var sum RunSummary
	if err := json.NewDecoder(resp.Body).Decode(&sum); err != nil {
		t.Fatal(err)
	}
	if sum.ID != "sum1" || sum.Scenario != "R2" || sum.Events != 4 {
		t.Fatalf("summary info = %+v", sum.RunInfo)
	}
	if sum.ByType["auth_fail"] != 2 || sum.ByType["auth_ok"] != 1 ||
		sum.ByType["treasure_read"] != 1 {
		t.Fatalf("byType = %v, want auth_fail:2 auth_ok:1 treasure_read:1", sum.ByType)
	}
	if sum.ByHost["ws2"] != 3 || sum.ByHost["backup"] != 1 {
		t.Fatalf("byHost = %v, want ws2:3 backup:1", sum.ByHost)
	}
}

func TestFleetAggregatesAcrossRuns(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	post := func(run, scenario, defense, ev string) {
		resp, err := http.Post(
			ts.URL+"/v1/runs/"+run+"/events?scenario="+scenario+"&defense="+defense,
			"application/json", strings.NewReader(ev))
		if err != nil {
			t.Fatal(err)
		}
		resp.Body.Close()
	}
	post("a", "R2", "none", `{"type":"auth_fail","host":"ws2"}`)
	post("a", "R2", "none", `{"type":"auth_ok","host":"ws2"}`)
	post("b", "R3", "vanguard", `{"type":"scan","host":"ws1"}`)
	post("c", "R2", "vanguard", `{"type":"scan","host":"ws1"}`)
	// finish one run, so running/done split is exercised
	resp, err := http.Post(ts.URL+"/v1/runs/b/finish", "application/json", nil)
	if err != nil {
		t.Fatal(err)
	}
	resp.Body.Close()

	resp, err = http.Get(ts.URL + "/v1/summary")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("fleet status = %d, want 200", resp.StatusCode)
	}
	var f FleetSummary
	if err := json.NewDecoder(resp.Body).Decode(&f); err != nil {
		t.Fatal(err)
	}
	if f.Runs != 3 || f.Running != 2 || f.Done != 1 || f.Events != 4 {
		t.Fatalf("fleet totals = %+v, want runs:3 running:2 done:1 events:4", f)
	}
	if f.ByScenario["R2"] != 2 || f.ByScenario["R3"] != 1 {
		t.Fatalf("byScenario = %v, want R2:2 R3:1", f.ByScenario)
	}
	if f.ByDefense["none"] != 1 || f.ByDefense["vanguard"] != 2 {
		t.Fatalf("byDefense = %v, want none:1 vanguard:2", f.ByDefense)
	}
}

func TestFleetIsEmptyWithNoRuns(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	resp, err := http.Get(ts.URL + "/v1/summary")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	var f FleetSummary
	if err := json.NewDecoder(resp.Body).Decode(&f); err != nil {
		t.Fatal(err)
	}
	if f.Runs != 0 || f.Events != 0 || len(f.ByScenario) != 0 {
		t.Fatalf("empty fleet = %+v", f)
	}
}

func TestSummaryForUnknownRunIs404(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	resp, err := http.Get(ts.URL + "/v1/runs/nope/summary")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusNotFound {
		t.Fatalf("summary status = %d, want 404", resp.StatusCode)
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

	lines := make(chan string, 16)
	go readLines(resp.Body, lines)

	if got := recv(t, lines); got != `data: {"type":"auth_ok"}` {
		t.Fatalf("replay line = %s", got)
	}

	run.Append(json.RawMessage(`{"type":"port_probe"}`))
	if got := recv(t, lines); got != `data: {"type":"port_probe"}` {
		t.Fatalf("live line = %s", got)
	}

	// Finishing the run emits an explicit end event, then closes the stream.
	run.Finish(nil, "")
	if got := recv(t, lines); got != "event: end" {
		t.Fatalf("expected the end event after finish, got %q", got)
	}
	// The end event's data line, then the stream closes.
	_ = recv(t, lines)
	select {
	case _, ok := <-lines:
		if ok {
			t.Fatal("expected the stream to close after the end event")
		}
	case <-time.After(2 * time.Second):
		t.Fatal("stream did not close after the run finished")
	}
}

func TestResponsesAllowCrossOriginReads(t *testing.T) {
	ts := httptest.NewServer(NewServer(NewHub()))
	defer ts.Close()
	resp, err := http.Get(ts.URL + "/v1/runs")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if got := resp.Header.Get("Access-Control-Allow-Origin"); got != "*" {
		t.Fatalf("Access-Control-Allow-Origin = %q, want *", got)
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

func TestCommandEndpointSeedsReadsAndDecides(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	seed := `{"threshold":"MANEUVER","proposals":[` +
		`{"id":"c2","action":"Isoler la zone","level":"MANEUVER","route":"escalate","state":"pending"}]}`
	resp, err := http.Post(ts.URL+"/v1/command", "application/json", strings.NewReader(seed))
	if err != nil || resp.StatusCode != http.StatusOK {
		t.Fatalf("seed failed: %v / %v", err, resp.StatusCode)
	}

	// A machine approver is refused.
	bad := strings.NewReader(`{"approver":"ai"}`)
	r, _ := http.Post(ts.URL+"/v1/command/c2/approve", "application/json", bad)
	if r.StatusCode != http.StatusBadRequest {
		t.Fatalf("a machine approver must be refused, got %d", r.StatusCode)
	}

	// A human général approves.
	good := strings.NewReader(`{"approver":"general-vincent"}`)
	r2, _ := http.Post(ts.URL+"/v1/command/c2/approve", "application/json", good)
	if r2.StatusCode != http.StatusOK {
		t.Fatalf("approve failed: %d", r2.StatusCode)
	}
	var p CommandProposal
	_ = json.NewDecoder(r2.Body).Decode(&p)
	if p.State != "approved" || p.Approver != "general-vincent" {
		t.Fatalf("want approved by the général, got %q / %q", p.State, p.Approver)
	}

	// The board now shows nothing awaiting.
	g, _ := http.Get(ts.URL + "/v1/command")
	var board CommandBoard
	_ = json.NewDecoder(g.Body).Decode(&board)
	if board.Awaiting != 0 {
		t.Fatalf("want 0 awaiting after approval, got %d", board.Awaiting)
	}
}

func TestCommandProposalsEndpointAppends(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	body := `{"action":"Isoler la zone compromise","level":"MANEUVER","route":"escalate","state":"approved"}`
	resp, err := http.Post(ts.URL+"/v1/command/proposals", "application/json", strings.NewReader(body))
	if err != nil || resp.StatusCode != http.StatusCreated {
		t.Fatalf("append failed: %v / %v", err, resp.StatusCode)
	}
	var p CommandProposal
	_ = json.NewDecoder(resp.Body).Decode(&p)
	if p.ID == "" || p.State != "pending" {
		t.Fatalf("want a fresh id and a pending state, got %+v", p)
	}

	bad, _ := http.Post(ts.URL+"/v1/command/proposals", "application/json", strings.NewReader(`{"route":"nope"}`))
	if bad.StatusCode != http.StatusBadRequest {
		t.Fatalf("an unknown route must be a 400, got %d", bad.StatusCode)
	}
}

func TestFinishCarriesTheArchetypeToTheSummaryAndTheFleet(t *testing.T) {
	hub := NewHub()
	ts := httptest.NewServer(NewServer(hub))
	defer ts.Close()

	ev := strings.NewReader(`{"type":"attack_step","phase":"lateral_movement"}`)
	if r, err := http.Post(ts.URL+"/v1/runs/x/events?scenario=RR3-pivot&defense=none", "application/json", ev); err != nil || r.StatusCode >= 300 {
		t.Fatalf("ingest failed: %v", err)
	}
	fin := strings.NewReader(`{"measures":{"treasure_intact":0},"archetype":"soldat"}`)
	if r, err := http.Post(ts.URL+"/v1/runs/x/finish", "application/json", fin); err != nil || r.StatusCode != http.StatusOK {
		t.Fatalf("finish failed: %v", err)
	}
	resp, _ := http.Get(ts.URL + "/v1/runs/x/summary")
	var sum RunSummary
	_ = json.NewDecoder(resp.Body).Decode(&sum)
	if sum.Archetype != "soldat" {
		t.Fatalf("want the soldat archetype in the summary, got %q", sum.Archetype)
	}
	resp2, _ := http.Get(ts.URL + "/v1/summary")
	var fleet FleetSummary
	_ = json.NewDecoder(resp2.Body).Decode(&fleet)
	if fleet.ByArchetype["soldat"] != 1 {
		t.Fatalf("want one soldat in the fleet, got %v", fleet.ByArchetype)
	}
}
