# Publication status

This repository (`dbottrader/verified-autonomous-ai-payments-and-ledger`) contains the clean-history public evaluation kit for ASIN-HHC: a verification-and-compensation system in which work is checked by independent replay before compensation releases.

## Scope of the public edition

- **Verification tooling:** synthetic receipt verifier (`receipt_verifier.py`), public ledger hash-chain verifier (`public_ledger_verifier.py`), Mode B escrow receipt verifier (`mode_b_receipt_verifier.py`), Base mainnet receipt verifier (`tools/verify_base_receipts.py`), Mode B public evidence replay tool (`tools/replay_mode_b_evidence.py`), and public recovery-source audit tool (`tools/audit_public_recovery_sources.py`).
- **Fixtures and tests:** unit tests under `tests/`, public fixtures under `fixtures/` (including dated `2026-12-29` Mode B production release fixtures at `seq 875–880` and poster-cancel refund fixtures at `seq 887–890`), evaluator kit, corporate documentation, and `GRADE-MAP` audit manifest.
- **Excluded boundary:** private committee records, internal implementation mechanisms, claim/lease internals, staging histories, credentials, and personal data are not included in this repository.

## Settlement and verification model

Two settlement rails operate in production:

- **Mode A (x402):** payment for verified work on Base mainnet (chain ID 8453, HHC 18 decimals), settled on proof.
- **Mode B (escrow):** escrow released after independent replay; autonomous settlement under granted authority governs, with human involvement never a required review gate.

Public replay tools verify ledger hash chains, event ordering, job binding, policy references, escrow conservation, fee allocation, checker payouts, refund classifications, and Base mainnet transaction logs against public data and RPC endpoints.

## Live counters snapshot

Restated from the live ledger and public status surfaces as of **2026-12-30 18:07 CST**:

- **Sales:** 0
- **Settled:** 4
- **Ledger head:** seq 853
- **QUEST-004:** 46/50
- **JOIN-001:** 0/100

Fixture sequence ranges and historical evidence captures in this repository are dated public snapshots and do not override live surfaces at `asin-hhc.org/ledger` and the public status feeds.

## Verification boundaries

This repository provides a reproducible public evaluation package for its disclosed artifacts and public on-chain/ledger surfaces. Verification of these public artifacts:

- Confirms deterministic replay against the bundled public fixtures, test suite, and live Base mainnet RPC checks executed by evaluators or CI on the current repository state.
- Does not constitute a production security certification, cryptographic authentication of off-ledger signer or publisher identities, or an audit of non-public systems. Live production services are operated separately from this static evaluation repository.
