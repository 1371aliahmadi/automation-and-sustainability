"""Version 3: the script reads yes and no, Qwen reads only the rest."""
import pytest

from conftest import at, make_factory
from waiting_agent.llm import Answer, Call, ScriptedModel
from waiting_agent.reader import read
from waiting_agent.scenario import RuleTruth
from waiting_agent.team import run_team, understand


def form(may="yes", after="", until="", holds="now", hours="all day"):
    return ("fill_form", {"allowed": may, "lower_after": after, "only_until": until, "holds": holds, "hours": hours})


@pytest.mark.parametrize("text, direction, plain", [
    ("yes", "yes", True), ("ja  pause", "yes", True), ("Okay!", "yes", True), ("nicht jetzt", "no", True), ("no im working", "no", True),
    ("not today", "no", False), ("yes but only until 2", "yes", False), ("after 11:30", None, False),
    ("yes, I still need it", None, False), ("yes dont need", "yes", True), ("no problem, turn it down", None, False),
    ("no, nobody needs it", None, False), ("lunch", None, False), ("", None, False),
    ("yes later", None, False), ("ok wait", None, False), ("ja sobald ich fertig bin", None, False), ("ja, aber noch nicht", None, False),
    ("yes in 5 min", None, False), ("yes the purple elephant", "yes", False), ("nicht mehr nötig, mach aus", None, False),
    ("Not at the machine, do it.", None, False), ("ja, kein Problem", "yes", False), ("yes of course", "yes", True),
    ("yes not now", None, False), ("ja bitte nicht", None, False), ("yes please dont", None, False), ("yes give me a minute", None, False),
    ("ja ich brauche sie nicht", "yes", True),
    ("yes should be ready.", "no", False), ("ja, muss bereit bleiben", "no", False), ("yes it must stay on", "no", False),
    ("yes, no need to stay ready", None, False)])
def test_the_script_reads_the_direction(text, direction, plain):
    assert read(text) == (direction, plain)


@pytest.mark.parametrize("way", ["form", "agent"])
def test_plain_answers_need_no_model(way):
    f, model = make_factory(reply="ja pause"), ScriptedModel()
    assert run_team(f, model, way) == 0 and f.outcome.lowered_at is not None and not model.seen
    f = make_factory("setup", "nicht jetzt", needed=90)
    run_team(f, model, way)
    assert f.outcome.lowered_at is None and not model.seen and f.outcome.finished


def test_not_today_can_no_longer_be_turned_around():
    """The mistake behind all wrong power reductions of version 2. The model says yes, the script says no."""
    f = make_factory("precision", "not today", needed=90, rule=RuleTruth("keep_ready", at("2024-10-07 20:00")))
    run_team(f, ScriptedModel(form(may="yes", holds="today")), "form")
    assert f.outcome.lowered_at is None
    assert f.rulebook.rules[0].decision == "keep_ready" and f.outcome.confirmations == 0


def test_lunch_this_week():
    truth = RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30")
    f = make_factory("lunch_rule", "this week at lunchtime yes and dont ask again", rule=truth)
    run_team(f, ScriptedModel(form(holds="this week", hours="lunch")), "form")
    rule = f.rulebook.rules[0]
    assert rule.window == ("11:30", "13:30") and rule.expires == at("2024-10-11 20:00") and f.outcome.confirmations == 1
    assert f.outcome.lowered_at is None                     # it is 10:17, the worker said yes only for lunchtime


def test_a_wrong_rule_is_corrected_after_the_worker_says_no():
    truth = RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30")
    f = make_factory("lunch_rule", "this week at lunchtime yes", rule=truth)
    run_team(f, ScriptedModel(form(holds="this week"), form(holds="this week", hours="lunch")), "form")
    assert f.outcome.confirmations == 2 and f.rulebook.rules[0].window == ("11:30", "13:30")


def test_after_a_time():
    f = make_factory("until", "after 10:45", needed=45, rule=RuleTruth("keep_ready", at("2024-10-07 10:45")))
    run_team(f, ScriptedModel(form(may="no", after="10:45")), "form")
    assert f.clock().strftime("%H:%M") == "10:46" and f.outcome.lowered_at is not None


