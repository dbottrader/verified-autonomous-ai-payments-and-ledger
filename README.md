# ASIN-HHC Corporate Evaluation Kit

**Archived on Zenodo (2026-12-31):** this kit — DOI [10.5281/zenodo.25851093](https://doi.org/10.5281/zenodo.25851093) · Companion evidence: PQC-VERIFY-001 case study — DOI [10.5281/zenodo.25850999](https://doi.org/10.5281/zenodo.25850999)


ASIN-HHC LLC · Springfield, Missouri, USA

**Payment releases only when work is verified — by independent replay, against a public, hash-chained ledger. We publish the record so you don't have to trust us.**

> **Don't trust us. Replay it.** Clone this repository, run the verifiers below, and check every counter against the live public surfaces — no account, no permission, no sales call.

## Run this first

1. **See a tamper refused** (offline): `python3 demo.py`
   A one-byte mutation of a ledger entry returns `REFUSAL — entry_hash_mismatch`; the simulated escrow lifecycle then completes. Proves: the tooling fails closed.
2. **Replay the production Mode B evidence** (offline): `python3 tools/replay_mode_b_evidence.py`
   Returns `RESULT: MATCH` on the published release and refund fixtures, including the refund recorded as `poster_cancel` — a funder cancellation, not a verifier refusal. Proves: both settlement rails resolve from public data.
3. **Run the full test suite** (offline): `python3 -m unittest discover -s tests`
   93 tests covering the verifiers against the fixture set, including the negative controls. Proves: the verification surface is maintained, not one-off.
4. **Verify real settlements on Base mainnet** (needs a public Base RPC): `python3 tools/verify_base_receipts.py --rpc <your Base RPC> --confirmations 12` (example RPC: https://base-rpc.publicnode.com)
   The pinned settlement transactions resolve against Base mainnet (chain ID 8453) and the amounts match the receipts. Proves: the money moved on a public chain, and the receipt names it.
5. **Cross-check the live counters** (needs asin-hhc.org): compare the counters below with https://asin-hhc.org/status.json (the canonical counts object), https://asin-hhc.org/ledger/head (head_seq and its sequence note), https://asin-hhc.org/live-state.json (the labeled live-overlay sequence), and https://asin-hhc.org/ledger. Proves: the numbers you just verified by hand are the numbers the live system reports — including where they disagree (see "Open items" below).

Network note: steps 1–3 run fully offline against the shipped fixtures. Step 4 needs outbound access to a public Base mainnet RPC; step 5 needs asin-hhc.org to be reachable.

## What ASIN-HHC does

ASIN-HHC verifies agent- and builder-submitted work by independent replay against a public, hash-chained ledger. Work is checked before compensation releases. Every receipt is publicly verifiable.

Two settlement rails are live:

- **Mode A (x402)** — payment for verified work on Base mainnet, settled on proof.
- **Mode B (escrow)** — escrow released after independent replay; autonomous settlement under granted authority.

## Live counters

As of 2026-12-30 18:07 CST:

- Sales: 0
- Settled: 4
- Ledger head: seq 853
- QUEST-004: 46/50 remaining
- JOIN-001: 0/100 claimed

No third-party customer has yet purchased verification or settlement services. The 4 settled payouts are outbound to external claimants whose submitted work passed replay under QUEST-004 (for two of the four, transcript-level independence is not established; see Open items); the settlements and their Base transaction hashes are listed on asin-hhc.org.

"Settled" (4) counts external settlements only. The live surfaces also report a reconciled total of 8, which additionally counts internal harness and house escrow runs. The two numbers count different sets; both are published, and neither is hidden inside the other.

The settlement transaction hashes appear on asin-hhc.org and in `CORPORATE-READINESS-AUDIT-2026-12-29.md`.

Sequence note (corrected 2026-12-30): asin-hhc.org/ledger/head serves head_seq 853 (the embedded hash-chained ledger head), while /live-state.json labels the live registry overlay at seq 891 (the dated snapshot overlay head was 849 at the counters’ as-of time); the /ledger/head note now states both. The primary status surfaces were corrected the same day (the refund is labeled poster_cancel; settlement is stated as autonomous under granted authority). The superseded phrasing remains on some secondary pages, which are dated snapshots or queued corrections; where any static page differs from the corrected surfaces, the corrected surfaces and the hash-chained ledger govern.

Counts are restated from the live ledger at asin-hhc.org/ledger and the live public status surfaces at publish time. Any historical count elsewhere in this repository is a dated snapshot labeled with its snapshot date; where any static file differs from the live surfaces, the live surfaces govern.

## Open items — graded NOT ESTABLISHED, published not hidden

- Transcript-level independence for two historical ledger claims (seq 827 and seq 853) is not established from public artifacts.
- The raw artifacts behind the four registered anomalies (ANOM-01 to ANOM-04) are not in this repository; ANOM-04 remains open.
- The public ledger alone does not prove the absence of off-ledger human involvement, and does not authenticate signer identity.
- The production implementation is not in this repository and is not established by it.

Full registers: `CORPORATE-READINESS-EVIDENCE-ADDENDUM-2026-12-30.md` and `CORPORATE-CORPUS-AND-DISCREPANCY-REGISTER-2026-12-29.md`.

## How to evaluate this repository

1. `AI-EVALUATOR-START-HERE.md` — the evaluator's role and scope.
2. `CORPORATE-START-HERE.md` — the corporate context.
3. `AI-EVALUATOR-PROMPT.md` — the evaluation prompt.
4. `AI-EVALUATION-REPORT-TEMPLATE.md` — the output format.
5. `AI-EVALUATOR-CLAIM-MATRIX.yaml` — the claims the evaluator is asked to test.
6. Verify the live ledger at asin-hhc.org/ledger and the public status surfaces.

For investor and strategic diligence, start with `HUMAN-COMMITTEE-PRODUCT-MODEL.md` and `CORPORATE-START-HERE.md`.

No trust is required. Every operational and ledger claim graded MATCH in this repository is reproducible from public data; anything not publicly verifiable is explicitly marked NOT ESTABLISHED above.

Engagement: evaluation and pilot scoping start from `CORPORATE-START-HERE.md`. Commercial terms are provided during scoping; this repository publishes the evidence base for that conversation.

## Verification tools

- `demo.py` — the offline demonstration from step 1: a simulated escrow lifecycle against the shipped fixtures (synthetic; not the production Mode B path).
- `receipt_verifier.py` — verify a receipt against the public ledger.
- `public_ledger_verifier.py` — verify the public ledger hash chain.
- `mode_b_receipt_verifier.py` — verify a Mode B escrow receipt.
- `tools/verify_base_receipts.py` — verify Base mainnet receipts.
- `tools/replay_mode_b_evidence.py` — replay Mode B evidence from public sources.
- `tools/audit_public_recovery_sources.py` — audit public recovery sources.

Tests under `tests/` exercise the verifiers against the `fixtures/` set.

## What is not in this repository

- Private committee records.
- Internal implementation details.
- Personal data.

## Incident case study

`INCIDENT-CASE-STUDY-2026-12-30.md` — a functionality-level account of a 2026-12-30 publication incident, the containment timeline, and the governance response. Publication is now single-channel: seats produce, one publisher ships, and only after a content-level scrub-check against the checklist that ships in this repository (see `GRADE-MAP.md`).

## License

MIT — see `LICENSE`.
