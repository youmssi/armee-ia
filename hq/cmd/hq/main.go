// Command hq runs the headquarters' live surface: an HTTP server that holds the
// army's runs and streams their events over Server-Sent Events.
package main

import (
	"log"
	"net/http"
	"os"
	"strconv"

	"github.com/youmssi/armee-ia/hq"
)

func main() {
	addr := os.Getenv("HQ_ADDR")
	if addr == "" {
		addr = ":8081"
	}

	hub := hq.NewHub()
	if dir := os.Getenv("HQ_DATA_DIR"); dir != "" {
		store, err := hq.NewFileStore(dir)
		if err != nil {
			log.Fatalf("hq: open data dir %s: %v", dir, err)
		}
		var opts []hq.HubOption
		if max := os.Getenv("HQ_MAX_RUNS"); max != "" {
			n, err := strconv.Atoi(max)
			if err != nil {
				log.Fatalf("hq: HQ_MAX_RUNS must be an integer, got %q", max)
			}
			opts = append(opts, hq.WithMaxRuns(n))
		}
		hub, err = hq.NewHubWithStore(store, opts...)
		if err != nil {
			log.Fatalf("hq: load runs from %s: %v", dir, err)
		}
		log.Printf("hq persisting runs under %s", dir)
	}

	log.Printf("hq listening on %s", addr)
	if err := http.ListenAndServe(addr, hq.NewServer(hub)); err != nil {
		log.Fatal(err)
	}
}
