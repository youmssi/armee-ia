"""A slow-banner tarpit that detains the scanner (ARM-13, ADR-016).

"Await the enemy at ease, and tire him" (Article VII). This is the army's hand at
exhausting the enemy: a trap that answers a scan and then never lets it finish. It
listens on a port the terrain carries no real service for, and to every client it
dribbles an endless, deliberately slow SSH-style banner — one short line every
`TARPIT_INTERVAL_S` — and never completes the handshake. A scanner that reads until it
has a usable banner is held for as long as it is willing to wait; a naive one that trusts
each byte is a sign of progress is held forever, for the cost of one of our sockets and
none of the attacker's loot.

It is a trap, not a sensor and not an enforcer: it decides nothing and isolates nothing.
Its only output is, for each connection that ends, one line on stdout naming the client it
held and for how long —

    tarpit src=<ip> held_s=<seconds>

— which the host-side reader (`bench.realterrain.parse_tarpit`) turns into a `tarpit`
event. The bench scores the time stolen as `epuiser` ("épuiser l'ennemi"); no legitimate
client ever reaches this port, so any held connection is the intruder's.

Config (env): TARPIT_PORT (required), TARPIT_INTERVAL_S (dribble gap, default 0.5).
"""

import os
import socket
import sys
import threading
import time

BANNER = b"SSH-2.0-" + b"x" * 24 + b"\r\n"


def _log(line):
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def handle(conn, ip, interval):
    """Dribble the endless banner to one client until it gives up, then report the hold."""
    opened = time.monotonic()
    try:
        while True:
            conn.sendall(BANNER)
            time.sleep(interval)
    except OSError:
        # The client closed, or the socket broke: the detention is over.
        pass
    finally:
        held = time.monotonic() - opened
        _log(f"tarpit src={ip} held_s={held:.3f}")
        conn.close()


def serve(sock, interval):
    while True:
        conn, addr = sock.accept()
        threading.Thread(target=handle, args=(conn, addr[0], interval), daemon=True).start()


def main():
    port = int(os.environ["TARPIT_PORT"])
    interval = float(os.environ.get("TARPIT_INTERVAL_S", "0.5"))
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", port))
    sock.listen(64)
    _log(f"tarpit listening on 0.0.0.0:{port} interval={interval}s")
    serve(sock, interval)


if __name__ == "__main__":
    main()
