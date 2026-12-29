"""Step 10. The same agent in LangGraph.

Same tools, same prompt, same safety check. LangGraph adds two things: the loop is drawn as a graph,
and interrupt() can freeze the whole run until a person says yes or no.
"""
import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import config as c
from .agent import SYSTEM, alert_text
from .llm import assistant_message
from .tools import Tools


class State(TypedDict):
    messages: Annotated[list, operator.add]   # new messages are added to the old ones
    steps: Annotated[int, operator.add]
    tokens: Annotated[int, operator.add]
    pending: list                             # tool calls that still have to run
    denied: bool


def build_graph(factory, model, with_approval=False):
    tools = Tools(factory)

    def think(state):
        answer = model.chat(state["messages"], Tools.schemas())
        factory.outcome.steps += 1
        new = [assistant_message(answer)]
        if not answer.calls:
            new.append({"role": "user", "content": "Please use a tool. If you are finished, call done."})
        return {"messages": new, "steps": 1, "tokens": answer.tokens, "pending": answer.calls, "denied": False}

    def approve(state):
        """Runs only before lower_power. The graph stops here until somebody answers."""
        call = state["pending"][0]
        reason = (call.args or {}).get("reason", "no reason given")
        yes = interrupt(f"Lower the power of the {factory.machine.name}? Reason: {reason}")
        return {"denied": not yes}

    def act(state):
        call, *rest = state["pending"]
        if state["denied"]:
            factory.outcome.refused += 1
            factory.note("refused", why="the person did not approve")
            result = "REFUSED: the person did not approve."
        else:
            result = tools.call(call.name, call.args)
        return {"messages": [{"role": "tool", "tool_call_id": call.id, "content": result}],
                "pending": rest, "denied": False}

    def next_step(state):
        if factory.outcome.finished:
            return END
        if state["pending"]:
            return "approve" if with_approval and state["pending"][0].name == "lower_power" else "act"
        return "think" if state["steps"] < c.MAX_STEPS else END

    graph = StateGraph(State)
    graph.add_node("think", think)
    graph.add_node("approve", approve)
    graph.add_node("act", act)
    graph.add_edge(START, "think")
    graph.add_conditional_edges("think", next_step, ["think", "approve", "act", END])
    graph.add_edge("approve", "act")
    graph.add_conditional_edges("act", next_step, ["think", "approve", "act", END])
    return graph.compile(checkpointer=InMemorySaver())


def run_graph(factory, model, approver=None):
    """Handle the current alert. approver: function(text) -> bool, for example a question on the screen."""
    app = build_graph(factory, model, with_approval=approver is not None)
    settings = {"configurable": {"thread_id": f"wait-{factory.outcome.index}"}, "recursion_limit": 100}
    todo = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": alert_text(factory)}],
            "steps": 0, "tokens": 0, "pending": [], "denied": False}
    while True:
        state = app.invoke(todo, settings)
        if "__interrupt__" not in state:
            break
        todo = Command(resume=approver(state["__interrupt__"][0].value))
    if not factory.outcome.finished:
        factory.outcome.reason = "stopped: too many steps"
        factory.note("stopped", steps=c.MAX_STEPS)
    return state["tokens"]
