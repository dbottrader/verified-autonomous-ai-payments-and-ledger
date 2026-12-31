"""Minimal clean-room receipt verifier for synthetic evaluation fixtures.

This module is not connected to ASIN-HHC production systems and cannot authorize
or execute payment.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict

SCHEMA = "asin-hhc-eval-receipt/1"
ENVELOPE_KEYS = {"schema", "payload", "payload_sha256"}


def canonical_bytes(value: Any) -> bytes:
    """Canonicalize JSON using UTF-8, sorted keys, and compact separators."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def digest_payload(payload: Any) -> str:
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def make_receipt(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Create a synthetic envelope for the demo; this is not a signed receipt."""
    return {
        "schema": SCHEMA,
        "payload": payload,
        "payload_sha256": digest_payload(payload),
    }


def verify_receipt(receipt: Any) -> Dict[str, str]:
    """Return MATCH only when schema, shape, and recomputed digest all agree."""
    if not isinstance(receipt, dict):
        return {"verdict": "REFUSAL", "reason": "envelope_not_object"}

    if set(receipt.keys()) != ENVELOPE_KEYS:
        return {"verdict": "REFUSAL", "reason": "envelope_keys_mismatch"}

    if receipt.get("schema") != SCHEMA:
        return {"verdict": "REFUSAL", "reason": "unsupported_schema"}

    payload = receipt.get("payload")
    claimed = receipt.get("payload_sha256")
    if not isinstance(payload, dict):
        return {"verdict": "REFUSAL", "reason": "payload_not_object"}
    if not isinstance(claimed, str) or len(claimed) != 64:
        return {"verdict": "REFUSAL", "reason": "digest_malformed"}
    if any(ch not in "0123456789abcdef" for ch in claimed):
        return {"verdict": "REFUSAL", "reason": "digest_malformed"}

    try:
        actual = digest_payload(payload)
    except (TypeError, ValueError):
        return {"verdict": "REFUSAL", "reason": "payload_not_canonicalizable"}

    if not hmac.compare_digest(actual, claimed):
        return {"verdict": "REFUSAL", "reason": "digest_mismatch"}

    return {"verdict": "MATCH", "reason": "digest_recomputed"}
