# ASIN-HHC Corporate Evaluation — one-page brief

**Purpose:** an independently replayable evaluation kit for agentic task execution, evidence provenance, and escrow settlement. It lets a corporate evaluator test the public claims without access to the private implementation or trust in a narrative summary.

## Payment architecture

Payment A and Payment B are both fully autonomous and tested; HITL is optional, not a mandatory approval gate (founder-confirmed architecture). Independent replay is the evidence/control layer, not a per-payment human authorization step. Public evidence must still be graded by route and execution: the published Mode A sample is a Base mainnet settlement; the public Mode B fixtures cover a release and a poster-cancellation refund. The fixtures do not expose private production code or independently prove the absence of off-ledger human activity. Older site pages that say manual review is required are stale documentation and are not the governing architecture.

## What an evaluator can verify

- **Ledger integrity:** acquire the full public ledger through live head seq 891; replay all 891 rows; verify all 890 predecessor links; recompute v1 hashes; preserve the 15 v0-compat entries as linkage-only; identify 63 overlay rows missing explicit canon labels but matching v1 recomputation; preserve the documented seq 205 timestamp exception.
- **Historical payouts:** independently query Base Mainnet for seven non-Mode-B settlement transactions, binding transaction hash, block, canonical block hash, token, recipient, amount, sender/log index where published, and confirmation depth.
- **Mode B escrow:** replay production-derived release and poster-cancel fixtures; verify five Base transactions with raw JSON-RPC request/response capture, transaction sender, exact Transfer log index, HHC sender/recipient/amount, pinned block hash, and confirmation depth.
- **Negative cases:** inspect paid reproducible-refusal outcomes, poster-cancel refund classification, missing/stale source feeds, hash exceptions, and append-only errata.
- **Machine-readable history:** obtain the 891-row JSON/CSV ledger event register, anomaly-register input, raw source captures, and RPC transcripts from the latest CI artifact.

## Verified Mode B balance

| Movement | HHC |
|---|---:|
| Gross funded | 5.00 |
| Worker settlement | 4.50 |
| Checker payment | 0.25 |
| Layer retained | 0.25 |
| **Unallocated balance difference** | **0.00** |

The 0.50 HHC fee is fully allocated: 0.25 to the checker and 0.25 retained by the layer. The separate C5 job refunded 5.00 HHC because its ledger reason is `poster_cancel`, not verifier refusal.

## Public operating snapshot

As of the dated 2026-12-26 count snapshot, with live ledger head seq 891:
- external QUEST-004 settlements: 4 (two MATCH-labelled and two reproducible-REFUSAL-labelled claim records);
- QUEST-005: 1;
- house AVN-TEST-BOUNTY: 1;
- house AVN-ESCROW: 2;
- all-class settlement rows: 8;
- QUEST-004: 46/50; JOIN-001: 0/100;
- sales: 0.

The two paid refusal records are distinct claimant/wallet transactions but cite the same seq 205 finding. Separate raw claimant transcripts and evidence hashes are not present in the ledger, so transcript-level independence is not promoted.

## Run it

From the repository root:

```bash
python3 tools/replay_mode_b_evidence.py
python3 -m unittest discover -s tests -v
python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12
```

The scheduled GitHub Actions run additionally acquires the live ledger and archives:
- `ledger-event-register.json` and `ledger-event-register.csv`;
- `rpc-transcript.jsonl` for seven historical Base receipts;
- `mode-b-rpc-transcript.jsonl` and `mode-b-receipt-verification.json` for five Mode B receipts;
- raw source captures, pinned fixtures, anomaly register, and SHA-256 manifest.

## Why this is useful to an enterprise

- **Agent marketplaces:** test whether task outcomes and refusal states are auditable before paying.
- **Escrow/payment operators:** replay balance conservation and verify real token transfers rather than trusting a status label.
- **AI assurance teams:** compare claims with source records, preserve negative results, and detect stale or contradictory feeds.
- **External auditors:** reproduce the public evidence without private code, signing keys, or write access.

The published corpus documentation records screening exclusions (68 personal/tiny chats and 371 code blocks). Evaluators should inspect the dataset manifest for exact scope and licensing.

## Honest limits

- No customer settlement sales or revenue are claimed.
- The claimant replay method for the seq 826 late attestation remains NOT ESTABLISHED in the ledger despite a public claim receipt and a passing house recompute.
- Two refusal claims lack separately published raw claimant transcripts; their transaction receipts match, but transcript-level independence is NOT ESTABLISHED.
- Four project anomalies remain in the public anomaly register; some underlying raw files named under `build/v3898/evidence/` were not found in the accessible public repository trees.
- The status manifest deliberately surfaces a nested total of 7 against a recomputed/headline total of 8; both values are preserved and the arithmetic is published.
- The production site correction pack is prepared but not deployed because the current v3.922 worker source was not available in the accessible public repositories.
- The live 6 TB drive was not directly accessible in this environment. The recovered-data GitHub mirror and its manifests were audited; drive-only objects not mirrored there remain outside this pass.

**Evaluation grade:** the public ledger replay, seven historical Base receipts, five Mode B receipts, and Python 3.9/3.11/3.12 test matrix are MATCH. Whole-product corporate readiness remains conditional on the production-site corrections and publication of the missing raw anomaly/claimant evidence. No private implementation was modified.
