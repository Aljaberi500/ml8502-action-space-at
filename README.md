# Action-Space Adversarial Training for Network Intrusion Detection

ML8502 course project (MBZUAI, Fall 2026), Ali Aljaberi.

- Proposal: `proposal/ML8502_Project_Proposal_Ali_Aljaberi.pdf`
- Full-study report: `report/ML8502_Full_Study_Report_Ali_Aljaberi.pdf`

An attacker who controls the sending host can delay, pad and add packets: continuous
delays and integer-valued padding and packet counts. `code/actionmap.py` is an audited
action-to-feature model that maps these actions to model-consistent UNSW-NB15 flow
features. Gradient search through it (with straight-through rounding) finds a strong
candidate perturbation within the modelled budget, and adversarial training can use it.
The model has not been validated against real traffic; all results concern modelled actions.

The full study trains and attacks 350 detectors: 10 seeds, two feature sets (all features
and TTL-free), three attacker budgets, every baseline retrained at each budget, plus
ablations. It compares them at a fixed false-positive rate under a pre-registered decision
rule (improvement on one axis, non-inferiority within 1 point on the other).

## Layout

| Path | Contents |
|---|---|
| `code/` | Audit, action map and unit tests, attacks, pilot, full study, analysis and report scripts (see `code/README.md`) |
| `data/README.md` | Where to get UNSW-NB15 and the SHA-256 hashes of the files used |
| `results/` | Pilot outputs (JSON) |
| `results/study/` | Full study: per-run metadata, per-seed metrics for every threshold protocol (`metrics.json`), transfer, strength, budget-sweep and operating-point results |
| `proposal/` | Proposal LaTeX source (ICML 2026 template), generated tables and figures |
| `report/` | Full-study report LaTeX source; `report/generated/` holds its tables, figures and numbers, all produced by `code/report_study.py` |

## Reproduce

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r code/requirements.txt
# put the two UNSW-NB15 CSVs in data/ as described in data/README.md
code/reproduce.sh        # pilot and proposal, about an hour on a laptop CPU
code/run_study.sh        # full study, 350 models, about 2 h on 18 CPU cores
code/run_followups.sh    # transfer, strength and budget-sweep analyses
.venv/bin/python code/report_study.py
cd report && latexmk -pdf report.tex
```

The per-flow attack results and model checkpoints of the full study (about 600 MB) are
not in the repository; `code/run_study.sh` regenerates them. The committed
`results/study/*/metrics.json` files contain every per-seed number behind the report's
main, decision and threshold tables.

## Status

Done: feature audit, action map with unit tests, attacks, pilot, full budget-matched study
(10 seeds, both feature sets), decision tests with equivalence and Holm correction,
threshold protocols, novel-flow analysis, operating-point sensitivity, attack-strength
checks (stronger attack, transfer, budget sweep), ablations.
Not done: the testbed check of the action model against real traffic (R1 in the proposal).
