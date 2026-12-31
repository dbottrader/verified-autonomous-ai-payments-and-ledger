import json
import math
import pathlib
import unittest

from receipt_verifier import canonical_bytes, digest_payload, make_receipt, verify_receipt


class ReceiptVerifierTests(unittest.TestCase):
    def setUp(self):
        self.payload = {"alpha": 1, "beta": "two"}
        self.receipt = make_receipt(self.payload)

    def test_unchanged_payload_matches(self):
        self.assertEqual(
            verify_receipt(self.receipt),
            {"verdict": "MATCH", "reason": "digest_recomputed"},
        )

    def test_fixed_external_fixture_matches(self):
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "valid-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertEqual(
            verify_receipt(fixture),
            {"verdict": "MATCH", "reason": "digest_recomputed"},
        )

    def test_changed_payload_refuses(self):
        tampered = dict(self.receipt)
        tampered["payload"] = {"alpha": 1, "beta": "changed"}
        self.assertEqual(verify_receipt(tampered)["reason"], "digest_mismatch")

    def test_unknown_envelope_key_refuses(self):
        tampered = dict(self.receipt)
        tampered["extra"] = True
        self.assertEqual(verify_receipt(tampered)["reason"], "envelope_keys_mismatch")

    def test_unknown_schema_refuses(self):
        tampered = dict(self.receipt)
        tampered["schema"] = "future/99"
        self.assertEqual(verify_receipt(tampered)["reason"], "unsupported_schema")

    def test_malformed_digest_refuses(self):
        tampered = dict(self.receipt)
        tampered["payload_sha256"] = "not-a-digest"
        self.assertEqual(verify_receipt(tampered)["reason"], "digest_malformed")

    def test_non_object_envelope_refuses(self):
        self.assertEqual(verify_receipt([])["reason"], "envelope_not_object")

    def test_non_object_payload_refuses(self):
        tampered = dict(self.receipt)
        tampered["payload"] = ["not", "an", "object"]
        self.assertEqual(verify_receipt(tampered)["reason"], "payload_not_object")

    def test_nan_payload_refuses(self):
        tampered = {"schema": self.receipt["schema"], "payload": {"bad": math.nan},
                    "payload_sha256": "0" * 64}
        self.assertEqual(
            verify_receipt(tampered)["reason"], "payload_not_canonicalizable"
        )

    def test_uppercase_digest_refuses(self):
        tampered = dict(self.receipt)
        tampered["payload_sha256"] = self.receipt["payload_sha256"].upper()
        self.assertEqual(verify_receipt(tampered)["reason"], "digest_malformed")

    def test_canonicalization_is_key_order_independent_and_utf8(self):
        left = {"z": "café", "a": {"y": 2, "x": 1}}
        right = {"a": {"x": 1, "y": 2}, "z": "café"}
        self.assertEqual(canonical_bytes(left), canonical_bytes(right))
        self.assertIn("café".encode("utf-8"), canonical_bytes(left))
        self.assertEqual(digest_payload(left), digest_payload(right))


    def test_public_ledger_fixture_matches(self):
        from public_ledger_verifier import verify_public_ledger_fixture
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "mainnet-seq-879-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertEqual(
            verify_public_ledger_fixture(fixture),
            {"verdict": "MATCH", "reason": "ledger_hashes_and_adjacent_link_recomputed"},
        )

    def test_public_ledger_amount_tamper_refuses(self):
        from public_ledger_verifier import verify_public_ledger_fixture
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "mainnet-seq-879-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        payload = json.loads(fixture["entry"]["payload"])
        payload["amount_hhc"] = 450
        fixture["entry"]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_public_ledger_fixture(fixture)["reason"], "entry_hash_mismatch")

    def test_public_ledger_transaction_tamper_refuses(self):
        from public_ledger_verifier import verify_public_ledger_fixture
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "mainnet-seq-879-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        payload = json.loads(fixture["entry"]["payload"])
        payload["tx"] = "0x" + "0" * 64
        fixture["entry"]["payload"] = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(verify_public_ledger_fixture(fixture)["reason"], "entry_hash_mismatch")

    def test_public_ledger_previous_link_tamper_refuses(self):
        from public_ledger_verifier import verify_public_ledger_fixture
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "mainnet-seq-879-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        fixture["entry"]["prev_hash"] = "0" * 64
        self.assertEqual(verify_public_ledger_fixture(fixture)["reason"], "entry_hash_mismatch")

    def test_public_ledger_sequence_gap_refuses(self):
        from public_ledger_verifier import verify_public_ledger_fixture
        fixture_path = pathlib.Path(__file__).parent.parent / "fixtures" / "mainnet-seq-879-receipt.json"
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        fixture["entry"]["seq"] += 2
        self.assertEqual(verify_public_ledger_fixture(fixture)["reason"], "sequence_not_consecutive")


if __name__ == "__main__":
    unittest.main()
