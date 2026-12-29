"""Step 1. Load the real power data."""
from functools import lru_cache

import numpy as np
import pandas as pd

from . import config as c


@lru_cache(maxsize=None)
def holidays():
    return set(pd.to_datetime(pd.read_csv(c.DATA / "holidays_2024.csv").date).dt.date)


@lru_cache(maxsize=None)
def load_power(machine_id):
    """Power in kW, one value per minute, in local time. The file stores UTC."""
    d = pd.read_csv(c.DATA / f"{machine_id}_2024.csv.gz")
    time = pd.to_datetime(d.time, utc=True).dt.tz_convert("Europe/Berlin")
    return pd.Series(d.kw.to_numpy(), index=pd.DatetimeIndex(time), name=machine_id)


def working_time(index):
    """True on working days between 06:00 and 20:00."""
    free = np.isin(index.date, list(holidays())) | (index.day_of_week >= 5)
    return ~free & (index.hour >= c.DAY_START) & (index.hour < c.DAY_END)


@lru_cache(maxsize=None)
def waiting_limit(machine_id):
    """A machine can only be waiting below half of its high working power.

    Computed on January to June only. The experiments use July to December,
    so nothing from the test period leaks into this number.
    """
    s = load_power(machine_id)
    s = s[(s.index.month <= 6) & (s > c.ON_KW)]
    return 0.5 * float(s.quantile(0.95))
