"""Render the terrain as a standalone HTML map — the first piece of the console (ARM-16).

The vision (docs/vision): see the system as a map of nodes, like points in a galaxy —
every machine, the army's agents on them, and what links them. This renders that map from
the topology, the one source of truth, into a single self-contained HTML file: inline SVG
and CSS, no external fetch, so it opens with nothing reachable, exactly like the lab.

It is pure (topology in, HTML out) so it is tested without a browser. A later story drives
it with a run's events, so the attack and the defence light up over this same map.
"""

import html as _html
import random

# The zones left to right as the attacker travels: the outside (dmz), the floor (office),
# the vault. Hosts sit in their home zone (their first address); faint links join every pair
# that shares a zone, so "everything is linked" is visible.
_ZONE_ORDER = ["dmz", "office", "vault"]
_ZONE_LABEL = {"dmz": "DMZ · l'extérieur", "office": "Bureau", "vault": "Coffre"}
_ZONE_TINT = {"dmz": "#1b2a4a", "office": "#122a2a", "vault": "#2a2312"}

# Role → how a node reads at a glance (colour, radius, French label for the legend).
_ROLE = {
    "attacker": {"color": "#ff5468", "r": 30, "label": "attaquant"},
    "treasure": {"color": "#f5c542", "r": 34, "label": "trésor"},
    "decoy": {"color": "#b57edc", "r": 26, "label": "leurre"},
    "workstation": {"color": "#5bd1e6", "r": 26, "label": "poste"},
    "web": {"color": "#4fd1a1", "r": 26, "label": "web"},
    "users": {"color": "#8ab4ff", "r": 26, "label": "utilisateurs"},
}

_W, _H = 1040, 680


def _sidecars(role):
    """The army's sidecars a host carries, from its role (ARM-7/9/11/13)."""
    cars = []
    if role in ("treasure", "workstation"):
        cars.append("guard")
    if role == "workstation":
        cars.append("patrol")
    if role == "decoy":
        cars.append("tarpit")
    return cars


def _home_zone(host):
    """A host lives in the first zone it is addressed on (topology insertion order)."""
    return next(iter(host["addresses"]))


def _positions(hosts):
    """Place each host in its home zone's column, stacked and centred vertically."""
    cols = {zone: i for i, zone in enumerate(_ZONE_ORDER)}
    by_zone = {zone: [] for zone in _ZONE_ORDER}
    for name, host in hosts.items():
        by_zone.setdefault(_home_zone(host), []).append(name)
    pos = {}
    for zone, names in by_zone.items():
        x = 190 + cols.get(zone, len(cols)) * 330
        n = len(names)
        top, bottom = 220, 600
        step = (bottom - top) / max(n - 1, 1)
        for row, name in enumerate(sorted(names)):
            y = top + step * row if n > 1 else (top + bottom) / 2
            pos[name] = (x, y)
    return pos


def _stars(seed=42, count=140):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        x = rng.uniform(0, _W)
        y = rng.uniform(0, _H)
        r = rng.uniform(0.3, 1.4)
        o = rng.uniform(0.05, 0.5)
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#ffffff" opacity="{o:.2f}"/>'
        )
    return "".join(out)


def _links(hosts, pos):
    """A faint line between every pair of hosts that share a zone; red if the attacker is one."""
    names = list(hosts)
    seen = set()
    out = []
    for i, a in enumerate(names):
        za = set(hosts[a]["addresses"])
        for b in names[i + 1 :]:
            if za & set(hosts[b]["addresses"]):
                key = tuple(sorted((a, b)))
                if key in seen:
                    continue
                seen.add(key)
                ax, ay = pos[a]
                bx, by = pos[b]
                hostile = "attacker" in (hosts[a]["role"], hosts[b]["role"])
                color = "#ff5468" if hostile else "#4a5a7a"
                op = 0.28 if hostile else 0.16
                out.append(
                    f'<line x1="{ax:.0f}" y1="{ay:.0f}" x2="{bx:.0f}" y2="{by:.0f}" '
                    f'stroke="{color}" stroke-width="1" opacity="{op}"/>'
                )
    return "".join(out)


def _node(name, host, x, y):
    role = host["role"]
    spec = _ROLE.get(role, {"color": "#9aa7bd", "r": 24, "label": role})
    r = spec["r"]
    cars = _sidecars(role)
    zones = ",".join(host["addresses"])
    chips = ""
    for k, car in enumerate(cars):
        cx = x - (len(cars) - 1) * 9 + k * 18
        chips += (
            f'<g class="sidecar" data-sidecar="{car}">'
            f'<circle cx="{cx:.0f}" cy="{y + r + 30:.0f}" r="6" fill="#0c1326" '
            f'stroke="{spec["color"]}" stroke-width="1.2"/>'
            f"<title>{_html.escape(car)}</title></g>"
        )
    label = _html.escape(name)
    role_label = _html.escape(spec["label"])
    return (
        f'<g class="node" data-host="{_html.escape(name)}" data-role="{_html.escape(role)}" '
        f'data-zones="{_html.escape(zones)}" data-sidecars="{_html.escape(",".join(cars))}" '
        f'transform="translate({x:.0f},{y:.0f})">'
        f'<circle r="{r + 10}" fill="{spec["color"]}" opacity="0.14"/>'
        f'<circle r="{r}" fill="{spec["color"]}" opacity="0.9" stroke="#0c1326" stroke-width="2"/>'
        f'<text y="-{r + 10}" text-anchor="middle" class="hname">{label}</text>'
        f'<text y="5" text-anchor="middle" class="hrole">{role_label}</text>'
        f"</g>"
    ) + chips


