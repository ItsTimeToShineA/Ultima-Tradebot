from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import mt5, wick_phase


class WickTests(unittest.TestCase):
    def test_build_places_gate_after_shadow_and_before_trading(self):
        with TemporaryDirectory() as work:
            source = wick_phase.build(Path(work) / "source")
            code = (source / "WickPattern" / mt5.EA).read_text("utf-8-sig")
        gate = code.index("if((k==5 || k==10) && secondLimit<=0 && !WickPhaseAllows")
        self.assertLess(code.index("StartPair(t,k,d,distance"), gate)
        self.assertLess(code.index('Skip(t,k,d,"V205_PAUSE")'), gate)
        self.assertLess(gate, code.index('Skip(t,k,d,"ORDERS_DISABLED")'))
        self.assertIn("if(!tester)return INIT_FAILED;", code)

    def test_regime_decisions_are_consistent_with_measurements(self):
        for mode, eff, wick, opp, reclaim, allowed in [
            ("range", .1, .2, .3, 1, 0), ("range", -.1, .5, .6, 0, 1),
            ("continuation", .9, .2, .4, 0, 0), ("continuation", .6, .2, .1, 0, 1),
            ("countertrend", -.7, .5, .1, 0, 0), ("countertrend", -.7, .6, .5, 1, 1),
        ]:
            info = f"mode={mode} eff={eff} wick={wick} opp={opp} reclaim={reclaim}"
            with self.subTest(info):
                self.assertEqual(wick_phase.verify_fields(mode, info + f" allow={allowed}"), bool(allowed))
                with self.assertRaises(ValueError):
                    wick_phase.verify_fields(mode, info + f" allow={1 - allowed}")

    def test_rounding_and_unavailable_context(self):
        self.assertTrue(wick_phase.verify_fields("unavailable", "mode=unavailable allow=1"))
        with self.assertRaises(ValueError):
            wick_phase.verify_fields("unavailable", "mode=unavailable allow=0")
        for allowed in ("0", "1"):
            info = f"mode=range eff=0.35000000 wick=0.33333333 opp=0 reclaim=1 allow={allowed}"
            self.assertEqual(wick_phase.verify_fields("range", info), allowed == "1")
        with self.assertRaises(ValueError):
            wick_phase.verify_fields("range", "mode=range eff=nan wick=.7 opp=0 reclaim=1 allow=1")
