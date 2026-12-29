"""The accountant: is an AI agent worth it? Plain arithmetic, no AI.

  python balance.py            uses the newest results of ../energy-agent and power_log.csv

It adds up what a helper saves and what it costs: electricity for the computer and time of the people it asks.
Numbers marked ASSUMED are guesses. Change them and run it again.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PRICE = 0.179            # euro per kWh, BDEW autumn 2026, small and medium industry
WAGE = 40.0              # euro per hour of a worker, ASSUMED
ANSWER_SECONDS = 10      # time a worker loses per question, ASSUMED


@dataclass
class Helper:
    """What one helper did in a test. All numbers are for the same waits."""
    name: str
    saved_kwh: float
    questions: int            # questions and confirmations together
    ai_seconds: float = 0     # time the model was thinking
    ai_watts: float = 0       # extra power of the computer while thinking

    def euro(self, price=PRICE, wage=WAGE, answer_seconds=ANSWER_SECONDS):
        ai_kwh = self.ai_seconds * self.ai_watts / 3_600_000
        energy, people = self.saved_kwh * price, self.questions * answer_seconds / 3600 * wage
        numbers = {"saved kWh": self.saved_kwh, "AI kWh": ai_kwh, "energy saved EUR": energy,
                   "AI electricity EUR": ai_kwh * price, "people's time EUR": people,
                   "left over EUR": energy - ai_kwh * price - people}
        return {"helper": self.name} | {k: round(float(v), 2) for k, v in numbers.items()}

    def longest_answer(self, price=PRICE, wage=WAGE):
        """How many seconds a question may take before asking costs more than the energy is worth."""
        ai = self.ai_seconds * self.ai_watts / 3_600_000
        return (self.saved_kwh - ai) * price / wage * 3600 / self.questions if self.questions else float("inf")


def machines_needed(saved_kwh_per_machine_year, computer_watts):
    """How many machines until the saving pays the electricity of a computer that runs all year only for this?"""
    return computer_watts * 8760 / 1000 / saved_kwh_per_machine_year


def extra_watts(log):
    """Average watts while the model is at work minus watts while the card does nothing. None if one was not measured.

    The card rests for moments between two answers. These moments belong to the work, so whole minutes are compared.
    """
    minutes = log.groupby(log.time.str[:16])[["watts", "busy_percent"]].mean()
    work, rest = minutes[minutes.busy_percent >= 20].watts, minutes[minutes.busy_percent < 3].watts
    return float(work.mean() - rest.min()) if len(work) >= 3 and len(rest) >= 2 else None


def main():
    project = Path(__file__).resolve().parents[1] / "energy-agent"
    folders = sorted((p for p in (project / "results").glob("v3_*") if len(list(p.glob("new_*.csv"))) == 12),
                     key=lambda p: max(f.stat().st_mtime for f in p.iterdir()))
    if not folders:
        sys.exit("No final test of the energy agent found. Run  python run_v3.py --final --only form  there first.")
    files = sorted(folders[-1].glob("new_*.csv"))
    rows = pd.concat([pd.read_csv(f, keep_default_na=False) for f in files])
    print(f"Final test: {len(files)} experiments, {len(rows)} waits, from {folders[-1].name}")
    log = Path(__file__).with_name("power_log.csv")
    watts = extra_watts(pd.read_csv(log)) if log.exists() else None
    if watts is None:
        watts = 200
        print("Power of the graphics card not measured completely: 200 W is ASSUMED. See power_meter.py")
    else:
        print(f"Measured: the graphics card needs {watts:.0f} W more while Qwen is thinking. The rest of the computer is not included.")

    sys.path.insert(0, str(project))
    from run_all import FINAL_MACHINES, FINAL_SEEDS, simple_systems
    simple = simple_systems("new", FINAL_SEEDS, FINAL_MACHINES)
    helpers = [Helper(n, simple[n].saved_kwh.sum(), int(simple[n].questions.sum())) for n in ("keywords", "form")]
    asked = int((rows.questions.astype(int) + rows.confirmations.astype(int)).sum())
    helpers.append(Helper("script + Qwen", rows.saved_kwh.astype(float).sum(), asked, rows.seconds.astype(float).sum(), watts))
    print(pd.DataFrame([h.euro() for h in helpers]).to_string(index=False))
    print(f"\nASSUMED: a question costs a worker {ANSWER_SECONDS} seconds at {WAGE:.0f} euro per hour.")
    for h in helpers:
        print(f"{h.name}: asking is worth it only if an answer takes less than {h.longest_answer():.1f} seconds.")


if __name__ == "__main__":
    main()
