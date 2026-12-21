"""Offline candidate screening; not a portfolio backtest or live approval."""
import argparse
import json
from collections import defaultdict
from .learning import load, replay

def evaluate(rows):
    baseline = defaultdict(list)
    challenger = defaultdict(list)
    for p in replay(rows):
        month = p["time"][:7]
        r = p["realized_r"]
        baseline[month].append(r)
        # Keep cold-start signals; screen only when sufficient history exists.
        keep = not p["sufficient_history"] or p["expected_r"] > 0
        if keep:
            challenger[month].append(r)
    def stats(values):
        equity = peak = dd = 0.
        for r in values:
            equity += r
            peak = max(peak,equity)
            dd = max(dd,peak-equity)
        gains = sum(max(r,0) for r in values)
        losses = sum(max(-r,0) for r in values)
        return dict(trades=len(values),net_r=equity,closed_trade_dd_r=dd,
                    profit_factor=gains/losses if losses else None)
    months = sorted(baseline)
    return dict(warning="Candidate-level R only; overlapping trades and margin not simulated",
                baseline=stats([r for m in months for r in baseline[m]]),
                challenger=stats([r for m in months for r in challenger[m]]),
                monthly={m:dict(baseline=stats(baseline[m]),challenger=stats(challenger[m]))
                         for m in months})

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("output")
    a=p.parse_args()
    with open(a.output,"w",encoding="utf-8") as f:
        json.dump(evaluate(load(a.input)),f,indent=2,allow_nan=False)
