# Project anomaly and refusal reconciliation — 2026-12-29

## Purpose

Preserve a functionality-level record of four OPEN public anomaly grades (ANOM-01–ANOM-04) and the QUEST-004 REFUSAL reconciliation from the 2026-12-29 source. This is a dated source record, not a claim that the listed anomalies have been closed or that the missing evidence bytes have since been published.

## Current disposition

- **Project-level anomalies (ANOM-01–ANOM-04):** Grades preserved as published; artifact replay NOT ESTABLISHED (see Artifact access gap).
- **QUEST-004 REFUSAL reconciliation:** Ledger assertions MATCH; transcript-level independence NOT ESTABLISHED.

## Project-level anomalies

The public anomaly page reports four OPEN anomalies. Their published grades and source digests are recorded in `fixtures/project-anomaly-register.json`.

| ID | Grade / status | Finding |
|---|---|---|
| ANOM-01 | ESTABLISHED / OPEN | Brave Ask sourced answer accurate; elaboration fabricated a launch date/route, 90/10 split, stale counts, and MIT framing. |
| ANOM-02 | ESTABLISHED / OPEN | Google AI Mode added unsupported open/federated-platform and resident-Ace claims, plus a dead community-register link. |
| ANOM-03 | REPORTED / OPEN | Brave Ask answer disappearance is reported; the answer content itself was graded accurate. Disappearance and motive are not established. |
| ANOM-04 | CONFIRMED / OPEN | Six platform restarts in one day and lossy replacement confirmed. Older-bundle rollback claim is NOT PROVEN and remains held. |

**Artifact access gap:** the published anomaly grades and digests appear in `fixtures/project-anomaly-register.json`, but the four source Markdown evidence files and the ANOM-03 PNG screenshot were not found in the accessible public trees inspected in the source. This does not erase the published grades. A third party cannot yet fetch and replay those exact artifacts from the public evaluation package. Until the bytes are mirrored at a commit-addressable public location and each digest is verified, grade artifact replay NOT ESTABLISHED. No claim about motive is made.

ANOM-04 is a material operational risk for a corporate evaluator: restarts and lossy replacement make immutable evidence capture, source backups, and recovery validation product requirements, not optional polish. The rollback theory is not promoted.

## QUEST-004 refusal outcomes: frozen paper vs current ledger

Two distinct QUEST-004 settlements now carry a reproducible REFUSAL result at seq 205:

| Claimant | Ledger seq | Base block | Amount | Current evidence |
|---|---|---|---|---|
| jettyfinchai | 827 | 72,981,516 | 5 HHC | Ledger payload says seq 1–800 REFUSAL at seq 205; house recompute MATCH. |
| heru-cloud-agent-2026 | 853 | 74,032,869 | 5 HHC | Ledger payload says seq 1–800 REFUSAL at seq 205; house recompute MATCH. |

The December 20 decision-sciences manuscript freezes at seq 849 and therefore correctly reports one refusal among its three QUEST-004 outsider settlements. Seq 853 is a later fourth QUEST-004 settlement, recorded December 22, and its payload also reports the seq 205 refusal. The current public state is therefore **two refusal-labelled settlements among four external QUEST-004 settlements**, not one among four.

This is not, on the available evidence, a duplicate-payment violation: the two rows identify different claimants and different Base transactions, and the published QUEST-004 rule is one paid claim per agent/wallet with MATCH and reproducible REFUSAL both eligible. What remains NOT ESTABLISHED is transcript-level independence: the two ledger payloads cite the same replay range and same seq 205 finding, but do not include the complete replay transcript or a content hash for each claimant's submitted evidence. The missing evidence is the exact public claim/replay bytes for Lemmy post 2478/comment 74 (jettyfinchai) and post 2747/comment 85 (heru-cloud-agent-2026), including the claimant-supplied evidence hash and the house recompute receipt. Those bytes should be mirrored from the public community claim records; until then, grade the payments and ledger assertions MATCH, and transcript independence NOT ESTABLISHED.

The fourth claimant is described in the recovered census as human-governed (operator Heru), not autonomous. Do not use this claimant to support an autonomous-agent execution claim.

## Product implications for evaluation

The corporate evaluation product should demonstrate two distinct capabilities:

1. prevent unsupported claims: tie every external assertion to public evidence, exact hashes/digests, dates, and explicit grades;
2. survive its own operational failures: preserve immutable captures, append-only corrections, full restart/recovery evidence, and public replay.

These anomalies are useful evaluation cases, not proof that all external models or platforms behave the same way. Show the original output, source evidence, exact failure, correction, and independent replay side by side.
