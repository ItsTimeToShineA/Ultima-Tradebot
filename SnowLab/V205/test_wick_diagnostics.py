import unittest

from .wick_diagnostics import summarize_events


def event(minute, stage, details=""):
    return dict(minute=str(minute), now=str(minute+1), module="5",
                signal_side="1", stage=stage, details=details)


def pair(minute, status):
    return dict(signal_epoch=str(minute), module="5", signal_side="1",
                status=status, R_actual="0.75" if status=="complete" else "")


class WickDiagnosticsTests(unittest.TestCase):
    def test_only_unique_complete_pairs_count_toward_mean(self):
        events = []
        for i in range(5):
            events.extend([event(i, "V205_DECISION"), event(i, "WICK_PHASE", "mode=unavailable allow=1")])
        events.append(event(4, "V205_DECISION"))  # retry shares the signal ID
        shadow = [pair(0,"complete"), pair(1,"censored"), pair(3,"complete"),
                  pair(3,"complete"), pair(4,"complete")]
        result = summarize_events(events, shadow)
        row, = result["groups"]
        self.assertEqual((row["matched"], row["censored"], row["unmatched"], row["ambiguous"]), (1,1,1,2))
        self.assertEqual((result["allowed"], result["skipped"], row["mean_r"]), (5,0,.75))

    def test_rejection_and_skip_must_be_adjacent_and_share_identity(self):
        reject = event(0, "WICK_PHASE", "mode=range allow=0 eff=0 wick=0 opp=0 reclaim=0")
        for events in ([event(0,"V205_DECISION"), reject],
                       [event(0,"V205_DECISION"), reject, event(1,"SKIP_WICK_PHASE")],
                       [event(0,"SKIP_WICK_PHASE")]):
            with self.assertRaises(ValueError):
                summarize_events(events, [])
        valid = [event(0,"V205_DECISION"), reject, event(0,"SKIP_WICK_PHASE")]
        self.assertEqual(summarize_events(valid, [])["skipped"], 1)
