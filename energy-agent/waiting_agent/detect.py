"""Step 2. Notice that a machine is waiting, minute by minute, without looking into the future."""
from dataclasses import dataclass

import numpy as np

from . import config as c


@dataclass(frozen=True)
class Wait:
    start: int   # first flat minute
    alert: int   # minute at which the detector is sure (FLAT_MINUTES reached)
    end: int     # first minute after the wait. The agent must never see this.


class WaitDetector:
    """Feed it one power value per minute. It answers 'alert', 'ended' or None."""

    def __init__(self, limit_kw, floor_kw):
        self.limit_kw = limit_kw    # above this the machine is working
        self.floor_kw = floor_kw    # at or below this it is already in low power
        self.reset()

    def reset(self):
        self.values, self.misses, self.alerted = [], 0, False

    def feed(self, kw, in_working_time):
        usable = in_working_time and self.floor_kw < kw < self.limit_kw
        if self.values:
            level = np.median(self.values[-60:])
            if usable and abs(kw - level) <= max(c.FLAT_BAND * level, 0.02):
                self.values += [level] * self.misses + [kw]
                self.misses = 0
                if len(self.values) >= c.FLAT_MINUTES and not self.alerted:
                    self.alerted = True
                    return "alert"
                return None
            self.misses += 1
            if in_working_time and self.misses <= c.BRIDGE_MINUTES:
                return None
            was_alerted = self.alerted
            self.reset()
            if usable:
                self.values = [kw]
            return "ended" if was_alerted else None
        if usable:
            self.values = [kw]
        return None


def find_waits(kw, in_working_time, limit_kw, floor_kw):
    """Run the detector over a whole array. Used to build the experiment, not by the agent."""
    detector, waits, alert, last_flat = WaitDetector(limit_kw, floor_kw), [], None, 0
    for i, value in enumerate(np.nan_to_num(kw)):
        answer = detector.feed(value, bool(in_working_time[i]))
        if answer == "alert":
            alert, start = i, i + 1 - len(detector.values)
        if answer == "ended":
            waits.append(Wait(start, alert, last_flat + 1))
            alert = None
        if alert is not None and detector.values and detector.misses == 0:
            last_flat = i
    if alert is not None:
        waits.append(Wait(start, alert, last_flat + 1))
    return waits
