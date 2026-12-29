"""Step 9. Compare what happened with the hidden truth."""
import pandas as pd


def possible_kwh(scenario, h):
    """The most that a perfect, instantly informed helper could save in this wait."""
    first = max(h.wait.alert, h.needed_until)
    return float((scenario.kw[first:h.wait.end] - scenario.machine.low_kw).clip(min=0).sum()) / 60


def check_rule(rule, truth):
    """Did the agent remember the exception exactly as far as the worker meant it?"""
    if truth is None:
        return "too broad"
    if rule.decision != truth.decision:
        return "wrong"
    slack = pd.Timedelta(minutes=30)
    if rule.expires > truth.until + slack or (truth.window and not rule.window):
        return "too broad"
    if truth.window and (rule.window[0] < "10:30" or rule.window[1] > "14:30"):
        return "too broad"
    if rule.expires < truth.until - slack or (rule.window and not truth.window):
        return "too narrow"
    return "right"


def score(factory):
    """One row per wait."""
    s, rows = factory.scenario, []
    for o in factory.outcomes:
        h = s.waits[o.index]
        saved = wrong = 0.0
        if o.lowered_at is not None:
            first_ok = max(o.lowered_at, h.needed_until)
            saved = float((s.kw[first_ok:h.wait.end] - s.machine.low_kw).clip(min=0).sum()) / 60
            wrong = max(0, min(h.needed_until, h.wait.end) - o.lowered_at)
        verdicts = [check_rule(r, h.rule) for r in o.rules]
        rows.append({
            "machine": s.machine.id, "seed": s.seed, "split": s.split, "wait": o.index,
            "time": s.time[h.wait.alert].isoformat(), "kind": h.kind, "answered": h.delay is not None,
            "possible_kwh": possible_kwh(s, h), "saved_kwh": saved,
            "wrong_low": int(wrong > 0), "wrong_minutes": wrong,
            "questions": o.questions, "confirmations": o.confirmations, "refused": o.refused, "bad_calls": o.bad_calls, "steps": o.steps,
            "rules": len(verdicts), "rules_right": verdicts.count("right"),
            "rules_too_broad": verdicts.count("too broad") + verdicts.count("wrong"),
            "rules_too_narrow": verdicts.count("too narrow"), "reason": o.reason,
        })
    return pd.DataFrame(rows)


def summary(rows):
    """One line per system."""
    return pd.Series({
        "waits": len(rows),
        "saved_%": 100 * rows.saved_kwh.sum() / rows.possible_kwh.sum(),
        "saved_kwh": rows.saved_kwh.sum(),
        "wrong_low": rows.wrong_low.sum(),
        "questions": rows.questions.sum(),
        "confirmations": rows.confirmations.sum(),
        "rules": rows.rules.sum(),
        "rules_too_broad": rows.rules_too_broad.sum(),
        "refused": rows.refused.sum(),
        "bad_calls": rows.bad_calls.sum(),
    })
