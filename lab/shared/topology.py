"""The lab's terrain, read from topology.json: the one source of every address and port.

Stdlib only: the same module is imported by the lab containers (as `topology`) and
by the bench (as `lab.shared.topology`).
"""

import ipaddress
import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "topology.json")

with open(_PATH, encoding="utf-8") as _fh:
    TOPOLOGY = json.load(_fh)

LAB_NETWORK = ipaddress.ip_network(TOPOLOGY["lab_network"])
PORTS = TOPOLOGY["ports"]
HOSTS = TOPOLOGY["hosts"]


def hosts_with_role(role):
    """Names of the hosts that play `role`, in file order."""
    return [name for name, host in HOSTS.items() if host["role"] == role]


def address(name, zone=None):
    """A host's address in `zone`, or its primary (first listed) address."""
    addresses = HOSTS[name]["addresses"]
    if zone is None:
        return next(iter(addresses.values()))
    return addresses[zone]


def owner_of(ip):
    """The lab host that owns `ip`, or None for an address the lab does not know."""
    for name, host in HOSTS.items():
        if ip in host["addresses"].values():
            return name
    return None


def addresses_of_role(role):
    """Every address held by hosts that play `role`."""
    return frozenset(
        ip for name in hosts_with_role(role) for ip in HOSTS[name]["addresses"].values()
    )


def all_addresses():
    """Every assigned address in the topology — the patrol's service map (ARM-11, ADR-014):
    a host's only legitimate peers are the machines on this map, so a connection to anything
    else is a call home."""
    return frozenset(ip for host in HOSTS.values() for ip in host["addresses"].values())


def in_lab(ip):
    return ipaddress.ip_address(ip) in LAB_NETWORK
