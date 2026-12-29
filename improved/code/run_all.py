"""Figure E of 'Don't Blame the Robots' (Mishel, Shierholz and Schmitt 2013), rebuilt from public CPS-ORG files.

Usage: python3 -I code/run_all.py <inputs folder> [<out folder>] [<settings json>]
Inputs: <inputs>/nber/morgYY.dta (NBER CPS outgoing rotation group extracts), <inputs>/autor/morg-prep.zip
(the occupation crosswalk programs the authors cite). Writes curves, fit statistics and choices to <out>.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import occ_crosswalk as oc  # noqa: E402
from fits import lowess_stata, lowess_sm, lowess_r2, quad_fit  # noqa: E402

YEARS = [1979, 1980, 1982, 1983, 1985, 1989, 2000, 2002, 2003, 2005, 2007]
TOPCODE = {}  # weekly earnings top code is read from the data: the maximum of earnwke in the year


def need(path):
    if not os.path.exists(path):
        sys.exit(f"STOP: input missing: {path}")
    return path


def pick(cols, names):
    for n in names:
        if n in cols:
            return n
    return None


def load_year(inputs, year, S):
    f = need(os.path.join(inputs, "nber", f"morg{year % 100:02d}.dta"))
    with pd.io.stata.StataReader(f) as rd:
        cols = list(rd.variable_labels().keys())
        vl = rd.value_labels()
    # occupation variable of the coding period (NBER names): 1970 codes to 1982, 1980 codes 1983-1991,
    # 1990 codes 1992-2002, 2000 codes from 2003
    cand = (["occ70", "occ"] if year <= 1982 else ["occ80", "occ"] if year <= 1991
            else ["occ90", "occ80", "occ"] if year <= 2002 else ["occ00", "occ2000", "occ"])
    occv = pick(cols, cand)
    if occv is None:
        sys.exit(f"STOP: no occupation variable among {cand} in {f}")
    clv = pick(cols, ["class94", "class"] if year >= 1994 else ["class", "class94"])
    want = [c for c in ["age", "earnwke", "uhourse", "paidhre", "earnhre", "earnwt", occv, clv] if c]
    d = pd.read_stata(f, columns=want, convert_categoricals=False)
    d = d.rename(columns={occv: "occ", clv: "cls"})
    info = {"year": year, "rows_file": len(d), "occ_var": occv, "class_var": clv}
    # class of worker: drop unincorporated self-employed and unpaid workers, by the file's own labels
    drop_codes = []
    if clv and S["drop_unincorporated_self_employed"]:
        lab = vl.get(clv)  # the label set named like the variable
        if lab is None:  # fall back on any label set that mentions self-employment
            for k, v in vl.items():
                if any("self" in str(t).lower() for t in v.values()):
                    lab = v
        if lab:
            for code, t in lab.items():
                t = str(t).lower()
                if ("self" in t and ("not inc" in t or "uninc" in t or "not-inc" in t)) or "without pay" in t:
                    drop_codes.append(code)
        if not lab:  # files from 1986 on carry no labels: CPS class-of-worker codes (codebooks), as labelled in 1979-1985
            drop_codes = [7, 8] if clv == "class94" else [6, 7]
    info["class_codes_dropped"] = drop_codes
    d = d[~d["cls"].isin(drop_codes)] if clv else d
    d = d[(d.age >= S["age_min"]) & (d.age <= S["age_max"])]
    # hourly wage: hourly paid workers report their rate (cents); others weekly earnings over usual hours
    top = d["earnwke"].max()
    wk = d["earnwke"].where(d["earnwke"] < top, d["earnwke"] * S["topcode_factor"])
    hrs = d["uhourse"].astype("float64")
    hrs = hrs.where(hrs > 0)
    hourly = (d["paidhre"] == 1) & (d["earnhre"] > 0)
    wage = np.where(hourly, d["earnhre"] / 100.0, wk / hrs)
    d = d.assign(wage=wage, hrs=hrs)
    d = d[(d.wage > 0) & np.isfinite(d.wage)]
    if S["drop_hours_vary"]:
        d = d[d.hrs > 0]
    d = d[d.earnwt > 0]
    info["topcode_weekly"] = float(top)
    info["rows_sample"] = len(d)
    return d, info


def occ_shares(inputs, S, maps):
    rows, infos, rank = [], [], None
    for y in YEARS:
        d, info = load_year(inputs, y, S)
        d = d.assign(occ1990dd=oc.to_occ1990dd(d["occ"], y, maps))
        info["rows_no_occ1990dd"] = int(d.occ1990dd.isna().sum())
        if info["rows_no_occ1990dd"] > 0.01 * len(d):  # the cited programs assert that every code is matched
            sys.exit(f"STOP: {info['rows_no_occ1990dd']} of {len(d)} rows of {y} get no occ1990dd code (crosswalk or merge key)")
        d = d[d.occ1990dd.notna()]
        w = d.earnwt * d.hrs if S["weight"] == "earnwt_x_uhourse" else d.earnwt
        d = d.assign(w=w)
        g = d.groupby("occ1990dd")["w"].sum()
        rows.append(pd.DataFrame({"year": y, "occ1990dd": g.index, "emp": g.values}))
        if y == S["rank_year"]:
            lw = np.log(d.wage) if S["rank_by"] == "mean_log_wage" else d.wage
            rank = (d.assign(x=lw * d.w).groupby("occ1990dd")[["x", "w"]].sum())
            rank = pd.DataFrame({"occ1990dd": rank.index, "mean_wage": (rank.x / rank.w).values,
                                 "emp": rank.w.values})
        infos.append(info)
    return pd.concat(rows, ignore_index=True), rank, infos


def percentile_weights(rank, n_bins):
    """Autor's Figure 10 program: occupations sorted by base-year mean wage, laid along the base-year
    employment distribution, each split across the percentile bins it covers. Returns psh[occ, bin]."""
    r = rank.sort_values(["mean_wage", "occ1990dd"]).reset_index(drop=True)
    cum = np.cumsum(r.emp / r.emp.sum()) * n_bins
    left = np.concatenate([[0.0], cum[:-1]])
    right = cum.to_numpy()
    edges = np.arange(n_bins + 1)
    over = np.clip(np.minimum(right[:, None], edges[None, 1:]) - np.maximum(left[:, None], edges[None, :-1]), 0, None)
    psh = over / (right - left)[:, None]
    return r.occ1990dd.to_numpy(), psh


def log_bin_shares(emp, occs, psh, S):
    """log employment share of each percentile bin in each year."""
    out = {}
    for y, g in emp.groupby("year"):
        s = g.set_index("occ1990dd")["emp"]
        tot = s.sum() if S["share_denominator"] == "all_occupations" else s.reindex(occs).fillna(0).sum()
        sh = s.reindex(occs).fillna(0).to_numpy() / tot
        out[y] = np.log(sh @ psh)
    return out


def changes(L, S):
    """Change in log bin shares for the three periods, with the coding-break adjustment."""
    def adj(a0, a1, b0, b1):
        if S["break_adjust"] == "four_annual_mean":
            return ((L[a1] - L[a0]) + (L[b1] - L[b0])) / 4.0
        if S["break_adjust"] == "two_year_changes_mean":
            return ((L[a1] - L[a0]) + (L[b1] - L[b0])) / 2.0
        return L[b0] - L[a1]  # none: the observed 1982-83 (2002-03) change
    p1 = (L[1982] - L[1979]) + adj(1980, 1982, 1983, 1985) + (L[1989] - L[1983])
    p2 = L[2000] - L[1989]
    p3 = (L[2002] - L[2000]) + adj(2000, 2002, 2003, 2005) + (L[2007] - L[2003])
    return {"1979-89": p1, "1989-2000": p2, "2000-07": p3,
            "1979-89 unadjusted": L[1989] - L[1979], "2000-07 unadjusted": L[2007] - L[2000]}


def changes_occ_level(emp, occs, psh, S):
    """Switch adjust_level=occupations: the break adjustment made on each occupation's log share
    (occupations with a share in every year used), then the adjusted shares are put in bins."""
    sh = {}
    for y, g in emp.groupby("year"):
        s = g.set_index("occ1990dd")["emp"]
        tot = s.sum() if S["share_denominator"] == "all_occupations" else s.reindex(occs).fillna(0).sum()
        sh[y] = s.reindex(occs).fillna(0).to_numpy() / tot
    with np.errstate(divide="ignore"):
        L = {y: np.log(v) for y, v in sh.items()}
    d = changes(L, S)
    out = {}
    for k, base in [("1979-89", 1979), ("1989-2000", 1989), ("2000-07", 2000)]:
        end_log = L[base] + d[k]
        ok = np.isfinite(end_log) & np.isfinite(L[base])
        end = np.where(ok, np.exp(np.where(ok, end_log, 0)), 0)
        start = np.where(ok, sh[base], 0)
        out[k] = np.log(end @ psh) - np.log(start @ psh)
    out["1979-89 unadjusted"] = np.log(sh[1989] @ psh) - np.log(sh[1979] @ psh)
    out["2000-07 unadjusted"] = np.log(sh[2007] @ psh) - np.log(sh[2000] @ psh)
    return out


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    inputs = a[0]
    out = a[1] if len(a) > 1 else os.path.join(HERE, "..", "out")
    sfile = a[2] if len(a) > 2 else os.path.join(HERE, "settings.json")
    S = json.load(open(sfile))
    os.makedirs(out, exist_ok=True)
    maps, counts = oc.build_maps(need(os.path.join(inputs, "autor", "morg-prep.zip")))
    emp, rank, infos = occ_shares(inputs, S, maps)
    occs, psh = percentile_weights(rank, S["n_bins"])
    if S["adjust_level"] == "occupations":
        ch = changes_occ_level(emp, occs, psh, S)
    else:
        ch = changes(log_bin_shares(emp, occs, psh, S), S)
    x = np.arange(1, S["n_bins"] + 1, dtype=float)
    lw = lowess_stata if S["lowess"] == "stata" else lowess_sm
    curves = pd.DataFrame({"percentile": x.astype(int)})
    stats = []
    for k, y in ch.items():
        fit = lw(x, y, S["bandwidth"])
        curves[k + " raw"] = y
        curves[k + " smoothed"] = fit
        q = quad_fit(x, y)
        stats.append({"series": k, "lowess_r2": lowess_r2(y, fit), **q})
    curves.to_csv(os.path.join(out, "figE_curves.tsv"), sep="\t", index=False, float_format="%.6f")
    pd.DataFrame(stats).to_csv(os.path.join(out, "fit_stats.tsv"), sep="\t", index=False, float_format="%.6f")
    pd.DataFrame(infos).to_csv(os.path.join(out, "samples.tsv"), sep="\t", index=False)
    rank.assign(in_ranking=True).to_csv(os.path.join(out, "rank_1979.tsv"), sep="\t", index=False, float_format="%.6f")
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("choice\tvalue\twhere in the paper\n")
        for k, v in S.items():
            if k.startswith("_") or k.endswith("_where") or k.endswith("_options"):
                continue
            f.write(f"{k}\t{v}\t{S.get(k + '_where', S.get(k.split('_')[0] + '_where', ''))}\n")
    with open(os.path.join(out, "crosswalk_counts.tsv"), "w") as f:
        for k, v in counts.items():
            f.write(f"{k}\t{v}\n")
    print(pd.DataFrame(stats).to_string(index=False))


if __name__ == "__main__":
    main()
