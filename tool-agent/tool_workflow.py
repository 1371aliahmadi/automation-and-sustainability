"""The simple software: a forecast plus one rule. No language model.

Forecast: a random forest guesses how many safe cuts are left, from the tool's age and how much its signals have
changed since it was new. Rule: change the tool when the guess falls below a margin.
Both are learned only from OTHER tools, never from the tool that is being tested.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from tool_costs import cost_per_100_cycles, play

FIRST_DECISION = 5             # the first cuts show what 'new' looks like
MARGINS = range(0, 81, 2)


def describe(cuts):
    """What is known before cut number a: age, conditions, change of each signal against the tool's first 3 cuts."""
    sig = [c for c in cuts if c.startswith("s_")]
    s = cuts[sig].reset_index(drop=True).astype(float)
    new = s.iloc[:3].mean()
    size = s.iloc[:3].abs().mean() + 1e-9
    recent = s.rolling(3, min_periods=1).mean().shift(1)       # shift: the current cut has not happened yet
    x = ((recent - new) / size).clip(-20, 20)
    for c in ("age", "adoc_mm", "rdoc_mm", "type"):
        x[c] = cuts[c].to_numpy()
    return x.iloc[FIRST_DECISION:]


def fit(tools):
    x = pd.concat([describe(t) for t in tools])
    y = np.concatenate([t.left.to_numpy()[FIRST_DECISION:] for t in tools])
    return RandomForestRegressor(200, min_samples_leaf=5, max_features=0.3, n_jobs=-1, random_state=0).fit(x, y)


def change_after(guess, margin):
    """Age at which the rule changes the tool. None: the tool breaks first."""
    low = np.flatnonzero(np.asarray(guess) < margin)
    return FIRST_DECISION + int(low[0]) if len(low) else None


def forecasts(cuts):
    """For every tool: forecasts from a model that never saw it, and the margin that was best for the other tools."""
    tools = {k: g for k, g in cuts.groupby("tool")}
    out = {}
    for k in tools:
        others = [t for t in tools if t != k]
        inner = {t: fit([tools[u] for u in others if u != t]).predict(describe(tools[t])) for t in others}
        out[k] = {"guess": fit([tools[t] for t in others]).predict(describe(tools[k])),
                  "inner": inner, "life": int(tools[k].left.max())}
    lives = {k: v["life"] for k, v in out.items()}
    return out, lives


def best_margin(inner, lives, damage):
    return min(MARGINS, key=lambda m: cost_per_100_cycles([play(lives[t], change_after(g, m), damage) for t, g in inner.items()]))


def workflow(out, lives, damage):
    return {k: play(v["life"], change_after(v["guess"], best_margin(v["inner"], lives, damage)), damage) for k, v in out.items()}
