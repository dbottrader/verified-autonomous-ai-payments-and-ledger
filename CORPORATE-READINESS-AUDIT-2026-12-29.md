# Corporate readiness audit — 2026-12-29 (dated snapshot)

Snapshot date: 2026-12-29.
Subsequent canonical live-counter snapshot (2026-12-30 18:07 CST): sales 0, settled 4, ledger seq 853, QUEST-004 46/50, JOIN-001 0/100.
Scope: public corporate evaluation repository compared with public ASIN-HHC endpoints and Base mainnet data as of the 2026-12-29 audit date.
Disposition: ADDITIVE DATED AUDIT RECORD. Private implementation repositories and internal controls are outside scope and untouched. See CORPORATE-READINESS-EVIDENCE-ADDENDUM-2026-12-30.md for the 2026-12-30 readiness update.

## Executive grade (2026-12-29 baseline and final 2026-12-29 update)

**PACKAGE: NOT ESTABLISHED as whole-project corporate-ready.** Within its disclosed public evaluation scope, the kit's deterministic fixture replay and Base mainnet receipt checks passed in the 2026-12-29 dated observation; whole-project readiness remains bounded by the open gates below.

| Assertion | Grade (2026-12-29 final update) | Primary evidence / reason |
|---|---|---|
| Public Mode B release event fixture recomputes | MATCH | Release fixture SHA-256 bc5b83f7d06a3e80292f49eee45e3b1fb7c898872a78c78a077fcfd8576203b3; seq 875–880. |
| Public Mode B poster-cancel refund fixture recomputes | MATCH | Refund fixture SHA-256 2050d66b4010275acc4d67a964f466c39c85d1db0a617f4fb3451cffc47c98e2; seq 887–890. |
| The refund is a verifier refusal | WRONG | seq 889–890 and the published fixture explicitly record poster_cancel, not verifier refusal. |
| Five Mode B Base transaction checks passed | MATCH (time-bound 2026-12-29 observation) | Five-check Base RPC verifier passed at chain ID 8453, 12 confirmations, HHC 18 decimals. |
| Seven historical Base settlement receipts match pinned ledger rows | MATCH (time-bound 2026-12-29 observation; upgraded from initial baseline) | Initially NOT ESTABLISHED prior to full RPC run; subsequently verified 7/7 MATCH in the final 2026-12-29 live-acquisition observation. |
| Full public historical failures, refusals, anomalies, and correction entries are reconciled row-by-row | NOT ESTABLISHED | The register indexes public findings but does not establish transcript-level independence for all historical claims. |
| Current live status feeds agree | WRONG / STALE (at 2026-12-29 capture) | At the 2026-12-29 capture, /live-state.json reported seq 891 while /ledger/head and /ops.json served seq 853, /status.json returned stale count text referencing seq 824 and a nested reconciled_settled_total=7 mismatch, and /status carried wrong refund/manual-review copy. |
| Mode B's recorded sequence proves no off-ledger human involvement | NOT ESTABLISHED | Autonomous settlement under granted authority governs; independent replay verifies on-ledger events but cannot prove the absence of off-ledger activity. |
| Corporate package is complete to external evaluator/auditor verification standard | NOT ESTABLISHED | Historical transcript reconciliation, live status-surface alignment, signer authentication, and private implementation diligence remain open. |

## Mode B: actual published event records

The two repository JSON fixtures are published extracts of production ledger records, not the synthetic in-memory escrow reference model. In standalone fixture mode, the CLI reads pinned JSON files; evaluators can also verify live Base transactions directly via public RPC.

### Release — MATCH

- Job: job_20261225_118dc5
- Ledger events: seq 875–880
- Fixture SHA-256: bc5b83f7d06a3e80292f49eee45e3b1fb7c898872a78c78a077fcfd8576203b3
- Order: created -> funded -> checked -> policy evaluated -> settlement -> checker paid
- Arithmetic: 5.00 HHC gross = 4.50 worker + 0.50 retained fee; 0.50 fee = 0.25 checker + 0.25 layer
- Worker settlement tx: 0x35a8a54b8718fbb8c59ecf0e91ca7782ffe740c3f376e9bdec0f2637bbf03a1e
- Checker payment tx: 0x214929f7d1c9d3d72fbb6491c51b7bb2b26444923c50b329e063f6307df96f8c

