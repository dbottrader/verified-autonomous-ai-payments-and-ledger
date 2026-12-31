"""Run synthetic receipt, public ledger, and simulated escrow controls."""
import json
from copy import deepcopy
from pathlib import Path

from receipt_verifier import make_receipt, verify_receipt
from public_ledger_verifier import verify_public_ledger_fixture
from escrow_reference import Decision, EscrowReferenceEngine


def main() -> None:
    payload = {
        "artifact": "synthetic-evaluation-only",
        "claim": "the sample payload is unchanged",
        "sequence": 1,
    }
    receipt = make_receipt(payload)
    print("SYNTHETIC CONTROL:", verify_receipt(receipt))

    tampered = deepcopy(receipt)
    tampered["payload"]["claim"] = "changed after sealing"
    print("SYNTHETIC NEGATIVE CONTROL:", verify_receipt(tampered))

    fixture_path = Path(__file__).parent / "fixtures" / "mainnet-seq-879-receipt.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    print("PUBLIC LEDGER CONTROL:", verify_public_ledger_fixture(fixture))

    tampered_fixture = deepcopy(fixture)
    entry_payload = json.loads(tampered_fixture["entry"]["payload"])
    entry_payload["amount_hhc"] = 450
    tampered_fixture["entry"]["payload"] = json.dumps(
        entry_payload, separators=(",", ":"), ensure_ascii=True
    )
    print("PUBLIC LEDGER NEGATIVE CONTROL:", verify_public_ledger_fixture(tampered_fixture))

    engine = EscrowReferenceEngine()
    engine.create_job("demo-job", "poster", "worker", 500, "HHC")
    engine.fund("demo-job", "poster")
    engine.submit_work("demo-job", "worker", "a" * 64)
    engine.record_replay("demo-job", "independent-replayer", "MATCH", "b" * 64)
    result = engine.manual_review("demo-job", "manual-reviewer", Decision.RELEASE)
    print("SIMULATED ESCROW LIFECYCLE:", result["state"])
    print("ESCROW AUDIT CHAIN:", "MATCH" if engine.verify_audit_trail(engine.audit_trail()) else "REFUSAL")
    print("SIMULATED ONLY: no funds or HHC moved.")


if __name__ == "__main__":
    main()
