"""Run synthetic receipt, public ledger, and simulated escrow controls.

Exit status signals the outcome to callers and CI: 0 when every control
produces its expected verdict, 1 when any control deviates. The printed
lines are unchanged; the exit code is the machine-readable signal.
"""
import json
import sys
from copy import deepcopy
from pathlib import Path

from receipt_verifier import make_receipt, verify_receipt
from public_ledger_verifier import verify_public_ledger_fixture
from escrow_reference import Decision, EscrowReferenceEngine


def main() -> int:
    failures = []

    def check(label: str, result, expected: str) -> None:
        verdict = result.get("verdict") if isinstance(result, dict) else result
        if verdict != expected:
            failures.append(f"{label}: expected {expected}, got {verdict}")

    payload = {
        "artifact": "synthetic-evaluation-only",
        "claim": "the sample payload is unchanged",
        "sequence": 1,
    }
    receipt = make_receipt(payload)
    synthetic = verify_receipt(receipt)
    print("SYNTHETIC CONTROL:", synthetic)
    check("SYNTHETIC CONTROL", synthetic, "MATCH")

    tampered = deepcopy(receipt)
    tampered["payload"]["claim"] = "changed after sealing"
    synthetic_negative = verify_receipt(tampered)
    print("SYNTHETIC NEGATIVE CONTROL:", synthetic_negative)
    check("SYNTHETIC NEGATIVE CONTROL", synthetic_negative, "REFUSAL")

    fixture_path = Path(__file__).parent / "fixtures" / "mainnet-seq-879-receipt.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    ledger = verify_public_ledger_fixture(fixture)
    print("PUBLIC LEDGER CONTROL:", ledger)
    check("PUBLIC LEDGER CONTROL", ledger, "MATCH")

    tampered_fixture = deepcopy(fixture)
    entry_payload = json.loads(tampered_fixture["entry"]["payload"])
    entry_payload["amount_hhc"] = 450
    tampered_fixture["entry"]["payload"] = json.dumps(
        entry_payload, separators=(",", ":"), ensure_ascii=True
    )
    ledger_negative = verify_public_ledger_fixture(tampered_fixture)
    print("PUBLIC LEDGER NEGATIVE CONTROL:", ledger_negative)
    check("PUBLIC LEDGER NEGATIVE CONTROL", ledger_negative, "REFUSAL")

    engine = EscrowReferenceEngine()
    engine.create_job("demo-job", "poster", "worker", 500, "HHC")
    engine.fund("demo-job", "poster")
    engine.submit_work("demo-job", "worker", "a" * 64)
    engine.record_replay("demo-job", "independent-replayer", "MATCH", "b" * 64)
    result = engine.manual_review("demo-job", "manual-reviewer", Decision.RELEASE)
    print("SIMULATED ESCROW LIFECYCLE:", result["state"])
    audit_ok = engine.verify_audit_trail(engine.audit_trail())
    print("ESCROW AUDIT CHAIN:", "MATCH" if audit_ok else "REFUSAL")
    if not audit_ok:
        failures.append("ESCROW AUDIT CHAIN: expected MATCH")
    print("SIMULATED ONLY: no funds or HHC moved.")

    if failures:
        print("DEMO RESULT: REFUSAL (" + "; ".join(failures) + ")")
        return 1
    print("DEMO RESULT: MATCH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
