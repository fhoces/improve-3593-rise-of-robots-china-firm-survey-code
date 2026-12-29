"""Made-up firm files shaped like the CEES 2016 wave as the paper describes it (p. 79-80, Appendix Table 1).

python3 test/make_fake.py <out folder> <n firms> <seed>

Two provinces, 20 county-level districts each, 26 prefectures, firms with a 4-digit industry code,
a 2015 worker count (a few blanks and one zero), assets (blanks), the robot question (1/0, no blanks).
Robot use depends on the firm's industry, its province and its log workers with a known slope per
standard deviation (written to truth.json). The numbers here are our own, not the paper's.
"""
import json
import os
import shutil
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))

# Our own made-up values (none is a printed result of the paper).
TRUE_BETA_PER_SD = 0.05
MEDIAN_WORKERS = 150
LOG_SD_WORKERS = 1.6


def make(out, n, seed):
    rng = np.random.default_rng(seed)
    conc = pd.read_csv(os.path.join(HERE, "..", "inputs", "cic2_to_ifr12.tsv"), sep="\t")
    groups = sorted(conc["ifr12"].unique())
    # industry: size shift and robot base rate, tied together so that leaving out industry biases the slope
    size_shift = {g: s for g, s in zip(groups, np.linspace(-0.8, 0.8, len(groups)))}
    base_rate = {g: 0.16 + 0.15 * (s + 0.8) / 1.6 for g, s in size_shift.items()}
    prov_names = ["Guangdong", "Hubei"]
    prov_shift = {"Guangdong": 0.03, "Hubei": -0.02}
    prefectures = {"Guangdong": [f"GD{i:02d}" for i in range(15)], "Hubei": [f"HB{i:02d}" for i in range(11)]}

    rows = []
    prov = rng.choice(prov_names, size=n, p=[0.55, 0.45])
    for i in range(n):
        p = prov[i]
        dist = int(rng.integers(0, 20))
        pref = prefectures[p][dist % len(prefectures[p])]
        cic2 = int(rng.choice(conc["cic2"]))
        g = conc.loc[conc["cic2"] == cic2, "ifr12"].iloc[0]
        lnw = np.log(MEDIAN_WORKERS) + size_shift[g] + LOG_SD_WORKERS * rng.standard_normal()
        rows.append(dict(firm_id=f"{'44' if p == 'Guangdong' else '42'}{dist:02d}{i:05d}", province=p, prefecture=pref,
                         district=f"{p[:2].upper()}-D{dist:02d}", cic4=cic2 * 100 + int(rng.integers(10, 99)),
                         lnw=lnw, g=g))
    d = pd.DataFrame(rows)
    sd = d["lnw"].std(ddof=1)
    z = (d["lnw"] - d["lnw"].mean()) / sd
    prob = np.array([base_rate[g] for g in d["g"]]) + d["province"].map(prov_shift).to_numpy() + TRUE_BETA_PER_SD * z
    prob = np.clip(prob, 0.0, 1.0)
    d["use_robots_2015"] = (rng.random(n) < prob).astype(int)
    d["workers_2015"] = np.round(np.exp(d["lnw"])).clip(lower=1).astype("float")
    d["assets_2015"] = np.round(np.exp(d["lnw"] + 2.5 + rng.standard_normal(n)), 1)
    # blanks, as in Appendix Table 1 (some firms without a worker count or assets)
    n_blank_w = max(3, n // 200)
    blank_w = rng.choice(n, size=n_blank_w, replace=False)
    d.loc[blank_w, "workers_2015"] = np.nan
    rest = np.setdiff1d(np.arange(n), blank_w)
    zero_w = rng.choice(rest, size=1, replace=False)
    d.loc[zero_w, "workers_2015"] = 0.0
    d.loc[rng.choice(n, size=max(4, n // 120), replace=False), "assets_2015"] = np.nan
    # sorted by district, as a survey file usually is
    d = d.sort_values(["province", "district", "firm_id"]).reset_index(drop=True)
    cols = ["firm_id", "province", "prefecture", "district", "cic4", "workers_2015", "assets_2015", "use_robots_2015"]
    os.makedirs(out, exist_ok=True)
    d[cols].to_csv(os.path.join(out, "firms_2016.csv"), index=False)
    shutil.copy(os.path.join(HERE, "..", "inputs", "cic2_to_ifr12.tsv"), out)
    truth = dict(n=n, n_yes=int(d["use_robots_2015"].sum()), n_blank_workers=int(n_blank_w), n_zero_workers=1,
                 n_regression=int(n - n_blank_w - 1), true_beta_per_sd=TRUE_BETA_PER_SD, seed=seed)
    with open(os.path.join(out, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    return truth


if __name__ == "__main__":
    print(make(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
