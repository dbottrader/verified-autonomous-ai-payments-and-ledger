#!/usr/bin/env python3
"""Deterministic replay of the published, non-synthetic Mode B ledger fixtures.

This replays the exact payload strings shipped from the public ledger. It does
not call production code, mutate funds, authenticate ledger authorship, or
replace live Base RPC receipt verification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
from decimal import Decimal

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mode_b_receipt_verifier import verify_mode_b_receipt  # noqa: E402

FIXTURES = (
    ("release", ROOT / "fixtures/mode-b-release-job_20261225_118dc5.json",
     ["avn_job_created", "avn_job_funded", "avn_job_checked",
      "avn_policy_evaluated", "avn_settlement", "avn_checker_paid"]),
    ("refund", ROOT / "fixtures/mode-b-refund-job_20261225_f510d6.json",
     ["avn_job_created", "avn_job_funded", "avn_job_refundable", "avn_refund"]),
)


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_and_replay(label: str, path: pathlib.Path, expected_kinds: list[str], emit: bool = True) -> list[str]:
    errors: list[str] = []
    try:
        fixture = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{label}: fixture unreadable or invalid JSON ({exc})"]
    records = fixture.get("records", [])
    kinds = [r.get("kind") for r in records]
    if kinds != expected_kinds:
        errors.append(f"{label}: event order mismatch: {kinds!r}")
    verdict = verify_mode_b_receipt(fixture)
    if verdict.get("verdict") != "MATCH":
        errors.append(f"{label}: ledger verifier refused: {verdict}")
    payloads = []
    for record in records:
        try:
            payloads.append(json.loads(record["payload"]))
        except (KeyError, TypeError, ValueError):
            errors.append(f"{label}: invalid payload at seq {record.get('seq')}")
            return errors
    if any(p.get("job_id") != fixture.get("job_id") for p in payloads):
        errors.append(f"{label}: cross-job event detected")
    if label == "release" and len(payloads) == 6:
        funded, policy, settlement, checker = payloads[1], payloads[3], payloads[4], payloads[5]
        if settlement.get("funding_tx_hash") != funded.get("funding_tx_hash"):
            errors.append("release: settlement funding transaction does not bind to funding event")
        if settlement.get("policy_record_seq") != records[3].get("seq"):
            errors.append("release: settlement does not bind to policy event sequence")
        if Decimal(str(settlement.get("gross_escrow_hhc", -1))) != Decimal(str(funded.get("funded_amount_hhc", -2))):
            errors.append("release: gross escrow does not equal funded amount")
        if Decimal(str(settlement.get("worker_paid_hhc", -1))) + Decimal(str(settlement.get("FEE_RETAINED", -1))) != Decimal(str(settlement.get("gross_escrow_hhc", -2))):
            errors.append("release: worker payout plus retained fee does not conserve escrow")
        if Decimal(str(settlement.get("checker_paid_hhc", -1))) + Decimal(str(settlement.get("layer_retained_hhc", -1))) != Decimal(str(settlement.get("FEE_RETAINED", -2))):
            errors.append("release: fee allocation does not reconcile")
        if checker.get("amount_hhc") != settlement.get("checker_paid_hhc"):
            errors.append("release: checker payment amount differs from settlement allocation")
        if checker.get("to") is None or checker.get("tx") is None or checker.get("block") is None:
            errors.append("release: checker payment chain binding incomplete")
        if settlement.get("tx") is None or settlement.get("block") is None or settlement.get("to") is None:
            errors.append("release: worker settlement chain binding incomplete")
        if policy.get("decision") != "VERIFIED_COMPLETE":
            errors.append("release: policy decision is not VERIFIED_COMPLETE")
    if label == "refund" and len(payloads) == 4:
        funded, refundable, refund = payloads[1], payloads[2], payloads[3]
        if refundable.get("reason") != "poster_cancel" or refund.get("reason") != "poster_cancel":
            errors.append("refund: reason is not consistently poster_cancel")
        if Decimal(str(refund.get("amount_hhc", -1))) != Decimal(str(funded.get("funded_amount_hhc", -2))):
            errors.append("refund: refund amount does not equal funded amount")
        if refundable.get("to_address") != refund.get("to_address"):
            errors.append("refund: refundable and refund recipient differ")
        if not refund.get("refund_tx_hash") or refund.get("block") is None:
            errors.append("refund: chain binding incomplete")
    if emit:
        print(f"{label.upper()}: {'FAIL' if errors else 'MATCH'}")
        print(f"  fixture_sha256={sha256_file(path)}")
        print(f"  job_id={fixture.get('job_id')}")
        print(f"  sequences={[r.get('seq') for r in records]}")
        print(f"  event_kinds={kinds}")
        if label == "release" and len(payloads) == 6:
            p = payloads[4]
            print(f"  escrow={p.get('gross_escrow_hhc')} worker={p.get('worker_paid_hhc')} fee={p.get('FEE_RETAINED')} checker={p.get('checker_paid_hhc')} layer={p.get('layer_retained_hhc')}")
            print(f"  worker_tx={p.get('tx')} checker_tx={payloads[5].get('tx')}")
        if label == "refund" and len(payloads) == 4:
            print(f"  refund_reason={payloads[3].get('reason')} amount={payloads[3].get('amount_hhc')} tx={payloads[3].get('refund_tx_hash')}")

    if emit:
        for error in errors:
            print(f"  ERROR: {error}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", choices=("all", "release", "refund"), default="all")
    args = parser.parse_args()
    selected = [item for item in FIXTURES if args.fixture in ("all", item[0])]
    errors = []
    for label, path, kinds in selected:
        errors.extend(load_and_replay(label, path, kinds))
    print("RESULT: " + ("FAIL" if errors else "MATCH"))
    print("Scope: public ledger fixture replay only; run tools/verify_base_receipts.py separately for live Base receipt checks.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
