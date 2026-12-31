"""Verifier for a public ASIN-HHC ledger-record fixture.

This verifies the published ledger hash algorithm and adjacent hash linkage.
It does not query Base, authenticate a signer, or establish payment finality.
Scope: hash integrity and linkage only — signature and authority checks are
out of scope for this fixture verifier and are not implied by a MATCH.

The expected job/program binding defaults to the published fixture's values
and can be overridden by the caller, so the verifier is not hard-bound to a
single fixture.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


FIXTURE_SCHEMA = "asin-hhc-public-ledger-entry/1"
HASH_FIELDS = ("ts", "actor", "kind", "payload", "prev_hash")


def canonical_ledger_bytes(entry: dict[str, Any]) -> bytes:
    body = {key: entry[key] for key in HASH_FIELDS}
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


def recompute_entry_hash(entry: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_ledger_bytes(entry)).hexdigest()


def verify_public_ledger_fixture(
    fixture: Any,
    expected_job_id: str = "job_20261225_118dc5",
    expected_program: str = "AVN-ESCROW",
) -> dict[str, str]:
    if not isinstance(fixture, dict):
        return {"verdict": "REFUSAL", "reason": "fixture_not_object"}
    if fixture.get("schema") != FIXTURE_SCHEMA:
        return {"verdict": "REFUSAL", "reason": "unsupported_schema"}
    previous = fixture.get("previous_entry")
    entry = fixture.get("entry")
    if not isinstance(previous, dict) or not isinstance(entry, dict):
        return {"verdict": "REFUSAL", "reason": "entry_shape_invalid"}
    required = set(HASH_FIELDS) | {"seq", "hash"}
    if not required.issubset(previous) or not required.issubset(entry):
        return {"verdict": "REFUSAL", "reason": "entry_fields_missing"}
    if not isinstance(previous["payload"], str) or not isinstance(entry["payload"], str):
        return {"verdict": "REFUSAL", "reason": "payload_must_preserve_ledger_string"}
    try:
        previous_hash = recompute_entry_hash(previous)
        entry_hash = recompute_entry_hash(entry)
    except (KeyError, TypeError, ValueError, UnicodeEncodeError):
        return {"verdict": "REFUSAL", "reason": "entry_not_canonicalizable"}
    if previous_hash != previous["hash"]:
        return {"verdict": "REFUSAL", "reason": "previous_hash_mismatch"}
    if entry_hash != entry["hash"]:
        return {"verdict": "REFUSAL", "reason": "entry_hash_mismatch"}
    if entry["seq"] != previous["seq"] + 1:
        return {"verdict": "REFUSAL", "reason": "sequence_not_consecutive"}
    if entry["prev_hash"] != previous["hash"]:
        return {"verdict": "REFUSAL", "reason": "previous_link_mismatch"}
    try:
        payload = json.loads(entry["payload"])
    except (TypeError, ValueError):
        return {"verdict": "REFUSAL", "reason": "payload_json_invalid"}
    if payload.get("job_id") != expected_job_id:
        return {"verdict": "REFUSAL", "reason": "unexpected_job_id"}
    if payload.get("program") != expected_program:
        return {"verdict": "REFUSAL", "reason": "unexpected_program"}
    return {"verdict": "MATCH", "reason": "ledger_hashes_and_adjacent_link_recomputed"}
