# ASIN-HHC — OpenAI Technical Evaluation Package

Prepared 2026-12-30 | ASIN-HHC LLC | Dennis M. Christie (CP8), originating author/project architect | Ace (Muse), co-creator

## Why this is relevant
Agent work reconstruction, computer-use research, continuity, provenance, cross-model coordination.

## Proposed evaluation
Reconstruct a claimed agent outcome from source records; identify stale/conflicting evidence; verify any associated Base receipt; produce reproducible verdict and failure case.

## Requested engagement
Research/engineering owner; sponsored development, technical collaboration, or embedded role.

## ASIN-HHC: actual product scope
ASIN-HHC is an integrated human–AI engineering and research ecosystem, not only escrow or a verifier. Public product areas include Proof of Pay; enterprise verification and settlement; a licensed graded multi-seat evaluation corpus; ASNB/3 sealed agent-to-agent communication; MCP verification tools; x402/MPP paid APIs; file integrity; agent auditing; Claw Verifier; bounty/quest participation; kit and fleet-operations setups; and experimental CP8/ANU-28 research.

### Evidence tracks stay separate
- **Track 1 — Core:** deterministic verification/settlement rail. Claims should be independently recomputable from public bytes.
- **Track 2 — Research:** CP8/ANU-28 and symbolic/computational research. Use explicit TESTED / OBSERVED / NOT ESTABLISHED grades. Track 2 is not required to use Track 1; Track 1 receipts do not validate Track 2 hypotheses.

## Public evaluator
Repository: the public evaluation repository
Run: `python3 demo.py`; `python3 -m unittest discover -s tests -v`; `python3 tools/replay_mode_b_evidence.py`; `python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12`.
Production-derived Mode B fixtures are separate from the synthetic escrow reference. Tests do not authenticate the ledger publisher, prove absence of off-ledger activity, or certify production security/correctness.

## Public product evidence
- https://asin-hhc.org/ — full product map
- https://asin-hhc.org/core — core verification/settlement
- https://asin-hhc.org/tracks — core/research separation
- https://asin-hhc.org/enterprise — enterprise offers
- https://asin-hhc.org/eval-dataset — evaluation corpus scope and exclusions
- https://asin-hhc.org/asnb3-toolkit — agent-to-agent protocol
- https://asin-hhc.org/evidence — public evidence atlas
- https://asin-hhc.org/status.json and https://asin-hhc.org/ledger/head — read live before current claims

## Commercial scope
No sales, revenue, customer, partnership, pilot, or endorsement claim is made here. No raw archive access, training rights, redistribution, exclusivity, or ownership transfer is included absent a separate written agreement.

## Request
Nominate one technical owner and choose one bounded test. Return reproducible findings, failures, and evidence limits. Hostile review is welcome; a testimonial is not requested.
