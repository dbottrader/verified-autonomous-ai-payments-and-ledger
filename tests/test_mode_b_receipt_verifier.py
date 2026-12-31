import copy
import json
import pathlib
import unittest

from mode_b_receipt_verifier import verify_mode_b_receipt

FIXTURES = pathlib.Path(__file__).parent.parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ModeBReceiptVerifierTests(unittest.TestCase):
    def test_live_release_vector_matches(self):
        result = verify_mode_b_receipt(load("mode-b-release-job_20261225_118dc5.json"))
        self.assertEqual(result["verdict"], "MATCH")
        self.assertEqual(result["outcome"], "RELEASED")

    def test_autonomous_release_has_no_human_approval_event(self):
        fixture = load("mode-b-release-job_20261225_118dc5.json")
        kinds = [record["kind"] for record in fixture["records"]]
        self.assertEqual(
            kinds,
            [
                "avn_job_created",
                "avn_job_funded",
                "avn_job_checked",
                "avn_policy_evaluated",
                "avn_settlement",
                "avn_checker_paid",
            ],
        )
        self.assertFalse(any("human" in kind or "manual" in kind for kind in kinds))
        result = verify_mode_b_receipt(fixture)
        self.assertEqual(result["verdict"], "MATCH")
        self.assertEqual(result["outcome"], "RELEASED")

    def test_live_refund_vector_matches_as_poster_cancel_not_verifier_refusal(self):
        fixture = load("mode-b-refund-job_20261225_f510d6.json")
        self.assertEqual(fixture["outcome_reason"], "poster_cancel")
        result = verify_mode_b_receipt(fixture)
        self.assertEqual(result["verdict"], "MATCH")
        self.assertEqual(result["outcome"], "REFUNDED")

    def test_release_payload_tamper_refuses(self):
        fixture = load("mode-b-release-job_20261225_118dc5.json")
        payload = json.loads(fixture["records"][3]["payload"])
        payload["precheck"]["recomputed_digest"] = "sha256:" + "0" * 64
        fixture["records"][3]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "entry_hash_mismatch")

    def test_missing_policy_event_refuses(self):
        fixture = load("mode-b-release-job_20261225_118dc5.json")
        fixture["records"] = [e for e in fixture["records"] if e["kind"] != "avn_policy_evaluated"]
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "previous_link_mismatch")

    def test_broken_policy_guard_refuses(self):
        fixture = load("mode-b-release-job_20261225_118dc5.json")
        payload = json.loads(fixture["records"][3]["payload"])
        payload["guards"]["no_open_dispute"] = False
        fixture["records"][3]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "entry_hash_mismatch")

    def test_refund_is_not_mislabeled_as_verifier_refusal(self):
        fixture = load("mode-b-refund-job_20261225_f510d6.json")
        fixture["records"][2]["payload"] = fixture["records"][2]["payload"].replace("poster_cancel", "verifier_refusal")
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "entry_hash_mismatch")

    def test_refund_transaction_tamper_refuses(self):
        fixture = load("mode-b-refund-job_20261225_f510d6.json")
        payload = json.loads(fixture["records"][3]["payload"])
        payload["refund_tx_hash"] = "0x" + "0" * 64
        fixture["records"][3]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "entry_hash_mismatch")

    def test_funding_transaction_tamper_refuses(self):
        fixture = load("mode-b-release-job_20261225_118dc5.json")
        payload = json.loads(fixture["records"][1]["payload"])
        payload["funding_tx_hash"] = "0x" + "0" * 64
        fixture["records"][1]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_mode_b_receipt(fixture)["reason"], "entry_hash_mismatch")


if __name__ == "__main__":
    unittest.main()
