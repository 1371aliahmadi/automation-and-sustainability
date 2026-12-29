import pandas as pd
import pytest

from conftest import at, make_factory
from waiting_agent.factory import Refused
from waiting_agent.tools import Tools


def test_no_low_power_without_an_answer(factory):
    with pytest.raises(Refused, match="no answer"):
        factory.lower_power("I think it is fine")
    assert factory.outcome.lowered_at is None and factory.outcome.refused == 1


def test_low_power_after_an_answer(factory):
    factory.ask("Needed?")
    factory.lower_power("worker said so")
    assert factory.outcome.lowered_at is not None and factory.kw == factory.machine.low_kw


def test_silence_is_not_permission():
    f = make_factory(delay=None)
    assert f.ask("Needed?") is None
    with pytest.raises(Refused):
        f.lower_power("nobody answered")


def test_an_answer_does_not_count_for_the_next_wait(factory):
    factory.ask("Needed?")
    factory.begin(1)
    with pytest.raises(Refused, match="no answer"):
        factory.lower_power("he said yes yesterday")


def test_keep_ready_rule_blocks_low_power(all_day_factory):
    f = all_day_factory
    f.ask("Needed?")
    f.save_rule(decision="keep_ready", expires="2024-10-07 20:00", window=None, quote="all day today")
    with pytest.raises(Refused, match="keep_ready"):
        f.lower_power("save energy")


def test_a_rule_ends_when_it_says(all_day_factory):
    f = all_day_factory
    f.ask("Needed?")
    f.save_rule(decision="keep_ready", expires="2024-10-07 20:00", window=None, quote="all day today")
    assert f.rulebook.covering(at("2024-10-07 19:59"), "keep_ready")
    assert not f.rulebook.covering(at("2024-10-08 10:15"), "keep_ready")


@pytest.mark.parametrize("change, message", [
    ({"expires": "forever"}, "expires"),
    ({"expires": ""}, "end"),
    ({"expires": "2025-01-01 20:00"}, "at most"),
    ({"expires": "2024-10-01 20:00"}, "past"),
    ({"quote": "switch everything off"}, "word for word"),
    ({"quote": ""}, "word for word"),
    ({"decision": "whatever"}, "decision"),
    ({"window": "lunch"}, "window"),
])
def test_bad_rules_are_rejected(all_day_factory, change, message):
    f = all_day_factory
    f.ask("Needed?")
    good = {"decision": "keep_ready", "expires": "2024-10-07 20:00", "window": None, "quote": "all day today"}
    with pytest.raises(ValueError, match=message):
        f.save_rule(**(good | change))
    assert f.rulebook.rules == []


def test_a_lunch_rule_only_holds_at_lunch():
    f = make_factory(reply="You can turn it down over lunch every day this week.")
    f.ask("Needed?")
    f.save_rule(decision="low_power_ok", expires="2024-10-11 20:00", window="11:30-13:30", quote="over lunch")
    assert f.rulebook.covering(at("2024-10-09 12:00"), "low_power_ok")
    assert not f.rulebook.covering(at("2024-10-09 10:15"), "low_power_ok")


def test_the_person_can_say_no():
    f = make_factory(approver=lambda text: False)
    f.ask("Needed?")
    with pytest.raises(Refused, match="did not approve"):
        f.lower_power("worker said so")


def test_tools_never_crash(factory):
    t = Tools(factory)
    assert t.call("explode", {}).startswith("ERROR")
    assert t.call("ask_worker", None).startswith("ERROR")
    assert t.call("ask_worker", {"text": "hi"}).startswith("ERROR")
    assert t.call("wait_minutes", {"minutes": "soon"}).startswith("ERROR")
    assert t.call("wait_minutes", {"minutes": -5}).startswith("ERROR")
    assert t.call("lower_power", {"reason": "x"}).startswith("REFUSED")
    assert factory.outcome.bad_calls == 5


def test_tools_do_not_give_away_the_truth(factory):
    """Nothing the agent can read may contain the hidden kind or the end of the wait."""
    t = Tools(factory)
    text = " ".join([t.machine_status(), t.list_rules(), t.ask_worker()])
    end = factory.clock(factory.current.wait.end)
    assert factory.current.kind not in text and f"{end:%H:%M}" not in text


def test_time_never_runs_past_the_end_of_the_wait(factory):
    Tools(factory).call("wait_minutes", {"minutes": 180})
    assert not factory.waiting and factory.now == factory.current.wait.end
    assert isinstance(factory.clock(), pd.Timestamp)
