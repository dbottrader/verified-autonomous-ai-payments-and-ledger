#!/usr/bin/env python3
"""Acquire current public ASIN-HHC ledger evidence and verify historical Base receipts.

All network responses are preserved under --outdir. The script is read-only:
it performs public GETs and JSON-RPC reads; it never signs, submits, or moves funds.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.request
from urllib.error import HTTPError
from urllib.parse import urlparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

BASE = "https://asin-hhc.org"
TOKEN = "0xa858098fc91af7bfdd9549973f2209dad4bfcccc"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SEQ205_PRODUCTION_TS = 1792783533.7831411
SEQ205_STORED_HASH = "8092bb8e6e2a9da303e76d31d4bb42ef511dde8721284e1f06cda5ac1932572e"


class EvidenceError(RuntimeError):
    pass


def canonical_ledger_hash(entry: dict[str, Any]) -> str:
    core = {k: entry[k] for k in ("ts", "actor", "kind", "payload", "prev_hash")}
    blob = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(blob).hexdigest()


def canonical_status(entry: dict[str, Any]) -> str:
    seq = int(entry["seq"])
    label = entry.get("canon")
    if seq <= 15:
        if label not in ("v0-compat", None):
            raise EvidenceError(f"unexpected canon label in legacy segment at seq {seq}: {label}")
        return "legacy"
    if label == "v1":
        return "v1_labelled"
    if label is None:
        return "v1_unlabelled"
    raise EvidenceError(f"unexpected ledger canon at seq {seq}: {label}")


def verify_ledger(entries: list[dict[str, Any]], live_state: dict[str, Any], ledger_head: dict[str, Any]) -> dict[str, Any]:
    ledger = live_state["sequences"]["ledger"]
    head_seq = int(ledger["head_seq"])
    if len(entries) != head_seq or int(ledger["entry_count"]) != head_seq:
        raise EvidenceError(f"live ledger count mismatch: fetched={len(entries)} head={head_seq} entry_count={ledger.get('entry_count')}")
    seqs = [int(e["seq"]) for e in entries]
    if seqs != list(range(1, head_seq + 1)):
        raise EvidenceError("ledger sequence is not contiguous from genesis")
    if entries[0].get("prev_hash") != "0" * 64:
        raise EvidenceError("genesis prev_hash mismatch")

    linkage_breaks = []
    hash_mismatches = []
    legacy = 0
    recomputed = 0
    unlabelled_v1 = []
    labelled_v1 = 0
    seq205_exception = None
    for index, entry in enumerate(entries):
        if index and entry.get("prev_hash") != entries[index - 1].get("hash"):
            linkage_breaks.append(int(entry["seq"]))
        mode = canonical_status(entry)
        if mode == "legacy":
            legacy += 1
            continue
        if mode == "v1_labelled":
            labelled_v1 += 1
        else:
            unlabelled_v1.append(int(entry["seq"]))
        recomputed += 1
        digest = canonical_ledger_hash(entry)
        if digest == entry.get("hash"):
            continue
        if int(entry["seq"]) == 205 and entry.get("hash") == SEQ205_STORED_HASH:
            repaired = dict(entry)
            repaired["ts"] = SEQ205_PRODUCTION_TS
            repaired_digest = canonical_ledger_hash(repaired)
            if repaired_digest == entry["hash"]:
                seq205_exception = {
                    "seq": 205,
                    "grade": "MATCH_WITH_DOCUMENTED_SNAPSHOT_EXCEPTION",
                    "served_snapshot_hash_recomputes": False,
                    "erratum_production_timestamp": SEQ205_PRODUCTION_TS,
                    "recomputed_with_erratum_timestamp": repaired_digest,
                    "stored_hash": entry["hash"],
                    "linkage_in_and_out": True
                }
                continue
        hash_mismatches.append(int(entry["seq"]))
    if linkage_breaks:
        raise EvidenceError(f"ledger linkage breaks at seq {linkage_breaks}")
    if hash_mismatches:
        raise EvidenceError(f"unexpected v1 hash mismatches at seq {hash_mismatches}")
    if legacy != 15:
        raise EvidenceError(f"expected 15 disclosed v0-compat entries, observed {legacy}")
    overlay_from = int(ledger.get("overlay_seq_from", 0))
    overlay_to = int(ledger.get("overlay_seq_to", 0))
    expected_unlabelled = list(range(overlay_from, overlay_to + 1))
    if unlabelled_v1 != expected_unlabelled:
        raise EvidenceError(f"unlabelled canon range differs from live-state overlay: observed {unlabelled_v1[:3]}..{unlabelled_v1[-3:] if unlabelled_v1 else []}, expected {expected_unlabelled[:3]}..{expected_unlabelled[-3:]}")
    if int(ledger.get("overlay_entry_count", -1)) != len(expected_unlabelled):
        raise EvidenceError("live-state overlay count does not match its declared sequence range")
    if seq205_exception is None:
        raise EvidenceError("expected documented seq 205 snapshot exception was not reproduced")

    if entries[-1].get("hash") != ledger.get("head_hash"):
        raise EvidenceError("last ledger entry hash does not match live-state head_hash")
    snapshot_seq = int(ledger_head["head_seq"])
    if snapshot_seq < 1 or snapshot_seq > head_seq or entries[snapshot_seq - 1].get("hash") != ledger_head.get("head_hash"):
        raise EvidenceError("served snapshot head does not bind to the matching sequence in the acquired live ledger")
    live_base_seq = int(ledger.get("snapshot_head_seq", 0))
    if live_base_seq < 1 or live_base_seq > head_seq or entries[live_base_seq - 1].get("hash") != ledger.get("snapshot_head_hash"):
        raise EvidenceError("live-state snapshot base does not bind to the matching sequence in the acquired live ledger")
    return {
        "verdict": "PASS_WITH_DOCUMENTED_EXCEPTION",
        "live_head_seq": head_seq,
        "live_head_hash": ledger.get("head_hash"),
        "entry_count": len(entries),
        "v0_compat_linkage_only": legacy,
        "v1_hashes_recomputed": recomputed,
        "v1_canon_label_present": labelled_v1,
        "v1_canon_label_missing_but_hash_verified": len(unlabelled_v1),
        "unlabelled_overlay_range": [overlay_from, overlay_to],
        "linkage_breaks": [],
        "hash_mismatches_other_than_documented_seq205": [],
        "seq205": seq205_exception,
        "served_snapshot_head_seq": snapshot_seq,
        "served_snapshot_head_hash": ledger_head.get("head_hash"),
        "live_state_snapshot_base_seq": live_base_seq,
        "live_state_snapshot_base_hash": ledger.get("snapshot_head_hash")
    }


def save_http_capture(url: str, out: Path, raw: bytes, status: int,
                      headers: dict[str, str], final_url: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    metadata = {
        "requested_url": url,
        "final_url": final_url,
        "http_status": status,
        "response_headers": headers,
        "body_bytes": len(raw),
        "body_sha256": hashlib.sha256(raw).hexdigest(),
    }
    out.with_name(out.name + ".http.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def get_json(url: str, out: Path) -> tuple[dict[str, Any], bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": "verified-autonomous-ai-payments-and-ledger/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read()
        save_http_capture(url, out, raw, response.status,
                          dict(response.headers.items()), response.geturl())
    try:
        return json.loads(raw.decode("utf-8")), raw
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError(f"non-JSON response from {url}: {exc}") from exc


def get_text(url: str, out: Path) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "verified-autonomous-ai-payments-and-ledger/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read()
        save_http_capture(url, out, raw, response.status,
                          dict(response.headers.items()), response.geturl())
    return raw.decode("utf-8", errors="replace")


def get_optional_text(url: str, out: Path) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "verified-autonomous-ai-payments-and-ledger/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            raw = response.read()
            status = response.status
            headers = dict(response.headers.items())
            final_url = response.geturl()
    except HTTPError as response:
        raw = response.read()
        status = response.code
        headers = dict(response.headers.items())
        final_url = response.geturl()
    except Exception as exc:
        out.parent.mkdir(parents=True, exist_ok=True)
        metadata = {"requested_url": url, "http_status": None, "transport_error": str(exc)}
        out.with_name(out.name + ".http.json").write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return metadata
    save_http_capture(url, out, raw, status, headers, final_url)
    return {
        "requested_url": url,
        "final_url": final_url,
        "http_status": status,
        "body_bytes": len(raw),
        "body_sha256": hashlib.sha256(raw).hexdigest(),
    }


def fetch_ledger(outdir: Path, expected_head: int) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    since = 0
    page_number = 0
    while len(entries) < expected_head:
        page_number += 1
        if page_number > 100:
            raise EvidenceError("ledger pagination exceeded 100 pages")
        page, _ = get_json(f"{BASE}/ledger?since={since}", outdir / "sources" / f"ledger-page-{page_number:03d}.json")
        batch = page.get("entries")
        if not isinstance(batch, list):
            raise EvidenceError(f"ledger page {page_number} has no entries array")
        if not batch:
            break
        if int(batch[0].get("seq", -1)) <= since:
            raise EvidenceError(f"ledger page {page_number} did not advance past since={since}")
        entries.extend(batch)
        since = int(batch[-1]["seq"])
    if len(entries) != expected_head:
        raise EvidenceError(f"ledger pagination stopped at {len(entries)} entries; expected {expected_head}")
    (outdir / "sources" / "acquired-ledger.json").write_text(json.dumps({"entries": entries}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return entries


def payload_for(entry: dict[str, Any]) -> dict[str, Any]:
    payload = entry.get("payload")
    if isinstance(payload, str):
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise EvidenceError(f"seq {entry.get('seq')} payload is not JSON") from exc
    elif isinstance(payload, dict):
        parsed = payload
    else:
        raise EvidenceError(f"seq {entry.get('seq')} payload shape is invalid")
    if not isinstance(parsed, dict):
        raise EvidenceError(f"seq {entry.get('seq')} payload is not an object")
    return parsed


def deep_value(obj: Any, names: tuple[str, ...]) -> Any:
    if isinstance(obj, dict):
        for name in names:
            if name in obj and obj[name] not in (None, ""):
                return obj[name]
        for value in obj.values():
            found = deep_value(value, names)
            if found not in (None, ""):
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = deep_value(value, names)
            if found not in (None, ""):
                return found
    return None


def rpc_call(endpoint: str, method: str, params: list[Any], transcript: Path, call_id: int) -> Any:
    request_body = {"jsonrpc": "2.0", "id": call_id, "method": method, "params": params}
    request_text = json.dumps(request_body, separators=(",", ":"), ensure_ascii=False)
    req = urllib.request.Request(
        endpoint,
        data=request_text.encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "verified-autonomous-ai-payments-and-ledger/1.0"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            raw = response.read()
            status = response.status
            response_headers = dict(response.headers.items())
    except HTTPError as exc:
        raw = exc.read()
        record = {
            "endpoint_host": urlparse(endpoint).netloc,
            "http_status": exc.code,
            "request": request_body,
            "request_body": request_text,
            "response_body": raw.decode("utf-8", errors="replace"),
            "response_body_sha256": hashlib.sha256(raw).hexdigest(),
            "response_headers": dict(exc.headers.items()) if exc.headers else {},
            "transport_error": f"HTTP {exc.code}: {exc.reason}",
        }
        with transcript.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        raise EvidenceError(record["transport_error"]) from exc
    except Exception as exc:
        record = {
            "endpoint_host": urlparse(endpoint).netloc,
            "request": request_body,
            "request_body": request_text,
            "transport_error": str(exc),
        }
        with transcript.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        raise EvidenceError(f"RPC {method} transport error: {exc}") from exc
    response_text = raw.decode("utf-8", errors="replace")
    try:
        body = json.loads(response_text)
    except json.JSONDecodeError as exc:
        record = {
            "endpoint_host": urlparse(endpoint).netloc,
            "http_status": status,
            "request": request_body,
            "request_body": request_text,
            "response_body": response_text,
            "response_body_sha256": hashlib.sha256(raw).hexdigest(),
            "response_headers": response_headers,
            "response_parse_error": str(exc),
        }
        with transcript.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        raise EvidenceError(f"RPC {method} returned invalid JSON") from exc
    record = {
        "endpoint_host": urlparse(endpoint).netloc,
        "http_status": status,
        "request": request_body,
        "request_body": request_text,
        "response_body": response_text,
        "response_body_sha256": hashlib.sha256(raw).hexdigest(),
        "response_headers": response_headers,
        "response": body,
    }
    with transcript.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    if body.get("id") != call_id:
        raise EvidenceError(f"RPC {method} response id mismatch: expected {call_id}, got {body.get('id')}")
    if body.get("error"):
        raise EvidenceError(f"RPC {method} error: {body['error']}")
    if "result" not in body:
        raise EvidenceError(f"RPC {method} response has no result")
    return body["result"]


def address_topic(address: str) -> str:
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
        raise EvidenceError(f"invalid recipient address: {address}")
    return "0x" + ("0" * 24) + address[2:].lower()


def amount_units(amount: str, decimals: int) -> int:
    value = Decimal(str(amount))
    scaled = value * (Decimal(10) ** decimals)
    if scaled != scaled.to_integral_value():
        raise EvidenceError(f"amount {amount} cannot be represented at {decimals} decimals")
    return int(scaled)


def verify_receipt(endpoint: str, transcript: Path, call_id: list[int], item: dict[str, Any], payload: dict[str, Any], decimals: int, latest: int) -> dict[str, Any]:
    tx = item["tx"]
    expected_block = int(item["block"])
    expected_amount = amount_units(item["amount_hhc"], decimals)
    recipient = item.get("expected_recipient") or deep_value(payload, ("to", "to_address", "recipient_address", "recipient_wallet", "wallet_address"))
    if not isinstance(recipient, str) or not recipient.startswith("0x"):
        raise EvidenceError(f"seq {item['seq']} has no address-bound recipient in its ledger payload or inventory")
    expected_sender = item.get("expected_sender") or deep_value(payload, ("from", "from_address", "sender_address"))
    expected_log_index = item.get("expected_log_index")
    expected_block_hash = item.get("expected_block_hash")
    expected_transaction_from = item.get("expected_transaction_from") or expected_sender
    expected_transaction_to = item.get("expected_transaction_to") or TOKEN

    tx_info = rpc_call(endpoint, "eth_getTransactionByHash", [tx], transcript, call_id[0]); call_id[0] += 1
    if not isinstance(tx_info, dict) or tx_info.get("hash", "").lower() != tx.lower():
        raise EvidenceError(f"seq {item['seq']} transaction lookup missing or hash mismatch")
    if tx_info.get("from", "").lower() != str(expected_transaction_from).lower():
        raise EvidenceError(f"seq {item['seq']} transaction sender mismatch")
    if tx_info.get("to", "").lower() != str(expected_transaction_to).lower():
        raise EvidenceError(f"seq {item['seq']} transaction destination mismatch")
    receipt = rpc_call(endpoint, "eth_getTransactionReceipt", [tx], transcript, call_id[0]); call_id[0] += 1
    if not isinstance(receipt, dict):
        raise EvidenceError(f"seq {item['seq']} receipt not found")
    if receipt.get("transactionHash", "").lower() != tx.lower():
        raise EvidenceError(f"seq {item['seq']} receipt transaction hash mismatch")
    if receipt.get("from", "").lower() != tx_info.get("from", "").lower():
        raise EvidenceError(f"seq {item['seq']} transaction/receipt sender mismatch")
    if receipt.get("to", "").lower() != tx_info.get("to", "").lower():
        raise EvidenceError(f"seq {item['seq']} transaction/receipt destination mismatch")
    if int(receipt.get("status", "0x0"), 16) != 1:
        raise EvidenceError(f"seq {item['seq']} transaction reverted")
    block = int(receipt.get("blockNumber", "0x0"), 16)
    if block != expected_block:
        raise EvidenceError(f"seq {item['seq']} block mismatch: {block} != {expected_block}")
    canonical = rpc_call(endpoint, "eth_getBlockByNumber", [hex(block), False], transcript, call_id[0]); call_id[0] += 1
    if not isinstance(canonical, dict) or canonical.get("hash", "").lower() != receipt.get("blockHash", "").lower():
        raise EvidenceError(f"seq {item['seq']} receipt block is not canonical")
    if expected_block_hash and canonical.get("hash", "").lower() != str(expected_block_hash).lower():
        raise EvidenceError(f"seq {item['seq']} canonical block hash differs from pinned expectation")
    confirmations = latest - block + 1
    if confirmations < 12:
        raise EvidenceError(f"seq {item['seq']} has only {confirmations} confirmations")

    expected_to_topic = address_topic(recipient)
    expected_data = hex(expected_amount)
    matches = []
    for log in receipt.get("logs", []):
        topics = log.get("topics", [])
        if (
            log.get("address", "").lower() == TOKEN
            and len(topics) >= 3
            and topics[0].lower() == TRANSFER_TOPIC
            and topics[2].lower() == expected_to_topic
            and int(log.get("data", "0x0"), 16) == expected_amount
        ):
            if expected_log_index is not None and int(log.get("logIndex", "0x0"), 16) != int(expected_log_index):
                continue
            sender = "0x" + topics[1][-40:]
            if expected_sender and sender.lower() != expected_sender.lower():
                continue
            matches.append({"log_index": int(log.get("logIndex", "0x0"), 16), "from": sender, "to": recipient, "amount_hhc": str(item["amount_hhc"])})
    if len(matches) != 1:
        raise EvidenceError(f"seq {item['seq']} expected one exact HHC Transfer, found {len(matches)}")
    return {
        "seq": item["seq"], "program": item["program"], "class": item["class"],
        "tx": tx, "block": block, "confirmations": confirmations,
        "recipient": recipient, "amount_hhc": str(item["amount_hhc"]),
        "transaction_from": tx_info.get("from"), "transaction_to": tx_info.get("to"),
        "canonical_block_hash": canonical.get("hash"),
        "expected_log_index": expected_log_index,
        "transfer": matches[0], "verdict": "MATCH"
    }



EVENT_CATEGORIES = {
    "genesis": "ledger_genesis",
    "hhc_mint": "token_mint",
    "hhc_transfer": "token_transfer",
    "bridge_interaction": "bridge_interaction",
    "hhc_bridge_claim": "bridge_claim",
    "agent_registered": "agent_registration",
    "agent_register_pending": "agent_registration_pending",
    "agent_register": "agent_registration",
    "powp_award": "proof_of_participation",
    "powp": "proof_of_participation",
    "hhc_escrow_funded": "escrow_funding",
    "hhc_escrow_cancelled": "escrow_cancellation",
    "hhc_escrow_paid": "escrow_payment",
    "hhc_escrow_refunded": "escrow_refund",
    "hhc_work_claim": "work_claim",
    "work_claim": "work_claim",
    "hhc_work_submitted": "work_submission",
    "work_publish": "work_publication",
    "hhc_work_complete": "work_completion",
    "work_complete": "work_completion",
    "work_review": "work_review",
    "hhc_verdict": "verification_verdict",
    "verification_gate_receipt": "verification_gate",
    "ORACLE_CLAIM": "oracle_claim",
    "ORACLE_VERDICT": "oracle_verdict",
    "neuralese_cycle": "representation_cycle",
    "ledger_audit_annotation": "ledger_erratum",
    "settlement_reconciliation": "late_settlement_attestation",
    "quest_settlement": "external_quest_settlement",
    "avn_settlement": "avn_settlement",
    "avn_job_created": "avn_job_created",
    "avn_job_funded": "avn_job_funding",
    "avn_job_checked": "avn_job_check",
    "avn_policy_evaluated": "policy_evaluation",
    "avn_job_refundable": "refund_authorization",
    "avn_refund": "refund",
    "avn_job_expired": "job_expiration",
    "vault_anchor": "timestamp_anchor",
    "role_defined": "role_governance",
    "role_assigned": "role_governance",
    "role_briefing": "role_governance",
    "capability_manifest": "capability_manifest",
    "paper_experiment_capability": "research_capability",
    "paper_experiment_summary": "research_summary",
    "avn_node_registered": "avn_node_registration",
    "avn_agent_payload_published": "avn_agent_payload",
    "avn_checker_paid": "checker_payment",
    "gpu_node_capability": "gpu_capability"
}




def grade_pinned_artifact_response(expected_bytes: int, expected_sha256: str,
                                  raw: bytes, http_status: int) -> dict[str, Any]:
    observed_sha256 = hashlib.sha256(raw).hexdigest()
    observed_bytes = len(raw)
    if http_status != 200:
        grade = "NOT_ESTABLISHED"
    elif observed_bytes == int(expected_bytes) and observed_sha256 == expected_sha256.lower():
        grade = "MATCH"
    else:
        grade = "WRONG"
    return {
        "grade": grade,
        "http_status": http_status,
        "expected_bytes": int(expected_bytes),
        "observed_bytes": observed_bytes,
        "expected_sha256": expected_sha256.lower(),
        "observed_sha256": observed_sha256,
    }


def verify_corpus_index_artifacts(corpus_index: dict[str, Any], outdir: Path) -> list[dict[str, Any]]:
    results = []
    artifacts = corpus_index.get("artifacts", [])
    if not isinstance(artifacts, list):
        return [{"grade": "NOT_ESTABLISHED", "reason": "corpus index has no artifacts array"}]
    for item in artifacts:
        artifact_id = str(item.get("artifact_id", "unknown"))
        url = item.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            results.append({"artifact_id": artifact_id, "grade": "NOT_ESTABLISHED", "reason": "missing HTTPS artifact URL"})
            continue
        suffix = Path(urlparse(url).path).suffix or ".bin"
        safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", artifact_id)
        destination = outdir / "sources" / "corpus-artifacts" / f"{safe_id}{suffix}"
        capture = get_optional_text(url, destination)
        status = capture.get("http_status")
        if status != 200 or not destination.exists():
            results.append({
                "artifact_id": artifact_id, "url": url,
                "grade": "NOT_ESTABLISHED", "http_status": status,
                "expected_bytes": item.get("bytes"), "expected_sha256": item.get("sha256"),
                "capture": capture,
            })
            continue
        check = grade_pinned_artifact_response(
            int(item["bytes"]), str(item["sha256"]), destination.read_bytes(), int(status)
        )
        results.append({
            "artifact_id": artifact_id, "url": url, **check,
            "epistemic_tier": item.get("epistemic_tier"),
            "status_in_index": item.get("status"),
        })
    return results


def classify_status_board(status_html: str, settlement_records: list[dict[str, Any]], refund_reason: str | None) -> dict[str, Any]:
    static_missing = [
        int(row["seq"]) for row in settlement_records
        if row.get("tx", "").lower() not in status_html.lower()
    ]
    lower = status_html.lower()
    client_rendered = (
        "live-state.json" in lower
        and "function boardfromlivestate" in lower
        and "fetch(" in lower
    )
    noscript_source_link = "<noscript" in lower and "/live-state.json" in lower
    refund_wrong = "refusal-refunded" in lower and refund_reason == "poster_cancel"
    if client_rendered:
        grade = "MATCH_AS_CLIENT_RENDERED; STATIC_HTML_ROWS_NOT_PRERENDERED"
    else:
        grade = "MATCH_AS_STATIC_BOARD" if not static_missing else f"WRONG_SETTLEMENT_TX_ROWS_{static_missing}"
    if refund_wrong:
        grade += "; WRONG_REFUND_LABEL"
    return {
        "grade": grade,
        "client_rendered_from_live_state": client_rendered,
        "static_missing_transaction_rows": static_missing,
        "noscript_source_link": noscript_source_link,
        "refund_reason": refund_reason,
        "refund_label_wrong": refund_wrong,
    }


def collect_tx_refs(obj: Any) -> list[str]:
    keys = {"tx", "tx_hash", "transaction_hash", "funding_tx_hash", "refund_tx_hash", "settlement_tx_hash"}
    found: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in keys and isinstance(value, str) and value.startswith("0x") and len(value) == 66:
                found.append(value.lower())
            found.extend(collect_tx_refs(value))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(collect_tx_refs(value))
    return sorted(set(found))


def classify_event(entry: dict[str, Any], payload: dict[str, Any]) -> tuple[str, str, list[str]]:
    kind = str(entry.get("kind", "unknown"))
    category = EVENT_CATEGORIES.get(kind, "other")
    tags: list[str] = []
    outcome = (
        payload.get("outcome")
        or payload.get("verdict")
        or payload.get("decision")
        or payload.get("result")
    )
    if kind == "verification_gate_receipt" and str(outcome).upper() == "REFUSED":
        tags.append("refusal")
        outcome = "REFUSAL"
    elif kind == "ORACLE_VERDICT" and str(outcome).upper() == "REFUSAL":
        tags.append("refusal")
        outcome = "REFUSAL"
    elif kind == "neuralese_cycle" and str(outcome).upper() == "REJECT":
        tags.append("rejected_cycle")
        outcome = "REJECT"
    elif kind == "hhc_verdict":
        outcome = str(outcome or "UNSPECIFIED").upper()
        tags.append("verdict")
    elif kind == "avn_policy_evaluated":
        outcome = str(outcome or "UNSPECIFIED").upper()
        tags.append("policy_decision")
    elif kind in ("quest_settlement", "avn_settlement", "hhc_escrow_paid"):
        outcome = "SETTLED"
        tags.append("settlement")
    elif kind in ("avn_refund", "hhc_escrow_refunded"):
        outcome = "REFUNDED"
        tags.append("refund")
    elif kind == "avn_job_refundable":
        outcome = "REFUNDABLE"
        tags.append("refund_authorization")
    elif kind == "hhc_escrow_cancelled":
        outcome = "CANCELLED"
        tags.append("cancellation")
    elif kind == "hhc_escrow_funded":
        outcome = "FUNDED"
        tags.append("funding")
    elif kind == "ledger_audit_annotation":
        outcome = "ERRATUM"
        tags.append("correction")
    elif kind == "settlement_reconciliation":
        outcome = "LATE_ATTESTATION"
        tags.append("reconciliation")
    if int(entry.get("seq", 0)) == 205:
        tags.append("documented_hash_anomaly_seq205")
    replay = payload.get("replay")
    if isinstance(replay, str) and "REFUSAL at seq 205" in replay:
        tags.append("replay_refusal_seq205")
    reason = payload.get("reason")
    if reason:
        tags.append("reason:" + str(reason))
    return category, str(outcome or "NO_EXPLICIT_OUTCOME").upper(), sorted(set(tags))


def build_ledger_event_register(entries: list[dict[str, Any]], live_state: dict[str, Any], outdir: Path) -> dict[str, Any]:
    records = []
    for entry in entries:
        payload = payload_for(entry)
        mode = canonical_status(entry)
        seq = int(entry["seq"])
        if mode == "legacy":
            hash_verdict = "LEGACY_LINKAGE_ONLY"
        elif seq == 205:
            hash_verdict = "MATCH_WITH_ERRATUM_TIMESTAMP"
        elif mode == "v1_unlabelled":
            hash_verdict = "MATCH_V1_LABEL_MISSING"
        else:
            hash_verdict = "MATCH_V1"
        category, outcome, tags = classify_event(entry, payload)
        raw_payload = entry.get("payload", "")
        if not isinstance(raw_payload, str):
            raw_payload = json.dumps(raw_payload, sort_keys=True, separators=(",", ":"))
        record = {
            "seq": seq,
            "ts": entry.get("ts"),
            "actor": entry.get("actor"),
            "kind": entry.get("kind"),
            "category": category,
            "outcome": outcome,
            "tags": tags,
            "program": payload.get("program"),
            "job_id": payload.get("job_id"),
            "claimant": payload.get("claimant"),
            "recipient": payload.get("to") or payload.get("to_address") or payload.get("recipient_address"),
            "amount_hhc": payload.get("amount_hhc"),
            "classification": payload.get("classification"),
            "disposition": payload.get("disposition"),
            "reconciliation_type": payload.get("reconciliation_type"),
            "historical_entry_created": payload.get("historical_entry_created"),
            "decision": payload.get("decision"),
            "claimant_replay_method": payload.get("claimant_replay_method"),
            "house_recompute_at_claim": payload.get("house_recompute_at_claim"),
            "settlement_id": payload.get("settlement_id"),
            "source_post": payload.get("source_post"),
            "canonical_claim_sha256": payload.get("canonical_claim_sha256"),
            "checker_receipt_id": payload.get("checker_receipt_id"),
            "policy_version": payload.get("policy_version"),
            "tx_refs": collect_tx_refs(payload),
            "canon_label": entry.get("canon", "MISSING"),
            "hash_verdict": hash_verdict,
            "linkage_verdict": "MATCH",
            "prev_hash": entry.get("prev_hash"),
            "entry_hash": entry.get("hash"),
            "payload_sha256": hashlib.sha256(raw_payload.encode("utf-8")).hexdigest(),
            "reason": payload.get("reason"),
            "replay": payload.get("replay"),
            "note": payload.get("note")
        }
        records.append(record)
    category_counts = dict(sorted(Counter(r["category"] for r in records).items()))
    kind_counts = dict(sorted(Counter(str(r["kind"]) for r in records).items()))
    outcome_counts = dict(sorted(Counter(r["outcome"] for r in records).items()))
    hash_counts = dict(sorted(Counter(r["hash_verdict"] for r in records).items()))
    register = {
        "schema": "asin-hhc-ledger-event-register/1",
        "source": "https://asin-hhc.org/ledger",
        "source_generated_at": live_state.get("generated_at"),
        "head_seq": live_state["sequences"]["ledger"]["head_seq"],
        "head_hash": live_state["sequences"]["ledger"]["head_hash"],
        "row_count": len(records),
        "mechanical_scope": "Every acquired ledger row is indexed with sequence/linkage status, hash-recompute grade, payload hash, event kind, and extracted public transaction/job/outcome fields.",
        "semantic_limit": "Event categories are deterministic labels derived from the published kind and payload. They do not independently prove off-chain work, claimant identity, operator independence, or the truth of free-text claims.",
        "category_counts": category_counts,
        "kind_counts": kind_counts,
        "outcome_counts": outcome_counts,
        "hash_verdict_counts": hash_counts,
        "records": records
    }
    (outdir / "ledger-event-register.json").write_text(json.dumps(register, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = outdir / "ledger-event-register.csv"
    fields = ["seq", "ts", "actor", "kind", "category", "outcome", "tags", "program", "job_id", "claimant", "recipient", "amount_hhc", "classification", "disposition", "reconciliation_type", "historical_entry_created", "decision", "claimant_replay_method", "house_recompute_at_claim", "settlement_id", "source_post", "canonical_claim_sha256", "checker_receipt_id", "policy_version", "tx_refs", "canon_label", "hash_verdict", "linkage_verdict", "prev_hash", "entry_hash", "payload_sha256", "reason", "replay", "note"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["tags"] = ";".join(record["tags"])
            row["tx_refs"] = ";".join(record["tx_refs"])
            writer.writerow({key: row.get(key) for key in fields})
    return {
        "row_count": len(records),
        "category_counts": category_counts,
        "kind_counts": kind_counts,
        "outcome_counts": outcome_counts,
        "hash_verdict_counts": hash_counts
    }


def classify_feeds(live_state: dict[str, Any], ledger_head: dict[str, Any], ops: dict[str, Any], status_json: dict[str, Any], status_html: str, refund_fixture: dict[str, Any], entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    live_generated = live_state.get("generated_at")
    ops_generated = ops.get("generated_at")
    live_ledger = live_state["sequences"]["ledger"]
    live_counts = live_state.get("counts", {})
    live_settlements = live_state.get("settlements", {})
    live_counter = live_settlements.get("head_counter", {})
    status_counts = status_json.get("honest_counts", {})
    status_counts_as_of = status_json.get("counts_as_of")
    by_program = live_settlements.get("by_program", {})
    settled_by_class = {
        "external_quest_004": by_program.get("QUEST-004", 0),
        "house": live_counter.get("settled_by_class", {}).get("house", 0),
        "external_quest_005": by_program.get("QUEST-005", 0),
        "house_avn_test_bounty": by_program.get("AVN-TEST-BOUNTY", 0),
        "house_avn_escrow": by_program.get("AVN-ESCROW", 0)
    }
    expected_counts = {
        "sales": live_counts.get("sales"),
        "revenue_usd": live_counts.get("revenue_usd"),
        "settled": live_counter.get("settled"),
        "settled_by_class": settled_by_class,
        "reconciled_settled_total": live_settlements.get("reconciled_settled_total"),
        "quest_004_slots": live_counts.get("quest_004_slots"),
        "join_001_claimed": live_counts.get("join_001_claimed")
    }
    top_counts_match = all(status_counts.get(k) == v for k, v in expected_counts.items())

    embedded_live = status_json.get("live_state", {})
    embedded_ledger = embedded_live.get("sequences", {}).get("ledger", {})
    embedded_settlements = embedded_live.get("settlements", {})
    embedded_reconciliation = embedded_settlements.get("reconciliation", {})
    embedded_rows = embedded_settlements.get("records", [])
    embedded_head_counter = embedded_settlements.get("head_counter", {}).get("settled", 0)
    embedded_uncounted = embedded_reconciliation.get("uncounted_by_head_counter", [])
    recomputed_embedded_total = int(embedded_head_counter) + len(embedded_uncounted)
    embedded_reconciled_total = embedded_settlements.get("reconciled_settled_total")
    embedded_ledger_total = embedded_settlements.get("ledger_entries_total")
    nested_total_matches = (
        embedded_reconciled_total == embedded_ledger_total
        == len(embedded_rows) == recomputed_embedded_total
    )
    embedded_head_matches = (
        embedded_ledger.get("head_seq") == live_ledger.get("head_seq")
        and embedded_ledger.get("head_hash") == live_ledger.get("head_hash")
    )
    embedded_base_seq = embedded_ledger.get("snapshot_head_seq")
    embedded_base_hash = embedded_ledger.get("snapshot_head_hash")
    current_base_seq = live_ledger.get("snapshot_head_seq")
    current_base_hash = live_ledger.get("snapshot_head_hash")
    entry_by_seq = {int(entry["seq"]): entry for entry in entries}
    embedded_base_hash_matches = bool(embedded_base_seq and entry_by_seq.get(int(embedded_base_seq), {}).get("hash") == embedded_base_hash)
    current_base_hash_matches = bool(current_base_seq and entry_by_seq.get(int(current_base_seq), {}).get("hash") == current_base_hash)
    served_snapshot_seq = int(ledger_head.get("head_seq", 0))
    served_snapshot_hash_matches = bool(served_snapshot_seq and entry_by_seq.get(served_snapshot_seq, {}).get("hash") == ledger_head.get("head_hash"))
    top_ledger = status_json.get("ledger", {})
    top_ledger_matches_snapshot = (
        top_ledger.get("head_seq") == ledger_head.get("head_seq")
        and top_ledger.get("head_hash") == ledger_head.get("head_hash")
    )
    refund_reason = None
    for record in refund_fixture.get("records", []):
        if record.get("kind") == "avn_refund":
            try:
                refund_reason = json.loads(record.get("payload", "{}")).get("reason")
            except json.JSONDecodeError:
                pass
    status_board = classify_status_board(status_html, live_settlements.get("records", []), refund_reason)

    ops_data = ops.get("counts", {}).get("data", {})
    ops_normalized = {
        "sales": ops_data.get("sales"),
        "revenue_usd": ops_data.get("revenue_usd"),
        "settled": ops_data.get("settled"),
        "settled_by_class": ops_data.get("settled_by_class"),
        "reconciled_settled_total": ops_data.get("reconciled_settled_total"),
        "quest_004_slots": ops_data.get("quest_004_slots_remaining"),
        "join_001_claimed": ops_data.get("join_001_claimed")
    }
    ops_counts_match = all(ops_normalized.get(k) == v for k, v in expected_counts.items())
    ops_stale = bool(ops_generated and live_generated and str(ops_generated) < str(live_generated))

    snapshot_pointers_match = embedded_base_hash_matches and current_base_hash_matches and served_snapshot_hash_matches
    if top_counts_match and top_ledger_matches_snapshot and embedded_head_matches and snapshot_pointers_match and nested_total_matches:
        status_grade = "MATCH_AS_MANIFEST"
    elif top_counts_match and top_ledger_matches_snapshot and embedded_head_matches and snapshot_pointers_match:
        status_grade = "MATCH_TOP_LEVEL; WRONG_NESTED_RECONCILIATION_FIELD_DISCLOSED"
    else:
        status_grade = "INCONSISTENT_MANIFEST_OR_SNAPSHOT_POINTER"
    if embedded_base_seq != current_base_seq:
        status_grade += "; DISTINCT_HASH_VALID_SNAPSHOT_BASES"
    if status_counts_as_of:
        status_grade += f"; COUNTS_AS_OF_{status_counts_as_of}"

    ops_grade = "MATCH_AS_DATED_SNAPSHOT" if ops_counts_match else "WRONG_COUNTS"
    if ops_stale:
        ops_grade += "; STALE_AS_LIVE_FEED"

    status_grade_board = status_board["grade"]

    findings = [
        {
            "source": "/live-state.json",
            "grade": "MATCH",
            "basis": f"live head seq {live_ledger['head_seq']} and generated_at {live_generated}"
        },
        {
            "source": "/ledger/head",
            "grade": "MATCH_AS_SNAPSHOT; STALE_AS_LIVE_HEAD",
            "basis": f"snapshot head seq {ledger_head.get('head_seq')}; live head is {live_ledger['head_seq']}"
        },
        {
            "source": "/ops.json",
            "grade": ops_grade,
            "basis": f"generated_at {ops_generated}; counts_as_of {ops_data.get('counts_as_of')}; snapshot source head {ops.get('ledger', {}).get('data', {}).get('head_seq')}; live head {live_ledger['head_seq']}"
        },
        {
            "source": "/status.json",
            "grade": status_grade,
            "basis": (
                f"schema={status_json.get('schema')}; generated_at={status_json.get('generated_at')}; "
                f"top_level_honest_counts_match={top_counts_match}; counts_as_of={status_counts_as_of}; "
                f"top_level_ledger_head_matches={top_ledger_matches_snapshot}; "
                f"embedded_live_head_matches={embedded_head_matches}; "
                f"embedded_snapshot_base_seq={embedded_base_seq} hash_match={embedded_base_hash_matches}; "
                f"live_state_snapshot_base_seq={current_base_seq} hash_match={current_base_hash_matches}; "
                f"served_snapshot_head_seq={served_snapshot_seq} hash_match={served_snapshot_hash_matches}; "
                f"nested_reconciled_total={embedded_reconciled_total}; ledger_entries_total={embedded_ledger_total}; "
                f"record_rows={len(embedded_rows)}; head_counter={embedded_head_counter}; "
                f"uncounted_rows={len(embedded_uncounted)}; recomputed_total={recomputed_embedded_total}"
            )
        },
        {
            "source": "/status",
            "grade": status_grade_board,
            "basis": (
                f"client_rendered_from_live_state={status_board['client_rendered_from_live_state']}; "
                f"static_html_missing_tx_rows={status_board['static_missing_transaction_rows']}; "
                f"noscript_source_link={status_board['noscript_source_link']}; "
                f"refund_fixture_reason={refund_reason}; refund_label_wrong={status_board['refund_label_wrong']}"
            )
        }
    ]
    return findings

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rpc", required=True, help="Base Mainnet JSON-RPC endpoint")
    parser.add_argument("--outdir", default="build/live-evidence", help="Directory for source and RPC evidence")
    args = parser.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    transcript = outdir / "rpc-transcript.jsonl"
    if transcript.exists():
        transcript.unlink()
    try:
        live_state, _ = get_json(f"{BASE}/live-state.json", outdir / "sources/live-state.json")
        ledger_head, _ = get_json(f"{BASE}/ledger/head", outdir / "sources/ledger-head.json")
        ops, _ = get_json(f"{BASE}/ops.json", outdir / "sources/ops.json")
        status_json, _ = get_json(f"{BASE}/status.json", outdir / "sources/status.json")
        status_html = get_text(f"{BASE}/status", outdir / "sources/status.html")
        errata = get_text(f"{BASE}/ledger-errata.md", outdir / "sources/ledger-errata.md")
        optional_sources = [
            ("corpus-index", "/corpus-index.json", "sources/corpus-index.json"),
            ("corpus-index-markdown", "/corpus-index.md", "sources/corpus-index.md"),
            ("artifact-index", "/artifact-index.json", "sources/artifact-index.json"),
            ("anomalies", "/anomalies.json", "sources/anomalies.json"),
            ("ace-build-files-errata", "/ace-build-files-errata", "sources/ace-build-files-errata.html"),
            ("ace-build-files-errata-markdown", "/ace-build-files-errata.md", "sources/ace-build-files-errata.md"),
            ("pipeline", "/pipeline", "sources/pipeline.md"),
            ("seat-instructions", "/seat-instructions", "sources/seat-instructions.md"),
        ]
        optional_source_results = {}
        for label, route, relative_path in optional_sources:
            optional_source_results[label] = get_optional_text(
                f"{BASE}{route}", outdir / relative_path
            )
        corpus_index_path = outdir / "sources/corpus-index.json"
        corpus_artifact_verifications = []
        if optional_source_results.get("corpus-index", {}).get("http_status") == 200 and corpus_index_path.exists():
            corpus_artifact_verifications = verify_corpus_index_artifacts(
                json.loads(corpus_index_path.read_text(encoding="utf-8")), outdir
            )
        refund_fixture = json.loads((Path(__file__).resolve().parents[1] / "fixtures/mode-b-refund-job_20261225_f510d6.json").read_text(encoding="utf-8"))
        entries = fetch_ledger(outdir, int(live_state["sequences"]["ledger"]["head_seq"]))
        ledger_result = verify_ledger(entries, live_state, ledger_head)
        event_register_result = build_ledger_event_register(entries, live_state, outdir)

        chain_id = int(rpc_call(args.rpc, "eth_chainId", [], transcript, 1), 16)
        if chain_id != 8453:
            raise EvidenceError(f"wrong chain id: {chain_id}")
        decimals = int(rpc_call(args.rpc, "eth_call", [{"to": TOKEN, "data": "0x313ce567"}, "latest"], transcript, 2), 16)
        if decimals != 18:
            raise EvidenceError(f"unexpected HHC decimals: {decimals}")
        latest = int(rpc_call(args.rpc, "eth_blockNumber", [], transcript, 3), 16)

        inventory_path = Path(__file__).resolve().parents[1] / "fixtures/historical-settlement-inventory.json"
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        inputs_dir = outdir / "inputs"
        inputs_dir.mkdir(parents=True, exist_ok=True)
        (inputs_dir / "historical-settlement-inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
        (inputs_dir / "project-anomaly-register.json").write_bytes((Path(__file__).resolve().parents[1] / "fixtures/project-anomaly-register.json").read_bytes())
        (inputs_dir / "mode-b-release-fixture.json").write_bytes((Path(__file__).resolve().parents[1] / "fixtures/mode-b-release-job_20261225_118dc5.json").read_bytes())
        (inputs_dir / "mode-b-refund-fixture.json").write_bytes((Path(__file__).resolve().parents[1] / "fixtures/mode-b-refund-job_20261225_f510d6.json").read_bytes())
        (inputs_dir / "mode-b-base-receipt-expectations.json").write_bytes((Path(__file__).resolve().parents[1] / "fixtures/mode-b-base-receipt-expectations.json").read_bytes())
        by_seq = {int(e["seq"]): e for e in entries}
        live_rows = {int(r["seq"]): r for r in live_state["settlements"]["records"]}
        checks = []
        next_id = [4]
        for item in inventory["settlements"]:
            seq = int(item["seq"])
            entry = by_seq.get(seq)
            live_row = live_rows.get(seq)
            if entry is None or live_row is None:
                raise EvidenceError(f"historical settlement seq {seq} missing from acquired ledger/live-state")
            payload = payload_for(entry)
            tx_in_payload = payload.get("tx") or payload.get("tx_hash") or payload.get("transaction_hash") or deep_value(payload, ("tx", "tx_hash", "transaction_hash"))
            if tx_in_payload and str(tx_in_payload).strip().lower() != str(item["tx"]).strip().lower():
                raise EvidenceError(f"seq {seq} tx differs: ledger_payload={tx_in_payload!r}, inventory={item['tx']!r}")
            ledger_recipient = payload.get("to") or payload.get("to_address") or payload.get("recipient_address") or deep_value(payload, ("to", "to_address", "recipient_address", "recipient_wallet", "wallet_address"))
            if item.get("expected_recipient") and ledger_recipient and ledger_recipient.lower() != item["expected_recipient"].lower():
                raise EvidenceError(f"seq {seq} recipient differs between inventory and ledger payload")
            ledger_sender = deep_value(payload, ("from", "from_address", "sender_address"))
            if item.get("expected_sender") and ledger_sender and ledger_sender.lower() != item["expected_sender"].lower():
                raise EvidenceError(f"seq {seq} sender differs between inventory and ledger payload")
            payload_amount = deep_value(payload, ("amount_hhc", "amount"))
            if payload_amount is not None and Decimal(str(payload_amount)) != Decimal(str(item["amount_hhc"])):
                raise EvidenceError(f"seq {seq} amount differs between inventory and ledger payload")
            payload_block = deep_value(payload, ("block", "block_number"))
            if payload_block is not None and int(payload_block) != int(item["block"]):
                raise EvidenceError(f"seq {seq} block differs between inventory and ledger payload")
            payload_program = deep_value(payload, ("program",))
            if payload_program and payload_program != item["program"]:
                raise EvidenceError(f"seq {seq} program differs between inventory and ledger payload")
            ledger_token = deep_value(payload, ("token_contract",))
            if ledger_token and ledger_token.lower() != TOKEN:
                raise EvidenceError(f"seq {seq} token contract differs from the published HHC contract")
            if live_row.get("tx", "").lower() != item["tx"].lower():
                raise EvidenceError(f"seq {seq} tx differs between inventory and live-state")
            if int(live_row.get("block", -1)) != int(item["block"]):
                raise EvidenceError(f"seq {seq} block differs between inventory and live-state")
            if Decimal(str(live_row.get("amount_hhc"))) != Decimal(str(item["amount_hhc"])):
                raise EvidenceError(f"seq {seq} amount differs between inventory and live-state")
            if entry.get("kind") != item["record_kind"]:
                raise EvidenceError(f"seq {seq} kind mismatch: {entry.get('kind')} != {item['record_kind']}")
            if seq == 826:
                if payload.get("historical_entry_created") is not False or payload.get("reconciliation_type") != "LATE_LEDGER_ATTESTATION":
                    raise EvidenceError("seq 826 no longer matches the published late-attestation semantics")
            checks.append(verify_receipt(args.rpc, transcript, next_id, item, payload, decimals, latest))

        feed_findings = classify_feeds(live_state, ledger_head, ops, status_json, status_html, refund_fixture, entries)
        result = {
            "schema": "asin-hhc-live-evidence-replay/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_generated_at": live_state.get("generated_at"),
            "ledger": ledger_result,
            "historical_base_receipts": {"verdict": "MATCH", "count": len(checks), "checks": checks},
            "row_by_row_ledger_event_register": event_register_result,
            "feed_discrepancies": feed_findings,
            "limits": [
                "This verifies public ledger data and public Base receipts; it does not authenticate the ledger publisher or transaction signer.",
                "The seq 205 snapshot exception is preserved and recomputed with the production timestamp published in Erratum 001; the served historical entry is not rewritten.",
                "The seven historical settlement receipts exclude the December 25 Mode B release at seq 879, which is checked by the existing five-transaction Mode B verifier.",
                "Raw public-source responses and JSON-RPC request/response pairs are included in this evidence bundle."
            ],
            "optional_source_captures": optional_source_results,
            "corpus_index_artifact_verifications": corpus_artifact_verifications,
            "source_hashes": {}
        }
        for path in sorted(outdir.rglob("*")):
            if path.is_file() and path.name not in ("summary.json", "SHA256SUMS"):
                result["source_hashes"][str(path.relative_to(outdir))] = hashlib.sha256(path.read_bytes()).hexdigest()
        (outdir / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        lines = [
            "RESULT: PASS",
            f"Live ledger: seq {ledger_result['live_head_seq']} ({ledger_result['verdict']})",
            f"Historical Base receipts: {len(checks)}/{len(checks)} MATCH",
            "Feed discrepancies: " + ", ".join(f"{x['source']}={x['grade']}" for x in feed_findings),
            f"Raw RPC transcript: {transcript}"
        ]
        print("\n".join(lines))
        return 0
    except Exception as exc:
        failure = {"schema": "asin-hhc-live-evidence-replay/1", "verdict": "FAIL", "error": f"{type(exc).__name__}: {exc}"}
        (outdir / "failure.json").write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
        print(f"RESULT: FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
