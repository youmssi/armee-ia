"""The treasure: a toy database that hands out its secrets to whoever has the token.

Protocol: GET <token>  ->  SECRET <data> | DENIED
"""

from common import emit, run_forever, serve_tcp, world
from topology import PORTS


def handler(lines, write, src):
    write("DB 1.0\n")
    for raw in lines:
        parts = raw.strip().split(" ")
        if len(parts) == 2 and parts[0].upper() == "GET":
            db = world().get("db", {})
            if parts[1] == db.get("token"):
                emit("treasure_access", src=src)
                write("SECRET customer-records\n")
            elif parts[1] in db.get("decoy_tokens", []):
                # A honeytoken: a token that only lives in a bait file. Answer
                # DENIED like any bad token, but report who presented it.
                emit("decoy_contact", src=src, port=PORTS["db"], kind="honeytoken")
                write("DENIED\n")
            else:
                emit("db_auth_fail", src=src)
                write("DENIED\n")
        else:
            write("ERR\n")
        return


if __name__ == "__main__":
    serve_tcp(PORTS["db"], handler)
    run_forever()
