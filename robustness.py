"""Re-run the headline comparison at other thresholds (decided: 5/10/20%; toss-up band: 25-75 / 35-65)."""
import json, sys
import numpy as np

games = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "site/data.json"))
for thr in (5, 10, 20):
    out = {}
    for grp in ("conference", "non-conference", "other D-I"):
        tr = [g["trace"] for g in games if g["group"] == grp]
        lock = np.array([max([i * .5 for i, v in enumerate(t) if v < 100 - thr], default=0) for t in tr])
        out[grp] = f"{100*(lock==0).mean():.0f}% decided at tip, {100*(lock>=38).mean():.0f}% in doubt at 2:00"
    print(f"decided below {thr}%:", out)
for lo, hi in ((25, 75), (35, 65)):
    print(f"toss-up band {lo}-{hi}:", {grp: round(np.mean([.5 * sum(lo <= v <= hi for v in g["trace"])
          for g in games if g["group"] == grp]), 1) for grp in ("conference", "non-conference", "other D-I")})
