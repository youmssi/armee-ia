package hq

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
)

// Store persists runs so hq's history survives a restart. It is append-only: a run
// is created once, its events are appended as they arrive, and it is marked done.
type Store interface {
	CreateRun(id, scenario, defense string) error
	AppendEvent(id string, ev Event) error
	FinishRun(id string, measures map[string]float64, archetype string) error
	LoadAll() ([]StoredRun, error)
	Delete(id string) error
}

// StoredRun is a run read back from a Store.
type StoredRun struct {
	ID        string
	Scenario  string
	Defense   string
	Status    string
	Events    []Event
	Measures  map[string]float64
	Archetype string
}

// FileStore keeps one append-only JSONL file per run under a directory. Each line is
// a record: the meta header, an event, or the finish marker. Reloading replays the
// file back into a run. Simple and dependency-free; a database sits behind the same
// Store interface later (ADR-002 / ADR-025).
type FileStore struct {
	dir string
	mu  sync.Mutex
}

// NewFileStore creates (if needed) the directory and returns a store over it.
func NewFileStore(dir string) (*FileStore, error) {
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return nil, err
	}
	return &FileStore{dir: dir}, nil
}

// safeName rejects ids that would escape the data directory.
func safeName(id string) (string, error) {
	if id == "" || strings.ContainsAny(id, `/\`) || strings.Contains(id, "..") {
		return "", fmt.Errorf("unsafe run id %q", id)
	}
	return id + ".jsonl", nil
}

func (s *FileStore) path(id string) (string, error) {
	name, err := safeName(id)
	if err != nil {
		return "", err
	}
	return filepath.Join(s.dir, name), nil
}

type fileLine struct {
	K        string             `json:"k"` // "meta" | "ev" | "st"
	Scenario string             `json:"scenario,omitempty"`
	Defense  string             `json:"defense,omitempty"`
	Status   string             `json:"status,omitempty"`
	D        json.RawMessage    `json:"d,omitempty"`
	Measures map[string]float64 `json:"measures,omitempty"`
	// Archetype is the intruder the run faced, carried on the finish line (ARM-89).
	Archetype string `json:"archetype,omitempty"`
}

func (s *FileStore) appendLine(id string, line fileLine) error {
	path, err := s.path(id)
	if err != nil {
		return err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	f, err := os.OpenFile(path, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
	if err != nil {
		return err
	}
	defer f.Close()
	b, err := json.Marshal(line)
	if err != nil {
		return err
	}
	_, err = f.Write(append(b, '\n'))
	return err
}

// CreateRun writes the run's meta header.
func (s *FileStore) CreateRun(id, scenario, defense string) error {
	return s.appendLine(id, fileLine{K: "meta", Scenario: scenario, Defense: defense})
}

// AppendEvent appends one event record.
func (s *FileStore) AppendEvent(id string, ev Event) error {
	return s.appendLine(id, fileLine{K: "ev", D: ev})
}

// FinishRun appends the finish marker, carrying the run's outcome measures so a reload
// knows how the run ended, not just that it did.
func (s *FileStore) FinishRun(id string, measures map[string]float64, archetype string) error {
	line := fileLine{K: "st", Status: statusDone, Measures: measures, Archetype: archetype}
	return s.appendLine(id, line)
}

// Delete removes a run's file. A missing file is not an error (already gone).
func (s *FileStore) Delete(id string) error {
	path, err := s.path(id)
	if err != nil {
		return err
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if err := os.Remove(path); err != nil && !os.IsNotExist(err) {
		return err
	}
	return nil
}

// LoadAll reads every run file back, oldest file first.
func (s *FileStore) LoadAll() ([]StoredRun, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	entries, err := os.ReadDir(s.dir)
	if err != nil {
		return nil, err
	}

	type dated struct {
		name string
		info os.FileInfo
	}
	files := make([]dated, 0, len(entries))
	for _, e := range entries {
		if e.IsDir() || !strings.HasSuffix(e.Name(), ".jsonl") {
			continue
		}
		info, err := e.Info()
		if err != nil {
			return nil, err
		}
		files = append(files, dated{e.Name(), info})
	}
	sort.Slice(files, func(i, j int) bool {
		return files[i].info.ModTime().Before(files[j].info.ModTime())
	})

	runs := make([]StoredRun, 0, len(files))
	for _, f := range files {
		run, err := s.readRun(strings.TrimSuffix(f.name, ".jsonl"), filepath.Join(s.dir, f.name))
		if err != nil {
			return nil, err
		}
		runs = append(runs, run)
	}
	return runs, nil
}

func (s *FileStore) readRun(id, path string) (StoredRun, error) {
	f, err := os.Open(path)
	if err != nil {
		return StoredRun{}, err
	}
	defer f.Close()

	run := StoredRun{ID: id, Status: statusRunning}
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 64*1024), 1024*1024)
	for sc.Scan() {
		raw := sc.Bytes()
		if len(raw) == 0 {
			continue
		}
		var line fileLine
		if err := json.Unmarshal(raw, &line); err != nil {
			return StoredRun{}, fmt.Errorf("corrupt record in %s: %w", path, err)
		}
		switch line.K {
		case "meta":
			run.Scenario = line.Scenario
			run.Defense = line.Defense
		case "ev":
			ev := make(Event, len(line.D))
			copy(ev, line.D)
			run.Events = append(run.Events, ev)
		case "st":
			if line.Status != "" {
				run.Status = line.Status
			}
			if line.Measures != nil {
				run.Measures = line.Measures
			}
			if line.Archetype != "" {
				run.Archetype = line.Archetype
			}
		}
	}
	return run, sc.Err()
}
