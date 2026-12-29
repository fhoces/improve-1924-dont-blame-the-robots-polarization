"""DIAGNOSTICS after the miss (not the result): each switch of code/settings.json changed alone, once.
Usage: python3 -I test/diagnostics.py <inputs> <out folder>"""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
inputs, out = sys.argv[1], sys.argv[2]
base = json.load(open(os.path.join(HERE, "..", "code", "settings.json")))
runs = [("share_denominator", "all_occupations"), ("rank_by", "mean_wage"), ("break_adjust", "two_year_changes_mean"),
        ("adjust_level", "occupations"), ("weight", "earnwt"), ("lowess", "statsmodels"), ("drop_hours_vary", False)]
rows = []
for k, v in runs:
    S = dict(base); S[k] = v
    o = os.path.join(out, f"{k}={v}"); os.makedirs(o, exist_ok=True)
    sf = os.path.join(o, "settings.json"); json.dump(S, open(sf, "w"), indent=1)
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "code", "run_all.py"), inputs, o, sf], check=True,
                   capture_output=True)
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "compare.py"), o], capture_output=True, text=True).stdout
    lines = r.splitlines()
    passed_printed = sum(1 for l in lines if l.startswith("passed\tprinted"))
    rows.append(f"{k}={v}\t{lines[0]}\tprinted numbers passed: {passed_printed} of 15")
open(os.path.join(out, "summary.tsv"), "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
