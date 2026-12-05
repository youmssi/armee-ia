"""Required settings from the environment: fail fast when one is missing or malformed."""

import os


def require(name, cast=str, environ=None):
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None or raw == "":
        raise SystemExit(f"missing required setting {name} (see .env.example)")
    try:
        return cast(raw)
    except ValueError as exc:
        raise SystemExit(f"invalid value for {name}: {raw!r}") from exc
