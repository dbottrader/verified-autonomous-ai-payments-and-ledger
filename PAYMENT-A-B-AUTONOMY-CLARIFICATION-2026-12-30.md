# Payment A and Payment B — autonomy clarification

**Date:** 2026-12-30  
**Purpose:** superseding clarification for corporate evaluators; historical audit records are preserved unchanged.

## Governing architecture

The founder confirms that **Payment A and Payment B are both fully autonomous and tested**. Human-in-the-loop (HITL) review is **optional**, not a mandatory approval gate. Independent replay is the evidence and control layer; it is not itself a per-payment human authorization step. The authority for automated execution is the founder-granted operating authority and the applicable system policy.

This is the governing architecture statement for corporate materials. Older public pages that say manual review is required or that unattended release is not claimed contain stale/contradictory wording and must not be repeated as the general rule. Preserve those pages and dated audit records as historical artifacts; correct them through a dated, traceable amendment rather than silently rewriting history.

## Public evidence, separately graded

| Route / claim | Public evidence currently identified | Grade and boundary |
|---|---|---|
| Payment A | Public Status page identifies Mode A as live on Base mainnet and records a settled 0.001 USDC sample with transaction hash. | **OBSERVED** public settlement record. This record alone does not document every internal automation test or prove the entire Payment A implementation. The founder's statement that Payment A is fully autonomous and tested is recorded separately as **FOUNDER-ASSERTED** architecture/test status. |
| Payment B | Public status and repository fixtures identify a funded release path, policy evaluation, settlement, checker payment, and a separate poster-cancellation refund. The corporate kit replays the published fixtures and has a Base RPC verifier. | **MATCH** for the repository's pinned fixture recomputation and the dated CI/RPC run cited in the readiness audit; **FOUNDER-ASSERTED** for the full general architecture statement that Payment B is autonomous and tested. A public ledger sequence without a human-approval event is not proof that no off-ledger human activity occurred. |
| Optional HITL | Founder explicitly states HITL is optional for both payment methods. | **FOUNDER-ASSERTED** governing configuration/architecture. Do not describe HITL as required. |
| Independent replay | Public fixtures and verifier demonstrate replay of published evidence; the replay result is part of the evidence/control path. | **MATCH** only for the exact pinned inputs and test runs. Replay is not a mandatory human authorization gate. |

## Important classification correction

The public Mode B refund fixture for job_20261225_f510d6 records poster_cancel. It is a poster-cancellation refund, not a verifier refusal. Keep that correction intact wherever the job is described.

The public Mode B release fixture for job_20261225_118dc5 records the release sequence and allocation. Its public event sequence contains no human-approval event. That absence is an observed property of the ledger sequence; it does not independently prove the absence of off-ledger activity. Do not inflate this limitation into a claim that human approval is required.

## Evaluator instructions

1. Evaluate Payment A and Payment B as separate routes; do not infer one route's internals from the other.
2. Recompute the published fixtures and independently inspect the referenced chain transactions where applicable.
3. Treat the founder's statement about both methods' autonomy and test status as an explicit architecture attestation, distinct from what a public fixture alone proves.
4. Treat HITL as an optional operational choice, never a default settlement gate.
5. Preserve older conflicting pages and audits as historical evidence; cite this dated clarification as the current correction.
6. Do not claim customer adoption, sales, revenue, or third-party production use from these technical records. Current public operating feeds must be checked before quoting counts.

## Public primary references

- Status: https://asin-hhc.org/status
- Live ops feed: https://asin-hhc.org/ops and https://asin-hhc.org/ops.json
- Public autonomous-loop record: https://asin-hhc.org/autonomous-loop-live
- Public corporate evaluation repository: this repository
- Mode B release/refund fixtures and replay commands: repository files referenced by README.md and CORPORATE-EVALUATION-GUIDE.md.

## Change control

This clarification does not modify production payment code, public website routes, ledger records, historical audits, or private implementation. It corrects the corporate-facing interpretation and supporting evaluator documentation. Any production-site copy correction requires a separate deployment against the current site source and a read-back receipt.