### Refund — MATCH, classified narrowly

- Job: job_20261225_f510d6
- Ledger events: seq 887–890
- Fixture SHA-256: 2050d66b4010275acc4d67a964f466c39c85d1db0a617f4fb3451cffc47c98e2
- Reason at seq 889–890: poster_cancel
- Refund: 5 HHC to the recorded funding address
- Refund tx: 0x555644a52d51e0dbd2cbc15b4a91c779150c7cad32a826c1ad8fdd82771f81a9
- This demonstrates a poster-cancellation refund, not a verifier-refusal refund. The public Status page phrase "Refusal-refunded" conflicts with the underlying poster_cancel event reason.

## Verification checks and negative controls

Evaluators running the test suite and verification scripts on this clean-history repository test:

- unit tests and Python syntax checks;
- production Mode B fixture replay (seq 875–880 and seq 887–890);
- five Base mainnet RPC checks at chain ID 8453, HHC 18 decimals, 12-confirmation minimum (binding funding transfers by exact Transfer log index and sender, and settlement/checker/refund transfers by token, recipient, amount, receipt, block, and confirmations);
- the separately labeled synthetic escrow reference demo;
- negative controls using synthetic mutations and mocked RPC responses: event-order mutation, refund-reason mutation, malformed/missing receipt, wrong recipient, noncanonical block hash, wrong funding Transfer log index, amount precision, and amount mismatch cases. (Negative controls demonstrate deterministic verifier refusal behavior, not a live malicious-chain test.)

## Dated ASIN-HHC state reconciliation (2026-12-29 capture)

Primary endpoints observed on 2026-12-29 (note: the subsequent 2026-12-30 18:07 CST live-counter snapshot records sales 0, settled 4, ledger seq 853, QUEST-004 46/50, JOIN-001 0/100; re-fetch live endpoints at evaluation time):

/live-state.json generated 2026-12-29T04:58:06.204Z:

- live ledger head seq 891, hash 5be3497fc1a349832de46063095b0381e1fcd0ed8eb6bbd47c6bd18f0259407c, 891 entries;
- served snapshot base seq 849 and overlay seq 829–891;
- 8 settlement records: QUEST-004 x4, QUEST-005 x1, AVN-TEST-BOUNTY x1, AVN-ESCROW x2;
- external QUEST-004 settled counter 4; all-class reconciled total 8;
- sales: 0 (zero commercial sales or paid pilots established); QUEST-004 paid 20 HHC, remaining 230 HHC (46/50).

/ledger/head generated 2026-12-29T03:29:31.713Z:

- served snapshot head seq 853, hash 20267d600207b7881fdde98eaf0c492c46f021ac96bec66354e503376d674bbe;
- pointed to /live-state.json for seq 891 in the 2026-12-29 capture.

/ops.json generated 2026-12-28T10:44:04Z:

- reported snapshot head 853 and entry count 891; timestamp was stale relative to the 2026-12-29 /live-state.json capture.

/status.json:

- schema asin-hhc-status-manifest/1 carried matching top-level fields (honest_counts, ledger head 853), while its nested live_state.settlements.reconciled_settled_total=7 was wrong against the 8 listed rows, and redirect responses returned a stale sales 0 settled 2 seq 824 QUEST-004 46/50 JOIN-001 0/100 counts string (worker 3.922).

Rendered /status page:

- loads its board client-side from /live-state.json (absence of static HTML transaction rows is not a missing-settlement defect), but mislabeled the December 25 Mode B refund as "Refusal-refunded" instead of poster_cancel and retained legacy manual-review wording.

/ledger-errata:

- documents seq 205 published-snapshot timestamp mutation (seq 204 -> 205 -> 206 linkage intact; production source timestamp recomputes under pinned v1 canon) and append-only attestation notices at seq 825–826.

## Eight-settlement Base receipt inventory (baseline vs. final 2026-12-29 update)

