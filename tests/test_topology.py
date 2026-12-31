"""The lab terrain read from topology.json, and the liaisons derived from it (ARM-74): the
dual-homed hosts that bridge the perimeter around the treasure. Pure, stdlib only."""

from lab.shared import topology


def test_a_dual_homed_host_is_a_bridge_a_single_zone_host_is_not():
    # ws2 has a foot in the office and the vault, so it bridges the two; ws1 is office-only; the
    # treasure db sits in the vault alone and bridges nothing.
    assert topology.is_bridge("ws2")
    assert not topology.is_bridge("ws1")
    assert not topology.is_bridge("db")


def test_the_liaisons_into_the_treasure_are_the_bridges_an_attacker_must_ride():
    liaisons = {entry["host"]: entry for entry in topology.treasure_liaisons()}
    # the treasure lives in the vault; the hosts that hold a vault address AND an outer one are the
    # bridges across the perimeter — ws2 (office->vault), web (dmz->vault), and the legitimate user.
    assert set(liaisons) == {"ws2", "web", "users"}
    assert liaisons["ws2"]["outer_zones"] == ["office"]
    assert liaisons["ws2"]["treasure_zone"] == "vault"
    # a benign role can be a structural liaison: this is who *can* cross, not who intends to.
    assert liaisons["users"]["role"] == "users"
    # the treasure host itself is the far end, never a liaison.
    assert "db" not in liaisons


def test_the_real_pivot_rides_a_real_liaison():
    # the pivot scenarios take their foothold on ws2; that foothold is one of the treasure liaisons,
    # so the real attack crosses a bridge the terrain actually has, not an invented one.
    bridges = {entry["host"] for entry in topology.treasure_liaisons()}
    assert "ws2" in bridges
