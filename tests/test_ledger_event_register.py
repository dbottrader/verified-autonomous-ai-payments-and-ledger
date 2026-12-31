import json
import tempfile
import unittest
from pathlib import Path

from tools.acquire_live_evidence import (
    build_ledger_event_register,
    classify_event,
    collect_tx_refs,
    classify_feeds,
)


class LedgerEventRegisterTests(unittest.TestCase):
    def test_verification_refusal_is_explicit(self):
        category, outcome, tags = classify_event(
            {"seq": 546, "kind": "verification_gate_receipt"},
            {"outcome": "REFUSED", "reason": "NO_INDEPENDENT_WITNESS"},
        )
        self.assertEqual(category, "verification_gate")
        self.assertEqual(outcome, "REFUSAL")
        self.assertIn("refusal", tags)

    def test_paid_refusal_is_settlement_with_refusal_tag(self):
        category, outcome, tags = classify_event(
            {"seq": 827, "kind": "quest_settlement"},
            {"replay": "seq 1-800 REFUSAL at seq 205 (reproducible, Erratum 001); house recompute MATCH"},
        )
        self.assertEqual(category, "external_quest_settlement")
        self.assertEqual(outcome, "SETTLED")
        self.assertIn("replay_refusal_seq205", tags)

    def test_erratum_and_late_attestation_are_separate_categories(self):
        self.assertEqual(
            classify_event({"seq": 825, "kind": "ledger_audit_annotation"}, {})[:2],
            ("ledger_erratum", "ERRATUM"),
        )
        self.assertEqual(
            classify_event({"seq": 826, "kind": "settlement_reconciliation"}, {})[:2],
            ("late_settlement_attestation", "LATE_ATTESTATION"),
        )

    def test_nested_transaction_references_are_collected(self):
        a = "0x" + "a" * 64
        b = "0x" + "b" * 64
        self.assertEqual(collect_tx_refs({"tx": a, "nested": {"funding_tx_hash": b}}), [a, b])


    def test_status_manifest_nested_reconciliation_is_detected(self):
        live_state = {
            "generated_at": "2026-12-29T06:46:47Z",
            "sequences": {"ledger": {"head_seq": 891, "head_hash": "h" * 64, "snapshot_head_seq": 849, "snapshot_head_hash": "c" * 64}},
            "counts": {"sales": 0, "revenue_usd": 0, "quest_004_slots": "46/50", "join_001_claimed": "0/100"},
            "settlements": {
                "head_counter": {"settled": 4, "settled_by_class": {"house": 0}},
                "by_program": {"QUEST-004": 4, "QUEST-005": 1, "AVN-TEST-BOUNTY": 1, "AVN-ESCROW": 2},
                "reconciled_settled_total": 8,
                "records": [{"seq": i, "tx": "0x" + format(i, "064x")} for i in range(1, 9)],
            },
        }
        counts = {
            "sales": 0, "revenue_usd": 0, "settled": 4,
            "settled_by_class": {
                "external_quest_004": 4, "house": 0, "external_quest_005": 1,
                "house_avn_test_bounty": 1, "house_avn_escrow": 2,
            },
            "reconciled_settled_total": 8, "quest_004_slots": "46/50", "join_001_claimed": "0/100",
        }
        embedded = {
            "sequences": {"ledger": {"head_seq": 891, "head_hash": "h" * 64, "snapshot_head_seq": 828, "snapshot_head_hash": "b" * 64}},
            "settlements": {
                "reconciled_settled_total": 7, "ledger_entries_total": 8,
                "records": [{} for _ in range(8)], "head_counter": {"settled": 4},
                "reconciliation": {"uncounted_by_head_counter": [{}, {}, {}, {}]},
            },
        }
        status_json = {
            "schema": "asin-hhc-status-manifest/1", "generated_at": "2026-12-29T06:46:52Z",
            "counts_as_of": "2026-12-26", "honest_counts": counts,
            "ledger": {"head_seq": 853, "head_hash": "s" * 64}, "live_state": embedded,
        }
        ops = {
            "generated_at": "2026-12-28T10:44:04Z",
            "counts": {"data": {
                "sales": 0, "revenue_usd": 0, "settled": 4,
                "settled_by_class": counts["settled_by_class"], "reconciled_settled_total": 8,
                "quest_004_slots_remaining": "46/50", "join_001_claimed": "0/100",
            }},
            "ledger": {"data": {"head_seq": 853}},
        }
        status_html = "Refusal-refunded " + " ".join(row["tx"] for row in live_state["settlements"]["records"])
        refund = {"records": [{"kind": "avn_refund", "payload": "{\"reason\":\"poster_cancel\"}"}]}
        entries = [{"seq": i, "hash": "x" * 64} for i in range(1, 892)]
        entries[827]["hash"] = "b" * 64
        entries[848]["hash"] = "c" * 64
        entries[852]["hash"] = "s" * 64
        entries[890]["hash"] = "h" * 64
        findings = classify_feeds(
            live_state, {"head_seq": 853, "head_hash": "s" * 64},
            ops, status_json, status_html, refund, entries,
        )
        by_source = {row["source"]: row for row in findings}
        self.assertIn("WRONG_NESTED_RECONCILIATION_FIELD_DISCLOSED", by_source["/status.json"]["grade"])
        self.assertIn("DISTINCT_HASH_VALID_SNAPSHOT_BASES", by_source["/status.json"]["grade"])
        self.assertIn("STALE_AS_LIVE_FEED", by_source["/ops.json"]["grade"])
        self.assertIn("WRONG_REFUND_LABEL", by_source["/status"]["grade"])

    def test_register_is_row_by_row_and_machine_readable(self):
        payload = json.dumps({"outcome": "REFUSED", "claimant_replay_method": "NOT ESTABLISHED"})
        entries = [
            {"seq": 1, "ts": 1, "actor": "a", "kind": "genesis", "payload": "{}", "prev_hash": "0" * 64, "hash": "1" * 64, "canon": "v0-compat"},
            {"seq": 16, "ts": 2, "actor": "b", "kind": "verification_gate_receipt", "payload": payload, "prev_hash": "1" * 64, "hash": "2" * 64, "canon": "v1"},
        ]
        live_state = {
            "generated_at": "2026-12-29T00:00:00Z",
            "sequences": {"ledger": {"head_seq": 2, "head_hash": "2" * 64}},
        }
        with tempfile.TemporaryDirectory() as tmp:
            result = build_ledger_event_register(entries, live_state, Path(tmp))
            register = json.loads((Path(tmp) / "ledger-event-register.json").read_text())
            self.assertEqual(result["row_count"], 2)
            self.assertEqual(register["row_count"], 2)
            self.assertEqual(register["records"][1]["outcome"], "REFUSAL")
            self.assertEqual(register["records"][1]["claimant_replay_method"], "NOT ESTABLISHED")
            self.assertTrue((Path(tmp) / "ledger-event-register.csv").exists())


if __name__ == "__main__":
    unittest.main()
