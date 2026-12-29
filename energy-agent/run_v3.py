"""Version 3: which combination is best?

  python run_v3.py            practice, on the 423 waits and 21 sentences that version 2 has used up
  python run_v3.py --final    final test with data/sentences_new.csv. Only when nothing will be changed any more

Compared: the keyword script, script + Qwen form, script + Qwen agent, the version 2 agent (its saved results) and the form.
Stop with Ctrl+C whenever you like. Finished parts are kept.
"""
import argparse
import ctypes
import hashlib
import re
import sys
import time
from pathlib import Path

import pandas as pd

from run_all import FINAL_MACHINES, FINAL_SEEDS, play_saved, simple_systems
from waiting_agent import config as c
from waiting_agent.llm import ModelProblem, OllamaModel, get_model
from waiting_agent.scenario import build_scenario
from waiting_agent.score import summary
from waiting_agent.team import run_team

NAMES = {"form": "script + form by", "agent": "script + agent"}


def line(name, rows):
    s = summary(rows)
    asked = s.questions + s.confirmations
    euro = s.saved_kwh * c.PRICE_KWH - asked * c.ANSWER_SECONDS / 3600 * c.WAGE
    calls = int((rows.steps.astype(int) > 0).sum())
    return {"system": name, "saved %": round(s["saved_%"], 1), "wrong": int(s.wrong_low), "questions": int(s.questions),
            "confirmations": int(s.confirmations), "waits with AI": calls, "left over EUR": round(euro, 1),
            "worth it below s per answer": round(s.saved_kwh * c.PRICE_KWH / c.WAGE * 3600 / asked, 1) if asked else ""}


def by_kind(systems):
    out = {}
    for name, r in systems.items():
        g = r.assign(s=r.saved_kwh.astype(float), p=r.possible_kwh.astype(float)).groupby("kind")[["s", "p"]].sum()
        out[name] = (100 * g.s / g.p.where(g.p > 0.05)).round(0)
    return pd.DataFrame(out)


def markdown(frame):
    head = [str(x) for x in frame.columns]
    rows = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in frame.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *rows])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--final", action="store_true", help="the final test with new sentences")
    p.add_argument("--only", choices=list(NAMES), help="try only one combination")
    p.add_argument("--model", help="Ollama model to use. For Claude or another service see README.md")
    a = p.parse_args()
    split = "new" if a.final else "final"
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        scenarios = [build_scenario(m, s, split) for m in FINAL_MACHINES for s in range(FINAL_SEEDS)]
    except ValueError as e:
        sys.exit(str(e))
    model = OllamaModel(a.model) if a.model else get_model()
    print("Model:", model.model)
    here = Path(__file__).parent / "waiting_agent"
    code = b"".join((here / f).read_bytes().replace(b"\r\n", b"\n") for f in ("reader.py", "team.py"))
    version = hashlib.sha256(code).hexdigest()[:6]
    slug = re.sub(r"[^A-Za-z0-9.]+", "-", model.model)
    systems = {k: v for k, v in simple_systems(split, FINAL_SEEDS, FINAL_MACHINES).items() if k in ("keywords", "form")}
    systems["perfect form"] = systems.pop("form")
    old = sorted((c.RESULTS / "qwen3.5-9b_78e6e5").glob("final_*.csv"))
    if split == "final" and len(old) == len(scenarios):
        systems["version 2 agent"] = pd.concat([pd.read_csv(f, keep_default_na=False) for f in old], ignore_index=True)
    for way in ([a.only] if a.only else NAMES):
        folder = c.RESULTS / f"v3_{slug}_{way}_{version}"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{NAMES[way]} {model.model}"
        systems[name] = pd.concat(
            [play_saved(folder, x, lambda f: run_team(f, model, way), f"{name} {i + 1}/{len(scenarios)} {x.machine.id}")
             for i, x in enumerate(scenarios)], ignore_index=True)
    # finished results of other models and of earlier code are shown too, so that no attempt is hidden
    for folder in sorted(c.RESULTS.glob("v3_*_??????")):
        other, way, code = folder.name[3:].rsplit("_", 2)
        name = f"{NAMES[way]} {other}" + ("" if code == version else f" (earlier code {code})")
        done = sorted(folder.glob(f"{split}_*.csv"))
        if folder.name != f"v3_{slug}_{way}_{version}" and len(done) == len(scenarios):
            systems[name] = pd.concat([pd.read_csv(f, keep_default_na=False) for f in done], ignore_index=True)
    table = pd.DataFrame([line(n, r) for n, r in systems.items()]).sort_values("saved %", ascending=False)
    kinds = by_kind(systems).reset_index()
    print("\n" + table.to_string(index=False) + "\n\nSaved % by situation\n" + kinds.to_string(index=False))
    name = "REPORT_v3_final.md" if a.final else "REPORT_v3_practice.md"
    (c.RESULTS / name).write_text(
        f"# Version 3, {'final test with new sentences' if a.final else 'practice on the sentences used up by version 2'}\n\n"
        f"Model `{model.model}`, code {version}, {time.strftime('%Y-%m-%d %H:%M')}, {len(systems['keywords'])} waits.\n"
        f"Left over: energy at {c.PRICE_KWH} EUR/kWh minus {c.ANSWER_SECONDS} s per question at {c.WAGE:.0f} EUR/h (both assumed for the time).\n\n"
        f"{markdown(table)}\n\nSaved % by situation:\n\n{markdown(kinds)}\n", encoding="utf-8")
    print(f"\nFinished. See results/{name}")


if __name__ == "__main__":
    try:
        main()
    except ModelProblem as e:
        sys.exit(f"\n{e}\nStart the same command again afterwards, finished parts are kept.")
    except KeyboardInterrupt:
        sys.exit("\nStopped. Start the same command again to continue.")
