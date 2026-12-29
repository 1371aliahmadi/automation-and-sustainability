"""Make the small data files in data/ from the original downloads. You only need this if data/ is empty.

  python scripts/prepare_data.py path/to/folder_with_zips

Source: KIT Karlsruhe, https://doi.org/10.35097/bjdg3m3rg5jv3skk, CC BY 4.0.
Changed here: only total active power, averaged per minute, in kW, small negative readings set to zero.
"""
import lzma
import sys
import zipfile
from pathlib import Path

import pandas as pd

MACHINES = ("E110", "CTX800TC", "Chiron800", "DMU125MB")
OUT = Path(__file__).resolve().parent.parent / "data"


def main(folder):
    folder = Path(folder)
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(next(folder.rglob("01exogenous_data.zip"))) as z:
        h = pd.read_csv(z.open("01exogenous_data/holidays_kalsruhe_bw_2018_2024.csv"))
    h = h[(h.is_holiday.astype(str).str.lower() == "true") & h.date.str.startswith("2024")]
    h[["date"]].sort_values("date").to_csv(OUT / "holidays_2024.csv", index=False)
    for m in MACHINES:
        with zipfile.ZipFile(next(folder.rglob(f"TEC_{m}.zip"))) as z:
            with lzma.open(z.open(f"TEC_{m}/P_total/2024_P_total.csv.xz")) as f:
                d = pd.read_csv(f)
        kw = pd.Series(d.P_total.to_numpy() / 1000, index=pd.to_datetime(d.WsDateTime, utc=True))
        kw = kw.resample("1min").mean().clip(lower=0).round(3)
        pd.DataFrame({"time": kw.index.strftime("%Y-%m-%dT%H:%MZ"), "kw": kw.to_numpy()}).to_csv(
            OUT / f"{m}_2024.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        print("wrote", m)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
