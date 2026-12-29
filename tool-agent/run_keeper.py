"""Agent 2 on 12 real cutting tools: how long can a tool be used if the worker looks at it in time?

  python run_keeper.py            without a language model
  python run_keeper.py --agent    also Qwen. Every sentence is read once, so this takes a minute or two

Real: how long each tool lasted, and the sensor signals. Simulated: what the worker sees and answers.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from tool_costs import best_fixed, cost_per_100_cycles, play
from tool_keeper import NEXT_LOOK, SOON, Look, look, read
from tool_workflow import FIRST_DECISION, best_margin, change_after

HERE = Path(__file__).parent
DAMAGE = 5            # a broken tool costs 5 new tools extra, ASSUMED
LOOK_COST = 0.05      # one look costs 5 % of a new tool, ASSUMED
VISIBLE = 10          # the worker sees that a tool is worn when at most 10 cuts are left, ASSUMED
MISTAKES = 0.1        # share of looks in which the worker is wrong, ASSUMED
ROUNDS = 500          # the worker's mistakes are random, so everything is repeated


def load_sentences(path=HERE / "data" / "looks.csv"):
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    return {k: [r["sentence"].strip() for r in rows if r["situation"] == k] for k in ("good", "few", "worn")}


def what_the_worker_sees(left, rng, mistakes=MISTAKES, visible=VISIBLE):
    true = "worn" if left <= visible else "few" if left <= 2 * visible else "good"
    if rng.random() < mistakes:
        return "few" if true == "worn" else "worn"
    return true


def use_tool(life, first, reader, sentences, rng, **worker):
    """One tool until it is changed or breaks. reader=None: the worker presses one of three buttons.
    Returns cuts, cost, broken, looks."""
    age, looks, unclear = first, 0, 0
    while age <= life:
        looks += 1
        seen = what_the_worker_sees(life - age, rng, **worker)
        if reader is None:
            answer = Look("worn" if seen == "worn" else "good", SOON if seen == "few" else NEXT_LOOK)
        else:
            answer = reader(sentences[seen][rng.integers(len(sentences[seen]))])
        if answer.condition == "unclear":                    # ask once more, then the safe choice
            unclear += 1
            if unclear < 2:
                continue
        if answer.condition != "good":
            return age, 1 + looks * LOOK_COST, 0, looks
        unclear = 0
        age += max(1, answer.more)
    return life, 1 + DAMAGE + looks * LOOK_COST, 1, looks


def script_only(sentence):
    return Look(read(sentence) or "unclear", NEXT_LOOK)


def result(name, rounds, lives):
    cost, broken, used, looks = np.mean([(cost_per_100_cycles([t[:3] for t in r]), sum(t[2] for t in r),
                                          100 * sum(t[0] for t in r) / sum(lives.values()), sum(t[3] for t in r) / len(r)) for r in rounds], axis=0)
    return {"system": name, "new tools per 100 cuts": round(cost, 2), "broken of 12": round(broken, 1),
            "tool life used %": round(used), "looks per tool": round(looks, 1)}


def first_looks(out, lives, width):
    """When the worker is asked for the first time: when the forecast is low, at the latest when an earlier tool broke."""
    latest = {k: min(lives[t] for t in lives if t != k and width[t] == width[k]) for k in lives}
    alarm = {k: change_after(v["guess"], best_margin(v["inner"], lives, DAMAGE)) for k, v in out.items()}
    return {k: max(FIRST_DECISION, min(alarm[k] or latest[k], latest[k])) for k in lives}, alarm, latest


def compare(out, lives, width, model=None, sentences=None, rounds=ROUNDS, **worker):
    sentences = sentences or load_sentences()
    first, alarm, latest = first_looks(out, lives, width)
    others = {k: [lives[t] for t in lives if t != k and width[t] == width[k]] for k in lives}
    once = lambda ages: [[(*play(lives[k], ages[k], DAMAGE), 0) for k in lives]]
    rows = [result("fixed number of cuts", once({k: best_fixed(others[k], DAMAGE) for k in lives}), lives),
            result("forecast alone", once(alarm), lives)]

    def many(ages, reader):
        rng = np.random.default_rng(1)
        return [[use_tool(lives[k], ages[k], reader, sentences, rng, **worker) for k in lives] for _ in range(rounds)]

    half = {k: max(FIRST_DECISION, latest[k] // 2) for k in lives}
    rows += [result("worker with buttons, no forecast", many(half, None), lives),
             result("forecast + worker with buttons", many(first, None), lives),
             result("forecast + worker's text, script reads", many(first, script_only), lives)]
    if model:
        memory = {s: look(s, model) for group in sentences.values() for s in group}      # each sentence is read once
        rows.append(result(f"forecast + worker's text, script and {model.model} read", many(first, memory.get), lives))
        return pd.DataFrame(rows), memory
    return pd.DataFrame(rows), {}


def saved_forecasts(cuts, calculate):
    """The forecasts take about 2 minutes, so they are kept until the code behind them changes."""
    code = hashlib.sha256(b"".join((HERE / f).read_bytes().replace(b"\r\n", b"\n") for f in ("tool_workflow.py", "tool_data.py"))).hexdigest()[:8]
    file = HERE / "data" / f"forecasts_{code}.json"
    if not file.exists():
        print("Calculating the forecasts, about 2 minutes, only once ...", flush=True)
        out, lives = calculate(cuts)
        file.write_text(json.dumps({"out": {k: {"guess": list(v["guess"]), "inner": {t: list(g) for t, g in v["inner"].items()}}
                                            for k, v in out.items()}, "lives": lives}), encoding="utf-8")
    d = json.loads(file.read_text(encoding="utf-8"))
    return ({int(k): {"guess": v["guess"], "inner": {int(t): g for t, g in v["inner"].items()}} for k, v in d["out"].items()},
            {int(k): v for k, v in d["lives"].items()})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--agent", action="store_true", help="also use Qwen")
    a = p.parse_args()
    model = None
    if a.agent:
        from waiting_agent.llm import get_model
        model = get_model()
        print("Model:", model.model)
    from tool_data import load_cuts
    from tool_workflow import forecasts
    cuts = load_cuts()
    out, lives = saved_forecasts(cuts, forecasts)
    width = {k: g.rdoc_mm.iloc[0] for k, g in cuts.groupby("tool")}
    table, memory = compare(out, lives, width, model)
    for sentence, r in memory.items():
        said = f"Qwen wrote: {', '.join(r.log)}" if r.used_model else "script"
        print(f"  {'change it' if r.condition != 'good' else f'look again after {r.more}':20}  {sentence:42} {said}")
    print("\n" + table.sort_values("new tools per 100 cuts").to_string(index=False))
    print(f"\nASSUMED: a broken tool costs {DAMAGE} new tools extra, a look {LOOK_COST}, the worker sees wear in the last {VISIBLE} cuts "
          f"and is wrong in {MISTAKES:.0%} of the looks.")
    print("\nHow good must the worker's eye be? (forecast + buttons)")
    print(pd.DataFrame([{"wrong looks %": round(100 * m)} | {k: v for k, v in compare(out, lives, width, rounds=200, mistakes=m)[0]
          .iloc[3].items() if k != "system"} for m in (0, .1, .2, .3)]).to_string(index=False))
    table.to_csv(HERE / "keeper_results.csv", index=False)


if __name__ == "__main__":
    main()
