"""Steps of the CEES chain in "The Rise of Robots in China" (Cheng, Jia, Li and Li, 2019).

From a firm file of the 2016 CEES wave to:
  - the share of firms that used robots in 2015 (p. 80),
  - the Figure 3A estimate: robot use (1/0) on standardized log workers, with province and
    industry fixed effects, OLS, robust standard errors (p. 81-82, Figure 3 note, Table 2 note).
Every open choice is read from settings.json. Our code, never run on the authors' data.
"""
import json
import os
import sys

import numpy as np
import pandas as pd


def load_settings(path):
    with open(path) as f:
        return json.load(f)


def choice(settings, key):
    return settings[key]["value"]


def read_table(path):
    if not os.path.exists(path):
        sys.exit(f"STOP: input file not found: {path}")
    if path.endswith(".dta"):
        return pd.read_stata(path, convert_categoricals=False)
    if path.endswith(".tsv"):
        return pd.read_csv(path, sep="\t")
    return pd.read_csv(path)


def robot_share(firms, settings):
    """Unweighted share of firms answering yes to the robot question (p. 80)."""
    col = settings["columns"]["robot_use"]
    y = firms[col]
    if y.isna().any():
        sys.exit(f"STOP: {int(y.isna().sum())} blank answers to the robot question; the paper reports none")
    bad = ~y.isin([0, 1])
    if bad.any():
        sys.exit(f"STOP: robot question has values other than 0 and 1: {sorted(y[bad].unique())[:5]}")
    w = settings["weights"]["value"]
    if w:
        return float(np.average(y, weights=firms[w])), int(len(y)), int(y.sum())
    return float(y.mean()), int(len(y)), int(y.sum())


def industry_groups(firms, concordance, settings):
    code = firms[settings["columns"]["industry_code"]]
    cic2 = (pd.to_numeric(code, errors="coerce") // 100).astype("Int64")
    grouping = choice(settings, "industry_grouping")
    if grouping == "cic2":
        return cic2.astype("string")
    if grouping == "ifr12":
        m = dict(zip(concordance["cic2"].astype(int), concordance["ifr12"]))
        out = cic2.map(lambda c: m.get(int(c)) if pd.notna(c) else None)
        unmapped = cic2.notna() & out.isna()
        if unmapped.any():
            sys.exit(f"STOP: industry codes outside the concordance: {sorted(cic2[unmapped].unique())[:10]}")
        return out.astype("string")
    sys.exit(f"STOP: unknown industry_grouping {grouping}")


def prepare(firms, concordance, settings):
    """Build y, z (standardized log workers), province and industry; report every drop."""
    c = settings["columns"]
    d = pd.DataFrame({
        "firm_id": firms[c["firm_id"]],
        "y": pd.to_numeric(firms[c["robot_use"]], errors="coerce"),
        "province": firms[c["province"]].astype("string"),
        "industry": industry_groups(firms, concordance, settings),
    })
    workers = pd.to_numeric(firms[c["workers"]], errors="coerce")
    drops = {
        "workers blank": int(workers.isna().sum()),
        "workers zero or negative": int((workers <= 0).sum()),
    }
    d["lnw"] = np.log(workers.where(workers > 0))
    if settings["weights"]["value"]:
        d["w"] = pd.to_numeric(firms[settings["weights"]["value"]], errors="coerce")
    else:
        d["w"] = 1.0
    est = d["y"].notna() & d["lnw"].notna() & d["province"].notna() & d["industry"].notna() & d["w"].notna()
    drops["province blank"] = int(d["province"].isna().sum())
    drops["industry blank"] = int(d["industry"].isna().sum())
    drops["any reason"] = int((~est).sum())
    over = choice(settings, "standardize_over")
    if over == "fe_residual":
        # second reading of the Figure 3 axis "log Workers 2015 (residual)": standardize the part of log workers
        # left after the province and industry fixed effects, over the regression sample (added at the second check)
        e = d.loc[est].reset_index(drop=True)
        e["z"] = e["lnw"]
        F = design(e)[0][:, 1:]
        sw = np.sqrt(e["w"].to_numpy(float))
        lnw = e["lnw"].to_numpy(float)
        r = lnw - F @ np.linalg.lstsq(F * sw[:, None], lnw * sw, rcond=None)[0]
        e["z"] = r / r.std(ddof=1)
        return e, drops, {"mean_lnw": float(lnw.mean()), "sd_lnw": float(r.std(ddof=1)), "n_std": len(e)}
    if over not in ("all_nonmissing", "estimation_sample"):
        sys.exit(f"STOP: unknown standardize_over {over}")
    base = d["lnw"].notna() if over == "all_nonmissing" else est
    mu = d.loc[base, "lnw"].mean()
    sd = d.loc[base, "lnw"].std(ddof=1)
    d["z"] = (d["lnw"] - mu) / sd
    return d.loc[est].reset_index(drop=True), drops, {"mean_lnw": mu, "sd_lnw": sd, "n_std": int(base.sum())}


def design(d):
    """Regressor z, a constant, and province and industry dummies (first level of each left out)."""
    X = [d["z"].to_numpy(float), np.ones(len(d))]
    names = ["z", "const"]
    for fe in ["province", "industry"]:
        levels = sorted(d[fe].unique())
        for lv in levels[1:]:
            X.append((d[fe] == lv).to_numpy(float))
            names.append(f"{fe}={lv}")
    return np.column_stack(X), names


def ols_robust(y, X, w, se_type):
    sw = np.sqrt(w)
    Xw, yw = X * sw[:, None], y * sw
    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    b = XtX_inv @ Xw.T @ yw
    e = yw - Xw @ b
    meat = (Xw * e[:, None]).T @ (Xw * e[:, None])
    V = XtX_inv @ meat @ XtX_inv
    n, k = X.shape
    k = np.linalg.matrix_rank(Xw)
    if se_type == "HC1":
        V = V * n / (n - k)
    elif se_type != "HC0":
        sys.exit(f"STOP: unknown se_type {se_type}")
    return b, np.sqrt(np.diag(V)), n, k


def figure3a(d, settings):
    X, names = design(d)
    b, se, n, k = ols_robust(d["y"].to_numpy(float), X, d["w"].to_numpy(float), choice(settings, "se_type"))
    return {"beta": float(b[0]), "se": float(se[0]), "n": n, "k": k}


def binned(d, settings):
    """Dots of the binned scatter: residuals of z and y on the fixed effects (Frisch-Waugh), equal-count bins."""
    X, _ = design(d)
    F = X[:, 1:]
    w = d["w"].to_numpy(float)
    sw = np.sqrt(w)

    def resid(v):
        coef = np.linalg.lstsq(F * sw[:, None], v * sw, rcond=None)[0]
        return v - F @ coef

    rz = resid(d["z"].to_numpy(float))
    ry = resid(d["y"].to_numpy(float))
    nb = choice(settings, "n_bins")
    bins = pd.qcut(pd.Series(rz).rank(method="first"), nb, labels=False)
    out = pd.DataFrame({"bin": bins, "rz": rz, "ry": ry}).groupby("bin").mean().reset_index()
    slope = float(np.polyfit(rz, ry, 1, w=sw)[0])
    return out, slope
