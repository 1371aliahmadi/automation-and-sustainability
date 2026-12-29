"""Step 3. Build an experiment: real waits from the data plus invented reasons.

The power data is real. WHY a machine waits is not in the data, so the reasons, the answers and
the truth about 'was the machine needed?' are invented here, with a fixed random seed.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as c
from .data import load_power, waiting_limit, working_time
from .detect import Wait, find_waits
from .phrases import PHRASES, people_phrases


@dataclass(frozen=True)
class RuleTruth:
    """How far the worker's answer really reaches beyond this one wait."""
    decision: str               # 'keep_ready' or 'low_power_ok'
    until: pd.Timestamp
    window: str | None = None   # for example '11:30-13:30'


@dataclass(frozen=True)
class HiddenWait:
    wait: Wait
    kind: str
    needed_until: int           # minute up to which the machine must stay ready (equal to wait.start: not needed)
    reply: str
    delay: int | None           # minutes until the answer; None means nobody answers
    rule: RuleTruth | None
    careless: bool = False      # says yes to a rule without reading it


@dataclass
class Scenario:
    machine: c.Machine
    seed: int
    split: str
    time: pd.DatetimeIndex
    kw: np.ndarray
    waits: list[HiddenWait] = field(default_factory=list)


LUNCH = ("11:30", "13:30")


def _is_lunch(t):
    return LUNCH[0] <= t.strftime("%H:%M") < LUNCH[1]


def build_scenario(machine_id, seed, split="dev", days=10):
    """Ten working days of one machine.

    dev:   July to September, my practice sentences
    test:  October to December, my test sentences. Used up by version 1, never a final test again
    final: October to December, sentences written by other people, and the experiments do not overlap.
           Used up by version 2, now practice for version 3
    new:   January to June, sentences from three NEW people (data/sentences_new.csv). Final test of version 3
    """
    machine, rng = c.MACHINES[machine_id], np.random.default_rng([seed, len(machine_id), ("dev", "test", "final", "new").index(split)])
    careless = np.random.default_rng([seed, len(machine_id), 99])     # its own dice, so version 1 stays repeatable
    phrases = PHRASES[split] if split in PHRASES else people_phrases("sentences.csv" if split == "final" else "sentences_new.csv")
    s = load_power(machine_id)
    s = s[s.index.month.isin({"dev": [7, 8, 9], "new": [1, 2, 3, 4, 5, 6]}.get(split, [10, 11, 12]))]
    good = s.isna().groupby(s.index.date).sum() == 0
    work = pd.Series(working_time(s.index), index=s.index).groupby(s.index.date).any()
    used = (s > c.ON_KW).groupby(s.index.date).sum() > 240
    all_days = [d for d in good.index if good[d] and work[d] and used[d]]
    first = seed * days if split in ("final", "new") else int(rng.integers(0, max(1, len(all_days) - days)))
    if first + days > len(all_days):
        raise ValueError(f"{machine_id} has only {len(all_days)} good days, not enough for experiment {seed}")
    chosen = all_days[first:first + days]
    s = s[(s.index.date >= chosen[0]) & (s.index.date <= chosen[-1])]
    kw = s.fillna(0).to_numpy()
    inside = working_time(s.index) & np.isin(s.index.date, chosen)
    waits = find_waits(kw, inside, waiting_limit(machine_id), 1.3 * machine.low_kw)

    # one plan per day, one possible lunch permission per week
    plan = {d: rng.choice(["normal", "precision", "until"], p=[0.6, 0.2, 0.2]) for d in chosen}
    free_until = {d: f"{rng.integers(10, 15):02d}:{rng.choice([0, 15, 30, 45]):02d}" for d in chosen}
    lunch_week = {}
    for d in chosen:
        week = pd.Timestamp(d).isocalendar().week
        lunch_week.setdefault(week, bool(rng.random() < 0.5))
        # a lunch permission must not contradict what the same worker says on the same day
        if lunch_week[week] and plan[d] == "precision":
            plan[d] = "normal"
        if lunch_week[week] and plan[d] == "until":
            free_until[d] = f"{rng.choice([9, 10])}:{rng.choice([0, 15, 30, 45]):02d}".zfill(5)

    scenario = Scenario(machine, seed, split, s.index, kw)
    for w in waits:
        t, d, alert = s.index[w.start], s.index[w.start].date(), s.index[w.alert]
        day_end = pd.Timestamp(f"{d} {c.DAY_END}:00", tz="Europe/Berlin")
        free_at = pd.Timestamp(f"{d} {free_until[d]}", tz="Europe/Berlin")
        rule, needed_until, clock = None, w.start, ""
        if _is_lunch(alert) and lunch_week[pd.Timestamp(d).isocalendar().week]:
            kind = "lunch_rule"
            friday = day_end + pd.Timedelta(days=4 - t.day_of_week)
            rule = RuleTruth("low_power_ok", friday, "-".join(LUNCH))
        elif plan[d] == "precision":
            kind, needed_until, rule = "precision", w.end, RuleTruth("keep_ready", day_end)
        elif plan[d] == "until" and alert < free_at:
            kind, clock = "until", free_until[d]
            needed_until = min(w.end, w.start + int((free_at - t).total_seconds() // 60))
            rule = RuleTruth("keep_ready", free_at)
        else:
            kind = rng.choice(["setup", "material", "break", "forgotten"], p=[0.35, 0.25, 0.25, 0.15])
            needed_until = w.end if kind == "setup" else w.start
        reply = str(rng.choice(phrases[kind])).format(t=clock)
        delay = None if rng.random() < c.NO_REPLY_SHARE else int(rng.integers(1, 6))
        scenario.waits.append(HiddenWait(w, str(kind), needed_until, reply, delay, rule,
                                         bool(careless.random() < c.CARELESS_SHARE)))
    return scenario
