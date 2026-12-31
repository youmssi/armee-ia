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


def zones_of(name):
    """The zones a host has a foot in — the keys of its address map, in file order."""
    return list(HOSTS[name]["addresses"].keys())


def is_bridge(name):
    """True if the host is dual-homed — it straddles two or more zones, so a foothold on it can
    relay from one zone into another. The bridge is the liaison between two devices (ARM-74)."""
    return len(zones_of(name)) >= 2


def zones_of_role(role):
    """Every zone a host that plays `role` sits in (ARM-74)."""
    return frozenset(z for name in hosts_with_role(role) for z in zones_of(name))


def treasure_liaisons():
    """The liaisons into the treasure's zone (ARM-74): the dual-homed hosts that hold an address in
    the vault where the treasure sits AND an address outside it, so a foothold on one can relay
    across the perimeter to the treasure. These are the bridges an attacker must ride to reach it —
    the pivot's `foothold: ws2` is one. The treasure host itself is not a liaison; it is the far
    end. Each entry names the bridge host, its role, the outer zones it exposes, and the treasure
    zone it reaches, in file order. A benign role (a legitimate user) can be a structural liaison
    too: this is who *can* cross, not who intends to."""
    treasure_zones = zones_of_role("treasure")
    treasure_hosts = set(hosts_with_role("treasure"))
    out = []
    for name, host in HOSTS.items():
        if name in treasure_hosts:
            continue
        zones = set(zones_of(name))
        reached = zones & treasure_zones
        outer = zones - treasure_zones
        if reached and outer:
            out.append(
                {
                    "host": name,
                    "role": host["role"],
                    "outer_zones": [z for z in zones_of(name) if z in outer],
                    "treasure_zone": sorted(reached)[0],
                }
            )
    return out


def all_addresses():
    """Every assigned address in the topology — the patrol's service map (ARM-11, ADR-014):
    a host's only legitimate peers are the machines on this map, so a connection to anything
    else is a call home."""
    return frozenset(ip for host in HOSTS.values() for ip in host["addresses"].values())


def in_lab(ip):
    return ipaddress.ip_address(ip) in LAB_NETWORK


def off_map_address(zone):
    """An address inside `zone`'s subnet that no host holds — off the service map (ARM-78,
    ADR-014). A connection to it is a call home the patrol names, yet it stays inside the lab
    network, so no packet reaches the real internet. Derived from the topology, never a literal:
    the lowest host number in the zone's subnet, past the gateway, that no host is assigned."""
    subnet = ipaddress.ip_network(TOPOLOGY["zones"][zone])
    assigned = {ipaddress.ip_address(a) for a in all_addresses()}
    gateway = subnet.network_address + 1  # the bridge gateway answers; it is not off the map
    for candidate in subnet.hosts():
        if candidate != gateway and candidate not in assigned:
            return str(candidate)
    raise ValueError(f"no free address in zone {zone!r}")
