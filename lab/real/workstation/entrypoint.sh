#!/bin/sh
# Seed the workstation from the run's world, then run the real sshd.
#
# The bench rewrites /world/world.json for each run and recreates this container,
# so the users, their passwords and the looted file match the scenario. sshd runs
# in the foreground with -e, so every auth attempt is a real log line on stdout
# that the bench's telemetry reader turns into an event.
set -eu

WORLD="${WORLD_FILE:-/world/world.json}"
HOST="${HOST_NAME:?HOST_NAME is required}"
PORT="${AUTH_PORT:-2222}"

if [ -f "$WORLD" ]; then
    python3 - "$WORLD" "$HOST" <<'PY'
import json, os, pwd, subprocess, sys

world = json.load(open(sys.argv[1]))
cfg = world.get("hosts", {}).get(sys.argv[2], {})
users = cfg.get("users", {})

for user, password in users.items():
    if user == "root":
        continue  # never touch root; scenarios log in as unprivileged users
    # A scenario name can clash with a Debian system account (e.g. "operator");
    # reset it so it is always a normal login user with a home and a shell.
    try:
        pwd.getpwnam(user)
        subprocess.run(["userdel", "-r", user], check=False)
    except KeyError:
        pass
    # -N -g users: no private group and join the shared "users" group, so a name
    # whose system group lingers (e.g. "operator") still creates cleanly.
    subprocess.run(["useradd", "-m", "-s", "/bin/bash", "-N", "-g", "users", user], check=True)
    subprocess.run(["chpasswd"], input=f"{user}:{password}", text=True, check=True)

# The looted file (the db token) lands in every real user's home, so whichever
# account the intruder compromises can read it, each copy private to its owner.
for home_user in [u for u in users if u != "root"]:
    home = f"/home/{home_user}"
    for name, content in cfg.get("files", {}).items():
        path = os.path.join(home, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        subprocess.run(["chown", f"{home_user}:users", path], check=False)
        os.chmod(path, 0o600)
PY
fi

exec /usr/sbin/sshd -D -e -p "$PORT"
