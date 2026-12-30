"""The exploration engine (ADR-024): propose candidate tactics, measure them on a terrain,
keep only what survives the multi-seed gate.

One loop, several proposers. A proposer is only a source of candidates; the loop scores each on a
terrain, keeps the best, and validates it across seeds through `catalogue.validate_tactic`.
Exploration proposes; measurement disposes.

- **(a) parameter search** (`explore`): candidates are parameter dicts for a known method.
- **(b) plan search** (`explore_plans`): candidates are ordered plans — sequences of methods — and
  a plan works only when it respects the catalogue's prerequisites (scan before login, loot before
  pivot). The proposer walks the orderings; the terrain rewards the chain that reaches the goal.
- (c) an LLM is a later proposer feeding the same loop.

The terrain is injected as `evaluate(candidate, seed) -> score in [0, 1]`, so the engine is pure
and tested with no lab and no model. The adversary's field notes (ADR-022) are the prior: pass the
candidates already known to fail as `avoid` and the search skips them.
"""

from itertools import permutations, product

from bench.catalogue import validate_tactic


def _run_search(
    candidates, evaluate, key, *, explore_seeds, validate_seeds, min_seeds, threshold, avoid
):
    """The shared loop: score every candidate on the explore seeds, keep the best, then validate
    the best across the validate seeds and put it to the gate. `key(candidate)` makes a hashable
    identity (so `avoid` can skip, and a plan or a param dict both fit)."""
    avoided = {key(a) for a in avoid}
    best, best_score, tried = None, -1.0, 0
    for candidate in candidates:
        if key(candidate) in avoided:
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


# --- proposer (a): parameter search ---------------------------------------------


def parameter_candidates(space, *, limit=1000):
    """Enumerate candidate parameter dicts from a space `{param: [values]}` (bounded by limit)."""
    keys = list(space)
    for count, combo in enumerate(product(*(space[k] for k in keys))):
        if count >= limit:
            return
        yield dict(zip(keys, combo))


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
    """Search a parameter `space` for a working tactic, then validate the best across seeds."""
    return _run_search(
        parameter_candidates(space, limit=limit),
        evaluate,
        lambda c: tuple(sorted(c.items())),
        explore_seeds=explore_seeds,
        validate_seeds=validate_seeds,
        min_seeds=min_seeds,
        threshold=threshold,
        avoid=avoid,
    )


# --- proposer (b): plan search --------------------------------------------------


def required_methods(catalogue, target):
    """Every method needed to reach `target`: its transitive prerequisites, and itself."""
    needed, stack = set(), [target]
    while stack:
        method = stack.pop()
        if method in needed:
            continue
        needed.add(method)
        stack.extend(catalogue.requires(method))
    return needed


def plan_candidates(catalogue, target, *, limit=5000):
    """Enumerate candidate plans to reach `target`: orderings of the methods it needs.

    A plan is a list of method ids. Only orderings that respect the catalogue's prerequisites are
    valid attacks; the proposer offers every ordering and lets the terrain reward the one that
    works, so the engine *discovers* the chain rather than being told it.
    """
    methods = sorted(required_methods(catalogue, target))
    for count, order in enumerate(permutations(methods)):
        if count >= limit:
            return
        yield list(order)


def explore_plans(
    catalogue,
    target,
    evaluate,
    *,
    explore_seeds=(0,),
    validate_seeds=(1, 2, 3),
    min_seeds=3,
    threshold=0.5,
    limit=5000,
    avoid=(),
):
    """Search the orderings of the methods that reach `target` for a working plan, then validate."""
    return _run_search(
        plan_candidates(catalogue, target, limit=limit),
        evaluate,
        tuple,
        explore_seeds=explore_seeds,
        validate_seeds=validate_seeds,
        min_seeds=min_seeds,
        threshold=threshold,
        avoid=avoid,
    )


def plan_reaches(catalogue, plan, target):
    """Execute a plan against the catalogue's prerequisites: a method succeeds only when all its
    requirements already succeeded earlier in the plan. Returns whether `target` is reached — the
    terrain a plan is scored on when the dependency structure is what is being searched.
    """
    done = set()
    for method in plan:
        if all(req in done for req in catalogue.requires(method)):
            done.add(method)
    return target in done
