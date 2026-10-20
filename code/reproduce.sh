#!/usr/bin/env bash
# Reproduce every number, table and figure in the proposal (about 1 hour on a laptop CPU).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-../.venv/bin/python}

$PY audit.py                                   # feature audit -> results/audit.json
$PY audit_table.py                             # appendix table of feature relations
$PY test_actionmap.py                          # g(x,0)=x, consistency, integrality, MTU
$PY run.py --seeds 0 1 2 3 4 --epochs 15 --rf --tag pilot
$PY run.py --seeds 0 1 2 --epochs 15 --rf --drop-ttl --tag pilot_nottl
$PY single_actions.py                          # one fixed action, RF and MLP
$PY report.py pilot                            # main table, Pareto figure, macros, decision rule
$PY extra_tables.py                            # appendix tables and macros
cd ../proposal && latexmk -pdf -interaction=nonstopmode proposal.tex
