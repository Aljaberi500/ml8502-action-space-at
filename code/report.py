"""Aggregate pilot runs (mean +- std over seeds) into the proposal's table and figure."""
import json
import sys

import matplotlib
import numpy as np

matplotlib.use("pdf")
import matplotlib.pyplot as plt

from common import OUT, ROOT

tag = sys.argv[1] if len(sys.argv) > 1 else "pilot"
SFX = "" if tag == "pilot" else f"_{tag}"          # output file suffix
PFX = "" if tag == "pilot" else "Nt"               # macro prefix (TTL-free run)
R = json.loads((OUT / f"{tag}.json").read_text())
for extra in sorted(OUT.glob(f"{tag}_extra_*.json")):   # extra variants run separately, same protocol
    R["runs"] += json.loads(extra.read_text())["runs"]
FIG = ROOT / "proposal" / "figures"
FIG.mkdir(exist_ok=True)

NAMES = {"clean": "MLP, clean", "pgd_at_q": r"PGD-AT, $\epsilon^\star/4$", "pgd_at": r"PGD-AT, $\epsilon^\star$",
         "fs_con_at": "Constrained FS-AT", "action_at": "Action-AT (ours)", "action_at_L": "Action-AT, large (ours)"}
ORDER = ["clean", "pgd_at_q", "pgd_at", "fs_con_at", "action_at", "action_at_L"]
BUD = ["small", "medium", "large"]


def collect(kind, th="test"):
    runs = [r for r in R["runs"] if r["kind"] == kind]
    if not runs:
        return None
    f = lambda g: np.array([g(r) for r in runs]) * 100
    out = {"n": len(runs),
           "clean": f(lambda r: r["clean"][th]["tpr"]),
           "auroc": f(lambda r: r["clean"][th]["auroc"]),
           "val_fpr": f(lambda r: r["clean"]["val"]["fpr"]),
           "val_tpr": f(lambda r: r["clean"]["val"]["tpr"]),
           "novel_clean": f(lambda r: r["clean"][th]["tpr_novel"]),
           "fsu": f(lambda r: r["attacks"]["fs_unconstrained"][th]["robust_tpr"]),
           "fsc": f(lambda r: r["attacks"]["fs_constrained"][th]["robust_tpr"]),
           "train_s": np.array([r["train_seconds"] for r in runs]),
           "attack_s": np.array([r["attack_seconds"] for r in runs])}
    for b in BUD:
        out[b] = f(lambda r: r["attacks"][b][th]["robust_tpr"])
        out[b + "_pgd"] = f(lambda r: r["attacks"][b][th]["robust_tpr_pgd"])
        out[b + "_gridonly"] = f(lambda r: r["attacks"][b][th]["grid_only_evasions"])
        out[b + "_val"] = f(lambda r: r["attacks"][b]["val"]["robust_tpr"])
    for name in ("fs_unconstrained", "fs_constrained"):
        v = [r["attacks"][name][th].get("violations_among_evasions", {}).get("any") for r in runs]
        v = [x for x in v if x is not None]
        out[name + "_viol"] = np.array(v) * 100 if v else np.array([np.nan])
    return out


S = {k: collect(k) for k in ORDER}
S = {k: v for k, v in S.items() if v is not None}
ms = lambda a: f"{a.mean():.1f}" + (rf"\,$\pm$\,{a.std(ddof=1):.1f}" if len(a) > 1 else "")

# ---- main table -------------------------------------------------------------
rf = R.get("rf")
rows = []
if rf:
    p = lambda x: f"{100 * x:.1f}"
    rows.append(" & ".join([r"RF, clean$^\dagger$", p(rf["clean"]["test"]["tpr"]),
                            *[p(rf["attacks"][b]["test"]["robust_tpr_grid"]) for b in BUD], "--", "--"]) + r" \\")
for k, v in S.items():
    cells = [NAMES[k], ms(v["clean"]), *[ms(v[b]) for b in BUD], ms(v["fsu"]), ms(v["fsc"])]
    if k.startswith("action_at"):
        cells = [rf"\textbf{{{c}}}" if i == 0 else c for i, c in enumerate(cells)]
    rows.append(" & ".join(cells) + r" \\")
table = r"""\begin{tabular}{@{}lcccccc@{}}
\toprule
 & Clean & \multicolumn{3}{c}{Action-space attack (ours)} & \multicolumn{2}{c}{Feature-space PGD} \\
\cmidrule(lr){3-5}\cmidrule(l){6-7}
Detector & TPR & small & medium & large & uncon. & constr. \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}"""
(FIG / f"table_main{SFX}.tex").write_text(table)

# ---- Pareto figure ----------------------------------------------------------
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "legend.fontsize": 6,
                     "xtick.labelsize": 6, "ytick.labelsize": 6, "font.family": "serif"})
fig, axes = plt.subplots(1, 2, figsize=(3.3, 1.9), sharey=True)
style = {"pgd_at_q": ("s", "#9ecae1"), "pgd_at": ("s", "#2171b5"), "fs_con_at": ("^", "#6a51a3"),
         "action_at": ("*", "#d94801"), "action_at_L": ("P", "#fd8d3c")}
