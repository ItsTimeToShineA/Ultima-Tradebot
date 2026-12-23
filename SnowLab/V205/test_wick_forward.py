import unittest

from .wick_forward import outcome


class ForwardLabelTest(unittest.TestCase):
    def test_strictly_future_and_directional(self):
        bars = {t: (100, 100 + t / 300) for t in range(0, 2100, 300)}
        bars[0] = (2000, 1)
        self.assertEqual(outcome(bars, 0, 1, 2100), "continuation")
        self.assertEqual(outcome(bars, 2, -1, 2100), "countertrend")
        self.assertIsNone(outcome(bars, 2, -1, 2099))

    def test_missing_bar_and_range(self):
        bars = {t: (100, 100 + (t // 300) % 2) for t in range(300, 2100, 300)}
        self.assertEqual(outcome(bars, 0, 1, 2100), "range")
        del bars[900]
        self.assertIsNone(outcome(bars, 0, 1, 2100))
