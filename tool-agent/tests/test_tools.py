import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
pytest.importorskip("sklearn")
import tool_workflow as w
from tool_data import load_cuts


@pytest.fixture
def file(tmp_path):
    """Made-up tools whose signal grows as they wear. Only for testing the code."""
    rng, rows = np.random.default_rng(0), []
    for tool, life in {1: 40, 2: 55, 3: 48, 4: 60, 5: 14}.items():
        for left in range(life, -1, -1):
            worn = 1 - left / life
            rows.append({"ToolIndex": tool, "MillingToolType": 1, "ADOC [mm]": 5, "RDOC [mm]": 8.0,
                         "ToolHolderLength [mm]": 160 if tool == 5 else 80, "HardnessMean [HRC]": 38 + rng.random(),
                         "std_I1": 1 + worn ** 2 + rng.normal(0, .01), "mean_V1": rng.normal(),
                         "CycleToFailure": left, "CycleToFailureNormalized": left / life})
    path = tmp_path / "x.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_reading_leaks_nothing(file):
    cuts = load_cuts(file)
    assert set(cuts.tool) == {1, 2, 3, 4}                                   # the long tool holder is left out
    assert [c for c in cuts if c.startswith("s_")] == ["s_std_I1", "s_mean_V1"]     # nothing about the remaining life
    first = cuts[cuts.tool == 1].iloc[0]
    assert first.age == 0 and first.left == 40


def test_the_published_file_is_untidy(file, tmp_path):
    """Two header lines, a misspelled column, 0,5 next to 0.5, missing cuts and one cut twice."""
    d = pd.read_csv(file).rename(columns={"ToolIndex": "TollIndex"})
    d["RDOC [mm]"] = "4,5"
    d = d[~((d.TollIndex == 1) & d.CycleToFailure.isin([30, 29]))]
    d = pd.concat([d, d.iloc[[3]]])
    untidy = tmp_path / "untidy.csv"
    untidy.write_text(";".join(f"Column{i + 1}" for i in range(d.shape[1])) + "\n" + d.to_csv(sep=";", index=False), encoding="utf-8")
    t = load_cuts(untidy).query("tool == 1")
    assert t.age.tolist() == list(range(41)) and t.left.tolist() == list(range(40, -1, -1))
    assert t.rdoc_mm.iloc[0] == 4.5
    assert t.s_std_I1.iloc[10] == t.s_std_I1.iloc[9]           # the missing cut shows the last known value


def test_forecast_does_not_see_the_current_cut(file):
    g = load_cuts(file).query("tool == 1")
    changed = g.copy()
    changed.loc[changed.index[10:], "s_std_I1"] = 999
    a, b = w.describe(g), w.describe(changed)
    assert a.loc[:10].equals(b.loc[:10]) and not a.loc[11:].equals(b.loc[11:])


def test_rule():
    assert w.change_after([30, 20, 9, 5], 10) == w.FIRST_DECISION + 2
    assert w.change_after([30, 20], 10) is None


def test_workflow_beats_breaking(file):
    out, lives = w.forecasts(load_cuts(file))
    plays = w.workflow(out, lives, damage=5)
    assert sum(p[2] for p in plays.values()) <= 1
