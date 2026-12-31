"""Negative controls: every verifier must REFUSE tampered input.

Added on outside-evaluator recommendation (2026-12-30): the kit shipped
positive fixtures and an in-demo tamper print, but no test-level negative
controls binding each verifier's REFUSAL path. These tests close that gap.
"""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mode_b_receipt_verifier import verify_mode_b_receipt
from public_ledger_verifier import verify_public_ledger_fixture
from receipt_verifier import make_receipt, verify_receipt


def load_fixture(name: str):
    return json.loads((ROOT / "fixtures" / name).read_text(encoding="utf-8"))


class ReceiptNegativeControls(unittest.TestCase):
    def test_tampered_receipt_payload_refused(self):
        receipt = make_receipt({"claim": "unchanged", "sequence": 1})
        self.assertEqual(verify_receipt(receipt)["verdict"], "MATCH")
        receipt["payload"]["claim"] = "changed after sealing"
        self.assertEqual(verify_receipt(receipt)["verdict"], "REFUSAL")


class PublicLedgerNegativeControls(unittest.TestCase):
    def setUp(self):
        self.fixture = load_fixture("mainnet-seq-879-receipt.json")
        self.assertEqual(
            verify_public_ledger_fixture(self.fixture)["verdict"], "MATCH"
        )

    def test_amount_tamper_refused(self):
        tampered = copy.deepcopy(self.fixture)
        payload = json.loads(tampered["entry"]["payload"])
        payload["amount_hhc"] = 450
        tampered["entry"]["payload"] = json.dumps(
            payload, separators=(",", ":"), ensure_ascii=True
        )
        self.assertEqual(
            verify_public_ledger_fixture(tampered)["verdict"], "REFUSAL"
        )

    def test_prev_hash_tamper_refused(self):
        tampered = copy.deepcopy(self.fixture)
        tampered["entry"]["prev_hash"] = "0" * 64
        self.assertEqual(
            verify_public_ledger_fixture(tampered)["verdict"], "REFUSAL"
        )

    def test_wrong_expected_binding_refused(self):
        result = verify_public_ledger_fixture(
            self.fixture, expected_job_id="job_does_not_match"
        )
        self.assertEqual(result["verdict"], "REFUSAL")
        self.assertEqual(result["reason"], "unexpected_job_id")


class ModeBNegativeControls(unittest.TestCase):
    def test_release_payload_tamper_refused(self):
        fixture = load_fixture("mode-b-release-job_20261225_118dc5.json")
        self.assertEqual(verify_mode_b_receipt(fixture)["verdict"], "MATCH")
        tampered = copy.deepcopy(fixture)
        record = tampered["records"][4]
        payload = json.loads(record["payload"])
        payload["gross_escrow_hhc"] = "999.00"
        record["payload"] = json.dumps(
            payload, separators=(",", ":"), ensure_ascii=True
        )
        self.assertEqual(verify_mode_b_receipt(tampered)["verdict"], "REFUSAL")


if __name__ == "__main__":
    unittest.main()
