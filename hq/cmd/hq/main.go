// Command hq runs the headquarters' live surface: an HTTP server that holds the
// army's runs and streams their events over Server-Sent Events.
package main

import (
	"log"
	"net/http"
	"os"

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
		hub, err = hq.NewHubWithStore(store)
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
