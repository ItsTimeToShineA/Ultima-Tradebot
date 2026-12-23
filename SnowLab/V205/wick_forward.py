"""Descriptive post-decision check of the next six complete broker M5 BID bars."""
import csv
from collections import Counter
from math import isfinite
from pathlib import Path

from SnowLab import desk, lab
from SnowLab.V203 import tester

MODES = ("continuation", "range", "countertrend")


def _bars(path):
    if path is None:
        source = desk.candles("GOLD.pro")[1]
    else:
        with Path(path).open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            source = []
            for index, row in enumerate(rows):
                if index == 0 and row[0].lower() in {"time", "t", "timestamp"}:
                    continue
                stamp, opening, high, low, close = row
                source.append((int(stamp), float(opening), float(high), float(low), float(close)))

    result = {}
    for stamp, opening, high, low, close in source:
        valid = all(isfinite(x) for x in (opening, high, low, close))
        if stamp % 300 or stamp in result or not valid or not (0 < low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError(f"Invalid M5 broker bar at {stamp}")
        result[stamp] = (opening, close)
    return result


def outcome(bars, now, side, end):
    """Align to the first bar opening strictly after the actual decision tick."""
    start = now - now % 300 + 300
    if start + 1800 > end:
        return None
    stamps = range(start, start + 1800, 300)
    if any(t not in bars for t in stamps):
        return None
    prices = [bars[start][0], *(bars[t][1] for t in stamps)]
    distance = sum(abs(b - a) for a, b in zip(prices, prices[1:]))
    signed = side * (prices[-1] - prices[0]) / distance if distance else 0
    if signed >= .35:
        return "continuation"
    if signed <= -.35:
        return "countertrend"
    return "range"


def evaluate(archive_path, bars_path=None):
    """Count all logged K5/K10 first-entry decisions, including skipped entries."""
    archive = Path(archive_path)
    settings = tester.read(archive / "test.ini").splitlines()
    end_date, = (line.split("=", 1)[1] for line in settings if line.startswith("ToDate="))
    end = lab.epoch(end_date.replace(".", "-"))
    bars = _bars(bars_path)
    batches = {}
    actual = Counter()
    for event in desk.audit(archive, "events"):
        if event["stage"] != "WICK_PHASE":
            continue
        fields = dict(pair.split("=", 1) for pair in event["details"].split())
        mode = fields["mode"]
        allow = fields["allow"]
        module = event["module"]
        side = int(event["signal_side"])
        if module not in {"5", "10"} or side not in {-1, 1} or allow not in {"0", "1"}:
            raise ValueError("Invalid wick decision")
        key = (f"K{module}", mode, allow == "1")
        batch = batches.setdefault(key, Counter())
        if mode == "unavailable":
            batch["unavailable"] += 1
            continue
        if mode not in MODES:
            raise ValueError(f"Unknown wick mode {mode}")
        observed = outcome(bars, int(event["now"]), side, end)
        if observed is None:
            batch["missing"] += 1
            continue
        actual[observed] += 1
        batch[observed] += 1
        batch["n"] += 1
        batch["correct"] += int(observed == mode)

    rows = []
    for (module, mode, allow), counts in sorted(batches.items()):
        row = dict(module=module, mode=mode, allow=allow)
        row.update({name: counts[name] for name in (*MODES, "n", "correct", "missing", "unavailable")})
        rows.append(row)
    return dict(evaluated=actual.total(), correct=sum(r["correct"] for r in rows),
                majority_correct=max(actual.values(), default=0), actual=dict(actual),
                missing=sum(r["missing"] for r in rows), unavailable=sum(r["unavailable"] for r in rows),
                rows=rows)