LABEL = {"pgd_at_q": "PGD-AT, ε*/4", "pgd_at": "PGD-AT, ε*", "fs_con_at": "Constrained FS-AT",
         "action_at": "Action-AT, medium (ours)", "action_at_L": "Action-AT, large (ours)"}
hard = [k for k in style if k in S]
xs = np.concatenate([S[k]["clean"] for k in hard])
ys = np.concatenate([S[k][b] for k in hard for b in ("medium", "large")])
for ax, b in zip(axes, ("medium", "large")):
    for k in hard:
        v = S[k]
        m, c = style[k]
        sd = lambda a: a.std(ddof=1) if v["n"] > 1 else 0
        ax.errorbar(v["clean"].mean(), v[b].mean(), xerr=sd(v["clean"]), yerr=sd(v[b]), fmt=m, color=c,
                    ms=7 if m == "*" else 4, elinewidth=0.6, capsize=1.2, label=LABEL[k])
    ax.set_xlim(np.floor(xs.min() - 1), np.ceil(xs.max() + 1))
    ax.set_ylim(np.floor(ys.min() - 1.5), np.ceil(ys.max() + 1))
    ax.set_title(f"{b} budget")
    ax.set_xlabel("clean TPR @ 1% FPR (%)")
    ax.grid(lw=0.3, alpha=0.5)
axes[0].set_ylabel("robust TPR (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.12),
           handletextpad=0.3, columnspacing=0.8)
fig.subplots_adjust(left=0.15, right=0.98, top=0.88, bottom=0.36, wspace=0.08)
fig.savefig(FIG / f"pareto{SFX}.pdf", bbox_inches="tight", pad_inches=0.01)
fig.savefig(OUT / f"pareto_{tag}_preview.png", dpi=250, bbox_inches="tight", pad_inches=0.01)

# ---- summary for the text ---------------------------------------------------
summ = {"info": R["info"], "rf": rf, "methods": {}}
for k, v in S.items():
    summ["methods"][k] = {key: (round(float(np.nanmean(a)), 2), round(float(np.nanstd(a, ddof=1)) if len(a) > 1 else 0.0, 2))
                          for key, a in v.items() if isinstance(a, np.ndarray)}
    summ["methods"][k]["n"] = v["n"]
(OUT / f"{tag}_summary.json").write_text(json.dumps(summ, indent=1))
print(table)
print(json.dumps(summ["methods"], indent=1))

# ---- LaTeX macros: every number quoted in the text comes from here ----------
KEY = {"clean": "Clean", "pgd_at_q": "PgdQ", "pgd_at": "Pgd", "fs_con_at": "Fscon", "action_at": "Act", "action_at_L": "ActL"}
mac = []
def nc(name, val):
    mac.append(rf"\newcommand{{\{PFX}{name}}}{{{val}}}")
fmt = lambda a: f"{np.nanmean(a):.1f}"
for k, v in S.items():
    K = KEY[k]
    nc(f"R{K}Tpr", fmt(v["clean"])); nc(f"R{K}Auc", fmt(v["auroc"]))
    nc(f"R{K}S", fmt(v["small"])); nc(f"R{K}M", fmt(v["medium"])); nc(f"R{K}L", fmt(v["large"]))
    nc(f"R{K}FsU", fmt(v["fsu"])); nc(f"R{K}FsC", fmt(v["fsc"]))
    nc(f"R{K}ValFpr", fmt(v["val_fpr"])); nc(f"R{K}ValTpr", fmt(v["val_tpr"]))
    nc(f"R{K}NovelTpr", fmt(v["novel_clean"]))
    nc(f"R{K}DropL", f"{np.nanmean(v['clean'] - v['large']):.1f}"); nc(f"R{K}DropM", f"{np.nanmean(v['clean'] - v['medium']):.1f}")
    nc(f"R{K}TrainS", f"{np.mean(v['train_s']):.0f}"); nc(f"R{K}AttackS", f"{np.mean(v['attack_s']):.0f}")
    nc(f"R{K}ViolU", fmt(v["fs_unconstrained_viol"])); nc(f"R{K}ViolC", fmt(v["fs_constrained_viol"]))
    nc(f"R{K}Std", f"{v['clean'].std(ddof=1):.1f}" if v["n"] > 1 else "0.0")
    nc(f"R{K}StdL", f"{v['large'].std(ddof=1):.1f}" if v["n"] > 1 else "0.0")
nc("Nseeds", str(max(v["n"] for v in S.values())))
grid_only = max(float(np.nanmax(v[b + "_gridonly"])) for v in S.values() for b in BUD)
nc("GridOnlyMax", f"{grid_only:.2f}")
vals_fpr = [float(np.nanmean(v["val_fpr"])) for v in S.values()]
nc("ValFprMin", f"{min(vals_fpr):.1f}"); nc("ValFprMax", f"{max(vals_fpr):.1f}")
if rf:
    nc("RRfTpr", f"{100 * rf['clean']['test']['tpr']:.1f}")
    for b, B in zip(BUD, "SML"):
        nc(f"RRf{B}", f"{100 * rf['attacks'][b]['test']['robust_tpr_grid']:.1f}")
    nc("RRfValFpr", f"{100 * rf['clean']['val']['fpr']:.1f}")
