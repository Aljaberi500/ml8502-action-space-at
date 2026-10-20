# Action-space adversarial training for NIDS: pilot code

Supplementary code for the ML8502 project proposal. Everything runs on a laptop CPU.

```bash
python3.12 -m venv ../.venv && ../.venv/bin/pip install -r requirements.txt
./reproduce.sh
```

Data: the UNSW-NB15 partitioned CSVs, placed in `../data/` as described in
`../data/README.md` (the official file names are swapped; hashes are listed there).

| File | What it does |
|---|---|
| `common.py` | Paths, loading, feature encoding (log1p + standardisation, one-hot). |
| `audit.py`, `audit_table.py` | Which feature relations hold, duplicates, split overlap, TTL shortcut. |
| `actionmap.py` | The map g(x, θ) from host actions (delay, padding, extra packets) to flow features, plus the budgets. |
| `test_actionmap.py` | Checks g(x, 0) = x exactly, consistency, integrality, monotonicity and the MTU cap. |
| `attacks.py` | Action-space PGD (straight-through rounding, restarts, floor/ceil search), grid search, feature-space PGD (unconstrained and constrained), consistency checks. |
| `run.py` | Trains RF, clean MLP, PGD-AT (two ε), constrained feature-space AT and Action-AT; evaluates all attacks at 1% FPR. |
| `single_actions.py` | Effect of one fixed action on every malicious test flow. |
| `report.py`, `extra_tables.py` | Tables, figure, LaTeX macros and the paired decision-rule test used in the proposal. |

Every number quoted in the proposal is generated into `../proposal/figures/*.tex`;
none is typed by hand.
