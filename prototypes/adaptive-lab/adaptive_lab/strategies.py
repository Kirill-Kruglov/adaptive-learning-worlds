"""Competing explanations for the same response, as explicit response strategies.

Each strategy deterministically predicts an answer for a trial, or `None` when it does not apply
to that trial. A non-applicable strategy is neither confirmed nor refuted by the trial (it is not a
"miss"). Rivals are compared **within a task family** (concept x task): success on ABB tasks
cannot retire a rival that still explains every AB answer.

Known shortcuts represented here (review of PR #8, finding 4):
  alternate_last  switch to the other item: solves every AB extend/predict trial
  short_window    repeat the last item if the last two differ, switch if they match:
                  solves every ABB trial in the current catalog
  run_center      pick the middle of a run of three identical symbols: solves every
                  find-the-break trial in the current catalog
`chance` (uniform random choice among displayed options) is handled separately as a null model.
"""
from __future__ import annotations

from . import canonical
from .catalog import rule_answer

STRATEGIES = ("rule", "position_bias", "repeat_last", "alternate_last", "short_window", "run_center")
RIVALS = STRATEGIES[1:]

DESCRIPTIONS = {
    "rule": "continues the repeating unit",
    "position_bias": "always picks the first (left-most) option",
    "repeat_last": "repeats the last visible item",
    "alternate_last": "switches to the other item (alternation only, no repeating-unit idea)",
    "short_window": "looks only at the last two items: repeat if they differ, switch if they match",
    "run_center": "taps the middle of a run of three identical items",
    "chance": "random choice among the displayed options",
}


def _other_seen(trial: dict, item: str) -> str | None:
    others = [o for o in trial["options"] if o != item and o in set(trial["shown"])]
    return others[0] if len(others) == 1 else None


def predict(strategy: str, trial: dict) -> str | None:
    task, shown, options = trial["task"], trial["shown"], trial["options"]
    if task == "free_build":
        return None
    if strategy == "rule":
        return rule_answer(trial)
    if strategy == "position_bias":
        return options[0]
    if task == "find_break":
        if strategy == "run_center":
            for i in range(1, len(shown) - 1):
                if shown[i - 1] == shown[i] == shown[i + 1]:
                    return str(i)
        return None
    if strategy == "repeat_last":
        return shown[-1] if shown[-1] in options else None
    if strategy == "alternate_last":
        return _other_seen(trial, shown[-1])
    if strategy == "short_window":
        if len(shown) < 2:
            return None
        a, b = shown[-2], shown[-1]
        if a != b:
            return b if b in options else None
        return _other_seen(trial, b)
    if strategy == "run_center":
        return None
    raise ValueError(strategy)


def consistent_with(trial: dict, answer: str) -> list[str]:
    return [s for s in STRATEGIES if predict(s, trial) == answer]


def discriminated(trial: dict) -> list[str]:
    """Rivals that apply to this trial and predict a different answer from the rule."""
    r = rule_answer(trial)
    return [s for s in RIVALS if (p := predict(s, trial)) is not None and p != r]


def family(trial: dict) -> str:
    """Task family: rivals are only compared within one concept x task."""
    return f"{trial['concept_id']}:{trial['task']}"


def item_key(trial: dict) -> str:
    """Item identity: identical content (symbols included) is the same item in any experience."""
    return canonical.digest({k: trial[k] for k in ("concept_id", "task", "unit", "shown", "options")})


def structure(trial: dict) -> dict:
    """Structural item family: the item with its symbols renamed by first appearance.

    "frog lily frog lily ? [frog, lily]" and "red blue red blue ? [red, blue]" have the same
    structure (ABAB?, options [A, B]); only their surface differs. Option ORDER is part of the
    structure, because position preferences predict different answers for different orders.
    """
    names: dict[str, str] = {}
    def letter(x: str) -> str:
        if x not in names:
            names[x] = "ABCDEFGH"[len(names)]
        return names[x]
    shown = "".join(letter(x) for x in trial["shown"])
    opts = trial["options"] if trial["task"] == "find_break" else [letter(x) for x in trial["options"]]
    return {"concept_id": trial["concept_id"], "task": trial["task"], "shown": shown, "options": opts}


def structure_key(trial: dict) -> str:
    return canonical.digest(structure(trial))


def chance_tails(k: int, option_counts: list[int]) -> tuple[float, float]:
    """(P[X >= k], P[X <= k]) for X = number of rule-consistent answers when every trial is answered
    uniformly at random among its options (Poisson-binomial, exact)."""
    dist = [1.0]
    for m in option_counts:
        p = 1.0 / m
        nxt = [0.0] * (len(dist) + 1)
        for i, v in enumerate(dist):
            nxt[i] += v * (1 - p)
            nxt[i + 1] += v * p
        dist = nxt
    return round(sum(dist[k:]), 6), round(sum(dist[: k + 1]), 6)


def spending_alpha(look: int, alpha: float = 0.05) -> float:
    """Per-look threshold for repeatedly re-checking a growing pool (review finding 3).

    alpha_L = alpha / (L (L + 1)) sums to alpha over L = 1, 2, ..., so by the union bound a
    uniformly random responder reaches "moderate" at ANY look with probability <= alpha,
    whatever the horizon. Conservative; a validated sequential design could replace it.
    """
    return alpha / (look * (look + 1))
