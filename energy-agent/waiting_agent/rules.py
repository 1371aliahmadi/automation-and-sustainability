"""Step 5. Exceptions that the agent remembers. Every one of them must end."""
import re
from dataclasses import dataclass

import pandas as pd

from . import config as c


@dataclass(frozen=True)
class Rule:
    decision: str                # 'keep_ready' or 'low_power_ok'
    expires: pd.Timestamp
    window: tuple[str, str] | None
    quote: str                   # the worker's own words
    created: pd.Timestamp

    def covers(self, now):
        if not self.created <= now < self.expires:
            return False
        return self.window is None or self.window[0] <= now.strftime("%H:%M") < self.window[1]

    def text(self):
        when = f"daily {self.window[0]}-{self.window[1]}, " if self.window else ""
        return f"{self.decision} ({when}until {self.expires:%a %d %b %H:%M}), because: \"{self.quote}\""

    def promise(self):
        """What this rule will do, in plain words. The worker reads this BEFORE the rule is saved."""
        hours = f"every day between {self.window[0]} and {self.window[1]}" if self.window else "at ANY time of day"
        action = ("I may lower the power WITHOUT asking you" if self.decision == "low_power_ok"
                  else "I will keep the machine READY and not ask you")
        return f"From now until {self.expires:%A %d %B, %H:%M}, {hours}, {action}. Correct?"


class RuleBook:
    def __init__(self):
        self.rules = []

    def add(self, **fields):
        rule = self.check(**fields)
        self.rules.append(rule)
        return rule

    def check(self, decision, expires, window, quote, now, heard):
        """Check everything in code. The model proposes a rule, this function decides if it is acceptable."""
        if decision not in ("keep_ready", "low_power_ok"):
            raise ValueError("decision must be 'keep_ready' or 'low_power_ok'")
        if expires and not re.match(r"\d{4}-\d{2}-\d{2}", str(expires)):
            raise ValueError("expires must look like 2024-10-07 20:00")
        try:
            end = pd.Timestamp(expires)
        except (ValueError, TypeError):
            raise ValueError("expires must look like 2024-10-07 20:00") from None
        if end is pd.NaT:
            raise ValueError("every rule needs an end: expires must look like 2024-10-07 20:00")
        end = end.tz_localize("Europe/Berlin") if end.tzinfo is None else end.tz_convert("Europe/Berlin")
        if end <= now:
            raise ValueError("expires is in the past")
        if end > now + pd.Timedelta(days=c.MAX_RULE_DAYS):
            raise ValueError(f"a rule may last at most {c.MAX_RULE_DAYS} days")
        hours = None
        if window:
            try:
                a, b = (pd.Timestamp(f"2024-01-01 {x.strip()}").strftime("%H:%M") for x in str(window).split("-"))
            except ValueError:
                raise ValueError("window must look like 11:30-13:30") from None
            if a >= b:
                raise ValueError("window must start before it ends")
            hours = (a, b)
        if not quote or not any(quote.strip().lower() in h.lower() for h in heard):
            raise ValueError("quote must be copied word for word from the worker's answer in this wait")
        return Rule(decision, end, hours, quote.strip(), now)

    def active(self, now):
        """Rules that have not ended yet, including those whose daily window is not open right now."""
        return [r for r in self.rules if r.created <= now < r.expires]

    def covering(self, now, decision):
        return [r for r in self.rules if r.decision == decision and r.covers(now)]
