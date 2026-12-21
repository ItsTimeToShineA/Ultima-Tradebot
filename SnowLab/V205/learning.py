"""Offline research only. No broker connection or order execution.
Input CSV: signal_id,time,available_at,module,side,range_pos,efficiency,
pullback,net_r. ISO timestamps with timezone; net_r includes costs.
available_at is when the outcome became known, not entry time.
Each row must be a unique candidate with causally computed features.
"""
import csv
import math
import argparse
from collections import defaultdict
from datetime import datetime

def stamp(s):
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.utcoffset() is None:
        raise ValueError("Timezone required")
    return t

def load(path):
    rows = []
    seen = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["signal_id"] in seen:
                raise ValueError("Duplicate signal")
            seen.add(r["signal_id"])
            t, end = stamp(r["time"]), stamp(r["available_at"])
            if end <= t:
                raise ValueError("Outcome must follow decision")
            x = [float(r[k]) for k in ("range_pos","efficiency","pullback","net_r")]
            if not all(map(math.isfinite, x)) or not all(0 <= v <= 1 for v in x[:2]):
                raise ValueError("Invalid feature")
            if r["side"] not in ("long","short"):
                raise ValueError("Invalid side")
            key = (r["module"], r["side"], min(3,int(x[0]*4)),
                   min(3,int(x[1]*4)), int(x[2] >= .5))
            rows.append((t,end,key,x[3],r["signal_id"]))
    return sorted(rows)

def replay(rows, min_samples=30, prior=30):
    """Expanding prequential estimates, shrunk toward module/side history.
    Outcomes ending at the current decision timestamp are excluded.
    No model selection or trading based on evaluation results.
    """
    import heapq
    pending = []
    groups = defaultdict(lambda: [0,0.,0])
    parents = defaultdict(lambda: [0,0.,0])
    for t,end,key,r,uid in rows:
        while pending and pending[0][0] < t:
            _,_,k,y = heapq.heappop(pending)
            for a in (groups[k],parents[k[:2]]):
                a[0] += 1
                a[1] += y
                a[2] += y > 0
        n,total,wins = groups[key]
        pn,pt,pw = parents[key[:2]]
        base = pt/pn if pn else 0.
        prob = pw/pn if pn else .5
        yield dict(signal_id=uid,time=t.isoformat(),samples=n,
                   expected_r=(total+prior*base)/(n+prior),
                   win_probability=(wins+prior*prob)/(n+prior),
                   sufficient_history=n>=min_samples,realized_r=r)
        heapq.heappush(pending,(end,uid,key,r))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("output")
    a=p.parse_args()
    result=list(replay(load(a.input)))
    if not result:
        raise ValueError("No candidates")
    with open(a.output,"w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader()
        w.writerows(result)

if __name__ == "__main__":
    main()
