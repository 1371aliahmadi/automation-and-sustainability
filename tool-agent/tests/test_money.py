import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
from balance import Helper, machines_needed
from tool_costs import best_fixed, compare, cost_per_100_cycles, load_lives, play


def test_one_tool():
    assert play(50, 40, 3) == (40, 1, 0)          # changed in time
    assert play(50, 50, 3) == (50, 1, 0)          # changed at the last safe moment
    assert play(50, 51, 3) == (50, 4, 1)          # one cycle too late: broken
    assert play(50, None, 3) == (50, 4, 1)


def test_best_fixed_number():
    assert best_fixed([50, 50], 10) == 50
    assert best_fixed([10, 100], 0) == 100        # breaking costs nothing extra: use them up


def test_perfect_is_never_beaten():
    tools = load_lives()
    assert len(tools) == 12
    for damage in (1, 3, 10):
        r = {k: cost_per_100_cycles(v) for k, v in compare(tools, damage).items()}
        assert r["perfect"] <= min(r.values())


def test_balance():
    h = Helper("x", saved_kwh=100, questions=36, ai_seconds=3600, ai_watts=1000)
    e = h.euro(price=0.2, wage=40, answer_seconds=10)
    assert e["AI kWh"] == 1 and e["energy saved EUR"] == 20 and e["people's time EUR"] == 4
    assert e["left over EUR"] == pytest.approx(15.8)
    assert h.longest_answer(price=0.2, wage=40) == pytest.approx(99 * 0.2 / 40 * 3600 / 36)


def test_machines_needed():
    assert machines_needed(876, 100) == pytest.approx(1)


def test_extra_watts():
    import pandas as pd
    from balance import extra_watts
    # five minutes of work with short rests in between, then five minutes of nothing
    log = pd.DataFrame({"time": [f"2026-12-29T09:{m:02d}:{s:02d}" for m in range(10) for s in (0, 20, 40)],
                        "watts": [100, 100, 40] * 5 + [10, 10, 10] * 5, "busy_percent": [90, 90, 0] * 5 + [0] * 15})
    assert extra_watts(log) == 70
    assert extra_watts(log[15:]) is None         # never seen at work
