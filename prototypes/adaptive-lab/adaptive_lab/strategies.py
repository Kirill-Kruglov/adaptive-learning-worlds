"""Competing explanations for the same response, as explicit response strategies.

Each strategy deterministically predicts an answer for a trial. Comparing a learner's answers with
every strategy shows which explanations remain plausible. A correct AB answer is often equally
well explained by "always pick the first option" or "switch to the other item", so it is not
treated as proof of a pattern idea.

`chance` (uniform random choice among displayed options) is handled separately as a null model in
`chance_tail`.
"""
from __future__ import annotations

from .catalog import rule_answer

STRATEGIES = ("rule", "position_bias", "repeat_last", "alternate_last")

DESCRIPTIONS = {
    "rule": "continues the repeating unit",
    "position_bias": "always picks the first (left-most) option",
    "repeat_last": "repeats the last visible item",
    "alternate_last": "switches to the other item; enough for AB, but no repeating-unit idea",
    "chance": "random choice among the displayed options",
}


def predict(strategy: str, trial: dict) -> str | None:
    task, shown, options = trial["task"], trial["shown"], trial["options"]
    if task == "free_build":
        return None
    if strategy == "rule":
        return rule_answer(trial)
    if strategy == "position_bias":
        return options[0]
    if task == "find_break":
        return None
    if strategy == "repeat_last":
        return shown[-1] if shown[-1] in options else None
    if strategy == "alternate_last":
        others = [o for o in options if o != shown[-1] and o in set(shown)]
        return others[0] if len(others) == 1 else None
    raise ValueError(strategy)


def consistent_with(trial: dict, answer: str) -> list[str]:
    return [s for s in STRATEGIES if predict(s, trial) == answer]


def discriminated(trial: dict) -> list[str]:
    """Strategies that predict a different answer from the rule on this trial."""
    r = rule_answer(trial)
    return [s for s in STRATEGIES[1:] if (p := predict(s, trial)) is not None and p != r]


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
    return round(sum(dist[k:]), 4), round(sum(dist[: k + 1]), 4)
