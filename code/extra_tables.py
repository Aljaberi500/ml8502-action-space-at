"""Appendix tables and extra macros (validation thresholds, TTL ablation, single actions)."""
import json

import numpy as np

from common import OUT, ROOT

FIG = ROOT / "proposal" / "figures"
NAMES = {"clean": "MLP, clean", "pgd_at_q": r"PGD-AT, $\epsilon^\star/4$", "pgd_at": r"PGD-AT, $\epsilon^\star$",
         "fs_con_at": "Constrained FS-AT", "action_at": "Action-AT (ours)", "action_at_L": "Action-AT, large (ours)"}
ORDER = list(NAMES)
BUD = ["small", "medium", "large"]
macros = []
nc = lambda n, v: macros.append(rf"\newcommand{{\{n}}}{{{v}}}")


def ms(a):
    a = np.asarray(a) * 100
    return f"{a.mean():.1f}" + (rf"\,$\pm$\,{a.std(ddof=1):.1f}" if len(a) > 1 else "")


def runs(R, k):
    return [r for r in R["runs"] if r["kind"] == k]


# ---- validation-calibrated thresholds + novel test records -------------------
R = json.loads((OUT / "pilot.json").read_text())
for extra in sorted(OUT.glob("pilot_extra_*.json")):
    R["runs"] += json.loads(extra.read_text())["runs"]
rows = []
for k in ORDER:
    rr = runs(R, k)
    if not rr:
        continue
    g = lambda f: [f(r) for r in rr]
    rows.append(" & ".join([NAMES[k], ms(g(lambda r: r["clean"]["val"]["fpr"])), ms(g(lambda r: r["clean"]["val"]["tpr"])),
                            *[ms(g(lambda r, b=b: r["attacks"][b]["val"]["robust_tpr"])) for b in ("medium", "large")],
                            ms(g(lambda r: r["clean"]["test"]["tpr_novel"])), ms(g(lambda r: r["clean"]["test"]["fpr_novel"]))]) + r" \\")
rf = R.get("rf")
if rf:
    p = lambda x: f"{100 * x:.1f}"
    rows.insert(0, " & ".join([r"RF, clean$^\dagger$", p(rf["clean"]["val"]["fpr"]), p(rf["clean"]["val"]["tpr"]),
                               p(rf["attacks"]["medium"]["val"]["robust_tpr_grid"]), p(rf["attacks"]["large"]["val"]["robust_tpr_grid"]),
                               p(rf["clean"]["test"]["tpr_novel"]), p(rf["clean"]["test"]["fpr_novel"])]) + r" \\")
val = r"""Thresholds set for 1\% FPR on the validation split give the test FPRs below, so the main text fixes the
operating point on benign test flows instead. The last two columns repeat the main metric on the """ + \
    f"{R['info']['test_novel_rows']:,}" + r""" test records that do not occur in the training partition.
\begin{center}\small
\begin{tabular}{@{}lcccccc@{}}
\toprule
 & \multicolumn{4}{c}{Validation threshold} & \multicolumn{2}{c}{Novel test records, test threshold} \\
\cmidrule(lr){2-5}\cmidrule(l){6-7}
Detector & test FPR & clean TPR & robust (medium) & robust (large) & clean TPR & FPR \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{center}"""
(FIG / "table_val.tex").write_text(val)

