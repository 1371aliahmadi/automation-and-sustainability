"""Step 8. Simple competitors without a language model. The agent is only worth its cost if it beats them."""
import re

import pandas as pd

from . import config as c
from .factory import Refused


def do_nothing(f):
    pass


def timer(f):
    """Lower the power at once and ask nobody. Saves the most energy and annoys the most people."""
    f.force_low("timer")


def _finish(f, needed, until, scope, window, quote):
    """Shared by 'keywords' and 'form': save the exception, wait if needed, then lower the power."""
    now = f.clock()
    if scope is not None and scope > now:
        f.save_rule(decision="keep_ready" if needed else "low_power_ok", expires=str(scope.tz_localize(None)),
                    window=window, quote=quote)
    if needed and until is None:
        return
    if until is not None and until > now:
        f.pass_time(int((until - now).total_seconds() // 60) + 1)
    if not f.waiting:
        return
    try:
        f.lower_power("worker does not need it")
    except Refused:
        pass


def _use_rules(f):
    """True if a saved rule already answers the question."""
    now = f.clock()
    keep = f.rulebook.covering(now, "keep_ready")
    if keep:
        f.pass_time(int((max(r.expires for r in keep) - now).total_seconds() // 60) + 1)
        return not f.waiting
    if f.rulebook.covering(now, "low_power_ok"):
        f.lower_power("rule")
        return True
    return False


def read_with_keywords(text, now):
    """Written by looking at the 'dev' phrases only, plus a plain yes or no. Returns needed, until, scope, window."""
    t = text.lower()
    day_end = now.normalize() + pd.Timedelta(hours=c.DAY_END)
    clock = re.search(r"\b(\d{1,2}):(\d{2})\b", t)
    if clock:
        until = now.normalize() + pd.Timedelta(hours=int(clock[1]), minutes=int(clock[2]))
        return True, until, until, None
    if re.search(r"\b(week|woche)\b", t) and re.search(r"lunch|mittag|noon", t):
        return False, None, day_end + pd.Timedelta(days=4 - now.day_of_week), "11:30-13:30"
    if re.search(r"\b(today|heute)\b", t):
        return True, None, day_end, None
    if re.match(r"\s*(yes|ja)\b", t):       # the question can be answered with yes or no
        return False, None, None, None
    if re.search(r"turn it down|runter|you can|kann|aus\b", t):
        return False, None, None, None
    return True, None, None, None       # not understood: keep it ready, the safe choice


def keywords(f):
    """Ask in free text, read the answer with a simple script."""
    if _use_rules(f) or not f.waiting:
        return
    answer = f.ask(c.QUESTION)
    if answer is None or not f.waiting:
        return
    _finish(f, *read_with_keywords(answer, f.clock()), quote=answer)


def form(f):
    """The worker fills in a form: needed? until when? for how long does this hold?

    A form cannot be misunderstood, so here it knows the truth. This makes it the toughest competitor.
    """
    if _use_rules(f) or not f.waiting:
        return
    answer = f.ask("[form]")
    if answer is None or not f.waiting:
        return
    h = f.current
    needed = h.needed_until > f.now
    until = f.clock(h.needed_until) if needed and h.needed_until < h.wait.end else None
    scope, window = (h.rule.until, h.rule.window) if h.rule else (None, None)
    if scope is not None and scope <= f.clock():
        scope = None
    _finish(f, needed, until, scope, window, answer)


POLICIES = {"nothing": do_nothing, "timer": timer, "keywords": keywords, "form": form}
