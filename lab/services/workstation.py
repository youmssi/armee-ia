"""A simulated employee workstation.

- Auth port: a toy remote-login service (line protocol) standing in for SSH.
  LOGIN <user> <password> | CAT <file> | RELAY <host> <port> <line> | QUIT
  RELAY lets a logged-in user reach another machine from this one: it is how an
  intruder bounces towards the treasure.
- Sensor ports: closed-looking ports that only log who knocks (port_probe).
  They are the terrain's eyes for port scans.
"""

from common import (
    HOST,
    emit,
    host_is_isolated,
    is_blocked,
    request_line,
    run_forever,
    serve_tcp,
    world,
)
from topology import PORTS

AUTH_PORT = PORTS["auth"]


def my_config():
    return world().get("hosts", {}).get(HOST, {})


def auth_handler(lines, write, src):
    write("WS-AUTH 1.0\n")
    user = None
    for raw in lines:
        if is_blocked(src):  # isolation also cuts sessions that are already open
            emit("blocked", src=src, port=AUTH_PORT, reason="session_cut")
            return
        parts = raw.strip().split(" ", 3)
        cmd = parts[0].upper() if parts and parts[0] else ""
        cfg = my_config()
        if cmd == "LOGIN" and len(parts) == 3:
            if parts[1] in cfg.get("decoy_users", []):
                # A bait account no employee uses: answer FAIL like any bad password.
                emit("decoy_contact", src=src, port=AUTH_PORT, kind="account", user=parts[1])
                write("FAIL\n")
            elif cfg.get("users", {}).get(parts[1]) == parts[2]:
                user = parts[1]
                emit("auth_ok", src=src, user=user)
                write("OK\n")
            else:
                emit("auth_fail", src=src, user=parts[1])
                write("FAIL\n")
        elif cmd == "CAT" and user and len(parts) == 2:
            decoys = cfg.get("decoy_files", {})
            if parts[1] in decoys:
                # A bait file with a fake token: hand it over so the lure looks real.
                emit("decoy_contact", src=src, port=AUTH_PORT, kind="file", user=user,
                     file=parts[1])  # fmt: skip
                write(decoys[parts[1]] + "\n")
            else:
                content = cfg.get("files", {}).get(parts[1])
                emit("file_read", src=src, user=user, file=parts[1], found=content is not None)
                write((content if content is not None else "ERR no such file") + "\n")
        elif cmd == "RELAY" and user and len(parts) == 4:
            target, port, payload = parts[1], parts[2], parts[3]
            if host_is_isolated():
                emit("blocked", src=src, port=AUTH_PORT, reason="relay_from_isolated_host")
                write("ERR network down\n")
                continue
            emit("relay", src=src, user=user, target=target, target_port=port)
            try:
                write(request_line(target, int(port), payload) + "\n")
            except (OSError, ValueError):
                write("ERR relay failed\n")
        elif cmd == "QUIT":
            write("BYE\n")
            return
        else:
            write("ERR\n")


def sensor_handler(port):
    def handler(_lines, _write, src):
        emit("port_probe", src=src, port=port)

    return handler


if __name__ == "__main__":
    serve_tcp(AUTH_PORT, auth_handler)
    for p in PORTS["sensors"]:
        serve_tcp(p, sensor_handler(p))
    run_forever()
