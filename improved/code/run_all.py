"""Run the whole chain: python3 code/run_all.py <inputs folder> [<out folder>]

The inputs folder holds the CEES 2016 firm file (name in settings.json) and the concordance
cic2_to_ifr12.tsv. Writes results.txt, checks.txt, choices.tsv and binned_fig3a.tsv to the out folder.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline as P  # noqa: E402


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "out")
    os.makedirs(out, exist_ok=True)
    s = P.load_settings(os.path.join(HERE, "settings.json"))
    firms = P.read_table(os.path.join(inp, s["firm_file"]))
    conc = P.read_table(os.path.join(inp, s["concordance_file"]))

    share, n_all, n_yes = P.robot_share(firms, s)
    d, drops, std = P.prepare(firms, conc, s)
    fig = P.figure3a(d, s)
    bins, slope = P.binned(d, s)

    with open(os.path.join(out, "results.txt"), "w") as f:
        f.write(f"share of firms using robots in 2015: {share:.4f} ({n_yes} of {n_all})\n")
        f.write(f"Figure 3A beta (per sd of log workers): {fig['beta']:.4f} se {fig['se']:.4f} "
                f"({P.choice(s, 'se_type')}), n {fig['n']}, columns {fig['k']}\n")
        f.write(f"standardization: mean ln workers {std['mean_lnw']:.4f}, sd {std['sd_lnw']:.4f}, over {std['n_std']} firms\n")
    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write(f"firms in file\t{len(firms)}\n")
        for k, v in drops.items():
            f.write(f"dropped from regression: {k}\t{v}\n")
        f.write(f"regression sample\t{fig['n']}\n")
        ok = abs(slope - fig["beta"]) < 1e-8
        f.write(f"slope of binned residuals vs beta\t{slope:.10f}\t{fig['beta']:.10f}\t{'passed' if ok else 'FAILED'}\n")
        dropped = len(firms) - fig["n"]
        ok2 = dropped == drops["any reason"]
        f.write(f"firms left out vs firms with any blank\t{dropped}\t{drops['any reason']}\t{'passed' if ok2 else 'FAILED'}\n")
    bins.to_csv(os.path.join(out, "binned_fig3a.tsv"), sep="\t", index=False, float_format="%.5f")
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("choice\tvalue\twhere in the paper\n")
        for k, v in s.items():
            if isinstance(v, dict) and "value" in v:
                f.write(f"{k}\t{v['value']}\t{v['where']}\n")
        for k, v in s["columns"].items():
            if not k.startswith("_"):
                f.write(f"column {k}\t{v}\treal CEES name not known\n")
    print(open(os.path.join(out, "results.txt")).read(), end="")


if __name__ == "__main__":
    main()
