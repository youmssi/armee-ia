"""Doctrine scoreboard: measurements -> a score out of 10 per principle.

A principle's score for one run is the mean of its measures' scores. Runs are
averaged per attacker level, then levels are combined with the doctrine's
weights (renormalised over the levels actually measured, and reported as such).

The report is written in French, like the doctrine (ADR-006).
"""

import statistics


def measure_score(value, best, worst):
    """Linear interpolation: `worst` -> 0, `best` -> 10, clamped. None counts as worst."""
    if value is None:
        return 0.0
    if best == worst:
        raise ValueError("best and worst must differ")
    fraction = (value - worst) / (best - worst)
    return round(10.0 * min(1.0, max(0.0, fraction)), 4)


def score(doctrine, results):
    """Return {principle_id: entry} for every principle in the doctrine."""
    weights = doctrine["level_weights"]
    board = {}
    for principle in doctrine["principles"]:
        specs = {m["measure"]: m for m in principle.get("measures", [])}
        per_level = {}
        for scenario in results["scenarios"].values():
            used = [name for name in scenario["measures"] if name in specs]
            if not used:
                continue
            for run in scenario["runs"]:
                notes = [
                    measure_score(run[name], specs[name]["best"], specs[name]["worst"])
                    for name in used
                ]
                per_level.setdefault(scenario["level"], []).append(statistics.fmean(notes))

        entry = {
            "name": principle["name"],
            "source": principle.get("source", ""),
            "phase": principle.get("phase"),
            "coverage": principle.get("coverage", "complete") if per_level else "none",
            "levels": sorted(per_level),
            "score": None,
            "stdev": None,
            "runs": sum(len(v) for v in per_level.values()),
        }
        if per_level:
            total_weight = sum(weights[level] for level in per_level)
            entry["score"] = round(
                sum(weights[lvl] * statistics.fmean(v) for lvl, v in per_level.items())
                / total_weight,
                2,
            )
            all_notes = [n for v in per_level.values() for n in v]
            entry["stdev"] = round(statistics.pstdev(all_notes), 2)
        board[principle["id"]] = entry
    return board


def _restricted(results, scenario_ids):
    return {"scenarios": {sid: results["scenarios"][sid] for sid in scenario_ids}}


def compare(doctrine, results, baseline):
    """Score a run and its baseline on the scenarios they share.

    Adding a scenario changes what a score measures, so two versions are compared
    only on common ground. Raises ValueError when they share no scenario.
    """
    now_ids = set(results["scenarios"])
    before_ids = set(baseline["scenarios"])
    shared = sorted(now_ids & before_ids)
    if not shared:
        raise ValueError("no scenario in common; record a new baseline instead")
    return {
        "shared": shared,
        "new": sorted(now_ids - before_ids),
        "dropped": sorted(before_ids - now_ids),
        "now": score(doctrine, _restricted(results, shared)),
        "before": score(doctrine, _restricted(baseline, shared)),
    }


def regressions(board, baseline_board, tolerance):
    """Principles whose score dropped by more than `tolerance` versus the baseline."""
    dropped = []
    for pid, entry in board.items():
        before = baseline_board.get(pid, {}).get("score")
        now = entry["score"]
        if before is None:
            continue
        if now is None or now < before - tolerance:
            dropped.append((pid, before, now))
    return dropped


def refused(comparison, tolerance):
    """Why a version is refused against its baseline: dropped scores, removed scenarios.

    Removing a scenario would hide a regression, so it refuses the version too.
    """
    return regressions(comparison["now"], comparison["before"], tolerance), comparison["dropped"]


def weakest(board):
    """Lowest-scored principles (several when tied)."""
    measured = {pid: e["score"] for pid, e in board.items() if e["score"] is not None}
    if not measured:
        return []
    low = min(measured.values())
    return [pid for pid, s in measured.items() if s == low]


COVERAGE_FR = {"complete": "complète", "partial": "partielle", "none": "aucune"}
LEVEL_FR = {"recruit": "recrue", "veteran": "vétéran", "ai_adversary": "adversaire IA"}


def render_report(board, meta, comparison=None, tolerance=0.0):
    """French report. `comparison` comes from `compare`; the change column and the
    verdict use the shared scenarios only."""

    def fmt(x):
        return "—" if x is None else f"{x:.1f}"

    def fmt2(x):
        return "—" if x is None else f"{x:.2f}"

    lines = [
        f"# Rapport de version — {meta.get('label', '?')}",
        "",
        f"- Défense : `{meta.get('defense')}`",
        f"- Doctrine : version {meta.get('doctrine_version', '?')}",
        f"- Essais par scénario : {meta.get('reps')}",
        f"- Graine de départ : {meta.get('seed')}",
        f"- Date : {meta.get('date')}",
        "",
        "| Principe | Source | Note /10 | Écart-type | Évolution | Niveaux | Couverture |",
        "|---|---|---|---|---|---|---|",
    ]
    for pid, e in board.items():
        delta = "—"
        if comparison:
            before = comparison["before"][pid]["score"]
            now = comparison["now"][pid]["score"]
            if before is not None and now is not None:
                delta = f"{now - before:+.1f}"
        levels = ", ".join(LEVEL_FR[lvl] for lvl in e["levels"]) or f"phase {e['phase']}"
        lines.append(
            f"| {e['name']} | {e['source']} | {fmt(e['score'])} | {fmt(e['stdev'])} "
            f"| {delta} | {levels} | {COVERAGE_FR[e['coverage']]} |"
        )

    measured = sum(1 for e in board.values() if e["score"] is not None)
    lines += ["", f"**Principes mesurés : {measured} sur {len(board)}.**"]
    low = weakest(board)
    if low:
        names = ", ".join(board[pid]["name"] for pid in low)
        tie = " (ex aequo)" if len(low) > 1 else ""
        lines.append(f"**Priorité de la version suivante : {names}**{tie}, note la plus basse.")
    if comparison is not None:
        lines += [
            "",
            "Comparaison sur les scénarios communs : " + ", ".join(comparison["shared"]) + ".",
        ]
        if comparison["new"]:
            lines.append("Nouveaux scénarios, non comparés : " + ", ".join(comparison["new"]) + ".")
        dropped, removed = refused(comparison, tolerance)
        if dropped or removed:
            lines += ["", f"**VERSION REFUSÉE** (tolérance {tolerance}) :"]
            for pid, before, now in dropped:
                lines.append(f"- {board[pid]['name']} : {fmt(before)} → {fmt(now)}")
            if removed:
                lines.append("- scénarios retirés depuis la référence : " + ", ".join(removed))
        else:
            lines.append(f"**Version acceptée** : aucune note ne recule (tolérance {tolerance}).")

    context = meta.get("context", {})
    if context:
        lines += [
            "",
            "## Contexte (non noté)",
            "",
            "| Scénario | Attaques abouties | Détections moyennes | Isolement médian (s) |",
            "|---|---|---|---|",
        ]
        for sid, c in context.items():
            done = f"{c['attacks_succeeded']} / {c['runs']}"
            lines.append(
                f"| {sid} | {done} | {c['mean_detections']:.1f} "
                f"| {fmt2(c.get('median_isolation_s'))} |"
            )
    lines.append("")
    return "\n".join(lines)
