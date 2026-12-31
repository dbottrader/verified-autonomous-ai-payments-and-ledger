import hashlib
import importlib.util
import io
import pathlib
import unittest
from email.message import Message
from unittest.mock import patch

MODULE = pathlib.Path(__file__).resolve().parents[1] / "tools" / "verify_base_receipts.py"
spec = importlib.util.spec_from_file_location("verify_base_receipts", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class BaseReceiptVerifierTests(unittest.TestCase):
    def test_decimal_amount_conversion_is_exact(self):
        self.assertEqual(mod.amount_to_units("0.1", 18), 10**17)
        self.assertEqual(mod.amount_to_units("0.25", 18), 25 * 10**16)

    def test_amount_with_excess_precision_is_rejected(self):
        with self.assertRaises(ValueError):
            mod.amount_to_units("0.0000000000000000001", 18)

    def test_exact_transfer_log_and_canonical_block_pass(self):
        recipient = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        tx_hash = "0x" + "1" * 64
        receipt = {
            "transactionHash": tx_hash,
            "status": "0x1",
            "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, "0x" + "0" * 64, mod.addr_topic(recipient)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            result = mod.verify_transfer("rpc", "refund", tx_hash, 100,
                                         recipient, "5", 18, 120, 12)
        self.assertEqual(result, [])

    def test_funding_transfer_binds_exact_log_index_sender_and_amount(self):
        sender = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        tx_hash = "0x" + "1" * 64
        receipt = {
            "transactionHash": tx_hash,
            "status": "0x1",
            "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "logIndex": hex(64),
                "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, mod.addr_topic(sender),
                           mod.addr_topic("0x" + "3" * 40)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            result = mod.verify_funding_transfer("rpc", "funding", tx_hash, 100,
                                                 sender, "5", 18, 120, 12, 64)
        self.assertEqual(result, [])

    def test_funding_transfer_wrong_log_index_refuses(self):
        sender = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        tx_hash = "0x" + "1" * 64
        receipt = {
            "transactionHash": tx_hash,
            "status": "0x1",
            "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "logIndex": hex(63),
                "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, mod.addr_topic(sender),
                           mod.addr_topic("0x" + "3" * 40)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            result = mod.verify_funding_transfer("rpc", "funding", tx_hash, 100,
                                                 sender, "5", 18, 120, 12, 64)
        self.assertTrue(any("log index 64" in item for item in result))

    def test_wrong_recipient_refuses(self):
        recipient = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        receipt = {
            "transactionHash": "0x" + "1" * 64,
            "status": "0x1",
            "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, "0x" + "0" * 64,
                           mod.addr_topic("0x" + "2" * 40)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            result = mod.verify_transfer("rpc", "refund", "0x" + "1" * 64, 100,
                                         recipient, "5", 18, 120, 12)
        self.assertTrue(any("no matching HHC Transfer log" in item for item in result))

    def test_noncanonical_block_refuses(self):
        receipt = {
            "transactionHash": "0x" + "1" * 64,
            "status": "0x1",
            "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": "0x" + "3" * 64}]):
            result = mod.verify_transfer("rpc", "refund", "0x" + "1" * 64, 100,
                                         "0x" + "1" * 40, "5", 18, 120, 12)
        self.assertTrue(any("canonical block" in item for item in result))


    def test_decoded_transfer_logs_expose_sender_recipient_and_log_index(self):
        sender = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        recipient = "0x" + "3" * 40
        receipt = {"logs": [{
            "logIndex": hex(64),
            "address": mod.TOKEN,
            "topics": [mod.TRANSFER_TOPIC, mod.addr_topic(sender), mod.addr_topic(recipient)],
            "data": hex(5 * 10**18),
        }]}
        decoded = mod.decoded_transfer_logs(receipt, 18)
        self.assertEqual(decoded[0]["log_index"], 64)
        self.assertEqual(decoded[0]["sender"], sender)
        self.assertEqual(decoded[0]["recipient"], recipient)
        self.assertEqual(decoded[0]["amount_hhc"], "5")

    def test_transfer_can_bind_exact_sender_and_log_index(self):
        sender = "0x14fe026dc2cc3d547eade2929b5f615bd07bd9a0"
        recipient = "0x" + "3" * 40
        tx_hash = "0x" + "1" * 64
        receipt = {
            "transactionHash": tx_hash, "status": "0x1", "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "logIndex": hex(64), "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, mod.addr_topic(sender), mod.addr_topic(recipient)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            result = mod.verify_transfer(
                "rpc", "refund", tx_hash, 100, recipient, "5", 18, 120, 12,
                expected_sender=sender, expected_log_index=64,
            )
        self.assertEqual(result, [])

    def test_rpc_preserves_raw_request_and_response(self):
        class FakeResponse:
            status = 200
            headers = {"Content-Type": "application/json"}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"jsonrpc":"2.0","id":1,"result":"0x123"}'
        mod.RPC_TRANSCRIPT.clear()
        mod.RPC_COUNTER = 0
        with patch.object(mod.urllib.request, "urlopen", return_value=FakeResponse()):
            result = mod.rpc("https://base-rpc.publicnode.com", "eth_blockNumber", [])
        self.assertEqual(result, "0x123")
        self.assertEqual(mod.RPC_TRANSCRIPT[0]["response_body"], '{"jsonrpc":"2.0","id":1,"result":"0x123"}')
        row = mod.RPC_TRANSCRIPT[0]
        self.assertEqual(row["request"]["method"], "eth_blockNumber")
        self.assertEqual(row["request_body_sha256"], hashlib.sha256(row["request_body"].encode()).hexdigest())
        self.assertEqual(row["response_body_sha256"], hashlib.sha256(row["response_body"].encode()).hexdigest())


    def test_rpc_rejects_mismatched_jsonrpc_response_id(self):
        class FakeResponse:
            status = 200
            headers = {"Content-Type": "application/json"}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"jsonrpc":"2.0","id":99,"result":"0x123"}'
        mod.RPC_TRANSCRIPT.clear()
        mod.RPC_COUNTER = 0
        with patch.object(mod.urllib.request, "urlopen", return_value=FakeResponse()):
            with self.assertRaisesRegex(mod.RpcError, "response id mismatch"):
                mod.rpc("https://base-rpc.publicnode.com", "eth_blockNumber", [])
        self.assertIn("response_body_sha256", mod.RPC_TRANSCRIPT[0])

    def test_rpc_archives_http_error_body_and_status(self):
        url = "https://base-rpc.publicnode.com"
        headers = Message()
        headers["Content-Type"] = "application/json"
        error = mod.HTTPError(url, 402, "Payment Required", headers, io.BytesIO(b'{"error":"payment required"}'))
        mod.RPC_TRANSCRIPT.clear()
        mod.RPC_COUNTER = 0
        with patch.object(mod.urllib.request, "urlopen", side_effect=error):
            with self.assertRaisesRegex(mod.RpcError, "HTTP 402"):
                mod.rpc(url, "eth_blockNumber", [])
        row = mod.RPC_TRANSCRIPT[0]
        self.assertEqual(row["http_status"], 402)
        self.assertEqual(row["response_body"], '{"error":"payment required"}')
        self.assertEqual(row["response_body_sha256"], hashlib.sha256(row["response_body"].encode()).hexdigest())

    def test_persist_evidence_writes_jsonl_and_hashed_summary(self):
        import hashlib
        import json
        import tempfile
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            transcript = pathlib.Path(tmp) / "rpc.jsonl"
            summary = pathlib.Path(tmp) / "receipt.json"
            mod.RPC_TRANSCRIPT[:] = [{"request": {"method": "eth_blockNumber"}, "response_body": "{}"}]
            mod.CHECK_RESULTS[:] = [{"label": "test", "verdict": "MATCH"}]
            args = SimpleNamespace(transcript=str(transcript), json_out=str(summary), confirmations=12)
            mod.persist_evidence(args, 8453, 18, 76000000, "PASS")
            raw = transcript.read_bytes()
            self.assertTrue(raw.endswith(b"\n"))
            document = json.loads(summary.read_text())
            self.assertEqual(document["rpc_pair_count"], 1)
            self.assertEqual(document["rpc_transcript_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(document["checks"][0]["verdict"], "MATCH")


    def test_transfer_rejects_wrong_pinned_block_hash(self):
        receipt = {
            "transactionHash": "0x" + "1" * 64, "status": "0x1", "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64, "logs": [],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            errors = mod.verify_transfer(
                "rpc", "worker", receipt["transactionHash"], 100, "0x" + "3" * 40,
                "4.5", 18, 120, 12, expected_block_hash="0x" + "4" * 64,
            )
        self.assertTrue(any("pinned expectation" in error for error in errors))

    def test_transfer_rejects_wrong_pinned_transaction_sender(self):
        sender = "0x" + "5" * 40
        receipt = {
            "transactionHash": "0x" + "1" * 64, "status": "0x1", "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64, "from": sender, "to": mod.TOKEN,
            "logs": [],
        }
        tx = {"hash": receipt["transactionHash"], "from": sender, "to": mod.TOKEN, "nonce": "0x1"}
        with patch.object(mod, "rpc", side_effect=[tx, receipt, {"hash": receipt["blockHash"]}]):
            errors = mod.verify_transfer(
                "rpc", "worker", receipt["transactionHash"], 100, "0x" + "3" * 40,
                "4.5", 18, 120, 12, expected_transaction_from="0x" + "6" * 40,
                include_transaction=True,
            )
        self.assertTrue(any("transaction sender differs from pinned expectation" in error for error in errors))

    def test_funding_transfer_binds_expected_recipient(self):
        sender = "0x" + "5" * 40
        recipient = "0x" + "3" * 40
        receipt = {
            "transactionHash": "0x" + "1" * 64, "status": "0x1", "blockNumber": hex(100),
            "blockHash": "0x" + "2" * 64,
            "logs": [{
                "logIndex": hex(64), "address": mod.TOKEN,
                "topics": [mod.TRANSFER_TOPIC, mod.addr_topic(sender), mod.addr_topic(recipient)],
                "data": hex(5 * 10**18),
            }],
        }
        with patch.object(mod, "rpc", side_effect=[receipt, {"hash": receipt["blockHash"]}]):
            errors = mod.verify_funding_transfer(
                "rpc", "funding", receipt["transactionHash"], 100, sender, "5", 18, 120, 12, 64,
                expected_recipient="0x" + "4" * 40,
            )
        self.assertTrue(any("no HHC Transfer" in error for error in errors))

    def test_missing_receipt_fails_closed(self):
        with patch.object(mod, "rpc", return_value=None):
            result = mod.verify_transfer("rpc", "refund", "0x" + "1" * 64, 100,
                                         "0x" + "1" * 40, "5", 18, 120, 12)
        self.assertEqual(result, ["refund: transaction receipt not found"])


if __name__ == "__main__":
    unittest.main()
