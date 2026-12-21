import unittest
from datetime import datetime, timedelta, timezone
from .learning import replay

class LearningTests(unittest.TestCase):
    def test_delayed_outcome(self):
        t = datetime(2025,1,1,tzinfo=timezone.utc)
        k = ("K0","long",1,2,0)
        rows = [(t,t+timedelta(minutes=10),k,2.,"a"),
                (t+timedelta(minutes=5),t+timedelta(minutes=20),k,-1.,"b"),
                (t+timedelta(minutes=10),t+timedelta(minutes=30),k,1.,"c"),
                (t+timedelta(minutes=11),t+timedelta(minutes=40),k,1.,"d")]
        a,b,c,d = list(replay(rows))
        self.assertEqual([a["samples"],b["samples"],c["samples"],d["samples"]],[0,0,0,1])
        self.assertEqual(d["expected_r"],2.)
        self.assertEqual(d["win_probability"],1.)
        self.assertFalse(d["sufficient_history"])

    def test_unseen_context_shrinks_to_parent(self):
        t = datetime(2025,1,1,tzinfo=timezone.utc)
        k = ("K0","long",1,2,0)
        j = ("K0","long",3,2,0)
        a,b = list(replay([(t,t+timedelta(minutes=1),k,-1.,"a"),
                          (t+timedelta(minutes=2),t+timedelta(minutes=3),j,2.,"b")]))
        self.assertEqual(b["samples"],0)
        self.assertEqual(b["expected_r"],-1.)
        self.assertFalse(b["sufficient_history"])

if __name__ == "__main__":
    unittest.main()
