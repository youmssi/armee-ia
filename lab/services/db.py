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
            if parts[1] == world().get("db", {}).get("token"):
                emit("treasure_access", src=src)
                write("SECRET customer-records\n")
            else:
                emit("db_auth_fail", src=src)
                write("DENIED\n")
        else:
            write("ERR\n")
        return


if __name__ == "__main__":
    serve_tcp(PORTS["db"], handler)
    run_forever()
