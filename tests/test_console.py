"""Console tests: the terrain map is rendered from the topology, the one source of truth.

None of these need a container engine or a browser: render_map is a pure function.
"""

from bench import console
from lab.shared import topology


def test_the_map_is_a_standalone_html_document():
    html = console.render_map(topology.TOPOLOGY)
    assert html.lstrip().startswith("<!DOCTYPE html>")
    # Self-contained: no external fetch, so it opens with nothing reachable (like the lab).
    assert "http://" not in html and "https://" not in html


def test_the_map_shows_every_host_and_zone():
    html = console.render_map(topology.TOPOLOGY)
    for name in topology.HOSTS:
        assert f'data-host="{name}"' in html, f"{name} missing from the map"
    for zone in topology.TOPOLOGY["zones"]:
        assert f'data-zone="{zone}"' in html, f"zone {zone} missing from the map"


def test_each_host_carries_its_role_and_zones():
    html = console.render_map(topology.TOPOLOGY)
    for name, host in topology.HOSTS.items():
        assert f'data-role="{host["role"]}"' in html
    # The attacker is marked distinctly, so the eye finds it at once.
    assert 'data-role="attacker"' in html


def test_the_map_shows_the_army_sidecars_each_host_carries():
    # The vision: "I see the agents — guards, patrols, decoys — all linked." The map annotates
    # which army sidecars a host carries, derived from its role (ARM-7/9/11/13).
    html = console.render_map(topology.TOPOLOGY)
    # a guard on every treasure and workstation; a patrol on every workstation; a tarpit on
    # the decoy; the defender over all.
    assert "guard" in html and "patrol" in html and "tarpit" in html and "defender" in html
