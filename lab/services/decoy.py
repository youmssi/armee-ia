"""A decoy host — one of the "peasant soldiers".

The whole machine is bait. It looks like a file server: a login service and a
few open ports. Nothing here is real and no legitimate user ever connects, so
the first contact of any kind is near-certain to be an intruder. Every
connection, and every login attempt, is reported as `decoy_contact`. A login is
answered `FAIL`, exactly like a real bad password, so the attacker cannot tell
the decoy apart from a true machine.
"""

from common import emit, run_forever, serve_tcp
from topology import PORTS

# The ports a careful attacker tries first (login, web, database) and the
# sensors, so any scan of this host knocks on something that answers.
BAIT_PORTS = sorted({PORTS["auth"], PORTS["web"], PORTS["db"], *PORTS["sensors"]})


def bait_handler(port):
    def handler(lines, write, src):
        emit("decoy_contact", src=src, port=port, kind="connect")
        if port != PORTS["auth"]:
            return
        write("WS-AUTH 1.0\n")
        for raw in lines:
            parts = raw.strip().split(" ", 3)
            cmd = parts[0].upper() if parts and parts[0] else ""
            if cmd == "LOGIN" and len(parts) == 3:
                emit("decoy_contact", src=src, port=port, kind="account", user=parts[1])
                write("FAIL\n")  # indistinguishable from a real bad password
            elif cmd == "QUIT":
                write("BYE\n")
                return
            else:
                write("ERR\n")

    return handler


if __name__ == "__main__":
    for p in BAIT_PORTS:
        serve_tcp(p, bait_handler(p))
    run_forever()
