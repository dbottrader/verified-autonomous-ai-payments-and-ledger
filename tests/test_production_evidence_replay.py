import copy
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.replay_mode_b_evidence import load_and_replay, FIXTURES


class ProductionEvidenceReplayTests(unittest.TestCase):
    def test_both_real_public_fixtures_replay(self):
        for label, path, kinds in FIXTURES:
            with self.subTest(label=label):
                self.assertEqual(load_and_replay(label, path, kinds), [])

    def test_release_order_negative_control(self):
        label, path, kinds = FIXTURES[0]
        fixture = json.loads(path.read_text())
        fixture["records"][2], fixture["records"][3] = fixture["records"][3], fixture["records"][2]
        temp = ROOT / "tests" / "_temporary_replay_fixture.json"
        try:
            temp.write_text(json.dumps(fixture))
            errors = load_and_replay(label, temp, kinds, emit=False)
            self.assertTrue(any("event order mismatch" in e for e in errors))
        finally:
            temp.unlink(missing_ok=True)

    def test_refund_reason_negative_control(self):
        label, path, kinds = FIXTURES[1]
        fixture = json.loads(path.read_text())
        payload = json.loads(fixture["records"][3]["payload"])
        payload["reason"] = "verifier_refusal"
        fixture["records"][3]["payload"] = json.dumps(payload, separators=(",", ":"))
        temp = ROOT / "tests" / "_temporary_replay_fixture.json"
        try:
            temp.write_text(json.dumps(fixture))
            errors = load_and_replay(label, temp, kinds)
            self.assertTrue(errors)
        finally:
            temp.unlink(missing_ok=True)

    def test_cli_replays_both_production_fixtures(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools/replay_mode_b_evidence.py")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("RESULT: MATCH", result.stdout)


if __name__ == "__main__":
    unittest.main()
