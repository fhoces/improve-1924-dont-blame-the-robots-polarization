"""Compare our outputs with the frozen targets (test/targets.tsv). Usage: python3 -I test/compare.py <out folder>
Rule (log/frozen.txt): points |ours-read| <= 0.04*|read| + 0.003 and same sign; printed numbers within 4 percent and same
sign, and, where digits_rule is yes, rounding to the printed digits."""
import os
import sys
from decimal import Decimal

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out")
T = pd.read_csv(os.path.join(HERE, "targets.tsv"), sep="\t", dtype={"target": str, "key": str})
C = pd.read_csv(os.path.join(out, "figE_curves.tsv"), sep="\t").set_index("percentile")
F = pd.read_csv(os.path.join(out, "fit_stats.tsv"), sep="\t").set_index("series")
rows, n_pt, ok_pt = [], 0, 0
for _, t in T.iterrows():
    tv = float(t.target)
    if t.kind == "point":
        ours = C.loc[int(t.key), t.series + " smoothed"]
        ok = abs(ours - tv) <= 0.04 * abs(tv) + 0.003 and (ours > 0) == (tv > 0)
        n_pt += 1; ok_pt += ok
    else:
        ours = F.loc[t.series, t.key]
        ok = abs(ours - tv) <= 0.04 * abs(tv) and (ours > 0) == (tv > 0)
        if t.digits_rule == "yes":
            q = Decimal(t.target)
            ok = ok and Decimal(str(ours)).quantize(q) == q
    rows.append(f"{'passed' if ok else 'failed'}\t{t.kind}\t{t.series}\t{t.key}\tours {ours:.4f}\ttarget {t.target}\t{t.source}")
head = f"Figure E: {ok_pt} of {n_pt} counted points match; Figure E {'MATCHES' if ok_pt == n_pt else 'MISSES'} (all {n_pt} needed)"
tests = os.path.join(out, "tests.txt")
extra = "\nStep tests (test/run_tests.py):\n" + open(tests).read() if os.path.exists(tests) else ""
open(os.path.join(out, "checks.txt"), "w").write(head + "\n" + "\n".join(rows) + "\n" + extra)
print(head); print("\n".join(rows))
