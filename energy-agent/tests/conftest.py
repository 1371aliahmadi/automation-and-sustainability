"""A tiny invented factory, so the tests need no data files and run in seconds."""
import numpy as np
import pandas as pd
import pytest

from waiting_agent import config as c
from waiting_agent.detect import Wait
from waiting_agent.factory import Factory
from waiting_agent.scenario import HiddenWait, RuleTruth, Scenario

BERLIN = "Europe/Berlin"


def at(text):
    return pd.Timestamp(text, tz=BERLIN)


def make_factory(kind="break", reply="Turn it down.", needed=0, delay=2, rule=None, approver=None, length=90, careless=False):
    """Three waits on Monday, Tuesday and Wednesday, each from 10:00. The alert comes after 15 minutes."""
    time = pd.date_range(at("2024-10-07 00:00"), periods=3 * 1440, freq="1min")
    kw, waits = np.full(len(time), 4.0), []
    for day in range(3):
        start = day * 1440 + 600
        kw[start:start + length] = 1.1
        waits.append(HiddenWait(Wait(start, start + 15, start + length), kind, start + needed, reply, delay, rule, careless))
    f = Factory(Scenario(c.MACHINES["E110"], 0, "dev", time, kw, waits), approver)
    f.begin(0)
    return f


@pytest.fixture
def factory():
    return make_factory()


@pytest.fixture
def all_day_factory():
    return make_factory("precision", "Keep it ready all day today.", needed=90,
                        rule=RuleTruth("keep_ready", at("2024-10-07 20:00")))
