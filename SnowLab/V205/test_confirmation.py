import unittest
from . import confirmation,entries,trend_mt5
from .test_entries import trade,fixture


class ConfirmationTests(unittest.TestCase):
    def test_alignment_preserves_trades(self):
        rows=[trade(i,100+i*20,-1) for i in range(35)]
        def study(label):
            return confirmation.evaluate(rows,lambda x:entries.Snapshot(label,"support"))
        aligned=study("with")
        self.assertEqual(aligned["TrendWick"]["trades"],30)
        self.assertEqual(aligned["Bestätigung"]["trades"],30)
        self.assertEqual(aligned["Uneinheitlich"]["trades"],35)
        self.assertEqual(study("mixed")["Uneinheitlich"]["trades"],30)

    def test_same_second_learn_before_decision_rejected(self):
        rows,events,stats=fixture(2)
        events[3]["now"]=events[2]["now"]
        with self.assertRaisesRegex(ValueError,"Abschlüsse"):
            trend_mt5.audit(events,rows,stats,lambda x:entries.Snapshot("with","support"))

