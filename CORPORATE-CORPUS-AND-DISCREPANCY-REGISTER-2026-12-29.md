# Public corpus reconciliation and discrepancy register — 2026-12-29 (dated snapshot)

Snapshot date: 2026-12-29.
Subsequent canonical live-counter snapshot (2026-12-30 18:07 CST): sales 0, settled 4, ledger seq 853, QUEST-004 46/50, JOIN-001 0/100.
Purpose: reconcile the public evaluation kit against public production endpoints and disclosed historical records as of the 2026-12-29 snapshot date. This dated artifact does not replace live endpoint verification or private implementation diligence.

## Scope and boundaries

This public evaluation kit includes only the public artifacts required to verify ledger integrity, public endpoint consistency, and Base mainnet settlement receipts. It excludes private archives, private repository paths, credentials, personal data, customer data, proprietary implementation mechanisms, and internal risk controls. Non-public archives not mirrored on public endpoints remain outside direct third-party verification.

## Dated public-source reconciliation (2026-12-29 capture)

In the 2026-12-29 capture window, /live-state.json served the seq 891 live-state view while /status.json and /ledger/head diverged across snapshot bases. Because the subsequent 2026-12-30 18:07 CST live-counter snapshot records ledger seq 853, evaluators must query live endpoints directly rather than treating 2026-12-29 snapshot heads as permanent live state.

| Source / claim | Grade (2026-12-29 capture) | Finding |
|---|---|---|
| /live-state.json | MATCH (as 2026-12-29 capture) | Generated 2026-12-29T06:27:04.181Z; reported ledger head seq 891, 891 entries, snapshot base seq 849, and overlay seq 829–891. |
| /ledger/head | MATCH AS SNAPSHOT; DIVERGED AT 2026-12-29 CAPTURE | Served snapshot head seq 853 (exported 2026-12-20) while pointing to seq 891 in /live-state.json at the 2026-12-29 capture. Verify live head at evaluation time. |
| /ops.json | STALE (at 2026-12-29 capture) | Generated 2026-12-28T10:44:04Z; counts dated 2026-12-26; ledger source remained snapshot seq 853. |
| /status.json | MATCH AS DATED MANIFEST; WRONG NESTED RECONCILIATION FIELD; DISTINCT HASH-VALID SNAPSHOT BASES | Schema asin-hhc-status-manifest/1 carried top-level counts matching the dated source and top-level ledger head 853. Its nested live_state.settlements.reconciled_settled_total=7 is a disclosed wrong field: it lists 8 rows (ledger_entries_total=8, 4 external QUEST-004 rows plus 4 additional ledger rows = 8). Its embedded base seq 828, live-state base seq 849, and served snapshot head seq 853 are distinct hash-valid pointers, not a chain break. |
| /status Mode B refund label | WRONG | Labels job_20261225_f510d6 as "Refusal-refunded"; the underlying seq 889–890 public fixture records poster_cancel. |
| /ledger-errata | MATCH | Erratum 001 documents the seq 205 snapshot timestamp mutation; Erratum 002 documents the missing original QUEST-004 settlement #1 entry and its late attestation at seq 826. |
| Legacy public verifier assumptions | STALE / INCOMPATIBLE | Legacy scripts assuming /ledger/head.head_seq (853) matches /live-state.json entry count (891) or expecting /status.json.honest_counts fail when feeds diverge. Evaluators must compare endpoints explicitly rather than relying on legacy assumptions. |
| 2026-12-15 historical counts snapshot | STALE HISTORICAL SNAPSHOT | Earlier 2026-12-15 counts (sales 0, settled 1, seq 806, QUEST-004 49/50) are historical snapshots, not current state. |
| 2026-12-20 manuscript dataset (seq 849) | MATCH AS FROZEN STUDY SNAPSHOT; STALE AS LIVE STATE | Freezes the observation window at seq 849 and six settled events. Its historical window remains valid; its counts are not live counters. |

## Settlement taxonomy — do not collapse the counts

In the 2026-12-29 reconciliation, the public ledger lists eight reconciled settlement rows across four classes:

- Four external QUEST-004 rows: seq 807, 826, 827, 853 (5 HHC each; 20 HHC total).
- One external QUEST-005 row: seq 828 (1 HHC).
- One house AVN-TEST-BOUNTY row: seq 835 (5 HHC).
- Two house AVN-ESCROW rows: seq 844 and 879 (4.5 HHC each).

Therefore:

