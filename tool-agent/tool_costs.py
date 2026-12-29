"""When should a cutting tool be changed? Too early wastes the tool, too late breaks it.

  python tool_costs.py

Uses only how long 14 real milling tools lasted (data/tool_lives.csv, Table 4 of Piecuch and Zabinski 2025,
doi 10.1038/s41597-025-04923-y). No sensor data yet. It answers one question first:
how much could a perfect decision save, compared with 'change after a fixed number of cycles'?
If that is little, a second agent is not worth building.

Costs are counted in 'new tools'. A normal change costs 1. A breakage costs 1 + damage (spoiled part, stopped machine).
The size of the damage is NOT in the data. It is an assumption, so several values are shown.
"""
from pathlib import Path

import pandas as pd

LIVES = Path(__file__).with_name("data") / "tool_lives.csv"
DAMAGE = (1, 3, 5, 10)


def load_lives():
    """Two tools in a double-length holder broke after 0 and 14 cycles. They are a different case and are left out."""
    t = pd.read_csv(LIVES)
    return t[t.holder_mm == 80].reset_index(drop=True)


def play(life, change_after, damage):
    """One tool. Returns cycles cut, cost, broken. 'life' cycles are safe, the next one breaks the tool."""
    if change_after is not None and change_after <= life:
        return change_after, 1, 0
    return life, 1 + damage, 1


def cost_per_100_cycles(results):
    cycles, cost, _ = map(sum, zip(*results))
    return 100 * cost / cycles


def best_fixed(lives, damage):
    """The fixed number of cycles that would have been cheapest for these tools."""
    return min(range(1, max(lives) + 1), key=lambda n: cost_per_100_cycles([play(x, n, damage) for x in lives]))


def compare(tools, damage):
    """Every rule is tested on a tool that was not used to choose it (leave one tool out, same cutting width only)."""
    out = {"until it breaks": [], "fixed number": [], "perfect": []}
    for i, tool in tools.iterrows():
        others = tools[(tools.index != i) & (tools.rdoc_mm == tool.rdoc_mm)].cycles_to_failure.tolist()
        life = tool.cycles_to_failure
        out["until it breaks"].append(play(life, None, damage))
        out["fixed number"].append(play(life, best_fixed(others, damage), damage))
        out["perfect"].append(play(life, life, damage))
    return out


def table(tools):
    rows = []
    for damage in DAMAGE:
        for name, r in compare(tools, damage).items():
            rows.append({"damage": damage, "rule": name, "cost per 100 cycles": round(cost_per_100_cycles(r), 2),
                         "broken": sum(x[2] for x in r),
                         "tool life used %": round(100 * sum(x[0] for x in r) / tools.cycles_to_failure.sum())})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(table(load_lives()).to_string(index=False))
