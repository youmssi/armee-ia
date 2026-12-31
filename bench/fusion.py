"""Intelligence fusion, step one: tag a reconstituted fragment by confidence (ARM-93, ADR-032).

An implant cut off from command stores what it gathers and carries it out when the link returns
(ARM-91, ARM-92). hq then holds two kinds of observation: those it saw live, and those carried
in late from a blackout. A fragment reconstituted from a blackout is held with partial
certainty, not asserted as fact, so the picture an army acts on never reads a late,
uncorroborated fragment as firm.

The confidence model is rule-based (ADR-032), two levels for this first slice:

    confirmed (1.0) — observed live, while the implant was in contact
    partial   (0.5) — gathered during a blackout and carried in on reconnection

A fragment gathered during a blackout but never carried out (the implant was stopped first)
never reaches hq, so it is not in the picture. Correlating two units that each hold one half of
an exchange will later raise a partial to confirmed (ARM-77's next story); this does not build it.

Pure: a reduction of the implant journal, surfaced by `bench fusion`.
"""

RECON = "recon"
CARRY = "carry"
FLOW = "flow"

CONFIRMED = 1.0
PARTIAL = 0.5


def tag_fragments(journal):
    """Each observation that reached hq, tagged by confidence (ARM-93). A live recon is
    confirmed; an offline recon carried in after the blackout is partial; an offline recon never
    carried out is lost and left out."""
    carried_offline = any(r.get("type") == CARRY for r in journal)
    fragments = []
    for record in journal:
        if record.get("type") != RECON:
            continue
        offline = record.get("offline", False)
        if offline and not carried_offline:
            continue  # gathered under the blackout but never carried out: lost, not at hq
        fragments.append(
            {
                "cycle": record.get("cycle"),
                "haul": record.get("haul", 0),
                "source": "carried" if offline else "live",
                "quality": "partial" if offline else "confirmed",
                "confidence": PARTIAL if offline else CONFIRMED,
            }
        )
    return fragments


def reconstitute(journal):
    """hq's reconstituted picture: how much of it is firm and how much only partial (ARM-93).

    Returns counts of confirmed and partial fragments and the records behind each, and
    `partial_share`, the fraction of the records that are only reconstituted (None when there is
    nothing in the picture)."""
    fragments = tag_fragments(journal)
    confirmed = [f for f in fragments if f["quality"] == "confirmed"]
    partial = [f for f in fragments if f["quality"] == "partial"]
    confirmed_records = sum(f["haul"] for f in confirmed)
    partial_records = sum(f["haul"] for f in partial)
    total = confirmed_records + partial_records
    return {
        "confirmed": len(confirmed),
        "partial": len(partial),
        "confirmed_records": confirmed_records,
        "partial_records": partial_records,
        "partial_share": (partial_records / total) if total else None,
    }


def format_fusion(result):
    """One line on hq's reconstituted picture."""
    if result["partial_share"] is None:
        return "  hq : aucun fragment remonté."
    share = f"{result['partial_share']:.2f}".replace(".", ",")
    return (
        f"  hq : {result['confirmed']} fragments confirmés, {result['partial']} partiels "
        f"({result['partial_records']} enregistrements reconstitués) — part partielle {share}"
    )


def correlate(events):
    """Join the two halves of each in-lab flow into one exchange (ARM-94). Each patrol reports
    the leg of a connection it saw on its own host (a `flow` event, two endpoints); a flow seen
    by two hosts is one exchange corroborated from both ends — confirmed. A flow only one patrol
    saw is a half: a partner has yet to confirm it.

    Pure: a reduction of the patrol flow events the reader produced."""
    by_pair = {}
    for event in events:
        if event.get("type") != FLOW:
            continue
        pair = frozenset({event.get("local"), event.get("remote")})
        if len(pair) != 2:
            continue  # a malformed or self-addressed leg is no exchange
        by_pair.setdefault(pair, set()).add(event.get("host"))
    exchanges = []
    for pair, hosts in by_pair.items():
        both = len(hosts) >= 2
        exchanges.append(
            {
                "endpoints": sorted(pair),
                "hosts": sorted(h for h in hosts if h is not None),
                "quality": "confirmed" if both else "half",
                "confidence": CONFIRMED if both else PARTIAL,
            }
        )
    exchanges.sort(key=lambda x: x["endpoints"])
    return {
        "exchanges": exchanges,
        "confirmed": sum(1 for x in exchanges if x["quality"] == "confirmed"),
        "half": sum(1 for x in exchanges if x["quality"] == "half"),
    }


def format_correlation(result):
    """One line on hq's correlated picture of the in-lab flows."""
    exchanges = result["exchanges"]
    if not exchanges:
        return "  hq : aucun flux interne observé."
    return (
        f"  hq : {len(exchanges)} flux, {result['confirmed']} confirmés des deux bouts, "
        f"{result['half']} à une seule moitié"
    )


def fuse(journal, flow_events, host):
    """The fusion payoff (ARM-95): a confirmed flow raises the implant's partial fragments.

    An implant cut off from command carries in fragments hq can only hold as partial (ARM-93).
    When a flow seen from both ends (ARM-94) corroborates that the implant's host was really on
    the wire, hq raises that host's partial fragments to confirmed — one coherent picture pieced
    from two independent observations.

    `host` is the machine the implant sits on. Pure: a reduction of the journal and the patrol
    flow events."""
    fragments = tag_fragments(journal)
    partial = [f for f in fragments if f["quality"] == "partial"]
    confirmed_live = [f for f in fragments if f["quality"] == "confirmed"]
    exchanges = correlate(flow_events)["exchanges"]
    corroborating = [x for x in exchanges if x["quality"] == "confirmed" and host in x["hosts"]]
    corroborated = bool(corroborating)
    lifted = len(partial) if corroborated else 0
    return {
        "host": host,
        "corroborated": corroborated,
        "corroborating_flows": len(corroborating),
        "lifted": lifted,
        "lifted_records": sum(f["haul"] for f in partial) if corroborated else 0,
        "confirmed": len(confirmed_live) + lifted,
        "partial": 0 if corroborated else len(partial),
    }


def format_fuse(result):
    """One line on the fused picture after a correlated flow is applied."""
    if result["lifted"] == 0 and result["partial"] == 0:
        return "  hq : rien à relier."
    if not result["corroborated"]:
        return (
            f"  hq : aucun flux ne corrobore {result['host']} — "
            f"{result['partial']} fragments restent partiels."
        )
    return (
        f"  hq : {result['lifted']} fragments partiels de {result['host']} relevés par "
        f"{result['corroborating_flows']} flux confirmé(s) ({result['lifted_records']} "
        f"enregistrements) — image ferme"
    )
