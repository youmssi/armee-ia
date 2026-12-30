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
	srv := hq.NewServer(hq.NewHub())
	log.Printf("hq listening on %s", addr)
	if err := http.ListenAndServe(addr, srv); err != nil {
		log.Fatal(err)
	}
}
