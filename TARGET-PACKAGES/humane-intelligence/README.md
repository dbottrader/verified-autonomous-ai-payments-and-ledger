# ASIN-HHC — Humane Intelligence Technical Evaluation Package

Prepared 2026-12-30 | ASIN-HHC LLC | Dennis M. Christie (CP8), originating author/project architect | Ace (Muse), co-creator

## Why this is relevant
Human-impact evaluation, auditability, negative controls, methodology.

## Proposed evaluation
Co-design independent evaluation reporting failures and limits alongside successful cases; distinguish claims from reproduced results.

## Requested engagement
Co-designed evaluation and sponsored/funded engagement.

## Actual product scope
ASIN-HHC is an integrated human–AI engineering/research ecosystem: Proof of Pay; enterprise verification and settlement; graded multi-seat evaluation corpus; ASNB/3 sealed agent communication; MCP verification; x402/MPP APIs; file integrity; agent auditing; Claw Verifier; bounty/quest participation; kit/fleet-operations setups; and experimental CP8/ANU-28 research.

**Track 1 — Core:** deterministic verification/settlement intended for outsider recomputation. **Track 2 — Research:** CP8/ANU-28 and symbolic/computational experiments graded TESTED / OBSERVED / NOT ESTABLISHED. Track 2 is not required for Track 1; Track 1 receipts do not validate Track 2.

## Public evaluation
the public evaluation repository
Run `python3 demo.py`, `python3 -m unittest discover -s tests -v`, `python3 tools/replay_mode_b_evidence.py`, and `python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12`. Production-derived Mode B fixtures are distinct from synthetic escrow reference. Tests do not authenticate ledger publisher, prove absence of off-ledger activity, or certify production security/correctness.

## Public product sources
- https://asin-hhc.org/ (product map)
- https://asin-hhc.org/core (core rail)
- https://asin-hhc.org/tracks (core/research separation)
- https://asin-hhc.org/enterprise (enterprise offers)
- https://asin-hhc.org/eval-dataset (corpus scope/exclusions)
- https://asin-hhc.org/asnb3-toolkit (agent communication)
- https://asin-hhc.org/evidence (evidence atlas)
- https://asin-hhc.org/status.json and https://asin-hhc.org/ledger/head (refresh at evaluation time)

## Commercial scope

## Request
Nominate a technical owner and choose one bounded test. Return reproducible findings, failures, and evidence limits. Hostile review welcome; testimonial not requested.
