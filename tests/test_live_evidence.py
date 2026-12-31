import hashlib
import io
import json
import tempfile
import unittest
from email.message import Message
from urllib.error import HTTPError
from pathlib import Path
from unittest.mock import patch

import tools.acquire_live_evidence as mod
from tools.acquire_live_evidence import (
    address_topic,
    amount_units,
    canonical_ledger_hash,
    deep_value,
    payload_for,
    canonical_status,
    classify_event,
    collect_tx_refs,
)


class LiveEvidenceTests(unittest.TestCase):

    def test_rpc_call_archives_exact_request_response_headers_and_hash(self):
        class FakeResponse:
            status = 200
            headers = {"Content-Type": "application/json", "Date": "Tue, 29 Dec 2026 07:00:00 GMT"}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"jsonrpc":"2.0","id":7,"result":"0x2105"}'

        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "rpc.jsonl"
            with patch.object(mod.urllib.request, "urlopen", return_value=FakeResponse()) as mocked:
                result = mod.rpc_call("https://base-rpc.publicnode.com", "eth_chainId", [], transcript, 7)
            self.assertEqual(result, "0x2105")
            row = json.loads(transcript.read_text().splitlines()[0])
            sent_body = mocked.call_args.args[0].data.decode("utf-8")
            self.assertEqual(row["request_body"], sent_body)
            self.assertEqual(row["response_body"], '{"jsonrpc":"2.0","id":7,"result":"0x2105"}')
            self.assertEqual(row["response_body_sha256"], hashlib.sha256(FakeResponse().read()).hexdigest())
            self.assertEqual(row["response_headers"]["Content-Type"], "application/json")
            self.assertEqual(row["endpoint_host"], "base-rpc.publicnode.com")

    def _receipt_fixture(self, log_index=43):
        tx = "0x" + "1" * 64
        sender = "0x" + "2" * 40
        recipient = "0x" + "3" * 40
        block_hash = "0x" + "4" * 64
        token = mod.TOKEN
        tx_info = {"hash": tx, "from": sender, "to": token}
        receipt = {
            "transactionHash": tx, "from": sender, "to": token,
            "status": "0x1", "blockNumber": hex(100), "blockHash": block_hash,
            "logs": [{
                "address": token,
                "topics": [mod.TRANSFER_TOPIC, mod.address_topic(sender), mod.address_topic(recipient)],
                "data": hex(5 * 10**18), "logIndex": hex(log_index),
            }],
        }
        item = {
            "seq": 900, "program": "QUEST-004", "class": "external_quest_004",
            "tx": tx, "block": 100, "amount_hhc": "5",
            "expected_recipient": recipient, "expected_sender": sender,
            "expected_transaction_from": sender, "expected_transaction_to": token,
            "expected_block_hash": block_hash, "expected_log_index": 43,
        }
        return item, tx_info, receipt, {"hash": block_hash}

    def test_historical_receipt_binds_transaction_block_and_exact_transfer_log(self):
        item, tx_info, receipt, block = self._receipt_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "rpc_call", side_effect=[tx_info, receipt, block]) as rpc:
                result = mod.verify_receipt(
                    "https://base-rpc.publicnode.com", Path(tmp) / "rpc.jsonl",
                    [1], item, {}, 18, 120,
                )
        self.assertEqual(result["verdict"], "MATCH")
        self.assertEqual(result["transfer"]["log_index"], 43)
        self.assertEqual(result["canonical_block_hash"], block["hash"])
        self.assertEqual([c.args[1] for c in rpc.call_args_list], [
            "eth_getTransactionByHash", "eth_getTransactionReceipt", "eth_getBlockByNumber"
        ])

    def test_historical_receipt_rejects_wrong_pinned_log_index(self):
        item, tx_info, receipt, block = self._receipt_fixture(log_index=44)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "rpc_call", side_effect=[tx_info, receipt, block]):
                with self.assertRaisesRegex(mod.EvidenceError, "expected one exact HHC Transfer"):
                    mod.verify_receipt(
                        "https://base-rpc.publicnode.com", Path(tmp) / "rpc.jsonl",
                        [1], item, {}, 18, 120,
                    )

    def test_historical_receipt_rejects_wrong_pinned_block_hash(self):
        item, tx_info, receipt, block = self._receipt_fixture()
        item["expected_block_hash"] = "0x" + "5" * 64
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "rpc_call", side_effect=[tx_info, receipt, block]):
                with self.assertRaisesRegex(mod.EvidenceError, "pinned expectation"):
                    mod.verify_receipt(
                        "https://base-rpc.publicnode.com", Path(tmp) / "rpc.jsonl",
                        [1], item, {}, 18, 120,
                    )

    def test_historical_receipt_rejects_wrong_transaction_sender(self):
        item, tx_info, receipt, block = self._receipt_fixture()
        item["expected_transaction_from"] = "0x" + "6" * 40
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "rpc_call", side_effect=[tx_info, receipt, block]):
                with self.assertRaisesRegex(mod.EvidenceError, "transaction sender mismatch"):
                    mod.verify_receipt(
                        "https://base-rpc.publicnode.com", Path(tmp) / "rpc.jsonl",
                        [1], item, {}, 18, 120,
                    )

    def test_corpus_index_artifact_hash_and_size_match(self):
        raw = b"screened public artifact"
        digest = hashlib.sha256(raw).hexdigest()
        result = mod.grade_pinned_artifact_response(len(raw), digest, raw, 200)
        self.assertEqual(result["grade"], "MATCH")
        self.assertEqual(result["observed_sha256"], digest)

    def test_corpus_index_artifact_hash_mismatch_is_wrong(self):
        raw = b"screened public artifact"
        result = mod.grade_pinned_artifact_response(len(raw), "0" * 64, raw, 200)
        self.assertEqual(result["grade"], "WRONG")

    def test_corpus_index_artifact_missing_route_is_not_established(self):
        result = mod.grade_pinned_artifact_response(10, "0" * 64, b"", 410)
        self.assertEqual(result["grade"], "NOT_ESTABLISHED")

    def test_status_board_client_rendering_is_not_misgraded_as_missing_rows(self):
        html = '<script>var BOARD_SOURCE_URL="/live-state.json"; function boardFromLiveState(live){} fetch(BOARD_SOURCE_URL)</script><noscript><a href="/live-state.json">Live counts</a></noscript>'
        records = [{"seq": 807, "tx": "0x" + "1" * 64}]
        result = mod.classify_status_board(html, records, None)
        self.assertEqual(result["grade"], "MATCH_AS_CLIENT_RENDERED; STATIC_HTML_ROWS_NOT_PRERENDERED")
        self.assertTrue(result["client_rendered_from_live_state"])
        self.assertEqual(result["static_missing_transaction_rows"], [807])
        self.assertTrue(result["noscript_source_link"])

    def test_status_board_refund_copy_must_match_ledger_reason(self):
        html = '<p>Refusal-refunded: job_20261225_f510d6</p>'
        result = mod.classify_status_board(html, [], "poster_cancel")
        self.assertTrue(result["refund_label_wrong"])
        self.assertIn("WRONG_REFUND_LABEL", result["grade"])



    def test_historical_rpc_archives_http_402_body_and_headers(self):
        url = "https://base-rpc.publicnode.com"
        headers = Message()
        headers["Content-Type"] = "application/json"
        error = HTTPError(url, 402, "Payment Required", headers, io.BytesIO(b'{"error":"payment required"}'))
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "rpc.jsonl"
            with patch.object(mod.urllib.request, "urlopen", side_effect=error):
                with self.assertRaisesRegex(mod.EvidenceError, "HTTP 402"):
                    mod.rpc_call(url, "eth_blockNumber", [], transcript, 1)
            row = json.loads(transcript.read_text().splitlines()[0])
            self.assertEqual(row["http_status"], 402)
            self.assertEqual(row["response_body"], '{"error":"payment required"}')
            self.assertEqual(row["response_body_sha256"], hashlib.sha256(row["response_body"].encode()).hexdigest())

    def test_optional_source_capture_preserves_404_body_and_headers(self):
        url = "https://asin-hhc.org/ace-build-files-errata"
        headers = Message()
        headers["Content-Type"] = "text/plain"
        error = HTTPError(url, 404, "Not Found", headers, io.BytesIO(b"route not found"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ace-build-files-errata.html"
            with patch.object(mod.urllib.request, "urlopen", side_effect=error):
                result = mod.get_optional_text(url, out)
            self.assertEqual(result["http_status"], 404)
            self.assertEqual(out.read_bytes(), b"route not found")
            metadata = json.loads(out.with_name(out.name + ".http.json").read_text())
            self.assertEqual(metadata["http_status"], 404)
            self.assertEqual(metadata["body_sha256"], hashlib.sha256(b"route not found").hexdigest())

    def test_json_source_capture_preserves_http_metadata(self):
        class FakeResponse:
            status = 200
            headers = {"Content-Type": "application/json", "ETag": '"abc"'}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"schema":"test/1","value":8}'
            def geturl(self): return "https://asin-hhc.org/live-state.json"

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "live-state.json"
            with patch.object(mod.urllib.request, "urlopen", return_value=FakeResponse()):
                parsed, raw = mod.get_json("https://asin-hhc.org/live-state.json", out)
            self.assertEqual(parsed["value"], 8)
            self.assertEqual(out.read_bytes(), raw)
            metadata = json.loads(out.with_name(out.name + ".http.json").read_text())
            self.assertEqual(metadata["http_status"], 200)
            self.assertEqual(metadata["response_headers"]["ETag"], '"abc"')
            self.assertEqual(metadata["body_sha256"], hashlib.sha256(raw).hexdigest())

    def test_ledger_hash_is_stable(self):
        entry = {
            "ts": 1,
            "actor": "test",
            "kind": "event",
            "payload": "{\"ok\":true}",
            "prev_hash": "0" * 64,
        }
        self.assertEqual(
            canonical_ledger_hash(entry),
            "8406475c32f5bf019bfb01d4f4d647ebc4f06785e4a2d51d85cb793c277039f7",
        )

    def test_overlay_without_canon_label_is_classified_for_v1_recompute(self):
        self.assertEqual(canonical_status({"seq": 829}), "v1_unlabelled")

    def test_legacy_segment_is_linkage_only(self):
        self.assertEqual(canonical_status({"seq": 15, "canon": "v0-compat"}), "legacy")

    def test_unknown_canon_label_refuses(self):
        with self.assertRaises(Exception):
            canonical_status({"seq": 829, "canon": "v0"})

    def test_address_topic(self):
        self.assertEqual(
            address_topic("0x7F591D52EC1A479fe0bDC8F9aC4a6645958dC20E"),
            "0x0000000000000000000000007f591d52ec1a479fe0bdc8f9ac4a6645958dc20e",
        )

    def test_decimal_amount_exact(self):
        self.assertEqual(amount_units("4.5", 18), 4500000000000000000)
        with self.assertRaises(Exception):
            amount_units("0.0000000000000000001", 18)

    def test_deep_value(self):
        self.assertEqual(deep_value({"outer": {"to": "0xabc"}}, ("to",)), "0xabc")

    def test_payload_json_string(self):
        entry = {"seq": 1, "payload": "{\"tx\":\"0x123\"}"}
        self.assertEqual(payload_for(entry)["tx"], "0x123")


if __name__ == "__main__":
    unittest.main()
