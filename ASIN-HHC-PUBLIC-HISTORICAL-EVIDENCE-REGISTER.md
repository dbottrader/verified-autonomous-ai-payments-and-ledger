# ASIN-HHC public historical evidence register

Purpose: give corporate investors and independent auditors one navigable index into the published ASIN-HHC record. This register points to the original public records; it does not replace them, flatten their chronology, or silently promote a self-reported result into independent verification.

**Primary evidence root:** https://asin-hhc.org

**Reading rule:** distinguish (1) public project/operator records, (2) independently reproduced results, (3) on-chain facts independently checked against Base, (4) house/test activity, (5) failures and corrections, and (6) open or unverified claims. A historical page is a dated snapshot unless it explicitly reads live data. Always compare it with the live status and ledger before stating current counts.

## 1. Canonical public record and live state

- [Live status and settlement reconciliation](https://asin-hhc.org/status) — settlement rows, classes, transaction hashes, ledger snapshot/head, reconciliation, anomalies, quest counts, sales/revenue and explicit accounting limits.
- [Machine-readable status](https://asin-hhc.org/status.json) — current machine-readable state.
- [Ops feed](https://asin-hhc.org/ops) and [ops JSON](https://asin-hhc.org/ops.json) — generated operational feed, timestamps, source freshness, work queue and service state. Do not treat an old feed timestamp as current.
- [Ledger head](https://asin-hhc.org/ledger/head) and [public ledger](https://asin-hhc.org/ledger) — primary append-only event record.
- [Live state](https://asin-hhc.org/live-state.json) — machine-readable state.
- [Full evidence atlas](https://asin-hhc.org/evidence) — consolidated historical evidence, claimant receipts, public commits and ledger recomputation entry point.
- [Everything / complete public index](https://asin-hhc.org/everything) — broad published project index.
- [Master evidence register v3](https://asin-hhc.org/master-register) — corrected evidence register, scope and claim grading.
- [Consolidated master package 00–15](https://asin-hhc.org/master-package) — graded artifacts, contribution records, incident register, corrections and hash manifests.

## 2. Published successes, external replays and receipts

- [Proof of work — historical replays, pilots and open list](https://asin-hhc.org/proof-of-work) — explicitly separates completed replays, interop tests, open items, house activity, and claims that are not established.
- [Evidence atlas](https://asin-hhc.org/evidence) — claimant receipts and transaction references. The page records, among other items:
  - QUEST-004 claimant #1: 5 HHC, Base transaction `0xb366ea011651c4093f605edbfb8e1feb36866a7ac5705d50b7972d4fb14fac3e`, block 69335835.
  - QUEST-004 claimant #2: 5 HHC, Base transaction `0xfb45800f9b25e059adce0a5b499a4b60cd375946b26c2444ee7832dda5dedbdb`, block 71503747.
- [Live status settlement rows](https://asin-hhc.org/status) — the current published settlement table includes later QUEST-004/005 and AVN records with exact sequence, class, amount, recipient and transaction hash. Read the row's class before calling it an external claimant payout; house/test records are not outsider settlements.
- [Autonomous loop live record](https://asin-hhc.org/autonomous-loop-live) — December 21 end-to-end acceptance run, 11/11 stages, with explicit house-harness boundary and Base transaction/ledger anchors.
- [Seeded exercise and preservation rules](https://asin-hhc.org/seeded-exercise) — exercise protocol; submitted failed/refused attempts are preserved, and operator-submitted, externally submitted and independently replayed tallies remain distinct.
- [One-command verification demo](https://asin-hhc.org/verify-demo) and [verifier source](https://asin-hhc.org/verify.py) — public ledger replay instructions and recorded historical run results.

## 3. Failures, refusals, incidents and additive corrections

Failures are part of the evidence record. Do not omit them from the corporate assessment or rewrite them as successes.

- [Corrections / Ace correction record](https://asin-hhc.org/corrections) — self-audit, identified operating failures, mechanical guards, test receipts, and still-open behavior repairs.
- [Master package incident register](https://asin-hhc.org/master-package) — incident records with observed effects and stated motive grades; observed behavior and causal/motive claims remain separate.
- [Ledger errata 001 and 002](https://asin-hhc.org/ledger-errata) — additive correction notices for the published ledger snapshot. Historical entries are not deleted, edited or backdated; errata and notices are appended.
- [Technical audit](https://asin-hhc.org/technical-audit) — independently recomputed audit findings, inconsistencies found and fixed, and explicit limitations.
- [VERIFY_INTEROP signing input](https://asin-hhc.org/signing-input) — published original and corrected packet distinction, exact signing bytes and the discovered framing defect.
- [Ingestion pipeline](https://asin-hhc.org/ingest-pipeline) — count-hallucination failure case, fail-closed gate, raw/derived provenance and test evidence.
- [Lab evidence bundles](https://asin-hhc.org/lab/) — runnable artifacts, hashes, commands, verified/not-verified boundaries, and intentionally excluded private or sensitive materials.

## 4. Technical, interoperability and provenance records

- [Technical audit](https://asin-hhc.org/technical-audit) — CP8 math, ACE spec, Holbrook, AEAD, bridge and build-runner results, with scope labels.
- [System / HarmonyOS public technical record](https://asin-hhc.org/system) — published system state, ANU28/ASNB/3 vectors and explicit not-checked fields.
- [Master package](https://asin-hhc.org/master-package) — artifacts, architecture, verification, incidents, corrections, contribution records and SHA256SUMS.
- [Ingestion pipeline](https://asin-hhc.org/ingest-pipeline) — public code pointer and reproducible test claims.
- [Lab](https://asin-hhc.org/lab/) — downloadable runnable bundles and hash verification commands.
- [WIMSE record](https://asin-hhc.org/wimse) — standards discussion participation and candidate status; do not describe discussion confirmation as adoption.
- [Base anchor manifest](https://asin-hhc.org/anchor) — separates already-confirmed chain anchors from items merely ready to anchor or not sent.
- [Token facts](https://asin-hhc.org/token) — HHC contract, chain, decimals and utility-credit description; not a price, market, or revenue claim.

## 5. Chain verification: preserve the receipt-level binding

For every settlement included in a corporate claim, preserve and expose the complete record tuple:

`program/class, ledger sequence, job/claim ID, recipient, exact HHC amount, transaction hash, block number, token contract, Transfer log index, receipt status, canonical block hash, confirmation depth, and public source URL`.

Use the [published status settlement rows](https://asin-hhc.org/status), [evidence atlas](https://asin-hhc.org/evidence), [anchor record](https://asin-hhc.org/anchor), and the relevant transaction on Base. The corporate verifier should reproduce receipt status, canonical inclusion, token contract, exact Transfer log, recipient and amount. Do not infer a missing log index or recipient from a transaction hash alone; retrieve the actual receipt and record the result.

Known contract facts published by the project: Base Mainnet (chain ID 8453), HHC contract `0xA858098fC91AF7bFdd9549973f2209DAD4BFCCcC`, 18 decimals. See [token facts](https://asin-hhc.org/token).

## 6. Snapshot chronology and reconciliation

The public record spans multiple dated snapshots. Do not combine numbers from different dates into one apparent current state. For each historical entry, record:
- source page and exact source URL;
- source publication/as-of date;
- ledger sequence and snapshot hash, where published;
- raw fixture/record SHA-256, where available;
- grade and verification method;
- chain receipt and block, where applicable;
- later erratum/correction references;
- current status as of the latest live fetch.

The [status page](https://asin-hhc.org/status) itself explains the relationship between snapshot head, live head, settlement classes and reconciled totals. The [ops feed](https://asin-hhc.org/ops) includes generated-at and fetched-at timestamps; its age is part of the evidence. Preserve disagreements between historical snapshots and current feeds as dated differences until the underlying records reconcile them.

## 7. What this register does not claim

This index does not itself independently verify every linked historical result. It does not establish customer revenue, paid corporate pilots, universal third-party adoption, signer identity, ledger publisher identity, private implementation correctness, or absence of off-ledger human involvement. Those require their own evidence and must retain the grade the primary record supports.

No historical success, failure, refusal, incident, fixture or correction is deleted or overwritten by this index. It is additive and points back to the source record.