- settled = 4 counts the external QUEST-004 class only (matching the 2026-12-30 18:07 CST live counter settled 4).
- reconciled_settled_total = 8 counts all four classes combined.
- The all-class total of eight rows is not eight external customers, eight commercial sales, or commercial traction.
- sales remain 0 (zero commercial sales or paid pilots established in the public count sources).

## Ledger integrity exception

The served public snapshot has one documented v1 content-hash exception at seq 205. Erratum 001 identifies the cause: a worker version-string replacement altered the embedded snapshot timestamp in the served snapshot while the original ledger entry remained unchanged. The original published hash still links cleanly from seq 204 into seq 206, and the erratum production timestamp (1792783533.7831411) recomputes to the stored hash. The public verifier reports this as MATCH_WITH_DOCUMENTED_SNAPSHOT_EXCEPTION; it neither rewrites the entry nor hides the mismatch. Under the published specification, the first 15 v0-compat entries are linkage-only, and the remaining 876 entries through seq 891 recompute under v1 hash rules (890/890 previous-hash links match).

## Verification framing and product boundaries

Evaluation should lead with blockchain verification and compensation — testing whether an evaluator can independently recompute proof before compensation releases — rather than token claims, generic AI claims, or commercial-traction assertions. Within that scope, the public kit provides:

- deterministic replay of production-derived Mode B ledger fixtures;
- independent Base Mainnet receipt verification;
- historical settlement receipt coverage;
- explicit feed-drift and ledger-exception disclosure;
- tamper/negative controls alongside a clearly labeled synthetic escrow lifecycle reference.

Key operational boundaries:

- Public evidence vs. private source: production-derived public fixtures and ledger records do not expose private implementation source.
- Autonomous settlement framing: autonomous settlement under granted authority governs both Mode A (x402) and Mode B (escrow); human involvement is never a required review gate. Independent replay functions as an evidence and verification control, not a human approval gate. While the ledger contains no human-approval gate event, a public ledger alone cannot cryptographically prove the absence of off-ledger activity.
- Refund classification: the December 25 Mode B refund event (seq 889–890) is poster_cancel, not verifier refusal.
- Synthetic reference separation: the synthetic escrow lifecycle reference model does not move live funds and does not describe production settlement paths.
- Traction boundary: zero commercial sales (sales: 0) and zero paid corporate pilots are established by the public count sources.

## Public ledger and Base Mainnet verification summary (2026-12-29 dated observation)

In the 2026-12-29 public verification runs:

- Ledger replay: 891/891 entries acquired through seq 891 (890/890 prev-hash links match; 15 v0-compat linkage-only entries; v1 content-hash checks pass with the single documented seq 205 timestamp exception).
- Seven historical Base Mainnet settlement receipts: 7/7 MATCH against their pinned ledger rows (seq 807, 826, 827, 828, 835, 844, 853), exact HHC contract, Transfer logs, recipient, and amount. (seq 826 is a late settlement reconciliation attestation, not a second distinct historical settlement; seq 835 and seq 844 are house harness/escrow settlements, not external customer traction.)
- Five Mode B Base Mainnet receipts: 5/5 MATCH across the two funding transfers, worker settlement, checker payout, and poster_cancel refund.
- Client-rendered Status page distinction: the /status board loads transaction rows client-side from /live-state.json, so absence of rows in initial static HTML is not a missing-settlement defect; the actual page discrepancy is the "Refusal-refunded" label conflicting with poster_cancel and legacy manual-review wording conflicting with autonomous settlement.

## Remaining independent-evidence limits

- Mechanical replay vs. off-ledger provenance: the ledger replay and settlement taxonomy establish deterministic hash linkage and on-chain transfer matching; they do not prove off-chain work quality, claimant identity, signer identity, or absence of off-ledger activity.
- Project anomaly artifacts: the four project anomaly grades and digests are recorded in fixtures/project-anomaly-register.json, but the underlying raw source artifacts are not mirrored at a commit-addressable public location in this repository.
- Claimant transcript independence: raw claim/replay bytes and claimant-supplied evidence digests for jettyfinchai (Lemmy post 2478/comment 74) and heru-cloud-agent-2026 (Lemmy post 2747/comment 85) are not embedded in the ledger. Ledger rows and Base receipts match; transcript-level independence remains NOT ESTABLISHED.
- Non-public sources and live production state: records not mirrored on accessible public endpoints remain outside third-party verification, and no production website or worker deployment is claimed by this static repository. See CORPORATE-READINESS-AUDIT-2026-12-29.md and CORPORATE-READINESS-EVIDENCE-ADDENDUM-2026-12-30.md for the dated readiness baseline and remaining verification gates.
