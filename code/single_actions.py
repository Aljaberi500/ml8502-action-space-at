"""How much does one fixed action change detection? (random forest and clean MLP, seed 0)

Applies the same theta to every malicious test flow and reports TPR at the
1%-FPR test threshold, overall and per attack category.
"""
import json

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestClassifier

from actionmap import apply_actions
from common import OUT, load_split
from run import logits, prepare, train_mlp

ACTIONS = [(0, 0, 0), (0.01, 0, 0), (0.1, 0, 0), (0, 16, 0), (0, 0, 1), (0, 0, 2), (0.1, 16, 2)]


def main():
    enc, fit, val, te, novel, info = prepare()
    X = lambda r, o: torch.cat([enc.z(r), o], 1).numpy()
    rf = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=0).fit(X(*fit[:2]), fit[2].numpy())
    mlp = train_mlp("clean", 0, enc, fit, None, 15)
    scorers = {"rf": lambda r, o: torch.tensor(rf.predict_proba(X(r, o))[:, 1]),
               "mlp": lambda r, o: logits(mlp, enc.z(r), o)}
    y = te[2]
    a = y == 1
    ra, oa = te[0][a], te[1][a]
    cats = load_split("test").attack_cat.values[a.numpy()]
    out = {}
    for name, sc in scorers.items():
        s = sc(te[0], te[1])
        tau = float(torch.quantile(s[y == 0].double(), 0.99))
        res = {"tau": tau}
        for th in ACTIONS:
            t = torch.tensor(th, dtype=torch.float32).repeat(len(ra), 1)
            t[:, 1] = torch.minimum(t[:, 1], (1500 - ra[:, enc.idx["smean"]]).clamp(min=0))
            det = (sc(apply_actions(ra, t, enc.idx), oa) >= tau).numpy()
            res[str(th)] = {"tpr": float(det.mean()),
                            "per_category": pd.Series(det).groupby(cats).mean().round(4).to_dict()}
        out[name] = res
        print(name, {k: round(v["tpr"], 3) for k, v in res.items() if k != "tau"})
    (OUT / "single_actions.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
