import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from supplement_compliance_gate import audit_script


class TestComplianceGate(unittest.TestCase):
    def test_compliant_script_passes(self):
        script = "Morning routine felt flat until I dialed in daily energy habits that help support clean focus without afternoon crash."
        res = audit_script(script, duration_sec=8.0)
        self.assertTrue(res["passed"])
        self.assertEqual(res["violations"], [])

    def test_banned_cure_claim_fails(self):
        script = "This miracle bottle is guaranteed to cure fatigue overnight."
        res = audit_script(script, duration_sec=4.0)
        self.assertFalse(res["passed"])
        self.assertGreaterEqual(len(res["violations"]), 3)


if __name__ == "__main__":
    unittest.main()
