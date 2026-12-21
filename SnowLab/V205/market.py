"""Causal gold market features from archived M5 BID candles."""
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
import csv
import gzip

def aggregate(rows, minutes):
    width=minutes*60
    buckets=defaultdict(list)
    for t,o,h,l,c in rows:
        buckets[(t//width)*width].append((t,o,h,l,c))
    out=[]
    for start, bars in sorted(buckets.items()):
        bars.sort()
        if [b[0] for b in bars] != list(range(start,start+width,300)):
            continue
        out.append((start+width,bars[0][1],max(b[2] for b in bars),
                    min(b[3] for b in bars),bars[-1][4]))
    return out

@lru_cache(maxsize=2)
def series(path):
    with gzip.open(path,"rt") as f:
        rows=[(int(t),float(o),float(h),float(l),float(c)) for t,o,h,l,c in csv.reader(f)]
    return {m:(tuple(x[0] for x in bars),bars) for m in (15,60)
            for bars in (aggregate(rows,m),)}

def window(data, decision, n, width, max_span=None, max_age=None):
    times,bars=data
    end=bisect_right(times,decision)
    if end<n or decision-times[end-1]>=(max_age or width):
        return None
    subset=bars[end-n:end]
    if subset[-1][0]-subset[0][0]>(max_span or (n-1)*width):
        return None
    return subset

def position(bars):
    hi,lo=max(x[2] for x in bars),min(x[3] for x in bars)
    return (bars[-1][4]-lo)/(hi-lo) if hi>lo else .5

def features(data, t):
    m15=window(data[15],t,20,900)
    h1=window(data[60],t,20,3600,max_span=72*3600,max_age=3*3600)
    if m15 is None or h1 is None:
        return None
    closes=[r[4] for r in m15[-17:]]
    movement=sum(abs(b-a) for a,b in zip(closes,closes[1:]))
    efficiency=abs(closes[-1]-closes[0])/movement if movement else 0.
    return (position(m15),position(h1),efficiency)

def context_bucket(values):
    """Eight coarse contexts, based on fixed midpoints and path efficiency."""
    if values is None:
        return -1
    m15,h1,eff=values
    return 4*int(h1>=.5)+2*int(m15>=.5)+int(eff>=.35)
