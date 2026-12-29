import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
pytest.importorskip("sklearn")
import run_keeper as r
from tool_keeper import NEXT_LOOK, SOON, look, read
from waiting_agent.llm import ScriptedModel


def form(condition, more=""):
    return ("fill_form", {"condition": condition, "more_cuts": more})


@pytest.mark.parametrize("text, meaning", [
    ("yes", "good"), ("looks good", "good"), ("Sieht noch gut aus", "good"), ("no", "worn"), ("edge is chipped", "worn"),
    ("nein kaputt", "worn"), ("replace it", "worn"), ("not good", None), ("good but a bit worn", None), ("yes its broken", None),
    ("yes replace it", None), ("noch 5 Teile dann wechseln", None), ("ok for now", None), ("no wear", None), ("no problem", None),
    ("", None), ("yes until lunch", None)])
def test_the_script_reads_only_plain_answers(text, meaning):
    assert read(text) == meaning


def test_plain_answers_need_no_model():
    model = ScriptedModel()
    assert look("yes", model).condition == "good" and look("worn", model).condition == "worn" and not model.seen


def test_the_number_of_cuts_is_used_but_limited():
    assert look("ok for 5 more parts", ScriptedModel(form("good", "5"))).more == 5
    assert look("ok for 200 more", ScriptedModel(form("good", "200"))).more == NEXT_LOOK
    assert look("ok for now", ScriptedModel(form("good", ""))).more == SOON


def test_zero_means_no_number():
    """Qwen wrote good and 0 for answers without a number. That must not turn a good tool into a worn one."""
    kept = look("sharp like new, go on", ScriptedModel(form("good", "0")))
    assert (kept.condition, kept.more) == ("good", SOON)
    assert look("put a new one in", ScriptedModel(form("worn", "0"))).condition == "worn"


def test_wrong_forms_come_back_as_text_and_end_safely():
    model = ScriptedModel(form("maybe"), form("good", "some"), "I think it is fine")
    assert look("hm", model).condition == "unclear"
    assert "ERROR" in model.seen[1][-1]["content"]


def test_a_careful_worker_never_breaks_a_tool_that_is_looked_at_in_time():
    rng = np.random.default_rng(0)
    for life in range(30, 150):
        cuts, cost, broken, looks = r.use_tool(life, 15, None, None, rng, mistakes=0)
        assert not broken and life - cuts <= r.VISIBLE


def test_too_late_is_broken():
    assert r.use_tool(20, 25, None, None, np.random.default_rng(0))[2] == 1


def test_unclear_answers_end_with_a_new_tool():
    cuts, _, broken, looks = r.use_tool(100, 20, lambda s: r.Look("unclear", 5), r.load_sentences(), np.random.default_rng(0))
    assert (cuts, broken, looks) == (20, 0, 2)
