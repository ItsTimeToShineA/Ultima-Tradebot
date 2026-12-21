"""Read verified historical MT5 fills and outcomes, using broker wall-clock seconds."""
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())

def read(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter=delimiter)

def stamp(t):
    # MT5 archive stores broker wall time as integer seconds. UTC here is a
    # sortable representation of that clock, not a conversion to UTC market time.
    return datetime.fromtimestamp(t, timezone.utc).isoformat()

@dataclass(frozen=True)
class Trade:
    uid: str
    entry: int
    exit: int
    module: str
    symbol: str
    side: str
    net: float
    risk: float
    reward: float
    friction: float
    reason: str
    mfe: float | None = None
    mae: float | None = None
    gross_exit: float | None = None
    market: tuple | None = None

    @property
    def r(self):
        return self.net / self.risk

    @property
    def group(self):
        return self.symbol, self.module, self.side

    @property
    def context(self):
        hour = datetime.fromtimestamp(self.entry, timezone.utc).hour
        return (*self.group, hour // 6, min(3, int(self.reward)), int(self.friction >= .1))

def paths(root, key):
    # The excursions are published estimates from complete intervening BID bars.
    # Unknown paths are kept unknown, particularly for very short trades.
    result = {}
    start = {"01": "2025-01-01", "12": "2025-12-01"}[key]
    p = root / "Marktphasen" / "Tradewege.csv"
    if not p.exists():
        return result
    for row in read(p, ";"):
        if row["Von"] != start or row["Profil"] != "Dynamik":
            continue
        def num(k):
            return float(row[k].replace(",", "."))
        if row["Günstigste Bewegung"] and row["Ungünstigste Bewegung"]:
            ident = (row["Entry"], row["Exit"], row["Modul"].split()[0], row["Richtung"].lower(),
                     num("Einstiegskurs"))
            if ident in result:
                raise ValueError("Ambiguous excursion")
            result[ident] = (max(0., num("Günstigste Bewegung")), max(0., -num("Ungünstigste Bewegung")), num("Exit brutto"))
    return result

def load_window(root, key):
    p = root / "Marktphasen" / "Dynamik" / key
    tag = (p / "tag.txt").read_text().strip()
    if not tag.isalnum():
        raise ValueError("Invalid archive tag")
    def data(kind):
        return read(p / f"SNOW5_R1_{tag}_{kind}.csv")
    fills = {}
    for e in data("events"):
        if e["stage"] != "FILL":
            continue
        if e["details"] in fills:
            raise ValueError("Duplicate fill")
        fills[e["details"]] = e
    excursions = paths(root, key)
    pending = {}
    result = []
    for d in data("deals"):
        uid = d["position_id"]
        if uid == "0":
            continue
        cash = sum(float(d[k]) for k in ("profit", "commission", "swap", "fee"))
        if d["entry_type"] == "0":
            if uid in pending:
                raise ValueError("Multiple entry legs not supported")
            pending[uid] = (d, cash)
            continue
        if d["entry_type"] != "1":
            raise ValueError("Unsupported exit type")
        a, entry_cash = pending.pop(uid)
        e = fills.pop(uid)
        t, u = int(a["time"]), int(d["time"])
        risk = float(e["planned_risk_cash"])
        price, sl, tp = map(float, (a["price"], e["sl"], e["tp"]))
        friction = float(e["friction"])
        if not all(map(isfinite, (risk, price, sl, tp, friction, cash, entry_cash))) or risk <= 0 or price == sl or u < t:
            raise ValueError("Invalid fill or risk")
        side = {"0":"long", "1":"short"}[a["side"]]
        module = "K" + a["module"]
        def wall(s):
            return stamp(s)[:19].replace("T", " ")
        mfe, mae, gross_exit = excursions.get((wall(t), wall(u), module, side, price), (None, None, None))
        result.append(Trade(f"{key}:{uid}", t, u, module, a["symbol"], side, cash+entry_cash, risk,
                            abs(tp-price)/abs(sl-price), friction, d["reason"], mfe, mae, gross_exit))
    stats = {r["metric"]: float(r["value"]) for r in data("summary") if r["module"] == "-1"}
    if pending or fills or len(result) != stats["total_trades"] or abs(sum(x.net for x in result)-stats["profit"]) > .02:
        raise ValueError("Archive reconciliation failed")
    if stats["initial_deposit"] != 1500 or stats["leverage"] != 20:
        raise ValueError("Unexpected baseline configuration")
    return result

def load(root=ROOT):
    # A single timeline: 2025 from January start, 2026 from December start,
    # dropping December overlap. Account states differ at the boundary.
    a, b = load_window(root, "01"), load_window(root, "12")
    rows = [x for x in a if x.entry < CUTOFF and x.exit < CUTOFF]
    rows += [x for x in b if x.entry >= CUTOFF]
    from dataclasses import replace
    from .market import series, features
    gold = root/"Kurse"/"GOLD.pro.csv.gz"
    if gold.exists():
        data=series(gold)
        rows=[replace(x, market=features(data,x.entry)) if x.symbol=="GOLD.pro" else x for x in rows]
    return sorted(rows, key=lambda x: (x.entry, x.uid))
