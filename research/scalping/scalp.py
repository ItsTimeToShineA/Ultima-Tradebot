"""SPY minute-bar scalping study. Run from workspace root."""
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
HOLDS = (1, 3, 5, 10, 15)

def features():
    b = pd.read_parquet("work/spy.parquet").sort_index()
    b = b.between_time("09:30", "15:59").copy()
    b["date"] = b.index.strftime("%Y-%m-%d")
    b["minute"] = b.index.hour * 60 + b.index.minute - 570
    # Require all 390 unique minutes, excluding shortened sessions and missing data.
    valid = b.groupby("date").minute.agg(["size", "nunique"])
    b = b[b.date.isin(valid.index[(valid["size"] == 390) & (valid["nunique"] == 390)])]
    b["volbase"] = b.groupby("minute").volume.transform(lambda s: s.shift().rolling(20, min_periods=15).mean())
    b["rvol"] = b.volume / b.volbase.replace(0, np.nan)
    g = b.groupby("date", sort=False)
    b["vwap"] = (((b.high+b.low+b.close)/3*b.volume).groupby(b.date).cumsum()
                 / g.volume.cumsum().replace(0, np.nan))
    b["ret"] = g.close.transform(lambda s: np.log(s).diff())
    b["vol"] = b.ret.groupby(b.date).transform(lambda s: s.rolling(20, min_periods=15).std())
    b["mom"] = g.close.transform(lambda s: np.log(s).diff(5))
    b["z"] = np.log(b.close/b.vwap) / (b.vol * np.sqrt(5)).replace(0, np.nan)
    b["band"] = g.close.transform(lambda s: np.log(s/s.iloc[0])) / (b.vol*np.sqrt(b.minute.clip(lower=1))).replace(0, np.nan)
    return b

def signals(b):
    # All features use completed bars. No execution prices enter the signals.
    mom = np.sign(b.mom).where(b.mom.abs() > b.vol*np.sqrt(5), 0)
    band = np.sign(b.band).where(b.band.abs() > 1.0, 0)
    prev = b.z.groupby(b.date).shift()
    rev = pd.Series(np.select([(prev < -1.5)&(b.z > prev)&(b.ret > 0),
                                (prev > 1.5)&(b.z < prev)&(b.ret < 0)], [1,-1], default=0), index=b.index)
    return {"momentum": mom, "band": band, "vwap_reversal": rev}

def cost_bp(entry, notional=5000, slip=0.5):
    if not ((entry > 0) & (entry <= notional)).all():
        raise ValueError("Invalid price or insufficient ticket for one share")
    shares = np.floor(notional/entry)
    value = shares*entry
    spread = np.maximum(0.01/entry*10000, 0.3)
    fees = (2*np.maximum(1, shares*.005)+shares*.000195)/value*10000 + .25
    return spread + 2*slip + fees

def simulate(b):
    sig = signals(b)
    rows = []
    for date, day in b.groupby("date", sort=True):
        if date < "2019": continue
        idx = day.index
        op = day.open.to_numpy()
        costs = cost_bp(day.open).to_numpy()
        for name, series in sig.items():
            raw = series.loc[idx].fillna(0).to_numpy()
            rv = day.rvol.to_numpy()
            for filter_name in ("all", "volume"):
                s = raw.copy()
                if filter_name == "volume": s[~(rv >= 1.5)] = 0
                s[:30] = 0
                for hold in HOLDS:
                    # Bar i closes at i+1, execution at open i+2.
                    i = 30
                    while i+2+hold < len(op):
                        if not s[i]:
                            i += 1
                            continue
                        entry_i = i+2
                        exit_i = entry_i+hold
                        entry, exit_ = op[entry_i], op[exit_i]
                        side = s[i]
                        gross = side*(exit_/entry-1)*10000
                        cost = costs[entry_i] + (1.0 if side < 0 else 0.0)
                        rows.append((date,name,filter_name,hold,side,entry,exit_,gross,cost,gross-cost,gross-2*cost))
                        # No overlapping trades within each configuration.
                        i = exit_i
    return pd.DataFrame(rows, columns="date signal filter hold side entry exit gross cost net stress".split())

def stats(t):
    if t.empty: return {"n": 0}
    daily = t.groupby("date").net.sum()
    return dict(n=len(t), days=len(daily), gross_bp=t.gross.mean(), cost_bp=t.cost.mean(),
                net_bp=t.net.mean(), double_cost_bp=t.stress.mean(),
                win_pct=(t.net>0).mean()*100, sum_net_bp=t.net.sum(),
                max_dd_bp=(daily.cumsum()-daily.cumsum().cummax().clip(lower=0)).min())

def main():
    t = simulate(features())
    t.to_csv(OUT/"trades.csv.gz", index=False, compression="gzip")
    keys = ["signal","filter","hold"]
    summary = pd.DataFrame([dict(zip(keys,k), **stats(g)) for k,g in t.groupby(keys)])
    summary.to_csv(OUT/"summary.csv", index=False)
    t["year"] = t.date.str[:4].astype(int)
    folds, selected = [], []
    for year in range(2021, 2027):
        train = t[(t.year >= year-2)&(t.year < year)]
        candidates = train.groupby(keys).agg(n=("net","size"), mean=("net","mean"))
        candidates = candidates[candidates.n >= 100].sort_values("mean", ascending=False)
        if candidates.empty or candidates.iloc[0]["mean"] <= 0:
            folds.append(dict(year=year, choice="flat", **stats(t.iloc[:0])))
            continue
        key = candidates.index[0]
        test = t[t.year.eq(year)&t.signal.eq(key[0])&t["filter"].eq(key[1])&t.hold.eq(key[2])].copy()
        test["fold"] = year
        selected.append(test)
        folds.append(dict(year=year,choice=str(key),train_net_bp=candidates.iloc[0]["mean"],**stats(test)))
    pd.DataFrame(folds).to_csv(OUT/"walk_forward.csv",index=False)
    z = pd.concat(selected) if selected else t.iloc[:0].assign(fold=0)
    z.to_csv(OUT/"selected.csv.gz",index=False,compression="gzip")
    if selected:
        print("WF", stats(z))
    print(pd.DataFrame(folds).to_string(index=False))
    print(summary.sort_values("net_bp",ascending=False).head(10).to_string(index=False))

if __name__ == "__main__": main()
