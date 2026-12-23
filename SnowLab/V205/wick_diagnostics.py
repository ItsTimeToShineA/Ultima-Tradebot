"""Reconcile K5/K10 Wick decisions with skips and completed shadow trades."""
from collections import Counter, defaultdict
from math import fsum, isfinite

from SnowLab import desk
from .wick_phase import verify_fields


def summarize_events(events, pairs):
    """Count every decision. Use original-side R only for unique shadow matches."""
    routes = Counter()
    decisions = defaultdict(list)
    expected_skip = None
    for event in events:
        stage = event["stage"]
        module = event["module"]
        key = (event["minute"], module, event["signal_side"])
        instant = (*key, event["now"])

        if expected_skip is not None:
            if stage != "SKIP_WICK_PHASE" or instant != expected_skip:
                raise ValueError("Wick rejection without matching skip")
            expected_skip = None
            continue
        if stage == "SKIP_WICK_PHASE":
            raise ValueError("Wick skip without matching rejection")
        if stage == "V205_DECISION" and module in ("5", "10"):
            routes[key] += 1
        if stage != "WICK_PHASE":
            continue
        if module not in ("5", "10") or key[2] not in ("1", "-1") or not routes[key]:
            raise ValueError("Wick decision without eligible route")
        fields = [part.split("=", 1) for part in event["details"].split()]
        details = dict(fields)
        if len(details) != len(fields):
            raise ValueError("Duplicate Wick audit field")
        mode = details["mode"]
        allow = verify_fields(mode, details)
        decisions[key].append((int(module), mode, allow))
        if not allow:
            expected_skip = instant
    if expected_skip is not None:
        raise ValueError("Missing final Wick skip")

    shadow = defaultdict(list)
    for pair in pairs:
        key = (pair["signal_epoch"], pair["module"], pair["signal_side"])
        if key in decisions:
            shadow[key].append(pair)

    counts = defaultdict(Counter)
    returns = defaultdict(list)
    for key, group_ids in decisions.items():
        candidates = shadow[key]
        # A retry may share the same signal minute, module and side. Even a
        # single completed pair cannot be attributed if two routes used the ID.
        if len(group_ids) > 1 or routes[key] > 1 or len(candidates) > 1:
            outcome = "ambiguous"
        elif not candidates:
            outcome = "unmatched"
        elif candidates[0]["status"] == "censored":
            outcome = "censored"
        elif candidates[0]["status"] == "complete":
            outcome = "matched"
            original_r = float(candidates[0]["R_actual"])
            if not isfinite(original_r):
                raise ValueError("Invalid completed Wick shadow return")
            returns[group_ids[0]].append(original_r)
        else:
            raise ValueError("Unknown shadow pair status")
        for group in group_ids:
            counts[group][outcome] += 1

    groups = []
    for group, outcomes in sorted(counts.items()):
        module, mode, allow = group
        values = returns[group]
        groups.append(dict(module=f"K{module}", mode=mode, allow=allow, decisions=sum(outcomes.values()),
                           matched=outcomes["matched"], unmatched=outcomes["unmatched"],
                           censored=outcomes["censored"], ambiguous=outcomes["ambiguous"],
                           mean_r=fsum(values)/len(values) if values else None))
    total = sum(row["decisions"] for row in groups)
    allowed = sum(row["decisions"] for row in groups if row["allow"])
    return dict(decisions=total, allowed=allowed, skipped=total-allowed, groups=groups)


def summarize(path):
    return summarize_events(desk.audit(path, "events"), desk.audit(path, "pairs"))