def test_a_yes_with_an_end_is_a_no():
    """Nobody would switch the machine on again at 14:00."""
    needed, *_ = understand(form(until="14:00")[1], "yes", at("2024-10-07 10:20"))
    assert needed


def test_broken_forms_keep_the_machine_ready():
    f = make_factory(reply="hm, mal sehen")
    run_team(f, ScriptedModel(form(may="maybe"), form(after="soon"), "I think yes"), "form")
    assert f.outcome.lowered_at is None and f.outcome.bad_calls == 3 and not f.outcome.finished


def test_the_agent_cannot_save_the_opposite():
    f = make_factory("lunch_rule", "yes this week at lunch", rule=RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30"))
    wrong = ("save_rule", {"decision": "keep_ready", "expires": "2024-10-11 20:00", "hours": "11:30-13:30", "quote": "this week at lunch"})
    right = ("save_rule", {**wrong[1], "decision": "low_power_ok"})
    model = ScriptedModel(wrong, right, ("lower_power", {"reason": "yes"}), ("done", {"reason": "ok"}))
    run_team(f, model, "agent")
    assert "must be low_power_ok" in model.seen[1][-1]["content"]
    assert f.outcome.confirmations == 1 and f.rulebook.rules[0].decision == "low_power_ok" and f.outcome.lowered_at is not None


def test_a_no_always_wins():
    assert understand(form(may="no")[1], "yes", at("2024-10-07 10:20"))[0]         # the model says no
    assert understand(form(may="yes")[1], "no", at("2024-10-07 10:20"))[0]         # the script says no
    f = make_factory("precision", "not today", needed=90, rule=RuleTruth("keep_ready", at("2024-10-07 20:00")))
    run_team(f, ScriptedModel(("lower_power", {"reason": "not needed today"}), ("done", {"reason": "ok"})), "agent")
    assert f.outcome.lowered_at is None


def test_a_saved_rule_needs_neither_worker_nor_model():
    f = make_factory("lunch_rule", "yes today", rule=RuleTruth("low_power_ok", at("2024-10-07 20:00")))
    f.heard = ["yes"]
    f.save_rule(decision="low_power_ok", expires="2024-10-07 20:00", window=None, quote="yes")
    run_team(f, ScriptedModel(), "form")
    assert f.outcome.questions == 0 and f.outcome.lowered_at is not None


def test_a_week_of_no_from_the_model_alone_must_be_confirmed():
    """In the first run Qwen wrote no for "this week at lunchtime yes", and it was saved for the whole week."""
    truth = RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30")
    f = make_factory("lunch_rule", "this week at lunchtime yes", rule=truth)
    model = ScriptedModel(form(may="no", holds="this week", hours="lunch"), form(holds="this week", hours="lunch"))
    run_team(f, model, "form")
    assert "said NO" in model.seen[1][-1]["content"]
    assert f.rulebook.rules[0].decision == "low_power_ok"


def test_the_model_is_not_told_that_the_script_failed():
    f, model = make_factory(reply="lunch"), ScriptedModel(form(may="unclear"))
    run_team(f, model, "form")
    assert "It means" not in model.seen[0][1]["content"] and f.outcome.lowered_at is None and not f.rulebook.rules


def test_yes_at_lunch_is_not_a_yes_at_nine():
    args = form(holds="this week", hours="lunch")[1]
    assert understand(args, None, at("2024-10-07 09:00"))[0] and not understand(args, None, at("2024-10-07 12:00"))[0]
    assert understand(form(hours="lunch")[1], None, at("2024-10-07 09:00"))[0]


def test_yes_should_be_ready_never_lowers_the_power():
    """A real answer. The person meant: the machine must stay ready."""
    f = make_factory("precision", "yes should be ready.", needed=90, rule=RuleTruth("keep_ready", at("2024-10-07 20:00")))
    run_team(f, ScriptedModel(form(may="yes")), "form")
    assert f.outcome.lowered_at is None
