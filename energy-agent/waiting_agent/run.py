"""Run one system on one or more experiments.

  python -m waiting_agent.run --system keywords
  python -m waiting_agent.run --system agent --machines E110 --seeds 1 --max-waits 3 --show
  python -m waiting_agent.run --system all --split test
"""
import argparse
import json
import time

import pandas as pd

from . import config as c
from .baselines import POLICIES
from .factory import Factory
from .scenario import build_scenario
from .score import score, summary


def play(scenario, handle, max_waits=None, approver=None):
    """Play all waits of one scenario in order. Rules survive from wait to wait, nothing else does."""
    factory = Factory(scenario, approver)
    for i in range(len(scenario.waits[:max_waits])):
        factory.begin(i)
        handle(factory)
    return factory


def ask_me(text):
    """You are the approver: the program stops and waits for your answer."""
    return input(f"\n>>> {text} [y/n] ").strip().lower().startswith("y")


def get_system(name, approve=False):
    if name in POLICIES:
        return POLICIES[name]
    from .llm import get_model
    model = get_model()
    print("model:", model.model)
    if name == "agent":
        from .agent import run_agent
        return lambda f: run_agent(f, model)
    from .graph_agent import run_graph
    return lambda f: run_graph(f, model, ask_me if approve else None)


def show(factory):
    """Print the story of a run in plain words."""
    last = None
    for e in factory.log:
        if e["event"] == "call":      # every raw tool call is in results/*.jsonl, here it would be too much
            continue
        if e["wait"] != last:
            last = e["wait"]
            print(f"\n--- wait {last} ---")
        rest = {k: v for k, v in e.items() if k not in ("wait", "time", "event")}
        print(f"{e['time'][:16].replace('T', ' ')}  {e['event']:<10}", *(f"{v}" for v in rest.values()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--system", default="keywords", choices=[*POLICIES, "agent", "graph", "all"])
    p.add_argument("--machines", nargs="+", default=list(c.PRACTICE_MACHINES), choices=list(c.MACHINES))
    p.add_argument("--seeds", type=int, default=3, help="number of experiments per machine")
    p.add_argument("--split", default="dev", choices=["dev", "test", "final"])
    p.add_argument("--max-waits", type=int, help="stop early, useful for a first try with a model")
    p.add_argument("--approve", action="store_true", help="you confirm every power reduction by hand (agent, graph)")
    p.add_argument("--show", action="store_true", help="print every step")
    a = p.parse_args()
    c.RESULTS.mkdir(exist_ok=True)
    table = {}
    for name in (list(POLICIES) if a.system == "all" else [a.system]):
        handle, rows, began = get_system(name, a.approve), [], time.time()
        for machine in a.machines:
            for seed in range(a.seeds):
                factory = play(build_scenario(machine, seed, a.split), handle, a.max_waits,
                               ask_me if a.approve and name == "agent" else None)
                rows.append(score(factory))
                if a.show:
                    show(factory)
                with open(c.RESULTS / f"{name}_{a.split}_{machine}_{seed}.jsonl", "w", encoding="utf-8") as out:
                    out.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in factory.log)
        rows = pd.concat(rows)
        rows.to_csv(c.RESULTS / f"{name}_{a.split}.csv", index=False)
        table[name] = summary(rows)
        print(f"{name}: {time.time() - began:.0f} s", flush=True)
    print(pd.DataFrame(table).T.round(1).to_string())


if __name__ == "__main__":
    main()
