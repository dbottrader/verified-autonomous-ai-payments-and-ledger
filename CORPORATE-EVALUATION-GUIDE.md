# Corporate evaluator guide

This repository is designed to let an independent engineering team test the public evidence and the evaluation harness without receiving production credentials or proprietary implementation source.

## Start here

Run from the repository root:

```bash
python3 --version
python3 -m unittest discover -s tests -v
python3 demo.py
```

No third-party Python packages, wallet, API key, blockchain RPC, or production account is required.

## Evaluation tracks

### A. Public Mode B evidence

Files:
- `mode_b_receipt_verifier.py`
- `fixtures/mode-b-release-job_20261225_118dc5.json`
- `fixtures/mode-b-refund-job_20261225_f510d6.json`
- `tests/test_mode_b_receipt_verifier.py`

The release fixture covers the published ledger sequence for job `job_20261225_118dc5`: funding (876), independent check (877), policy evaluation (878), settlement (879), and checker payment (880). The verifier recomputes the supplied ledger-record hashes, sequence ordering, previous-hash links, funding/settlement linkage, review evidence, and fee arithmetic.

The refund fixture covers job `job_20261225_f510d6`: creation (887), funding (888), refundable state (889), and refund (890). Its recorded reason is `poster_cancel`. It is deliberately not classified as a verifier refusal.

The production Mode B implementation is maintained separately from this evaluation repository. This public kit deliberately exposes the evaluation contract, deterministic receipt verifier, sanitized ledger fixtures, expected outcomes, and negative controls—not the private production implementation or deployment controls. Implementation-level diligence is a separately authorized process; the public evidence remains independently reproducible without granting access to proprietary internals.

**Operational status:** the December 25 funded-proof receipt records a completed MATCH path for `job_20261225_118dc5`: automated verifier verdict, independent checker event, escrow release, and on-chain settlement. The project operator identifies this particular execution as fully autonomous, with no human-in-the-loop (HITL) approval, manual reviewer, or human authorization step in the release path. The checker is an independent protocol role, not a human approval gate. The recorded sequence is job creation → funding → independent check → automated policy evaluation → escrow settlement → checker payment. The December 24 state pack separately recorded a fail-closed verifier-unavailable period and listed the automated DO-Alarm reconciler and atomic DO claim method as deferred at that observation. Those deferred follow-ups must not be silently upgraded to built without newer receipts, but they do not erase the later completed autonomous settlement. The separate public refund fixture for `job_20261225_f510d6` records `poster_cancel`, not a verifier-refusal refund. The fixtures prove the supplied ledger-record hashes and links recompute; they do not, by themselves, prove today's live ingress/readiness or independently establish Base finality. The ledger sequence contains no human-approval event; the operator's no-HITL statement is separately identified as an operator assertion. The public event record alone cannot establish the absence of off-ledger human action. This is a historical evidence limitation, not a human-approval requirement. The founder's governing architecture statement is that both Payment A and Payment B are fully autonomous and tested, with HITL optional rather than mandatory. Independent replay supplies evidence/control; it is not a per-payment human authorization gate. Older site wording that describes mandatory manual review is stale and must not be used as the governing architecture. See PAYMENT-A-B-AUTONOMY-CLARIFICATION-2026-12-30.md.

**Important:** these fixtures validate published ledger data and internal hash/linkage consistency. This Python validator does not independently query Base RPC, inspect ERC-20 logs, authenticate signers, or prove transaction finality. For independent chain confirmation, the evaluator should separately inspect the transaction hashes on Base and compare token contract, addresses, amounts, and block/log evidence.

### A2. Independent Base Mainnet transaction verification

Run `python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12`. This independently queries Base JSON-RPC, verifies chain ID 8453, and checks both funding transfers (including exact ledger log indexes and sender addresses), worker settlement, checker payment, and poster-cancel refund receipts against the HHC token contract, transaction hash, canonical block, exact recipient, exact decimal amount, and confirmation threshold. It requires no wallet or private key. A successful live run is time-bound evidence; it does not authenticate the ledger publisher.


### B. Public escrow lifecycle reference

Files:
- `escrow_reference.py`
- `tests/test_escrow_reference.py`
- `ESCROW-REFERENCE.md`

This is a separate synthetic reference lifecycle, not the Mode B production workflow. It demonstrates synthetic funding, artifact-hash submission, externally supplied independent replay evidence, an optional manual-review decision, release/refund, dispute resolution, and hash-chained audit events. Its manual-review example must not be read as a requirement or description of the completed autonomous Mode B path. Negative tests exercise premature release, wrong verdict/decision combinations, participant conflicts, invalid transitions, and audit tampering.

The included adapter is in-memory only. It does not move HHC or other funds. Actor labels are not authenticated identities; replay is represented by supplied evidence rather than independently executed by this model.

### C. Receipt and ledger integrity controls

Run `demo.py` and inspect `receipt_verifier.py`, `public_ledger_verifier.py`, and their tests. These are integrity checks over supplied data, not authenticity or production security certification.

## What is and is not public

Public:
- Evaluation source code, tests, fixtures, schemas, documented state transitions, and reproducible commands.
- The published Mode B ledger evidence included in the fixtures.
- Synthetic escrow behavior and the adapter interface.

Not included:
- Production AVN-ESCROW source or deployment configuration.
- Private committee orchestration, internal risk controls, signing keys, credentials, or secrets.
- Authority to initiate, release, refund, or control production funds.
- Private operational records or customer data.

The public package is intentionally sufficient to understand the evaluation claims, run the tests, reproduce the published-data checks, and identify exactly what remains unproven. It is not a substitute for separately authorized production diligence.

## How to submit an audit

Include:
1. Commit SHA and repository branch tested.
2. Python/runtime version and operating system.
3. Exact command, exit code, and complete test output.
4. Any independently recomputed hashes or chain explorer/RPC evidence, with block and log references.
5. A minimized failing fixture or test case.

Do not submit secrets, private keys, customer data, or proprietary source.

## Professional and commercial engagement

Dennis Christie welcomes substantive discussion arising from a reproducible evaluation, including:
- employment, contract engineering, or research collaboration;
- paid independent evaluation, sponsorship, or grant-funded milestones;
- licensing discussions for separately identified proprietary mechanisms;
- acquisition or purchase discussions, subject to IP ownership, contributor, patent, security, and chain-of-title diligence.

The public evaluation is intended to make the work inspectable without transferring the production implementation. A request to evaluate the public package does not grant access to private mechanisms. Any employment, compensation, sponsorship, license, investment, or acquisition arrangement requires separate direct discussion and written terms. This repository is not an offer to sell securities or an offer that automatically transfers IP.

Contact: open a GitHub discussion/issue or contact Dennis through the public GitHub profile: https://github.com/dbottrader. Public profile: https://x.com/mankind_peace.


## Non-synthetic replay (additional track)

The new `tools/replay_mode_b_evidence.py` command replays the published production release and refund fixtures, separate from the synthetic escrow lifecycle. It checks exact sequence order, hash chain, event/job binding, funding and policy references, settlement arithmetic, checker payment amount, and the poster-cancel refund. Run it with the full unit suite, then run the Base RPC verifier separately for actual receipt/log checks. The full command set and proof limits are in `NON-SYNTHETIC-MODE-B-REPLAY.md`. This is an additive track; existing files and historical evidence remain intact.
