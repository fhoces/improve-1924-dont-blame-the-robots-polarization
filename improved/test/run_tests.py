"""Tests of the steps, each with a planted error that must make it fail.
Usage: python3 -I test/run_tests.py <inputs folder>   (writes out/tests.txt)"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
import occ_crosswalk as oc  # noqa: E402
import run_all as ra  # noqa: E402
from fits import lowess_stata, lowess_sm  # noqa: E402

S = {"share_denominator": "all_occupations", "break_adjust": "four_annual_mean"}
lines = []


def check(name, ok_good, ok_planted):
    res = "PASS" if (ok_good and not ok_planted) else "FAIL"
    lines.append(f"{res}\t{name}\tgood version passes: {ok_good}\tplanted error caught: {not ok_planted}")


# 1. lowess: a straight line comes back unchanged; a spike at the centre of 5 points with bandwidth 0.8 keeps its
#    value under Stata's symmetric window of one point each side (hand computation: neighbour weights ~ 3e-11).
x5 = np.arange(1, 6.0); y5 = np.array([0, 0, 1.0, 0, 0])
xl = np.arange(1, 101.0); yl = 0.5 - 0.01 * xl
good = abs(lowess_stata(x5, y5, 0.8)[2] - 1) < 1e-6 and np.abs(lowess_stata(xl, yl, 0.8) - yl).max() < 1e-10
planted = abs(lowess_sm(x5, y5, 0.8)[2] - 1) < 1e-6 and np.abs(lowess_sm(xl, yl, 0.8) - yl).max() < 1e-10
check("lowess window (planted: nearest-points window)", good, planted)

# 2. percentile weights: each bin holds 1 percent of base-year employment; bins rise in mean wage.
rng = np.random.default_rng(7)
rank = pd.DataFrame({"occ1990dd": np.arange(30) * 7 + 3, "mean_wage": rng.normal(2, 0.4, 30), "emp": rng.uniform(1, 50, 30)})


def bins_ok(occs, psh, rk):
    r = rk.set_index("occ1990dd").loc[occs]
    e = (r.emp / r.emp.sum()).to_numpy()
    binsh = e @ psh
    mw = (psh * (e * r.mean_wage.to_numpy())[:, None]).sum(0) / binsh
    return np.allclose(binsh, 0.01) and np.all(np.diff(mw) >= -1e-12)


occs, psh = ra.percentile_weights(rank, 100)
bad = rank.assign(mean_wage=rank.occ1990dd)  # planted: sort by code; then test against the true wages
occs_b, psh_b = ra.percentile_weights(bad, 100)
check("percentile bins (planted: occupations sorted by code)", bins_ok(occs, psh, rank), bins_ok(occs_b, psh_b, rank))

# 3. bin shares: in the ranking year the bin shares add to one.
emp = pd.DataFrame({"year": 1979, "occ1990dd": rank.occ1990dd, "emp": rank.emp})
L = ra.log_bin_shares(emp, occs, psh, S)
good = abs(np.exp(L[1979]).sum() - 1) < 1e-9
Lb = np.log((rank.set_index("occ1990dd").emp.loc[occs].to_numpy()) @ psh)  # planted: not divided by the total
check("bin shares add to one (planted: no division by the year's total)", good, abs(np.exp(Lb).sum() - 1) < 1e-9)

# 4. break adjustment: log shares grow by g per year and jump by J in 1983 and 2003; the adjusted change must be 10 g
#    for 1979-89 and 7 g for 2000-07, with no trace of J.
g = np.linspace(-0.01, 0.02, 100); J = np.linspace(0.3, -0.2, 100)
Lm = {y: g * (y - 1979) + (J if 1983 <= y else 0) + (J if y >= 2003 else 0) for y in ra.YEARS}
c = ra.changes(Lm, S)
good = np.allclose(c["1979-89"], 10 * g) and np.allclose(c["2000-07"], 7 * g)


def changes_wrong_years(L):  # planted: the four annual changes taken around the wrong years (1979-1982 and 1983-1985)
    p1 = (L[1982] - L[1979]) + ((L[1982] - L[1979]) + (L[1985] - L[1983])) / 4.0 + (L[1989] - L[1983])
    return p1


check("coding-break adjustment (planted: wrong years)", good, np.allclose(changes_wrong_years(Lm), 10 * g))

# 5. crosswalk on the real 1979 file: almost every sample row gets an occ1990dd code.
inputs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "inputs")
maps, _ = oc.build_maps(os.path.join(inputs, "autor", "morg-prep.zip"))
Sx = {"drop_unincorporated_self_employed": True, "age_min": 18, "age_max": 64, "topcode_factor": 1.4, "drop_hours_vary": True}
d79, _ = ra.load_year(inputs, 1979, Sx)
d80, _ = ra.load_year(inputs, 1980, Sx)


def dist(d, yr_map):
    o = oc.to_occ1990dd(d.occ, yr_map, maps)
    w = (d.earnwt * d.hrs).to_numpy()
    s = pd.Series(w[~np.isnan(o)]).groupby(o[~np.isnan(o)]).sum()
    return s / s.sum(), float(np.isnan(o).mean())


s80, _ = dist(d80, 1980)
s79, un_good = dist(d79, 1979)
s79b, un_bad = dist(d79, 1985)  # planted: 1983-1991 crosswalk on 1970 codes
tvd = lambda a, b: 0.5 * a.sub(b, fill_value=0).abs().sum()
lines.append(f"INFO\tunmatched share 1979: correct {un_good:.4f}, planted {un_bad:.4f}; "
             f"distance 1979-1980 occupation shares: correct {tvd(s79, s80):.4f}, planted {tvd(s79b, s80):.4f}")
check("crosswalk merge key (planted: 1983-1991 table on 1979 codes): adjacent years differ by under 0.05",
      un_good < 0.01 and tvd(s79, s80) < 0.05, un_bad < 0.01 and tvd(s79b, s80) < 0.05)

out = os.path.join(HERE, "..", "out")
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "tests.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
