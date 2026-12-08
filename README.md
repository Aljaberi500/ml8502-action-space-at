# Action-Space Adversarial Training for Network Intrusion Detection

ML8502 course project (MBZUAI, Fall 2026), Ali Aljaberi.

- Proposal: `proposal/ML8502_Project_Proposal_Ali_Aljaberi.pdf`
- Full-study report: `report/ML8502_Full_Study_Report_Ali_Aljaberi_rev_Dec08.pdf`

An attacker who controls the sending host can delay, pad and add packets: continuous
delays and integer-valued padding and packet counts. `code/actionmap.py` is an audited
action-to-feature model that maps these actions to model-consistent UNSW-NB15 flow
features. Gradient search through it (with straight-through rounding) finds a strong
candidate perturbation within the modelled budget, and adversarial training can use it.
On 1,008 live loopback flows the model reproduces its eight features within 0.5% for UDP but only
approximately for TCP. The detectors were not tested on live traffic; all detection results concern modelled actions.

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
| `results/review/` | Follow-ups: per-run JSON for the extra baselines and extended attackers, and the summaries behind the follow-up tables (`summary.json`, `extended_summary.json`, `map_validation.json`, `bootstrap.json`, `unattackable.json`) |
| `testbed/`, `results/testbed/` | Live-traffic check of the action map: scripts, raw Argus records of 1,008 flows and the summary |
| `report/` | ML8502 report LaTeX source; `report/generated/` holds its tables, figures and numbers, all produced by `code/report_study.py`. `ML8502_Full_Study_Report_Ali_Aljaberi.pdf` is the 21 Oct version, `..._rev_Dec07.pdf` adds the follow-ups, `..._rev_Dec08.pdf` the live-traffic check |

## Reproduce

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r code/requirements.txt
# put the two UNSW-NB15 CSVs in data/ as described in data/README.md
code/reproduce.sh        # pilot and proposal, about an hour on a laptop CPU
code/run_study.sh        # full study, 350 models, about 2 h on 18 CPU cores
code/run_followups.sh    # transfer, strength and budget-sweep analyses
.venv/bin/python code/report_study.py
code/review_run.sh       # follow-ups: extra baselines, then attackers beyond the model
.venv/bin/python code/review_summary.py && .venv/bin/python code/review_stats.py
.venv/bin/python code/review_map_validation.py   # needs scapy and Argus, see code/README.md
# live-traffic check: Linux, root, Argus 5 built with XDR support; about 2 minutes, loopback only
sudo .venv/bin/python testbed/run_testbed.py --out results/testbed --argus-bin /path/to/argus/bin
.venv/bin/python testbed/analyze_testbed.py --dir results/testbed   # from the saved records, any OS
.venv/bin/python code/make_assets.py --results results --testbed results/testbed --out report/generated
cd report && latexmk -pdf report.tex             # or: tectonic report.tex
```

The per-flow attack results and model checkpoints of the full study (about 600 MB) are
not in the repository; `code/run_study.sh` regenerates them. The committed
`results/study/*/metrics.json` files contain every per-seed number behind the report's
main, decision and threshold tables. The follow-up tables (simple baselines, map check,
extended attackers) are typed into the report from the summaries in `results/review/`;
their per-flow arrays and checkpoints (about 265 MB) are likewise not in the repository.

## Status

Done: feature audit, action map with unit tests, attacks, pilot, full budget-matched study
(10 seeds, both feature sets), decision tests with equivalence and Holm correction,
threshold protocols, novel-flow analysis, operating-point sensitivity, attack-strength
checks (stronger attack, transfer, budget sweep), ablations, simple baselines, offline
check of the action map against Argus, live loopback check of the action map (R1 in the
proposal, on one host), attackers beyond the modelled actions.
Not done: a two-host testbed that replays real attack tools, and a second dataset
(CIC-IDS2018 or CTU-13). Both are listed as future work in the report.
