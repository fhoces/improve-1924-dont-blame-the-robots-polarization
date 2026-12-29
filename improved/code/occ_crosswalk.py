"""CPS occupation codes to the consistent occ1990dd codes, following the programs that the authors cite
(Autor's May/ORG prep programs, which use Dorn's crosswalks). Every code list is read at run time from
the published program files and crosswalk tables in <inputs>/autor/morg-prep.zip; nothing is typed here."""
import io
import re
import zipfile

import numpy as np
import pandas as pd

PREFIX = "morg-prep/"


def _read(z, name):
    return z.read(PREFIX + name).decode("latin-1")


def _strip_comments(txt):
    txt = re.sub(r"/\*.*?\*/", " ", txt, flags=re.S)
    return "\n".join(l for l in txt.splitlines() if not l.strip().startswith("*"))


def _stata_cond_to_mask(df, cond):
    """Evaluate a Stata condition made of ==, >=, <=, >, <, |, & and parentheses on the columns of df."""
    expr = cond.strip().rstrip(";")
    if not re.fullmatch(r"[\sA-Za-z0-9_=<>|&()]+", expr):
        raise ValueError("unexpected Stata condition: " + cond)
    return df.eval(expr, engine="python").astype(bool).to_numpy()


def _apply_replaces(df, txt, target, valvar=None):
    """Apply each 'replace <target>=<value> if <cond>' line, in order, as Stata would."""
    n = 0
    for line in _strip_comments(txt).replace(";", "\n").splitlines():
        m = re.match(r"\s*replace\s+" + target + r"\s*=\s*(\d+)\s+if\s+(.+)$", line)
        if not m:
            continue
        mask = _stata_cond_to_mask(df, m.group(2))
        df.loc[mask, target] = int(m.group(1))
        n += 1
    return n


def _mgmt_blocks(txt):
    txt = _strip_comments(txt)
    i = txt.index("if `1'<=2002")
    return txt[:i], txt[i:]


def build_maps(zip_path):
    """Return {scheme: DataFrame(occ, occ1990dd)} for the four CPS coding schemes used in 1979-2007."""
    z = zipfile.ZipFile(zip_path)
    conv = _strip_comments(_read(z, "morg-convert-occ1990dd.do"))
    mg_post, mg_pre = _mgmt_blocks(_read(z, "adjust_occ_mgmt.do"))
    maps, counts = {}, {}
    for scheme, cw, adj in [("1973-1982", "cps-1971-1982-crosswalk.dta", "adjust_occ1970_occ1990dd.do"),
                            ("1983-1991", "cps-1983-1991-crosswalk.dta", "adjust_occ1980_occ1990dd.do"),
                            ("1992-1994", "cps-1992-1994-crosswalk.dta", "adjust_occ1990_occ1990dd.do"),
                            ("1995-2002", "cps-1995-2002-crosswalk.dta", "adjust_occ1990_occ1990dd.do")]:
        d = pd.read_stata(io.BytesIO(z.read(PREFIX + cw)), convert_categoricals=False)[["occ", "occ1990"]]
        d = d.astype("int64")
        if scheme != "1973-1982":
            d = d[d.occ != 905]  # the program drops the military code before the merge
        d["occ1990dd"] = d["occ1990"]
        counts[scheme] = _apply_replaces(d, _read(z, adj), "occ1990dd")
        counts[scheme + " mgmt"] = _apply_replaces(d, mg_pre, "occ1990dd")
        maps[scheme] = d[["occ", "occ1990dd"]].reset_index(drop=True)
    # 2003 on: codes divided by 10, 1 percent codes moved to 5 percent codes, then census 2000 -> 1990
    rec = []
    for line in conv.splitlines():
        m = re.match(r"\s*replace\s+occ2000\s*=\s*(\d+)\s+if\s+(.+?);", line)
        if m:
            for a in re.findall(r"occ2000_1pct\s*==\s*(\d+)", m.group(2)):
                rec.append((int(a), int(m.group(1))))
    c = pd.read_stata(io.BytesIO(z.read(PREFIX + "census-2000-1990.dta")), convert_categoricals=False)
    c = c[["occ2000", "occ1990"]].drop_duplicates("occ2000").astype("int64")
    maps["2003-2009 recode"] = pd.DataFrame(rec, columns=["occ2000_1pct", "occ2000"])
    d = c.rename(columns={"occ2000": "occ"}).copy()
    d["occ1990dd"] = d["occ1990"]
    counts["2003-2009"] = _apply_replaces(d, _read(z, "adjust_occ2000_occ1990dd.do"), "occ1990dd")
    counts["2003-2009 mgmt"] = _apply_replaces(d, mg_post, "occ1990dd")
    maps["2003-2009"] = d[["occ", "occ1990dd"]].reset_index(drop=True)
    return maps, counts


def scheme_of(year):
    if year <= 1982:
        return "1973-1982"
    if year <= 1991:
        return "1983-1991"
    if year <= 1994:
        return "1992-1994"
    if year <= 2002:
        return "1995-2002"
    return "2003-2009"


def to_occ1990dd(occ, year, maps):
    """occ: array of CPS codes of one year. Returns occ1990dd (NaN where unknown or dropped)."""
    occ = pd.Series(np.asarray(occ, dtype="float64"))
    s = scheme_of(year)
    if s == "2003-2009":
        occ = np.floor(occ / 10)
        r = maps["2003-2009 recode"].set_index("occ2000_1pct")["occ2000"]
        occ = occ.map(lambda v: r.get(v, v))
    m = maps[s].set_index("occ")["occ1990dd"]
    out = occ.map(m).astype("float64")
    out[out == 999] = np.nan  # unknown occupation, dropped by the program
    return out.to_numpy()
