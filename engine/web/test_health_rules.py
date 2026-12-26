"""Run from the engine folder:  python web/test_health_rules.py"""
import unittest
from datetime import date

from health_rules import recheck_due, score

T = date(2026, 12, 26)


def deal(**kw):
    c = {k: [kw.pop(k, "CLEAR"), ""] for k in ("vote", "financing", "regulatory", "termination")}
    return {"target": "X", "outcome": "live", "checked": "2026-12-26", "checks": c, **kw}


class Rules(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(score(deal(), T)[0], "ON TRACK")
        self.assertEqual(score(deal(regulatory="OPEN"), T)[0], "WAITING")
        self.assertEqual(score(deal(regulatory="WARNING", vote="OPEN"), T)[0], "WATCH")
        self.assertEqual(score(deal(regulatory="WARNING", vote="FAILED"), T)[0], "AT RISK")
        self.assertEqual(score(deal(outcome="completed"), T)[0], "COMPLETED")
        self.assertEqual(score(deal(outcome="ended"), T)[0], "ENDED")

    def test_deadline(self):
        self.assertEqual(score(deal(long_stop="2027-01-25"), T)[0], "WATCH")
        self.assertEqual(score(deal(long_stop="2027-01-26"), T)[0], "ON TRACK")
        self.assertEqual(score(deal(long_stop="2026-12-25"), T)[0], "AT RISK")

    def test_recheck(self):
        self.assertFalse(recheck_due(deal(checked="2026-12-12"), T))
        self.assertTrue(recheck_due(deal(checked="2026-12-11"), T))
        self.assertTrue(recheck_due(deal(next_date="2026-12-25"), T))


if __name__ == "__main__":
    unittest.main()
