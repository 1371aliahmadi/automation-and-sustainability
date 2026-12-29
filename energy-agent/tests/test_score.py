import pytest

from conftest import at, make_factory
from waiting_agent.baselines import form, keywords, read_with_keywords, timer
from waiting_agent.factory import Factory
from waiting_agent.rules import Rule
from waiting_agent.scenario import RuleTruth
from waiting_agent.score import check_rule, score


def test_energy_is_counted_from_the_moment_of_lowering():
    f = make_factory()
    timer(f)
    row = score(f).iloc[0]
    assert row.saved_kwh == pytest.approx(75 * (1.1 - 0.44) / 60)   # 90 minutes minus 15 until the alert
    assert row.saved_kwh == pytest.approx(row.possible_kwh) and row.wrong_low == 0


def test_lowering_too_early_is_wrong_and_earns_nothing_for_that_time():
    f = make_factory("until", needed=45)
    timer(f)
    row = score(f).iloc[0]
    assert row.wrong_low == 1 and row.wrong_minutes == 30
    assert row.saved_kwh == pytest.approx(45 * (1.1 - 0.44) / 60)


def test_rule_verdicts():
    created = at("2024-10-07 10:20")
    today = RuleTruth("keep_ready", at("2024-10-07 20:00"))
    def verdict(end, truth, decision="keep_ready", window=None):
        return check_rule(Rule(decision, at(end), window, "q", created), truth)
    assert verdict("2024-10-07 20:00", today) == "right"
    assert verdict("2024-10-11 20:00", today) == "too broad"        # 'today' became 'this week'
    assert verdict("2024-10-07 12:00", today) == "too narrow"
    assert verdict("2024-10-07 20:00", None) == "too broad"         # the answer was about this wait only
    assert verdict("2024-10-07 20:00", today, "low_power_ok") == "wrong"
    lunch = RuleTruth("low_power_ok", at("2024-10-11 20:00"), "11:30-13:30")
    assert verdict("2024-10-11 20:00", lunch, "low_power_ok") == "too broad"
    assert verdict("2024-10-11 20:00", lunch, "low_power_ok", ("11:30", "13:30")) == "right"


def test_keyword_script_reads_simple_answers():
    now = at("2024-10-07 10:20")
    assert read_with_keywords("Bin am Rüsten, bitte anlassen.", now)[0] is True
    assert read_with_keywords("I'm on my break, turn it down.", now)[0] is False
    assert read_with_keywords("Keep it on until 11:45. After that you can turn it down.", now)[1] == at("2024-10-07 11:45")


@pytest.mark.parametrize("policy", [form, keywords])
def test_until_answer_waits_and_then_lowers(policy):
    f = make_factory("until", "Keep it on until 10:40. After that you can turn it down.", needed=40,
                     rule=RuleTruth("keep_ready", at("2024-10-07 10:40")))
    policy(f)
    row = score(f).iloc[0]
    assert row.wrong_low == 0 and row.saved_kwh > 0 and row.rules_right == 1


def test_real_data_gives_the_same_experiment_twice():
    from waiting_agent import config as c
    from waiting_agent.scenario import build_scenario
    if not (c.DATA / "E110_2024.csv.gz").exists():
        pytest.skip("data files are missing")
    a, b = build_scenario("E110", 1), build_scenario("E110", 1)
    assert a.waits == b.waits and len(a.waits) > 5
    for h in a.waits:
        assert h.wait.start < h.wait.alert < h.wait.end and h.wait.start <= h.needed_until <= h.wait.end
    assert isinstance(Factory(a), Factory)
