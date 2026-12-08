# Action-space adversarial training for NIDS: code

Everything runs on a laptop CPU.

```bash
python3.12 -m venv ../.venv && ../.venv/bin/pip install -r requirements.txt
./reproduce.sh          # pilot + proposal numbers
./run_study.sh          # full study (350 models)
./run_followups.sh      # transfer, strength, budget sweep
../.venv/bin/python report_study.py
./review_run.sh         # follow-ups (extra baselines, extended attackers, aggregates)
```

Data: the UNSW-NB15 partitioned CSVs, placed in `../data/` as described in
`../data/README.md` (the official file names are swapped; hashes are listed there).

## Shared pieces

| File | What it does |
|---|---|
| `common.py` | Paths, loading, feature encoding (log1p + standardisation, one-hot). |
| `audit.py`, `audit_table.py` | Which feature relations hold, duplicates, split overlap, TTL shortcut. |
| `actionmap.py` | The map g(x, θ) from host actions (delay, padding, extra packets) to flow features, plus the budgets. |
| `test_actionmap.py` | Checks g(x, 0) = x exactly, consistency at every budget, integrality, monotonicity, the mean-packet MTU cap, and the review's worked examples. |
| `attacks.py` | Action-space PGD (straight-through rounding, restarts, floor/ceil search), grid search, feature-space PGD (unconstrained and constrained), consistency checks. |

## Pilot (proposal)

| File | What it does |
|---|---|
| `run.py` | Trains RF, clean MLP, PGD-AT (two ε), constrained feature-space AT and Action-AT; evaluates all attacks at 1% FPR. |
| `single_actions.py` | Effect of one fixed action on every malicious test flow. |
| `report.py`, `extra_tables.py` | Tables, figure and LaTeX macros used in the proposal. |
| `reproduce.sh` | Runs all of the above. |

## Full study (report)

| File | What it does |
|---|---|
| `study.py` | Trains one detector per (method, seed, feature set) and saves, for every test flow, the clean score and the lowest logit each attack reaches (nested budgets), plus the actions found. Methods: `clean`, `rf`, `pgd:B`, `pgdq:B`, `fscon:B`, `act:B`, and the ablations `actsub:large:SUB`, `actmix:large`. |
| `run_study.sh` | The full design: 14 methods × 10 seeds × 2 feature sets, plus 7 ablations × 10 seeds. |
| `analyze.py` | Thresholds (test, held-out benign half, validation, 0.1% and 5% FPR), metrics including novel test flows, paired tests, the decision rule (dominance = improvement + non-inferiority within δ = 1; equivalence = TOST), Holm correction. |
| `transfer.py` | Replays the actions found against each model on every other model (same seed); union attack. |
| `strength.py` | 200-step × 10-restart PGD at two step sizes plus an 891-point grid on 5,000 test attacks. |
| `budget_curve.py` | Robust TPR for budgets from 0.025× to 2× the large budget. |
| `run_followups.sh` | Runs the three scripts above for both feature sets. |
| `report_study.py` | The tables, figures and LaTeX number macros used by `../report/report.tex` (written to `../report/generated/`), and the per-seed `metrics.json` files. |

## Follow-ups (added after the full study)

| File | What it does |
|---|---|
| `review_baselines.py` | Baselines with no gradient attack: feature removal (8 features, strict, strict without counters), random actions (uniform, corners), random forest with augmentation. |
| `review_extended_attack.py` | Attackers beyond the three modelled actions (V1 to V4: server gaps, jitter, handshake delay, TTL; and TTL only). |
| `review_run.sh` | Runs the two scripts above for both feature sets and 10 seeds. |
| `review_summary.py`, `review_stats.py` | Summary tables with the study's metrics and decision rule; bootstrap intervals. Write `summary.json` and `bootstrap.json` in `../results/review/`. |
| `review_aggregate.py` | Extended-attacker means over seeds and the share of malicious flows whose score no action lowers. Writes `extended_summary.json` and `unattackable.json`; run by `review_run.sh`. |
| `review_map_validation.py` | Writes 400 synthetic TCP flows to packet captures, applies each action at packet level, extracts features with Argus and compares them with g. Nothing is sent on a network. Needs `scapy` (not in `requirements.txt`) and the Argus binaries, located through the `ARGUS` and `RA` environment variables. |
| `make_assets.py` | Tables and figures built from the saved results, with no data or checkpoints needed. The report uses its testbed tables (`../report/generated/tables/`). |
| `../testbed/run_testbed.py` | Sends live TCP and UDP flows on loopback with and without the actions, captures them and extracts Argus records. Linux and root only. |
| `../testbed/analyze_testbed.py` | Compares those records with g. Runs anywhere on the saved `../results/testbed/flows.json`. |

Tables, figures and most numbers in the proposal and the report are generated into
`.tex` files; the few remaining numbers in the prose are read off those generated tables. The follow-up tables are typed in from the JSON summaries in
`../results/review/`.
