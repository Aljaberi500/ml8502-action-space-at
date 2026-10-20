# Action-Space Adversarial Training for Network Intrusion Detection

ML8502 course project (MBZUAI, Fall 2026), Ali Aljaberi. Supplementary code for the
project proposal in `proposal/ML8502_Project_Proposal_Ali_Aljaberi.pdf`.

An attacker who controls the sending host can delay, pad and add packets. `code/actionmap.py`
maps those actions to UNSW-NB15 flow features exactly and differentiably, so PGD can search
for each flow's worst realizable disguise and adversarial training can use it. The pilot
compares this against a random forest, a clean MLP, PGD adversarial training and a
constrained feature-space baseline, at 1% false-positive rate.

## Layout

| Path | Contents |
|---|---|
| `code/` | Audit, action map and unit tests, attacks, training, report scripts (see `code/README.md`) |
| `data/README.md` | Where to get UNSW-NB15 and the SHA-256 hashes of the files used |
| `results/` | Pilot outputs (JSON); every number in the proposal is generated from these |
| `proposal/` | LaTeX source (ICML 2026 template), generated tables and figures |

## Reproduce

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r code/requirements.txt
# put the two UNSW-NB15 CSVs in data/ as described in data/README.md
code/reproduce.sh        # about an hour on a laptop CPU
```

## Status

Done: feature audit, action map with unit tests, attacks, 5-seed pilot, TTL-free ablation,
paired decision-rule test. In progress: testbed check of the map against Argus captures,
budget-matched baselines, more seeds, ablations.
