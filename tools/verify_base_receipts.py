#!/usr/bin/env python3
"""Verify published Mode B ERC-20 transfers against Base Mainnet JSON-RPC.

This checks transaction receipt inclusion and exact HHC Transfer events. It does
not authenticate the ledger publisher, transaction signer, or production code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import urllib.request
from urllib.error import HTTPError
from urllib.parse import urlparse
from decimal import Decimal, InvalidOperation

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHAIN_ID = 8453
TOKEN = "0xa858098fc91af7bfdd9549973f2209dad4bfcccc"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


class RpcError(RuntimeError):
    pass


RPC_TRANSCRIPT: list[dict] = []
CHECK_RESULTS: list[dict] = []
RPC_COUNTER = 0


def rpc(url: str, method: str, params: list):
    global RPC_COUNTER
    RPC_COUNTER += 1
    request_object = {"jsonrpc": "2.0", "id": RPC_COUNTER, "method": method, "params": params}
    body = json.dumps(request_object, separators=(",", ":")).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    record = {
        "endpoint_host": urlparse(url).netloc,
        "request": request_object,
        "request_body": body.decode("utf-8"),
        "request_body_sha256": hashlib.sha256(body).hexdigest(),
    }
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read()
            response_text = raw.decode("utf-8")
            record["http_status"] = getattr(response, "status", None)
            record["response_headers"] = dict(response.headers.items())
            record["response_body"] = response_text
            record["response_body_sha256"] = hashlib.sha256(raw).hexdigest()
            data = json.loads(response_text)
    except HTTPError as exc:
        raw = exc.read()
        record["http_status"] = exc.code
        record["response_headers"] = dict(exc.headers.items()) if exc.headers else {}
        record["response_body"] = raw.decode("utf-8", errors="replace")
        record["response_body_sha256"] = hashlib.sha256(raw).hexdigest()
        record["transport_error"] = f"HTTP {exc.code}: {exc.reason}"
        RPC_TRANSCRIPT.append(record)
        raise RpcError(record["transport_error"]) from exc
    except Exception as exc:
        record["transport_error"] = f"{type(exc).__name__}: {exc}"
        RPC_TRANSCRIPT.append(record)
        raise
    RPC_TRANSCRIPT.append(record)
    if data.get("id") != RPC_COUNTER:
        raise RpcError(f"{method}: JSON-RPC response id mismatch (expected {RPC_COUNTER}, got {data.get('id')})")
    if "error" in data:
        raise RpcError(str(data["error"]))
    if "result" not in data:
        raise RpcError(f"{method}: JSON-RPC response has no result")
    return data["result"]


def decoded_transfer_logs(receipt: dict, decimals: int) -> list[dict]:
    decoded = []
    for log in receipt.get("logs", []):
        topics = log.get("topics", [])
        if (log.get("address", "").lower() != TOKEN
            or len(topics) < 3
            or topics[0].lower() != TRANSFER_TOPIC):
            continue
        raw_value = int(log.get("data", "0x0"), 16)
        decoded.append({
            "log_index": int(log.get("logIndex", "0x0"), 16),
            "sender": "0x" + topics[1][-40:],
            "recipient": "0x" + topics[2][-40:],
            "raw_amount": raw_value,
            "amount_hhc": str(Decimal(raw_value) / (Decimal(10) ** decimals)),
        })
    return decoded


def persist_evidence(args, chain_id=None, decimals=None, latest=None, verdict=None, error=None):
    transcript_bytes = b""
    transcript_path = None
    transcript_sha256 = None
    if args.transcript:
        transcript_path = pathlib.Path(args.transcript)
        transcript_path.parent.mkdir(parents=True, exist_ok=True)
        transcript_bytes = b"".join(
            (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            for row in RPC_TRANSCRIPT
        )
        transcript_path.write_bytes(transcript_bytes)
        transcript_sha256 = hashlib.sha256(transcript_bytes).hexdigest()
    if args.json_out:
        output_path = pathlib.Path(args.json_out)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        document = {
            "schema": "asin-hhc-mode-b-base-receipt-verification/1",
            "verdict": verdict or ("ERROR" if error else "UNKNOWN"),
            "chain_id": chain_id,
            "base_latest_block": latest,
            "token_contract": TOKEN,
            "token_decimals": decimals,
            "minimum_confirmations": args.confirmations,
            "rpc_pair_count": len(RPC_TRANSCRIPT),
            "rpc_transcript_path": str(transcript_path) if transcript_path else None,
            "rpc_transcript_sha256": transcript_sha256,
            "checks": CHECK_RESULTS,
            "error": error,
        }
        output_path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def addr_topic(address: str) -> str:
    raw = address.lower().removeprefix("0x")
    if len(raw) != 40:
        raise ValueError(f"invalid EVM address: {address}")
    int(raw, 16)
    return "0x" + raw.rjust(64, "0")


def amount_to_units(amount_hhc: str, decimals: int) -> int:
    try:
        amount = Decimal(str(amount_hhc))
    except InvalidOperation as exc:
        raise ValueError(f"invalid HHC amount: {amount_hhc}") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"invalid HHC amount: {amount_hhc}")
    scaled = amount * (Decimal(10) ** decimals)
    if scaled != scaled.to_integral_value():
        raise ValueError(f"HHC amount has more than {decimals} decimal places: {amount_hhc}")
    return int(scaled)


def verify_transfer(url: str, label: str, tx_hash: str, expected_block: int,
                    recipient: str, amount_hhc: str, decimals: int, latest: int,
                    min_confirmations: int, *, expected_sender: str | None = None,
                    expected_log_index: int | None = None, expected_block_hash: str | None = None,
                    expected_transaction_from: str | None = None,
                    include_transaction: bool = False) -> list[str]:
    errors = []
    tx_info = rpc(url, "eth_getTransactionByHash", [tx_hash]) if include_transaction else None
    receipt = rpc(url, "eth_getTransactionReceipt", [tx_hash])
    if receipt is None:
        errors = [f"{label}: transaction receipt not found"]
        CHECK_RESULTS.append({"label": label, "tx_hash": tx_hash, "verdict": "NOT_FOUND", "errors": errors})
        return errors
    if receipt.get("transactionHash", "").lower() != tx_hash.lower():
        errors.append(f"{label}: transaction hash mismatch")
    if int(receipt.get("status", "0x0"), 16) != 1:
        errors.append(f"{label}: transaction reverted")
    block = int(receipt["blockNumber"], 16)
    if block != expected_block:
        errors.append(f"{label}: block mismatch ({block} != {expected_block})")
    confirmations = latest - block + 1
    if confirmations < min_confirmations:
        errors.append(f"{label}: insufficient confirmations ({confirmations})")
    canonical_block = rpc(url, "eth_getBlockByNumber", [hex(block), False])
    canonical_hash = canonical_block.get("hash", "").lower() if canonical_block else None
    if canonical_block is None or canonical_hash != receipt.get("blockHash", "").lower():
        errors.append(f"{label}: receipt block is not the canonical block returned by this RPC")
    if expected_block_hash and canonical_hash != expected_block_hash.lower():
        errors.append(f"{label}: canonical block hash differs from pinned expectation")
    if include_transaction and tx_info is None:
        errors.append(f"{label}: transaction lookup not found")
    if tx_info is not None:
        if tx_info.get("hash", "").lower() != tx_hash.lower():
            errors.append(f"{label}: transaction lookup hash mismatch")
        if tx_info.get("to", "").lower() != TOKEN:
            errors.append(f"{label}: transaction destination is not the HHC token contract")
        if tx_info.get("from", "").lower() != receipt.get("from", "").lower():
            errors.append(f"{label}: transaction sender differs between transaction and receipt")
        if expected_transaction_from and tx_info.get("from", "").lower() != expected_transaction_from.lower():
            errors.append(f"{label}: transaction sender differs from pinned expectation")
    expected = amount_to_units(amount_hhc, decimals)
    expected_recipient = addr_topic(recipient).lower()
    decoded_logs = decoded_transfer_logs(receipt, decimals)
    matches = [
        row for row in decoded_logs
        if row["recipient"].lower() == recipient.lower()
        and row["raw_amount"] == expected
        and (expected_sender is None or row["sender"].lower() == expected_sender.lower())
        and (expected_log_index is None or row["log_index"] == expected_log_index)
    ]
    if not matches:
        errors.append(f"{label}: no matching HHC Transfer log to {recipient} for {amount_hhc} HHC")
    CHECK_RESULTS.append({
        "label": label,
        "tx_hash": tx_hash,
        "expected_block": expected_block,
        "actual_block": block,
        "transaction": {
            "from": tx_info.get("from") if tx_info else receipt.get("from"),
            "to": tx_info.get("to") if tx_info else receipt.get("to"),
            "nonce": tx_info.get("nonce") if tx_info else None,
        },
        "receipt_status": int(receipt.get("status", "0x0"), 16),
        "receipt_block_hash": receipt.get("blockHash"),
        "canonical_block_hash": canonical_hash,
        "confirmations": confirmations,
        "expected": {"recipient": recipient, "amount_hhc": str(amount_hhc), "sender": expected_sender, "log_index": expected_log_index, "block_hash": expected_block_hash, "transaction_from": expected_transaction_from},
        "matching_transfer_logs": matches,
        "all_hhc_transfer_logs": decoded_logs,
        "verdict": "MATCH" if not errors else "WRONG",
        "errors": errors,
    })
    return errors


def verify_funding_transfer(url: str, label: str, tx_hash: str, expected_block: int,
                            sender: str, amount_hhc: str, decimals: int, latest: int,
                            min_confirmations: int, expected_log_index: int, *,
                            expected_recipient: str | None = None,
                            expected_block_hash: str | None = None,
                            expected_transaction_from: str | None = None,
                            include_transaction: bool = False) -> list[str]:
    """Bind a ledger funding event to its exact HHC Transfer log index, sender, and optional recipient."""
    errors = []
    tx_info = rpc(url, "eth_getTransactionByHash", [tx_hash]) if include_transaction else None
    receipt = rpc(url, "eth_getTransactionReceipt", [tx_hash])
    if receipt is None:
        errors = [f"{label}: transaction receipt not found"]
        CHECK_RESULTS.append({"label": label, "tx_hash": tx_hash, "verdict": "NOT_FOUND", "errors": errors})
        return errors
    if receipt.get("transactionHash", "").lower() != tx_hash.lower():
        errors.append(f"{label}: transaction hash mismatch")
    if int(receipt.get("status", "0x0"), 16) != 1:
        errors.append(f"{label}: transaction reverted")
    block = int(receipt.get("blockNumber", "0x0"), 16)
    if block != expected_block:
        errors.append(f"{label}: block mismatch ({block} != {expected_block})")
    confirmations = latest - block + 1
    if confirmations < min_confirmations:
        errors.append(f"{label}: insufficient confirmations ({confirmations})")
    canonical_block = rpc(url, "eth_getBlockByNumber", [hex(block), False])
    canonical_hash = canonical_block.get("hash", "").lower() if canonical_block else None
    if canonical_block is None or canonical_hash != receipt.get("blockHash", "").lower():
        errors.append(f"{label}: receipt block is not canonical")
    if expected_block_hash and canonical_hash != expected_block_hash.lower():
        errors.append(f"{label}: canonical block hash differs from pinned expectation")
    if include_transaction and tx_info is None:
        errors.append(f"{label}: transaction lookup not found")
    if tx_info is not None:
        if tx_info.get("hash", "").lower() != tx_hash.lower():
            errors.append(f"{label}: transaction lookup hash mismatch")
        if tx_info.get("to", "").lower() != TOKEN:
            errors.append(f"{label}: transaction destination is not the HHC token contract")
        if tx_info.get("from", "").lower() != receipt.get("from", "").lower():
            errors.append(f"{label}: transaction sender differs between transaction and receipt")
        if expected_transaction_from and tx_info.get("from", "").lower() != expected_transaction_from.lower():
            errors.append(f"{label}: transaction sender differs from pinned expectation")
    expected_sender = addr_topic(sender).lower()
    expected_amount = amount_to_units(amount_hhc, decimals)
    decoded_logs = decoded_transfer_logs(receipt, decimals)
    matches = [
        row for row in decoded_logs
        if row["log_index"] == expected_log_index
        and row["sender"].lower() == sender.lower()
        and row["raw_amount"] == expected_amount
        and (expected_recipient is None or row["recipient"].lower() == expected_recipient.lower())
    ]
    if not matches:
        errors.append(f"{label}: no HHC Transfer at log index {expected_log_index} from {sender} for {amount_hhc} HHC")
    CHECK_RESULTS.append({
        "label": label,
        "tx_hash": tx_hash,
        "expected_block": expected_block,
        "actual_block": block,
        "transaction": {
            "from": tx_info.get("from") if tx_info else receipt.get("from"),
            "to": tx_info.get("to") if tx_info else receipt.get("to"),
            "nonce": tx_info.get("nonce") if tx_info else None,
        },
        "receipt_status": int(receipt.get("status", "0x0"), 16),
        "receipt_block_hash": receipt.get("blockHash"),
        "canonical_block_hash": canonical_hash,
        "confirmations": confirmations,
        "expected": {"sender": sender, "recipient": expected_recipient, "amount_hhc": str(amount_hhc), "log_index": expected_log_index, "block_hash": expected_block_hash, "transaction_from": expected_transaction_from},
        "matching_transfer_logs": matches,
        "all_hhc_transfer_logs": decoded_logs,
        "verdict": "MATCH" if not errors else "WRONG",
        "errors": errors,
    })
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", required=True, help="Base Mainnet JSON-RPC endpoint")
    ap.add_argument("--confirmations", type=int, default=12)
    ap.add_argument("--transcript", help="write raw JSON-RPC request/response pairs as JSONL")
    ap.add_argument("--json-out", help="write structured receipt verification results")
    args = ap.parse_args()
    RPC_TRANSCRIPT.clear()
    CHECK_RESULTS.clear()
    global RPC_COUNTER
    RPC_COUNTER = 0
    if args.confirmations < 1:
        ap.error("--confirmations must be >= 1")
    try:
        expectations = json.loads((ROOT / "fixtures/mode-b-base-receipt-expectations.json").read_text())
        if expectations.get("chain_id") != CHAIN_ID or expectations.get("token_contract", "").lower() != TOKEN:
            raise RpcError("pinned Mode B receipt expectations have wrong chain or token")
        expected_by_label = {item["label"]: item for item in expectations["checks"]}
        required_labels = {"release funding", "worker settlement", "checker payment", "refund-job funding", "poster-cancel refund"}
        if len(expected_by_label) != len(expectations["checks"]) or set(expected_by_label) != required_labels:
            raise RpcError("pinned Mode B receipt expectation labels are incomplete or duplicated")
        chain_id = int(rpc(args.rpc, "eth_chainId", []), 16)
        if chain_id != CHAIN_ID or chain_id != expectations.get("chain_id"):
            raise RpcError(f"wrong chain: expected Base Mainnet {CHAIN_ID}, got {chain_id}")
        decimals = int(rpc(args.rpc, "eth_call", [{"to": TOKEN, "data": "0x313ce567"}, "latest"]), 16)
        latest = int(rpc(args.rpc, "eth_blockNumber", []), 16)
        if not 0 <= decimals <= 36 or decimals != expectations.get("token_decimals"):
            raise RpcError(f"unexpected token decimals: {decimals}")
        checks = []
        release = json.loads((ROOT / "fixtures/mode-b-release-job_20261225_118dc5.json").read_text())
        records = {r["kind"]: json.loads(r["payload"]) for r in release["records"]}
        funding = records["avn_job_funded"]
        settlement = records["avn_settlement"]
        checker = records["avn_checker_paid"]
        release_funding_expectation = expected_by_label["release funding"]
        worker_expectation = expected_by_label["worker settlement"]
        checker_expectation = expected_by_label["checker payment"]
        if (funding["funding_tx_hash"] != release_funding_expectation["tx_hash"]
            or funding["block_number"] != release_funding_expectation["block"]
            or funding["funding_address"].lower() != release_funding_expectation["transfer_sender"].lower()
            or funding["log_index"] != release_funding_expectation["log_index"]
            or str(funding["funded_amount_hhc"]) != release_funding_expectation["amount_hhc"]):
            raise RpcError("release funding fixture differs from pinned receipt expectations")
        if (settlement["tx"] != worker_expectation["tx_hash"] or settlement["block"] != worker_expectation["block"]
            or settlement["to"].lower() != worker_expectation["transfer_recipient"].lower()
            or str(settlement["amount_hhc"]) != worker_expectation["amount_hhc"]):
            raise RpcError("worker settlement fixture differs from pinned receipt expectations")
        if (checker["tx"] != checker_expectation["tx_hash"] or checker["block"] != checker_expectation["block"]
            or checker["to"].lower() != checker_expectation["transfer_recipient"].lower()
            or str(checker["amount_hhc"]) != checker_expectation["amount_hhc"]):
            raise RpcError("checker payment fixture differs from pinned receipt expectations")
        checks += verify_funding_transfer(
            args.rpc, "release funding", funding["funding_tx_hash"], funding["block_number"],
            funding["funding_address"], str(funding["funded_amount_hhc"]), decimals, latest,
            args.confirmations, funding["log_index"],
            expected_recipient=release_funding_expectation["transfer_recipient"],
            expected_block_hash=release_funding_expectation["block_hash"],
            expected_transaction_from=release_funding_expectation["transaction_from"],
            include_transaction=True,
        )
        checks += verify_transfer(
            args.rpc, "worker settlement", settlement["tx"], settlement["block"],
            settlement["to"], str(settlement["amount_hhc"]), decimals, latest, args.confirmations,
            expected_sender=worker_expectation["transfer_sender"],
            expected_log_index=worker_expectation["log_index"],
            expected_block_hash=worker_expectation["block_hash"],
            expected_transaction_from=worker_expectation["transaction_from"],
            include_transaction=True,
        )
        checks += verify_transfer(
            args.rpc, "checker payment", checker["tx"], checker["block"],
            checker["to"], str(checker["amount_hhc"]), decimals, latest, args.confirmations,
            expected_sender=checker_expectation["transfer_sender"],
            expected_log_index=checker_expectation["log_index"],
            expected_block_hash=checker_expectation["block_hash"],
            expected_transaction_from=checker_expectation["transaction_from"],
            include_transaction=True,
        )
        refund = json.loads((ROOT / "fixtures/mode-b-refund-job_20261225_f510d6.json").read_text())
        refund_records = {r["kind"]: json.loads(r["payload"]) for r in refund["records"]}
        refund_funding = refund_records["avn_job_funded"]
        refund_funding_expectation = expected_by_label["refund-job funding"]
        refund_expectation = expected_by_label["poster-cancel refund"]
        event = refund_records["avn_refund"]
        if (refund_funding["funding_tx_hash"] != refund_funding_expectation["tx_hash"]
            or refund_funding["block_number"] != refund_funding_expectation["block"]
            or refund_funding["funding_address"].lower() != refund_funding_expectation["transfer_sender"].lower()
            or refund_funding["log_index"] != refund_funding_expectation["log_index"]
            or str(refund_funding["funded_amount_hhc"]) != refund_funding_expectation["amount_hhc"]):
            raise RpcError("refund-job funding fixture differs from pinned receipt expectations")
        if (event["refund_tx_hash"] != refund_expectation["tx_hash"] or event["block"] != refund_expectation["block"]
            or event["to_address"].lower() != refund_expectation["transfer_recipient"].lower()
            or str(event["amount_hhc"]) != refund_expectation["amount_hhc"]):
            raise RpcError("poster-cancel refund fixture differs from pinned receipt expectations")
        checks += verify_funding_transfer(
            args.rpc, "refund-job funding", refund_funding["funding_tx_hash"], refund_funding["block_number"],
            refund_funding["funding_address"], str(refund_funding["funded_amount_hhc"]), decimals, latest,
            args.confirmations, refund_funding["log_index"],
            expected_recipient=refund_funding_expectation["transfer_recipient"],
            expected_block_hash=refund_funding_expectation["block_hash"],
            expected_transaction_from=refund_funding_expectation["transaction_from"],
            include_transaction=True,
        )
        checks += verify_transfer(
            args.rpc, "poster-cancel refund", event["refund_tx_hash"], event["block"],
            event["to_address"], str(event["amount_hhc"]), decimals, latest, args.confirmations,
            expected_sender=refund_expectation["transfer_sender"],
            expected_log_index=refund_expectation["log_index"],
            expected_block_hash=refund_expectation["block_hash"],
            expected_transaction_from=refund_expectation["transaction_from"],
            include_transaction=True,
        )
        if checks:
            persist_evidence(args, chain_id, decimals, latest, "FAIL", checks)
            print("RESULT: FAIL")
            for item in checks:
                print(" - " + item)
            return 1
        persist_evidence(args, chain_id, decimals, latest, "PASS")
        print("RESULT: PASS")
        print(f"Chain ID: {chain_id}; Base latest block: {latest}; HHC decimals: {decimals}; minimum confirmations: {args.confirmations}")
        print("Verified: all five Mode B receipts, transaction senders, canonical block hashes, exact HHC Transfer log indices, senders, recipients, and amounts.")
        print("Not verified: transaction signer identity, ledger-publisher authenticity, or production implementation correctness.")
        return 0
    except Exception as exc:
        persist_evidence(args, locals().get("chain_id"), locals().get("decimals"), locals().get("latest"), "ERROR", f"{type(exc).__name__}: {exc}")
        print(f"RESULT: ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
