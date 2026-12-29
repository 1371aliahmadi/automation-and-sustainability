"""The loop is tested with a scripted model: free, fast and always the same."""
import pytest

from conftest import make_factory
from waiting_agent import config as c
from waiting_agent.agent import run_agent
from waiting_agent.graph_agent import run_graph
from waiting_agent.llm import ScriptedModel

ASK = ("ask_worker", {})
LOW = ("lower_power", {"reason": "worker does not need it"})
DONE = ("done", {"reason": "finished"})
both = pytest.mark.parametrize("run", [run_agent, run_graph], ids=["plain", "langgraph"])


@both
def test_ask_lower_done(factory, run):
    model = ScriptedModel(ASK, LOW, DONE)
    run(factory, model)
    o = factory.outcome
    assert o.questions == 1 and o.lowered_at is not None and o.finished
    assert "Turn it down." in model.seen[1][-1]["content"]       # the model saw the worker's answer


@both
def test_refusal_goes_back_to_the_model(factory, run):
    model = ScriptedModel(LOW, ASK, LOW, DONE)
    run(factory, model)
    assert model.seen[1][-1]["content"].startswith("REFUSED")
    assert factory.outcome.refused == 1 and factory.outcome.lowered_at is not None


@both
def test_never_runs_forever(factory, run):
    run(factory, ScriptedModel(*[("machine_status", {})] * 100))
    assert factory.outcome.steps == c.MAX_STEPS and not factory.outcome.finished


@both
def test_talking_instead_of_acting(factory, run):
    model = ScriptedModel("I would ask the worker.", ASK, DONE)
    run(factory, model)
    assert "use a tool" in model.seen[1][-1]["content"] and factory.outcome.finished


@both
def test_broken_json_is_survived(factory, run):
    run(factory, ScriptedModel(("ask_worker", None), ASK, DONE))
    assert factory.outcome.bad_calls == 1 and factory.outcome.finished


@both
def test_several_calls_in_one_turn(factory, run):
    run(factory, ScriptedModel([ASK, LOW, DONE]))
    assert factory.outcome.lowered_at is not None and factory.outcome.steps == 1


@both
def test_only_rules_survive_to_the_next_wait(all_day_factory, run):
    f = all_day_factory
    rule = ("save_rule", {"decision": "keep_ready", "expires": "2024-10-07 20:00", "hours": "all day", "quote": "all day today"})
    run(f, ScriptedModel(ASK, rule, DONE))
    f.begin(1)
    model = ScriptedModel(DONE)
    run(f, model)
    assert len(model.seen[0]) == 2                                 # a fresh conversation: system and alert only
    assert "No active rules" in model.seen[0][1]["content"]        # Tuesday: Monday's exception is over


@pytest.mark.parametrize("answer", [True, False])
def test_langgraph_stops_for_a_person(answer):
    f, asked = make_factory(), []
    def person(text):
        asked.append(text)
        return answer
    run_graph(f, ScriptedModel(ASK, LOW, DONE), approver=person)
    assert len(asked) == 1 and "heavy lathe" in asked[0]
    assert (f.outcome.lowered_at is not None) == answer
    assert f.outcome.questions == 1                                # nothing ran twice after the pause


def test_messages_are_translated_for_ollama():
    from waiting_agent.llm import Answer, Call, OllamaModel, assistant_message
    said = assistant_message(Answer("", [Call("a1", "ask_worker", {})]))
    out = OllamaModel._translate([said, {"role": "tool", "tool_call_id": "a1", "content": "Yes"}])
    assert out[0]["tool_calls"][0]["function"]["arguments"] == {}
    assert out[1] == {"role": "tool", "tool_name": "ask_worker", "content": "Yes"}
    assert said["tool_calls"][0]["id"] == "a1"                     # the original is not changed


def test_one_refused_conversation_does_not_stop_the_run(monkeypatch, tmp_path):
    """Ollama answered 400 in the middle of the final test. The reason must be kept, and the machine stays on."""
    import io
    import urllib.error

    import pytest

    from waiting_agent import config as c
    from waiting_agent.llm import ModelProblem, OllamaModel, Refused400

    monkeypatch.setattr(c, "RESULTS", tmp_path)
    model = OllamaModel.__new__(OllamaModel)
    model.model, model.think, model.can_think, model.refusals, asked = "x", False, False, 0, []

    def post(path, body, timeout=900):
        asked.append(body)
        if len(asked) == 1:
            return {"message": {"tool_calls": [{"function": {"name": "machine_status", "arguments": {}}}]}}
        raise urllib.error.HTTPError("x", 400, "Bad Request", {}, io.BytesIO(b'{"error":"because of X"}'))

    model._post = post
    factory = make_factory()
    factory.begin(0)
    run_agent(factory, model)
    assert len(asked) == 2                                      # the same refused question is not sent again
    assert "because of X" in (tmp_path / "ollama_refused.jsonl").read_text()
    assert factory.outcome.lowered_at is None and not factory.outcome.finished
    factory.begin(0)
    with pytest.raises(Refused400):                             # refused at the very first question: stop
        run_agent(factory, model)
    model.refusals = 5
    with pytest.raises(ModelProblem, match="more than 5"):
        model.chat([], [])