inf = R["info"]
for k2, name in [("train_rows_dedup", "NtrainDedup"), ("fit_rows", "Nfit"), ("val_rows", "Nval"),
                 ("test_novel_rows", "NtestNovel"), ("fit_attack", "NfitAttack"), ("fit_normal", "NfitNormal")]:
    nc(name, f"{inf[k2]:,}".replace(",", "{,}"))
nc("EpsStar", f"{inf['eps_matched']:.2f}")
runs_clean = [r for r in R["runs"] if r["kind"] == "clean"]
if runs_clean:
    cost = [r["attacks"]["large"]["test"].get("evasion_cost_median") for r in runs_clean]
    cost = [c for c in cost if c]
    if cost:
        nc("CostDt", f"{np.median([c['dt_s'] for c in cost]):.2f}")
        nc("CostB", f"{np.median([c['b_bytes'] for c in cost]):.0f}")
        nc("CostK", f"{np.median([c['k_pkts'] for c in cost]):.0f}")
total = sum(r["train_seconds"] + r["attack_seconds"] for r in R["runs"]) + (rf.get("seconds", 0) if rf else 0)
nc("PilotMinutes", f"{total / 60:.0f}")
(FIG / f"numbers_{tag}.tex").write_text("\n".join(mac) + "\n")
print(f"wrote {len(mac)} macros")

# ---- decision rule: paired differences (Action-AT minus baseline), 95% CI ------
from scipy import stats

def paired(kind_a, kind_b, key):
    A = {r["seed"]: r for r in R["runs"] if r["kind"] == kind_a}
    B = {r["seed"]: r for r in R["runs"] if r["kind"] == kind_b}
    seeds = sorted(set(A) & set(B))
    get = (lambda r: r["clean"]["test"]["tpr"]) if key == "clean" else (lambda r: r["attacks"][key]["test"]["robust_tpr"])
    d = np.array([get(A[s]) - get(B[s]) for s in seeds]) * 100
    if len(d) < 2:
        return d.mean(), np.nan, np.nan
    h = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    return d.mean(), d.mean() - h, d.mean() + h

verdicts, prow = {}, []
for ours in ("action_at", "action_at_L"):
  for k in ["clean", "pgd_at_q", "pgd_at", "fs_con_at"]:
    if k not in S or ours not in S:
        continue
    for b in BUD:
        c, cl, ch = paired(ours, k, "clean")
        r_, rl, rh = paired(ours, k, b)
        # A dominates B: not significantly worse on either axis, significantly better on one
        a_dom = ch >= 0 and rh >= 0 and (cl > 0 or rl > 0)
        b_dom = cl <= 0 and rl <= 0 and (ch < 0 or rh < 0)
        v = "ours dominates" if a_dom else ("baseline dominates" if b_dom else "neither")
        verdicts[f"{ours}|{k}/{b}"] = v
        tr = "medium" if ours == "action_at" else "large"
        prow.append(rf"{tr} & {NAMES[k]} & {b} & {c:+.1f} [{cl:+.1f}, {ch:+.1f}] & {r_:+.1f} [{rl:+.1f}, {rh:+.1f}] & {v} \\")
ptab = r"""\begin{tabular}{@{}lllccl@{}}
\toprule
Ours trained at & Baseline & Eval.\ budget & $\Delta$ clean TPR & $\Delta$ robust TPR & Verdict \\
\midrule
""" + "\n".join(prow) + r"""
\bottomrule
\end{tabular}"""
(FIG / f"table_pareto{SFX}.tex").write_text(ptab)
summ["verdicts"] = verdicts
(OUT / f"{tag}_summary.json").write_text(json.dumps(summ, indent=1))
n_dom_by = sum(v == "baseline dominates" for k, v in verdicts.items() if k.startswith("action_at|"))
n_dom = sum(v == "ours dominates" for k, v in verdicts.items() if k.startswith("action_at|"))
n_dom_by_L = sum(v == "baseline dominates" for k, v in verdicts.items() if k.startswith("action_at_L|"))
n_dom_L = sum(v == "ours dominates" for k, v in verdicts.items() if k.startswith("action_at_L|"))
with open(FIG / f"numbers_{tag}.tex", "a") as fh:
    for nm, v in [("NdomBy", n_dom_by), ("Ndom", n_dom), ("Ncomp", sum(k.startswith("action_at|") for k in verdicts)),
                  ("NdomByL", n_dom_by_L), ("NdomL", n_dom_L)]:
        fh.write(rf"\newcommand{{\{PFX}{nm}}}{{{v}}}" + "\n")
print(ptab)