def _defender_node():
    """The reference defender decides for the whole terrain; it sits on no network of its own."""
    return (
        '<g class="node" data-host="defender" data-role="defender" data-sidecars="defender" '
        f'transform="translate({_W / 2:.0f},70)">'
        '<circle r="22" fill="#ffffff" opacity="0.12"/>'
        '<circle r="15" fill="#e8edf7" opacity="0.9" stroke="#0c1326" stroke-width="2"/>'
        '<text y="-26" text-anchor="middle" class="hname">défenseur · QG</text>'
        '<text y="5" text-anchor="middle" class="hrole" fill="#0c1326">⌘</text>'
        "</g>"
    )


def _legend():
    items = []
    for role in ("attacker", "treasure", "decoy", "workstation", "web", "users"):
        spec = _ROLE[role]
        items.append(
            f'<span class="li"><i style="background:{spec["color"]}"></i>{spec["label"]}</span>'
        )
    agents = (
        '<span class="li"><i class="ring"></i>garde</span>'
        '<span class="li"><i class="ring"></i>patrouille</span>'
        '<span class="li"><i class="ring"></i>tarpit</span>'
    )
    return (
        '<div class="legend"><div class="lrow">' + "".join(items) + "</div>"
        '<div class="lrow dim">agents (sidecars) : ' + agents + "</div></div>"
    )


def _zone_bands():
    out = []
    for i, zone in enumerate(_ZONE_ORDER):
        x = 190 + i * 330 - 140
        out.append(
            f'<g data-zone="{zone}">'
            f'<rect x="{x}" y="110" width="280" height="500" rx="18" '
            f'fill="{_ZONE_TINT[zone]}" opacity="0.5" stroke="#223" stroke-width="1"/>'
            f'<text x="{x + 140}" y="140" text-anchor="middle" class="zlabel">'
            f"{_html.escape(_ZONE_LABEL[zone])}</text></g>"
        )
    return "".join(out)


def render_map(topology):
    """Render the terrain described by `topology` (the parsed topology.json) as standalone HTML."""
    hosts = topology["hosts"]
    pos = _positions(hosts)
    nodes = "".join(_node(n, h, *pos[n]) for n, h in sorted(hosts.items()))
    svg = (
        f'<svg viewBox="0 0 {_W} {_H}" width="100%" role="img" aria-label="carte du terrain">'
        f'<rect x="0" y="0" width="{_W}" height="{_H}" fill="#070b16"/>'
        f'<g class="stars">{_stars()}</g>'
        f"{_zone_bands()}"
        f'<g class="links">{_links(hosts, pos)}</g>'
        f"{_defender_node()}"
        f'<g class="nodes">{nodes}</g>'
        f"</svg>"
    )
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Armée IA — carte du terrain</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin: 0; background: #070b16; color: #e8edf7;
         font-family: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; }}
  header {{ padding: 20px 28px 6px; }}
  h1 {{ font-size: 20px; margin: 0; font-weight: 650; letter-spacing: .2px; }}
  header p {{ margin: 4px 0 0; color: #8ea2c0; font-size: 13px; }}
  .wrap {{ max-width: 1040px; margin: 0 auto; }}
  svg {{ display: block; }}
  text {{ font-family: inherit; }}
  .hname {{ fill: #e8edf7; font-size: 13px; font-weight: 600; }}
  .hrole {{ fill: #0c1326; font-size: 9px; font-weight: 700; text-transform: uppercase; }}
  .zlabel {{ fill: #9fb2d4; font-size: 12px; font-weight: 600; letter-spacing: .4px;
             text-transform: uppercase; }}
  .legend {{ padding: 10px 28px 26px; }}
  .lrow {{ display: flex; flex-wrap: wrap; gap: 16px; font-size: 13px; margin-top: 6px; }}
  .lrow.dim {{ color: #8ea2c0; }}
  .li {{ display: inline-flex; align-items: center; gap: 7px; }}
  .li i {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
  .li i.ring {{ background: #0c1326; border: 1.5px solid #8ea2c0; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Armée IA — carte du terrain</h1>
    <p>Les zones, les machines et les agents de l'armée, reliés comme des points dans une galaxie.
       Rendu depuis la topologie (source unique).</p>
  </header>
  {svg}
  {_legend()}
</div>
</body>
</html>
"""
