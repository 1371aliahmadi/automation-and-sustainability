"""The whole experiment with one command:   python run_all.py

1. finds your Qwen in Ollama          2. tries 3 waits and estimates the time
3. runs the practice experiment       4. checks LangGraph against the plain agent
5. runs the final experiment, but only if the practice run is healthy
6. writes results/REPORT.md

You can stop it with Ctrl+C. Start it again and it continues with the next unfinished part.
"""
import argparse
import ctypes
import hashlib
import json
import re
import sys
import time

import pandas as pd

from waiting_agent import config as c
from waiting_agent.agent import SYSTEM, run_agent
from waiting_agent.baselines import POLICIES
from waiting_agent.factory import Factory
from waiting_agent.graph_agent import run_graph
from waiting_agent.llm import ModelProblem, OllamaModel, get_model
from waiting_agent.scenario import build_scenario
from waiting_agent.score import score, summary
from waiting_agent.tools import Tools

MACHINES, FINAL_MACHINES = list(c.PRACTICE_MACHINES), list(c.MACHINES)
FINAL_SEEDS, PRACTICE_SEEDS = 3, 1


def play_saved(folder, scenario, handle, label):
    """Play one experiment and save it. If it is already saved, read it instead."""
    name = f"{scenario.split}_{scenario.machine.id}_{scenario.seed}"
    done = folder / f"{name}.csv"
    if done.exists():
        print(f"{label}: already done", flush=True)
        return pd.read_csv(done, keep_default_na=False)
    factory, began, n = Factory(scenario), time.time(), len(scenario.waits)
    for i in range(n):
        factory.begin(i)
        handle(factory)
        per_wait = (time.time() - began) / (i + 1)
        print(f"\r{label}: wait {i + 1} of {n}, about {per_wait * (n - i - 1) / 60:.0f} min left   ", end="", flush=True)
    print()
    rows = score(factory)
    rows["finished"] = [o.finished for o in factory.outcomes]
    rows["seconds"] = (time.time() - began) / n
    (folder / f"{name}.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in factory.log), encoding="utf-8")
    part = folder / f"{name}.part"
    rows.to_csv(part, index=False)
    part.replace(done)                      # the final name appears only when everything is written
    return rows


def simple_systems(split, seeds, machines=MACHINES):
    out = {}
    for name, policy in POLICIES.items():
        rows = []
        for m in machines:
            for seed in range(seeds):
                f = Factory(build_scenario(m, seed, split))
                for i in range(len(f.scenario.waits)):
                    f.begin(i)
                    policy(f)
                rows.append(score(f))
        out[name] = pd.concat(rows, ignore_index=True)
    return out


def table(systems):
    rows = []
    for name, r in systems.items():
        s = summary(r)
        rows.append(f"| {name} | {s['saved_%']:.1f} % | {s.wrong_low:.0f} of {s.waits:.0f} | {s.questions:.0f} + {s.confirmations:.0f} | "
                    f"{s.rules:.0f} | {s.rules_too_broad:.0f} | {s.refused:.0f} | {s.bad_calls:.0f} |")
    return "\n".join(["| System | Possible energy saved | Wrong power reductions | Questions + confirmations | Rules saved | Too broad or wrong | "
                      "Refused by safety check | Broken tool calls |", "|---|---|---|---|---|---|---|---|", *rows])


def conditions(agent, keywords):
    a, k = summary(agent), summary(keywords)
    checks = [
        ("saves at least 10 points more than keywords", f"{a['saved_%']:.1f} % against {k['saved_%']:.1f} %",
         a["saved_%"] >= k["saved_%"] + 10),
        ("wrong in at most 2 % of waits", f"{100 * a.wrong_low / a.waits:.1f} %", a.wrong_low <= 0.02 * a.waits),
        ("at most 10 % more questions than keywords (confirmations count too)",
         f"{a.questions + a.confirmations:.0f} against {k.questions:.0f}",
         a.questions + a.confirmations <= 1.1 * k.questions),
    ]
    return checks


def by_kind(rows):
    lines = ["| Hidden reason | Waits | Possible energy saved | Wrong | Rules saved | Too broad or wrong |", "|---|---|---|---|---|---|"]
    for kind, r in rows.groupby("kind"):
        possible = r.possible_kwh.sum()
        saved = f"{100 * r.saved_kwh.sum() / possible:.0f} %" if possible > 0.005 else "nothing to save"
        lines.append(f"| {kind} | {len(r)} | {saved} | {r.wrong_low.sum()} | {r.rules.sum()} | {r.rules_too_broad.sum()} |")
    return "\n".join(lines)


def write_report(model, practice, final=None, note=""):
    parts = [f"# Results\n\nModel: `{model}`. Written by `run_all.py` on {time.strftime('%Y-%m-%d %H:%M')}.\n"]
    if final:
        checks = conditions(final["agent"], final["keywords"])
        verdict = "The agent meets all three conditions." if all(ok for *_, ok in checks) else "The agent does NOT meet all conditions."
        parts += [f"## Final experiment (sentences by other people)\n\n**{verdict}**\n",
                  "\n".join(["| Condition fixed before the run | Result | Met |", "|---|---|---|",
                             *(f"| {t} | {r} | {'yes' if ok else 'NO'} |" for t, r, ok in checks)]),
                  "\n" + table(final), "\n### The agent by hidden reason\n\n" + by_kind(final["agent"]),
                  f"\nSeconds per wait: {final['agent'].seconds.mean():.0f}. "
                  f"Alerts finished with 'done': {100 * final['agent'].finished.mean():.0f} %."]
    parts += ["\n## Practice experiment (dev phrases)\n\n" + table(practice)]
    if note:
        parts.append("\n" + note)
    (c.RESULTS / "REPORT.md").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", help="Ollama model to use, for example qwen3:8b")
    p.add_argument("--max-hours", type=float, default=12, help="do not start if the estimate is longer")
    a = p.parse_args()
    if sys.platform == "win32":      # ask Windows not to go to sleep while this program runs
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    model = OllamaModel(a.model) if a.model else get_model()
    print("Model:", model.model)
    # results belong to one model, one prompt and one set of tools. Change any of them and a new folder is used.
    version = hashlib.sha256((SYSTEM + json.dumps(Tools.schemas())).encode()).hexdigest()[:6]
    folder = c.RESULTS / f"{re.sub(r'[^A-Za-z0-9.]+', '-', model.model)}_{version}"
    folder.mkdir(parents=True, exist_ok=True)
    agent = lambda f: run_agent(f, model)

    print("Building the experiments ...", flush=True)
    practice = [build_scenario(m, s, "dev") for m in MACHINES for s in range(PRACTICE_SEEDS)]
    try:
        final = [build_scenario(m, s, "final") for m in FINAL_MACHINES for s in range(FINAL_SEEDS)]
    except ValueError as e:
        final = []
        print(f"No final test yet: {e}\nOnly the practice part will run.")
    todo = sum(len(x.waits) for x in practice + final if not (folder / f"{x.split}_{x.machine.id}_{x.seed}.csv").exists())

    if todo:
        f = Factory(practice[0])
        f.begin(0)
        agent(f)                                 # the first call also loads the model, so it is not timed
        began = time.time()
        for i in (1, 2, 3):
            f.begin(i)
            agent(f)
        hours = (time.time() - began) / 3 * todo / 3600
        print(f"First try worked: {(time.time() - began) / 3:.0f} s per wait. About {hours:.1f} hours for {todo} waits.", flush=True)
        if hours > a.max_hours:
            sys.exit("That is too long for one night. Use a smaller model, for example: python run_all.py --model qwen3:4b")

    simple = simple_systems("dev", PRACTICE_SEEDS)
    rows = pd.concat([play_saved(folder, x, agent, f"practice {i + 1}/{len(practice)} {x.machine.id}")
                      for i, x in enumerate(practice)], ignore_index=True)
    simple["agent"] = rows
    s = summary(rows)
    write_report(model.model, simple)

    # LangGraph must do the same as the plain loop. Same model, same waits, no randomness.
    compare = folder / "langgraph_check.txt"
    if not compare.exists():
        f = Factory(practice[0])
        for i in range(5):
            f.begin(i)
            run_graph(f, model)
        same = sum(bool(x == y) for x, y in zip(score(f).saved_kwh.round(6), rows.saved_kwh[:5].astype(float).round(6)))
        compare.write_text(f"LangGraph check: same energy result as the plain agent in {same} of 5 waits.")
    note = compare.read_text()
    print(note)

    healthy = rows.finished.astype(str).eq("True").mean() >= 0.9 and s["saved_%"] >= 40 and s.wrong_low <= 0.05 * s.waits
    if not healthy:
        note += ("\n\n**Stopped before the final experiment.** The practice run is not good enough "
                 "(needed: 90 % finished, 40 % saved, at most 5 % wrong). The final test stays unused, so it is still fair.")
        write_report(model.model, simple, note=note)
        sys.exit("\nPractice run not good enough. The final experiment was NOT started. See results/REPORT.md")

    if not final:
        write_report(model.model, simple, note=note + "\n\nThe practice run is good enough. The final test waits for data/sentences.csv.")
        sys.exit("\nPractice run is good enough. The final test waits for data/sentences.csv. See results/REPORT.md")

    last = simple_systems("final", FINAL_SEEDS, FINAL_MACHINES)
    last["agent"] = pd.concat([play_saved(folder, x, agent, f"final {i + 1}/{len(final)} {x.machine.id}")
                               for i, x in enumerate(final)], ignore_index=True)
    write_report(model.model, simple, last, note)
    print("\nFinished. See results/REPORT.md")


if __name__ == "__main__":
    try:
        main()
    except ModelProblem as e:
        sys.exit(f"\n{e}\nStart the same command again afterwards, finished parts are kept.")
    except KeyboardInterrupt:
        sys.exit("\nStopped. Start the same command again to continue.")