| Seq | Program / class | Block | Amount | Tx hash | Initial baseline (2026-12-29) | Final 2026-12-29 update (time-bound observation) |
|---:|---|---:|---|---|---|---|
| 807 | QUEST-004 external | 71503747 | 5 HHC | 0xfb45800f9b25e059adce0a5b499a4b60cd375946b26c2444ee7832dda5dedbdb | NOT ESTABLISHED | MATCH (Base RPC receipt & Transfer log verified) |
| 826 | QUEST-004 settlement reconciliation | 69335835 | 5 HHC | 0xb366ea011651c4093f605edbfb8e1feb36866a7ac5705d50b7972d4fb14fac3e | NOT ESTABLISHED | MATCH (late attestation; not a second external payout) |
| 827 | QUEST-004 external | 72981516 | 5 HHC | 0xc3cdd00d3b59e993ae10ebef99afded5c10cd118a0e6ea88b7c4f1bafcc2b75e | NOT ESTABLISHED | MATCH (Base RPC receipt & Transfer log verified) |
| 828 | QUEST-005 external | 72982124 | 1 HHC | 0x0f11b8eea65443302533368628451ef6377635ff0e5302a9b95e11bb7026a384 | NOT ESTABLISHED | MATCH (Base RPC receipt & Transfer log verified) |
| 835 | AVN-TEST-BOUNTY house harness | 73215920 | 5 HHC | 0xc2a0b80268c85db06c0f02823f2def1fab0f2f65a686cc924f03358a6c766a44 | NOT ESTABLISHED | MATCH (house harness tx; not customer traction) |
| 844 | AVN-ESCROW house | 73270614 | 4.5 HHC | 0x3c7a834d2f0eee579485b3362a035d0684e8cec94aac3acf8b83947f482a050e | NOT ESTABLISHED | MATCH (house escrow tx; not customer traction) |
| 853 | QUEST-004 external | 74032869 | 5 HHC | 0x9216592b970d49f89dd36d648c1ab542675384ea959d77d09745c3bd4450a338 | NOT ESTABLISHED | MATCH (Base RPC receipt & Transfer log verified) |
| 879 | AVN-ESCROW house | 74899806 | 4.5 HHC | 0x35a8a54b8718fbb8c59ecf0e91ca7782ffe740c3f376e9bdec0f2637bbf03a1e | MATCH | MATCH (Mode B five-check verifier) |

In the final 2026-12-29 live-acquisition observation, all 891 ledger entries were acquired and replayed (retaining seq 205 as the documented snapshot timestamp exception), 7/7 historical Base receipts returned MATCH, and 5/5 Mode B Base receipts returned MATCH. That result is time-bound to the 2026-12-29 observation and is not a perpetual finality claim; evaluators can re-run the public Base RPC and ledger verification scripts directly against live endpoints.

## Governing boundaries

Autonomous settlement framing: Autonomous settlement under granted authority governs both Mode A (x402) and Mode B (escrow); human involvement is never a required review gate. Independent replay functions as an evidence and verification control, not a human approval gate. See PAYMENT-A-B-AUTONOMY-CLARIFICATION-2026-12-30.md.

Public evaluation scope: This public repository contains public verification tools, fixtures, tests, and audit documentation only. Private implementation repositories and internal mechanisms are outside scope and untouched.

Deployment boundary: No production website or worker deployment is performed or claimed by this static evaluation repository.

Historical record integrity: Dated 2026-12-29 evidence records remain labeled as dated snapshots rather than rewritten to erase prior states.

## Remaining gates — bounded, not a blanket failure

1. Non-public archive boundary: Non-public source archives and offline storage not mirrored on accessible public endpoints remain outside direct third-party byte verification and are not claimed as audited by this public evaluation kit.
2. Claim transcript independence: The two refusal-labeled QUEST-004 settlements (seq 827 and seq 853) have matching Base settlement receipts, while independent transcript-level verification remains NOT ESTABLISHED because separate claimant-evidence transcript digests are not published on-ledger.
3. Public status-surface alignment: Public /status refund wording ("Refusal-refunded" vs. poster_cancel), legacy manual-review wording, /status.json nested reconciled_settled_total mismatch, and feed-timestamp divergence remain open until corrected and verified on live endpoints.
4. Identity, off-ledger activity, and production diligence: Receipt verification does not authenticate signer identity or prove the absence of off-ledger activity, and public evaluation code does not substitute for separately authorized read-only diligence on private production systems.
5. Commercial-traction boundary: sales remain 0 (zero commercial sales or paid pilots established in the public count sources).

Audit summary: This public evaluation kit is reproducible and externally evaluable for its published evidence scope, grounded in blockchain verification and compensation. It does not claim whole-project corporate readiness, production security certification, audit coverage of non-public archives, or commercial traction.
