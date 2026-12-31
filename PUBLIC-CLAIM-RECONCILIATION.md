# Public claim reconciliation — Mode B autonomy and settlement review

Audit date: 2026-12-28  
Scope: public evaluation kit compared with the currently published ASIN-HHC product and operating pages.

## Governing public standard

The public-facing settlement standard is not described consistently across the site:

- The current Get HHC page says eligible Mode B jobs release only after independent replay **with manual review**, and says unattended automatic release is not claimed.
- The current Status page describes Mode B as live and fail-closed, says manual review is required, and says no unattended automatic release is claimed.
- The How It Works page describes payment under a standing rule on verified completion with no per-claim human approval step; uncertainty routes to a committee verdict.
- The broader public explanation also describes manual review after independent replay as the settlement discipline.

These are material wording differences, not interchangeable descriptions. CORRECTION (2026-12-29, founder precision ruling): the governing operating standard is automated execution under the founder's granted authority — independent replay is evidence and control, not authorization; human-in-the-loop review is optional and is not a settlement gate. The 'independent replay followed by manual review' formulation is RETIRED as a description of the general standard. For corporate evaluation, use the corrected standard stated here. The public site owner is reconciling the product pages to it; pages still carrying the retired wording are defects in correction, not statements of the standard. The discrepancy descriptions in this section are preserved as written — they document what the pages said when recorded.

## Specific December 25 Mode B release

The public ledger fixture records this event chain for `job_20261225_118dc5`:

1. Funding — seq 876.
2. Independent check — seq 877.
3. Automated policy evaluation — seq 878.
4. Settlement — seq 879.
5. Checker payment — seq 880.

The sequence contains no human-approval event. The project operator identifies this specific execution as fully autonomous and without HITL. The public ledger is append-only event evidence; by itself, absence of a human event does not prove absence of off-ledger human involvement. Evaluators should treat the autonomy claim as an operator assertion supported by the recorded automated sequence, not as a cryptographic proof of all off-ledger activity.

## Refund fixture correction

The refund for `job_20261225_f510d6` records `poster_cancel` at seq 889–890. It is a poster-cancellation refund, not a verifier-refusal refund. Do not label it as a refusal/refusal-refund example. The public Status page currently uses the phrase “Refusal-refunded” for this job; that wording conflicts with the underlying fixture reason and should be corrected at the source.

## Claims this kit does not make

- It does not claim customer revenue or commercial traction.
- It does not claim the public fixtures alone authenticate ledger authorship or signer identity.
- It does not claim the synthetic escrow reference is production Mode B.
- It does not claim a passing local test proves current production ingress, security, or deployment readiness.
- It does not publish private committee scoring, routing, risk controls, signer/runtime wiring, credentials, or deployment controls.

## Required committee review

Ask the committee to independently check:
- the exact public ledger entries and their hash/linkage recomputation;
- the Base transactions and HHC Transfer logs using the RPC verifier;
- the operator's no-HITL statement against any separately available execution receipts;
- the website's conflicting manual-review / unattended-release wording;
- the `poster_cancel` refund classification;
- the public/private source boundary and the license scope.

No discrepancy is silently normalized. Preserve the underlying records and publish any correction as a dated addendum.
