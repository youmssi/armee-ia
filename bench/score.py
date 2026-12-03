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


def weakest(board):
    """Lowest-scored principles (several when tied)."""
    measured = {pid: e["score"] for pid, e in board.items() if e["score"] is not None}
    if not measured:
        return []
    low = min(measured.values())
    return [pid for pid, s in measured.items() if s == low]


COVERAGE_FR = {"complete": "complète", "partial": "partielle", "none": "aucune"}
LEVEL_FR = {"recruit": "recrue", "veteran": "vétéran", "ai_adversary": "adversaire IA"}


def render_report(board, meta, baseline_board=None, tolerance=0.0):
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
        before = (baseline_board or {}).get(pid, {}).get("score")
        if before is not None and e["score"] is not None:
            delta = f"{e['score'] - before:+.1f}"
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
    if baseline_board is not None:
        dropped = regressions(board, baseline_board, tolerance)
        if dropped:
            lines += [
                "",
                f"**VERSION REFUSÉE** : {len(dropped)} note(s) en recul (tolérance {tolerance}).",
            ]
            for pid, before, now in dropped:
                lines.append(f"- {board[pid]['name']} : {fmt(before)} → {fmt(now)}")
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
