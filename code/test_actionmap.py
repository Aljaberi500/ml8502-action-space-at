"""Sanity checks for g: identity at theta = 0, consistency and integrality after actions."""
import torch

from actionmap import BUDGETS, apply_actions
from attacks import consistency_violations
from common import Encoder, load_split


def main():
    df = load_split("train")
    enc = Encoder().fit(df)
    raw = enc.raw(df)
    idx = enc.idx

    out0 = apply_actions(raw, torch.zeros(len(raw), 3), idx)
    assert torch.equal(out0, raw), "g(x, 0) must equal x"
    print("identity: ok")

    base = consistency_violations(enc, raw, raw)
    print("violations in the original data:", base)

    gen = torch.Generator().manual_seed(0)
    for bud in BUDGETS:
        hi = bud.bounds(raw, idx)
        th = torch.rand(hi.shape, generator=gen) * hi
        th[:, 1:] = th[:, 1:].round()
        adv = apply_actions(raw, th, idx)
        v = consistency_violations(enc, adv, raw)
        ints = all(torch.equal(adv[:, idx[c]], adv[:, idx[c]].round()) for c in ("spkts", "sbytes", "smean"))
        mono = all(bool((adv[:, idx[c]] >= raw[:, idx[c]]).all()) for c in ("dur", "spkts", "sbytes"))
        mtu = bool((adv[:, idx["smean"]] <= torch.maximum(raw[:, idx["smean"]], torch.tensor(1500.0))).all())
        print(f"{bud.name}: violations={v} integers={ints} monotone={mono} mtu={mtu}")
        assert ints and mono and mtu


if __name__ == "__main__":
    main()
