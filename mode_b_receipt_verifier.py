"""Fail-closed validator for public Mode B AVN-ESCROW ledger receipts.

Validates published ledger hashes, event order, funding linkage, automated-policy-gated
release evidence, and refund evidence. It does not sign, authorize, or execute
payments and does not independently query Base RPC.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

SCHEMA = "asin-hhc-mode-b-ledger-receipt/1"
HASH_FIELDS = ("ts", "actor", "kind", "payload", "prev_hash")
TRUE_GUARDS = (
    "signatures_valid",
    "independent_check_agrees",
    "no_open_dispute",
    "no_duplicate",
    "pool_sufficient",
)


def _refuse(reason: str) -> dict[str, str]:
    return {"verdict": "REFUSAL", "reason": reason}


def _entry_hash(entry: dict[str, Any]) -> str:
    body = {key: entry[key] for key in HASH_FIELDS}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def verify_mode_b_receipt(fixture: Any) -> dict[str, str]:
    if not isinstance(fixture, dict) or fixture.get("schema") != SCHEMA:
        return _refuse("unsupported_fixture")
    job_id = fixture.get("job_id")
    records = fixture.get("records")
    if not isinstance(job_id, str) or not isinstance(records, list) or not records:
        return _refuse("fixture_shape_invalid")
    anchor = fixture.get("anchor_prev_hash")
    if not isinstance(anchor, str) or len(anchor) != 64:
        return _refuse("anchor_invalid")

    parsed = []
    expected_prev = anchor
    previous_seq = None
    try:
        for entry in records:
            if not isinstance(entry, dict):
                return _refuse("entry_not_object")
            if not set(HASH_FIELDS + ("seq", "hash")).issubset(entry):
                return _refuse("entry_fields_missing")
            if not isinstance(entry["payload"], str):
                return _refuse("payload_must_preserve_raw_ledger_string")
            if entry["prev_hash"] != expected_prev:
                return _refuse("previous_link_mismatch")
            if previous_seq is not None and entry["seq"] != previous_seq + 1:
                return _refuse("sequence_not_consecutive")
            if _entry_hash(entry) != entry["hash"]:
                return _refuse("entry_hash_mismatch")
            payload = json.loads(entry["payload"])
            if not isinstance(payload, dict) or payload.get("job_id") != job_id:
                return _refuse("job_id_mismatch")
            parsed.append((entry["kind"], payload))
            expected_prev = entry["hash"]
            previous_seq = entry["seq"]
    except (KeyError, TypeError, ValueError, UnicodeEncodeError):
        return _refuse("entry_not_canonicalizable")

    by_kind = {}
    for kind, payload in parsed:
        if kind in by_kind:
            return _refuse("duplicate_event_kind")
        by_kind[kind] = payload

    created = by_kind.get("avn_job_created")
    funded = by_kind.get("avn_job_funded")
    if created is None or funded is None:
        return _refuse("creation_or_funding_missing")
    if created.get("escrow") is not True or funded.get("funded_amount_hhc") is None:
        return _refuse("escrow_funding_not_proven")

    if fixture.get("outcome_expected") == "RELEASED":
        checked = by_kind.get("avn_job_checked")
        policy = by_kind.get("avn_policy_evaluated")
        settlement = by_kind.get("avn_settlement")
        checker = by_kind.get("avn_checker_paid")
        if not all((checked, policy, settlement, checker)):
            return _refuse("independent_check_policy_or_settlement_event_missing")
        guards = policy.get("guards")
        precheck = policy.get("precheck")
        if policy.get("decision") != "VERIFIED_COMPLETE":
            return _refuse("policy_not_verified_complete")
        if not isinstance(guards, dict) or not all(guards.get(k) is True for k in TRUE_GUARDS):
            return _refuse("policy_guards_not_all_true")
        if not isinstance(precheck, dict) or precheck.get("verdict") != "MATCH" or precheck.get("agrees_with_receipt") is not True:
            return _refuse("replay_precheck_not_match")
        if settlement.get("program") != "AVN-ESCROW":
            return _refuse("unexpected_settlement_program")
        if settlement.get("policy_record_seq") != next(
            e["seq"] for e in records if e["kind"] == "avn_policy_evaluated"
        ):
            return _refuse("policy_record_reference_mismatch")
        if settlement.get("funding_tx_hash") is None or settlement.get("funding_tx_hash") != funded.get("funding_tx_hash"):
            return _refuse("funding_transaction_mismatch")
        if settlement.get("gross_escrow_hhc") != funded.get("funded_amount_hhc"):
            return _refuse("gross_escrow_mismatch")
        if settlement.get("amount_hhc") != settlement.get("worker_paid_hhc"):
            return _refuse("worker_amount_mismatch")
        if settlement.get("gross_escrow_hhc") != settlement.get("worker_paid_hhc", 0) + settlement.get("FEE_RETAINED", 0):
            return _refuse("escrow_conservation_mismatch")
        if settlement.get("FEE_RETAINED") != settlement.get("checker_paid_hhc", 0) + settlement.get("layer_retained_hhc", 0):
            return _refuse("fee_allocation_mismatch")
        if not isinstance(settlement.get("tx"), str) or not isinstance(settlement.get("block"), int):
            return _refuse("settlement_chain_reference_missing")
        if not isinstance(checker.get("tx"), str) or checker.get("job_id") != job_id:
            return _refuse("checker_payment_reference_missing")
        return {"verdict": "MATCH", "outcome": "RELEASED", "reason": "ledger_chain_and_policy_gated_autonomous_release_recomputed"}

    if fixture.get("outcome_expected") == "REFUNDED":
        refundable = by_kind.get("avn_job_refundable")
        refund = by_kind.get("avn_refund")
        if not refundable or not refund:
            return _refuse("refund_events_missing")
        if refundable.get("reason") != "poster_cancel" or refund.get("reason") != "poster_cancel":
            return _refuse("refund_reason_not_poster_cancel")
        if refundable.get("refund_id") != refund.get("refund_id"):
            return _refuse("refund_id_mismatch")
        if refundable.get("amount_hhc") != funded.get("funded_amount_hhc") or refund.get("amount_hhc") != funded.get("funded_amount_hhc"):
            return _refuse("refund_amount_mismatch")
        if refund.get("FEE_RETAINED") != 0 or refund.get("partial") is not False:
            return _refuse("refund_not_full_or_fee_retained")
        if not isinstance(refund.get("refund_tx_hash"), str) or not isinstance(refund.get("block"), int):
            return _refuse("refund_chain_reference_missing")
        return {"verdict": "MATCH", "outcome": "REFUNDED", "reason": "poster_cancel_refund_record_recomputed"}

    return _refuse("unsupported_expected_outcome")
