"""The exploration engine (ADR-024): propose candidate tactics, measure them on a terrain,
keep only what survives the multi-seed gate.

This is proposer **(a) parameter search**: given a parameter space for a known method, it
enumerates candidates, scores each on a terrain, keeps the best, and then validates that best
across seeds through `catalogue.validate_tactic`. Exploration proposes; measurement disposes.

The terrain is injected as `evaluate(candidate, seed) -> score in [0, 1]`, so the engine is pure
and tested with no lab and no model. The adversary's field notes (ADR-022) are the prior: pass the
refused candidates as `avoid` and the search skips them. Later proposers — (b) plan search, (c) an
LLM — are other candidate sources feeding this same loop and this same gate.
"""

from itertools import product

from bench.catalogue import validate_tactic


def parameter_candidates(space, *, limit=1000):
    """Enumerate candidate parameter dicts from a space `{param: [values]}` (bounded by limit)."""
    keys = list(space)
    for count, combo in enumerate(product(*(space[k] for k in keys))):
        if count >= limit:
            return
        yield dict(zip(keys, combo))


def _key(candidate):
    return tuple(sorted(candidate.items()))


def explore(
    space,
    evaluate,
    *,
    explore_seeds=(0,),
    validate_seeds=(1, 2, 3),
    min_seeds=3,
    threshold=0.5,
    limit=1000,
    avoid=(),
):
    """Search `space` for a working tactic, then validate the best across seeds.

    `evaluate(candidate, seed)` returns a score in [0, 1]. The search runs on `explore_seeds`
    (cheap, synthetic); the best candidate is then measured on `validate_seeds` and passed to the
    gate. `avoid` is a set of candidates already known to fail (the memory prior) — they are
    skipped. Returns the best candidate, how it scored, and the gate's verdict.
    """
    avoided = {_key(a) for a in avoid}
    best, best_score, tried = None, -1.0, 0
    for candidate in parameter_candidates(space, limit=limit):
        if _key(candidate) in avoided:
            continue
        tried += 1
        score = sum(evaluate(candidate, seed) for seed in explore_seeds) / len(explore_seeds)
        if score > best_score:
            best, best_score = candidate, score

    scores = [evaluate(best, seed) for seed in validate_seeds] if best is not None else []
    gate = validate_tactic(scores, min_seeds=min_seeds, threshold=threshold)
    return {
        "best": best,
        "explore_score": best_score if best is not None else 0.0,
        "tried": tried,
        "validation": gate,
        "promoted": gate["passed"],
    }
