"""Tests of the CEES chain on made-up files, and planted errors that must fail.

python3 test/run_tests.py <scratch folder>

T1 share; T2 fixed-effects algebra and HC1 se against an independent statsmodels regression;
T3 recovery of a known slope on 20,000 made-up firms; T4 the 1,115-firm made-up file end to end;
T5 printed values of Appendix Table 1 (the only place printed numbers appear).
P1 to P4: errors planted in copies of code/pipeline.py; each must make at least one test fail.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")
sys.path.insert(0, HERE)
import make_fake  # noqa: E402


def load_pipeline(path):
    spec = importlib.util.spec_from_file_location(f"pipeline_{abs(hash(path))}", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_tests(P, small, large):
    s = P.load_settings(os.path.join(CODE, "settings.json"))
    res = {}
    # T1 share on the 1,115-firm file
    firms = pd.read_csv(os.path.join(small, "firms_2016.csv"))
    conc = pd.read_csv(os.path.join(small, "cic2_to_ifr12.tsv"), sep="\t")
    truth = json.load(open(os.path.join(small, "truth.json")))
    share, n_all, n_yes = P.robot_share(firms, s)
    res["T1 share = ones / all answers"] = (n_all == truth["n"] and n_yes == truth["n_yes"]
                                            and abs(share - truth["n_yes"] / truth["n"]) < 1e-12,
                                            f"{share:.6f} vs {truth['n_yes'] / truth['n']:.6f}, n {n_all} vs {truth['n']}")
    # T2 algebra against an independent regression with full dummies
    d, drops, _ = P.prepare(firms, conc, s)
    fig = P.figure3a(d, s)
    ind = firms.copy()
    ind["cic2"] = ind["cic4"] // 100
    ind = ind.merge(conc, on="cic2", how="left")
    ind = ind[ind["workers_2015"] > 0].copy()
    ind["lnw"] = np.log(ind["workers_2015"])
    ind["zz"] = (ind["lnw"] - ind["lnw"].mean()) / ind["lnw"].std(ddof=1)
    ref = smf.ols("use_robots_2015 ~ zz + C(province) + C(ifr12)", data=ind).fit(cov_type="HC1")
    ok = abs(fig["beta"] - ref.params["zz"]) < 1e-8 and abs(fig["se"] - ref.bse["zz"]) < 1e-8 and fig["n"] == int(ref.nobs)
    res["T2 beta and HC1 se = statsmodels full dummies"] = (ok, f"{fig['beta']:.8f}/{fig['se']:.8f} vs "
                                                            f"{ref.params['zz']:.8f}/{ref.bse['zz']:.8f}, n {fig['n']} vs {int(ref.nobs)}")
    # T4 shape: counts of drops
    ok = (drops["workers blank"] == truth["n_blank_workers"] and drops["workers zero or negative"] == truth["n_zero_workers"]
          and fig["n"] == truth["n_regression"])
    res["T4 1,115-firm file: drops and regression n"] = (ok, f"blank {drops['workers blank']}, zero "
                                                          f"{drops['workers zero or negative']}, n {fig['n']} vs {truth['n_regression']}")
    _, slope = P.binned(d, s)
    res["T4b binned-plot slope = beta"] = (abs(slope - fig["beta"]) < 1e-8, f"{slope:.8f} vs {fig['beta']:.8f}")
    # T3 recovery on 20,000 firms
    firmsL = pd.read_csv(os.path.join(large, "firms_2016.csv"))
    truthL = json.load(open(os.path.join(large, "truth.json")))
    dL, _, _ = P.prepare(firmsL, conc, s)
    figL = P.figure3a(dL, s)
    gap = abs(figL["beta"] - truthL["true_beta_per_sd"])
    res["T3 recovery of known slope within 3 se"] = (gap < 3 * figL["se"], f"{figL['beta']:.4f} (se {figL['se']:.4f}) vs true "
                                                     f"{truthL['true_beta_per_sd']}")
    return res


def t5_printed():
    """Appendix Table 1: Use Robots N 1115, mean 0.086, sd 0.281 (printed values, test only).
    Look for whole counts of robot users k whose unweighted 0/1 mean and sd (n-1) round to the printed pair."""
    n, mean_p, sd_p = 1115, 0.086, 0.281
    ks = []
    for k in range(n + 1):
        m = k / n
        sd = np.sqrt(m * (1 - m) * n / (n - 1))
        if round(m, 3) == mean_p and round(sd, 3) == sd_p:
            ks.append((k, m, sd))
    msg = "; ".join(f"{k} firms: mean {m:.4f}, sd {sd:.4f}" for k, m, sd in ks) or "no whole count fits"
    return bool(ks), msg + f" (printed {mean_p}, {sd_p})"


MUTATIONS = {
    "P1 no standardization": ('d["z"] = (d["lnw"] - mu) / sd', 'd["z"] = d["lnw"]'),
    "P2 industry fixed effects dropped": ('for fe in ["province", "industry"]:', 'for fe in ["province"]:'),
    "P3 blank worker counts read as 1 worker": ('d["lnw"] = np.log(workers.where(workers > 0))',
                                                 'd["lnw"] = np.log(workers.fillna(1).where(workers.fillna(1) > 0))'),
    "P4 share over firms with a worker count": ('    y = firms[col]\n',
                                                 '    y = firms.loc[firms[settings["columns"]["workers"]].notna(), col]\n'),
}


def main():
    scratch = sys.argv[1]
    small, large = os.path.join(scratch, "fake1115"), os.path.join(scratch, "fake20000")
    make_fake.make(small, 1115, 20261229)
    make_fake.make(large, 20000, 7)
    lines = []
    all_ok = True
    res = run_tests(load_pipeline(os.path.join(CODE, "pipeline.py")), small, large)
    res["T5 printed Appendix Table 1 sd fits an unweighted mean"] = t5_printed()
    for k, (ok, msg) in res.items():
        lines.append(f"{k}\t{msg}\t{'passed' if ok else 'FAILED'}")
        all_ok &= ok
    src = open(os.path.join(CODE, "pipeline.py")).read()
    for name, (old, new) in MUTATIONS.items():
        assert src.count(old) == 1, f"mutation anchor not found once: {name}"
        mdir = os.path.join(scratch, "mut_" + name.split()[0])
        os.makedirs(mdir, exist_ok=True)
        open(os.path.join(mdir, "pipeline.py"), "w").write(src.replace(old, new))
        r = run_tests(load_pipeline(os.path.join(mdir, "pipeline.py")), small, large)
        failed = [k.split()[0] for k, (ok, _) in r.items() if not ok]
        caught = bool(failed)
        lines.append(f"{name}\tfailing tests: {', '.join(failed) or 'none'}\t{'caught' if caught else 'NOT CAUGHT'}")
        all_ok &= caught
    # the real inputs folder holds no firm file (data restricted): the run must stop with a clear message
    p = subprocess.run([sys.executable, "-I", os.path.join(CODE, "run_all.py"), os.path.join(HERE, "..", "inputs"),
                        os.path.join(scratch, "out_none")], capture_output=True, text=True)
    ok = p.returncode != 0 and "STOP: input file not found" in p.stderr
    lines.append(f"T6 missing firm file stops clearly\t{p.stderr.strip()[:27]}\t{'passed' if ok else 'FAILED'}")
    all_ok &= ok
    out = "\n".join(lines) + f"\nALL {'PASSED' if all_ok else 'NOT PASSED'}\n"
    print(out, end="")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