# ---- TTL-free ablation --------------------------------------------------------
p = OUT / "pilot_nottl.json"
if p.exists():
    T = json.loads(p.read_text())
    rows = []
    if T.get("rf"):
        q = lambda x: f"{100 * x:.1f}"
        rows.append(" & ".join([r"RF, clean$^\dagger$", q(T["rf"]["clean"]["test"]["tpr"]),
                                *[q(T["rf"]["attacks"][b]["test"]["robust_tpr_grid"]) for b in BUD]]) + r" \\")
    for k in ORDER:
        rr = runs(T, k)
        if not rr:
            continue
        g = lambda f: [f(r) for r in rr]
        rows.append(" & ".join([NAMES[k], ms(g(lambda r: r["clean"]["test"]["tpr"])),
                                *[ms(g(lambda r, b=b: r["attacks"][b]["test"]["robust_tpr"])) for b in BUD]]) + r" \\")
        if k in ("clean", "action_at"):
            K = "Clean" if k == "clean" else "Act"
            nc(f"T{K}Tpr", f"{100 * np.mean(g(lambda r: r['clean']['test']['tpr'])):.1f}")
            nc(f"T{K}L", f"{100 * np.mean(g(lambda r: r['attacks']['large']['test']['robust_tpr'])):.1f}")
    n = max(len(runs(T, k)) for k in ORDER)
    ttl = (r"Same protocol as \cref{tab:pilot} with \ft{sttl}, \ft{dttl} and \ft{ct\_state\_ttl} removed (" + str(n) +
           r" seeds). TPR (\%) at 1\% test FPR." + "\n" + r"""\begin{center}\small
\begin{tabular}{@{}lcccc@{}}
\toprule
 & Clean & \multicolumn{3}{c}{Action-space attack} \\
\cmidrule(l){3-5}
Detector & TPR & small & medium & large \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{center}""")
else:
    ttl = r"\emph{Pending.}"
(FIG / "table_ttl.tex").write_text(ttl)

# ---- single fixed actions -----------------------------------------------------
p = OUT / "single_actions.json"
if p.exists():
    S = json.loads(p.read_text())
    acts = [k for k in S["rf"] if k != "tau"]
    lab = lambda k: r"$\Delta t{=}%s$\,s, $b{=}%s$, $k{=}%s$" % tuple(x.strip() for x in k.strip("()").split(","))
    rows = [" & ".join([lab(a), f"{100 * S['rf'][a]['tpr']:.1f}", f"{100 * S['mlp'][a]['tpr']:.1f}"]) + r" \\" for a in acts]
    nc("SAclean", f"{100 * S['rf']['(0, 0, 0)']['tpr']:.1f}")
    nc("SAdelay", f"{100 * S['rf']['(0.01, 0, 0)']['tpr']:.1f}")
    nc("SAmlpDelay", f"{100 * S['mlp']['(0.01, 0, 0)']['tpr']:.1f}")
    gen = S["rf"]["(0.01, 0, 0)"]["per_category"].get("Generic")
    gen0 = S["rf"]["(0, 0, 0)"]["per_category"].get("Generic")
    nc("SAgeneric", f"{100 * gen:.1f}"); nc("SAgenericClean", f"{100 * gen0:.1f}")
    single = (r"One action applied to every malicious test flow (seed 0, no search). TPR (\%) at 1\% test FPR." + "\n" +
              r"""\begin{center}\small
\begin{tabular}{@{}lcc@{}}
\toprule
Action & Random forest & MLP, clean \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{center}""")
else:
    single = r"\emph{Pending.}"
(FIG / "table_single.tex").write_text(single)

# ---- duration artifact -----------------------------------------------------------
from common import load_split
d = load_split("train")
a, n = d[d.label == 1], d[d.label == 0]
nc("DurAttMed", f"{1e6 * a.dur.median():.0f}")          # microseconds
nc("DurBenMed", f"{1e3 * n.dur.median():.1f}")          # milliseconds
nc("DurAttSub", f"{100 * (a.dur < 1e-3).mean():.0f}")
nc("DurBenSub", f"{100 * (n.dur < 1e-3).mean():.0f}")

# ---- audit macros --------------------------------------------------------------
A = json.loads((OUT / "audit.json").read_text())
nc("TTLacc", f"{100 * A['ttl_only_depth3_tree_test_acc']:.1f}")
nc("Majacc", f"{100 * A['majority_class_test_acc']:.1f}")
(FIG / "numbers_extra.tex").write_text("\n".join(macros) + "\n")
print("\n".join(macros))
