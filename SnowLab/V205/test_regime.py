import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from .regime import build, NAME, mt5, check_guard


def event(stage,details=""):
    return dict(stage=stage,details=details,now="10",module="7",signal_side="1")


def deal(time,cash):
    return dict(time=str(time),profit=str(cash),fee="0",commission="0",swap="0")


class GuardTests(unittest.TestCase):
    def test_strict_start_balance(self):
        for cash in (0,-1,1):
            block=int(cash<0)
            events=[event("V205_DECISION","action=2"),event("START_GUARD",f"{1500+cash} {block}")]
            if block:
                events.append(event("SKIP_V205_PAUSE"))
            self.assertEqual(check_guard(events,[deal(0,1500),deal(9,cash)]),(1,block))

    def test_no_future_or_invented_skip(self):
        events=[event("V205_DECISION","action=2"),event("START_GUARD","1499 1"),event("SKIP_V205_PAUSE")]
        with self.assertRaises(ValueError):
            check_guard(events,[deal(0,1500),deal(11,-1)])
        for bad in (events[:2],events[1:],events[-1:]):
            with self.assertRaises(ValueError):
                check_guard(bad,[deal(0,1500),deal(9,-1)])

    def test_isolated_guard(self):
        with TemporaryDirectory() as tmp:
            src=build(Path(tmp)/"candidate",NAME)
            code=(src/"WickPattern"/mt5.EA).read_text("utf-8-sig")
            self.assertIn("if(!tester)return INIT_FAILED;",code)
            self.assertIn("balance<startGuardCapital",code)
            self.assertIn("if(count>=3)",code)
            self.assertNotIn("START_GUARD",(mt5.SOURCE/"WickPattern"/mt5.EA).read_text("utf-8-sig"))

    def test_strict_filter_remains_in_shadow_until_30_pairs(self):
        for n,retry in [(29,0),(30,0),(0,1)]:
            guard=n<30 and not retry
            events=[event("V205_DECISION",f"action=0 mn={n} retry={retry}")]
            if guard:
                events+=[event("START_GUARD","1499 1"),event("SKIP_V205_PAUSE")]
            self.assertEqual(check_guard(events,[deal(0,1500),deal(9,-1)],True),(int(guard),int(guard)))

    def test_strict_build(self):
        from .regime import STRICT
        with TemporaryDirectory() as tmp:
            src=build(Path(tmp)/"candidate",STRICT)
            code=(src/"WickPattern"/mt5.EA).read_text("utf-8-sig")
            self.assertIn("secondLimit<=0 && v205N[k][0]+v205N[k][1]<30",code)
            self.assertLess(code.index("StartPair(t,k,d"),code.index("double balance=AccountInfoDouble(ACCOUNT_BALANCE);",code.index("StartPair(t,k,d")))
