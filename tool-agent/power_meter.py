"""Measure how much electricity the graphics card uses while Qwen is working.

  python power_meter.py        start it in a SECOND window while run_all.py is running. Stop it with Ctrl+C.

Every 5 seconds one line goes into power_log.csv: time, watts, how busy the card is (in percent).
It only reads the card. It does not slow the run down and changes nothing.
"""
import csv
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

LOG = Path(__file__).with_name("power_log.csv")
COMMAND = ["nvidia-smi", "--query-gpu=power.draw,utilization.gpu", "--format=csv,noheader,nounits"]


def read_card(run=subprocess.run):
    """Watts and busy percent. Several cards are added up."""
    text = run(COMMAND, capture_output=True, text=True, timeout=20, check=True).stdout
    rows = [line.split(",") for line in text.strip().splitlines()]
    return sum(float(r[0]) for r in rows), max(float(r[1]) for r in rows)


def main():
    try:
        watts, busy = read_card()
    except FileNotFoundError:
        sys.exit("nvidia-smi was not found. This computer has no NVIDIA card or no driver, so this script cannot measure.")
    except (ValueError, subprocess.SubprocessError) as e:
        sys.exit(f"The card does not report its power ({e}).")
    new = not LOG.exists()
    print(f"Measuring. Now: {watts:.0f} W, {busy:.0f} % busy. Stop with Ctrl+C.")
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        if new:
            out.writerow(["time", "watts", "busy_percent"])
        try:
            while True:
                try:
                    watts, busy = read_card()
                    out.writerow([datetime.now().isoformat(timespec="seconds"), watts, busy])
                    f.flush()
                    print(f"\r{datetime.now():%H:%M:%S}  {watts:5.0f} W  {busy:3.0f} % busy   ", end="", flush=True)
                except (ValueError, subprocess.SubprocessError):
                    pass                    # one failed reading is no reason to stop
                time.sleep(5)
        except KeyboardInterrupt:
            print(f"\nSaved in {LOG}")


if __name__ == "__main__":
    main()
