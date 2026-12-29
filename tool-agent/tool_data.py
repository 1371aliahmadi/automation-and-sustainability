"""Read the 968 recorded cuts of 14 milling tools (FeatureAndMetadata_Milling.csv, CC BY 4.0, Piecuch and Zabinski 2025)."""
import re
from pathlib import Path

import pandas as pd

FILE = Path(__file__).with_name("FeatureAndMetadata_Milling.csv")
KNOWN = {"toolindex": "tool", "tollindex": "tool", "millingtooltype": "type", "adoc": "adoc_mm", "rdoc": "rdoc_mm",
         "toolholderlength": "holder_mm", "cycletofailure": "left"}
# These columns say how much life is left, or describe the experiment. The model must never see them as signals.
NOT_A_SIGNAL = ("failure", "index", "cycle", "hardness", "rotation", "feed", "diameter", "unnamed", "target", "number")


def simple(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\[.*?\]|\(.*?\)", "", str(name).lower()))


def load_cuts(path=FILE):
    """One row per cut: tool, conditions, age (cuts done before this one), left (safe cuts left), and signals called s_..."""
    if not Path(path).exists():
        raise SystemExit(f"{Path(path).name} is missing. Download it as described in README.md and put it into this folder.")
    with open(path, encoding="utf-8-sig") as f:
        first = f.readline()
    # the published file starts with an extra line 'Column1;Column2;...' and mixes 0.5 and 0,5
    raw = pd.read_csv(path, sep=";" if first.count(";") > first.count(",") else ",", dtype=str, encoding="utf-8-sig",
                      skiprows=1 if first.startswith("Column1") else 0)
    raw = raw.apply(lambda c: pd.to_numeric(c.str.replace(",", "."), errors="coerce")).dropna(axis=1, how="all")
    names = {col: simple(col) for col in raw.columns}
    out = pd.DataFrame({new: raw[col] for col, n in names.items() for old, new in KNOWN.items() if n == old})
    missing = set(KNOWN.values()) - set(out.columns)
    if missing:
        raise ValueError(f"columns not found: {sorted(missing)}. The file has: {list(raw.columns)[:15]} ...")
    signals = [c for c, n in names.items() if n not in KNOWN and not any(w in n for w in NOT_A_SIGNAL)
               and raw[c].nunique() > 20]
    out = pd.concat([out, raw[signals].add_prefix("s_")], axis=1)
    out = out[out.holder_mm == 80]                                       # see tool_costs.py
    return pd.concat([every_cut(t) for _, t in out.groupby("tool")], ignore_index=True)


def every_cut(t):
    """A few cuts were not recorded and one is there twice. The tool still got older, so a missing cut gets a row
    of its own with the last known signals, exactly what a real machine would know at that moment."""
    t = t.drop_duplicates("left").set_index("left").sort_index(ascending=False)
    full = t.reindex(range(t.index.max(), -1, -1)).ffill()
    full.index.name = "left"
    full = full.reset_index()
    return pd.concat([full, pd.Series(full.index, name="age")], axis=1).astype({"tool": int, "type": int})
