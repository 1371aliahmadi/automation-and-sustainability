"""Version 2: hours are mandatory, and the worker confirms every rule. Version 1 would fail these tests."""
import pandas as pd
import pytest

from conftest import at, make_factory
from waiting_agent import config as c
from waiting_agent.baselines import read_with_keywords
from waiting_agent.scenario import RuleTruth
from waiting_agent.tools import Tools

WORDS = "At noon you don't need to ask me this week."
LUNCH = RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30")


def rule(**change):
    return {"decision": "low_power_ok", "expires": "2024-10-11 20:00", "hours": "11:30-13:30", "quote": WORDS} | change


def lunch_tools(**more):
    f = make_factory("lunch_rule", WORDS, rule=LUNCH, **more)
    f.ask("Needed?")
    return f, Tools(f)


def test_a_rule_without_hours_fails():
    f, t = lunch_tools()
    no_hours = rule()
    del no_hours["hours"]
    assert t.call("save_rule", no_hours).startswith("ERROR")
    assert t.call("save_rule", rule(hours="")).startswith("ERROR")
    assert f.rulebook.rules == [] and f.outcome.confirmations == 0      # the worker was not even disturbed


def test_noon_cannot_become_all_day_any_more():
    """The most common mistake of version 1."""
    f, t = lunch_tools()
    answer = t.call("save_rule", rule(hours="all day"))
    assert answer.startswith("NOT SAVED") and "at ANY time of day" in answer
    assert f.rulebook.rules == []
    assert "saved" in t.call("save_rule", rule())                      # the corrected rule is accepted
    assert f.rulebook.covering(at("2024-10-09 12:00"), "low_power_ok")
    assert not f.rulebook.covering(at("2024-10-09 16:02"), "low_power_ok")


def test_the_wrong_direction_is_rejected():
    f = make_factory("until", "I need it until 11:00.", needed=60, rule=RuleTruth("keep_ready", at("2024-10-07 11:00")))
    f.ask("Needed?")
    wrong = {"decision": "low_power_ok", "expires": "2024-10-07 11:00", "hours": "all day", "quote": "until 11:00"}
    assert Tools(f).call("save_rule", wrong).startswith("NOT SAVED")
    assert "confirmed" in Tools(f).call("save_rule", wrong | {"decision": "keep_ready"})


def test_an_answer_about_this_moment_is_not_a_rule():
    f = make_factory("setup", "I'm changing the chuck right now.", needed=90)
    f.ask("Needed?")
    r = {"decision": "keep_ready", "expires": "2024-10-07 20:00", "hours": "all day", "quote": "right now"}
    assert Tools(f).call("save_rule", r).startswith("NOT SAVED")


def test_the_agent_may_not_annoy_the_worker_forever():
    f, t = lunch_tools()
    answers = [t.call("save_rule", rule(hours="all day")) for _ in range(4)]
    assert [a.split()[0] for a in answers] == ["NOT", "NOT", "REFUSED", "REFUSED"]
    assert f.outcome.confirmations == 2


def test_a_careless_worker_is_a_known_limit():
    """If nobody reads the question, the wrong rule is still saved. The confirmation helps, it is not a guarantee."""
    f, t = lunch_tools(careless=True)
    assert "confirmed" in t.call("save_rule", rule(hours="all day"))
    assert len(f.rulebook.rules) == 1


def test_expires_needs_a_full_date():
    f, t = lunch_tools()
    assert "must look like" in t.call("save_rule", rule(expires="Fri 11 Oct 20:00"))


def test_sentences_from_other_people(tmp_path, monkeypatch):
    from waiting_agent import config as c, phrases
    monkeypatch.setattr(c, "DATA", tmp_path)
    with pytest.raises(ValueError, match="missing"):
        phrases.people_phrases()
    lines = [f"{p};{i};{'Bis 11:30 bitte.' if i == 3 else 'Satz für ' + str(i)}" for p in "ABC" for i in range(1, 8)]
    (tmp_path / "sentences.csv").write_text("person;situation;sentence\n" + "\n".join(lines), encoding="utf-8-sig")
    found = phrases.people_phrases()
    assert found["until"] == ["Bis {t} bitte."] * 3 and len(found["break"]) == 3
    (tmp_path / "sentences.csv").write_text("person;situation;sentence\nA;3;Bis halb zwölf.", encoding="utf-8")
    with pytest.raises(ValueError, match="11:30"):
        phrases.people_phrases()
    lines[2] = "A;3;Keep it on, then turn it off."             # no time at all: a real answer, it stays
    (tmp_path / "sentences.csv").write_text("person;situation;sentence\n" + "\n".join(lines), encoding="utf-8-sig")
    assert phrases.people_phrases()["until"][0] == "Keep it on, then turn it off."


def test_the_question_is_always_the_same():
    """'yes' means the opposite if the agent is free to ask 'do you need the machine?'."""
    assert Tools.schemas()[2]["function"]["parameters"]["properties"] == {}
    assert "May I lower the power?" in c.QUESTION and "May I lower the power?" in Tools.ask_worker.__doc__


def test_the_keyword_script_understands_yes_and_no():
    now = pd.Timestamp("2024-10-08 10:00", tz="Europe/Berlin")
    assert read_with_keywords("Ja", now)[0] is False
    assert read_with_keywords("no", now)[0] is True
