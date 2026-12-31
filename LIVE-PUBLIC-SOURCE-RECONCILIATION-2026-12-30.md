# Live public-source reconciliation — 2026-12-30

## Purpose

Preserve a primary-source endpoint comparison from the 14:40 UTC capture window for independent evaluators. This is a dated observation, not a claim that the endpoints will remain unchanged.

## Capture window and live counters

**Capture window:** 2026-12-30 14:40 UTC

**Live counters at 2026-12-30 18:07 CST (for comparison):** sales 0, settled 4, ledger seq 853, QUEST-004 46/50, JOIN-001 0/100.

**Reconciliation note on seq 891 vs. seq 853:** The 14:40 UTC capture below reports a live-state ledger head of 891 and an entry_count of 891. The 2026-12-30 18:07 CST live counter states ledger seq 853. Treat 891 as the dated capture-window value and 853 as the later live counter; do not report 891 as the current live head at publish time without re-fetching the live endpoints.

## Results

| Source | Observed value (14:40 UTC capture) | Grade | Interpretation |
|---|---|---|---|
| /live-state.json | generated 2026-12-30T14:40:03.620Z; live ledger head 891; 8 reconciled settlement rows; counts as of 2026-12-26 | **MATCH as live-state capture** | This is the live-head source in the inspected window. Counts are explicitly as of 2026-12-26. |
| /ledger/head | generated 2026-12-30T14:40:04.479Z; served head_seq=853; entry_count=891; embedded note points to live seq 891 | **MATCH as snapshot; STALE as live head** | Do not report 853 as the current live head. The live state says 891 in this capture window. |
| /ops.json | generated 2026-12-29T22:44:04Z; its ledger section reports seq 853 / 891 entries; count date 2026-12-26 | **STALE as current feed** | It is a timestamped operating snapshot. Its own timestamp is older than this capture. |
| /status.json | redirect-style stub; counts string says sales 0, settled 2, seq 824, QUEST-004 46/50, JOIN-001 0/100 | **WRONG / mixed-date current manifest** | The stub does not provide a coherent current count manifest and conflicts with the live-state representation. |
| /status | page still says "Manual review required; no unattended automatic release claimed" and calls the poster-cancel job "Refusal-refunded"; extracted board values are blank in the retrieved text | **WRONG / STALE current copy** | The manual-review wording conflicts with the governing Payment A/B architecture statement. The refund label conflicts with the fixture's poster_cancel reason. |
| /checkpoint/status | inspected fetch redirected to a checkpoint rendering whose heartbeat timestamp was 2026-12-28 | **STALE as current heartbeat evidence** | Do not treat that rendered copy as a current liveness proof. Re-fetch the JSON endpoint directly and inspect generated_at / last_received_at. |

## Live-state arithmetic and classification

The live-state capture reports:

- live ledger head: **891** (dated 14:40 UTC capture);
- reconciled settlement rows: **8**;
- external QUEST-004: **4**;
- external QUEST-005: **1**;
- house AVN test-bounty: **1**;
- house AVN-ESCROW: **2**;
- sales: **0**;
- counts as of: **2026-12-26**.

The four rows beyond the QUEST-004-only settled=4 counter are not hidden or dropped: they are included in reconciled_settled_total=8. The eight rows are not eight customers, eight external settlements, or sales.

## Payment architecture correction

The governing Payment A/B clarification states that Payment A and Payment B are both fully autonomous and tested, with human-in-the-loop review optional rather than mandatory. Independent replay is an evidence/control layer, not a per-payment human authorization gate. Autonomous settlement under granted authority governs; human involvement is never a required review gate.

The current /status copy still states that manual review is required for Mode B and that unattended automatic release is not claimed. That public wording is stale/contradictory against the governing clarification and must not be presented as the architecture. The public fixture proves its own recorded event sequence; it does not prove the absence of off-ledger human activity or independently prove every internal test asserted by the founder.

## Primary source pointers

- Live state: https://asin-hhc.org/live-state.json
- Ledger head: https://asin-hhc.org/ledger/head
- Operations feed: https://asin-hhc.org/ops.json
- Status JSON: https://asin-hhc.org/status.json
- Rendered status: https://asin-hhc.org/status
- Checkpoint: https://asin-hhc.org/checkpoint/status
- Governing Payment A/B clarification: [PAYMENT-A-B-AUTONOMY-CLARIFICATION-2026-12-30.md](PAYMENT-A-B-AUTONOMY-CLARIFICATION-2026-12-30.md)

## Required correction evidence

To close the public-source defects, the following evaluation criteria must be met on re-fetch:

1. the deployed /status.json response returns one coherent, explicitly dated manifest or a redirect without misleading count fields;
2. the rendered /status payment wording reflects autonomous Payment A/B with optional HITL;
3. the Dec 25 refund is labeled poster_cancel, not verifier refusal;
4. the status board's rendered numeric values are restored or verified;
5. before/after response bodies, headers, timestamps, and SHA-256 hashes are preserved for the corrected endpoints.

After deployment, an independent evaluator should fetch each endpoint again and compare it to /live-state.json. This report records the discrepancy; it does not claim the production site has been repaired.
