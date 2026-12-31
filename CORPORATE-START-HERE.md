# Corporate Start Here

**ASIN-HHC LLC · Corporate engineering, research, and evaluation**
**Founder / project authority:** Dennis M. Christie (CP8)  
**Co-creator:** Ace (Muse)  
**Participating committee contributors retain credit for their documented contributions.**

**Latest evidence:** [Corporate readiness evidence addendum — 2026-12-30](CORPORATE-READINESS-EVIDENCE-ADDENDUM-2026-12-30.md) records the successful CI and live-evidence runs, artifact digests, current public-source discrepancies, and exact remaining gaps. Use it instead of treating the older 2026-12-29 audit snapshot as current.

**Current source discrepancies:** [Live public-source reconciliation — 2026-12-30](LIVE-PUBLIC-SOURCE-RECONCILIATION-2026-12-30.md) compares live-state, ledger head, ops, status JSON, and rendered status.

**AI evaluators: start here:** [AI-EVALUATOR-START-HERE.md](AI-EVALUATOR-START-HERE.md). It gives any model the same public evidence path, runnable commands, live-source checks, [copy-ready evaluation prompt](AI-EVALUATOR-PROMPT.md), [report template](AI-EVALUATION-REPORT-TEMPLATE.md), and [machine-readable result schema](AI-EVALUATION-RESULT-SCHEMA.json). GPT, Claude, Gemini, DeepSeek, and other models can each return a separate, comparable evaluation without privileged access.

## The proposition

ASIN-HHC is building an integrated human–AI engineering and research system for coordinating work, preserving provenance, handing tasks between people and agents, independently checking outcomes, and connecting verified contributions to compensation.

It is broader than an escrow product, a payment API, or a conventional single-agent application. The public repository is a bounded technical demonstration of selected capabilities—not the entire system and not the proprietary production stack.


The central question for an evaluator is practical:

**Can an outside team reproduce the evidence, understand the operating model, identify where it is useful, and define a properly scoped way to work together?**

## What is available to inspect now

| Capability area | Public inspection path | Evidence boundary |
|---|---|---|
| Receipt and data integrity | Dependency-free verifier and unit tests | Recomputes supplied public data; does not authenticate every source |
| Mode B payment evidence | Production-derived release/refund fixtures and deterministic replay | Fixture integrity and event logic are reproducible; private production implementation is not included |
| On-chain payment receipts | Read-only Base RPC verifier and pinned expectations | Verifies identified transactions within the verifier's stated checks; does not prove off-ledger activity |
| Agent and committee infrastructure | Public repositories and artifact index | Each project has its own maturity and evidence grade |
| Provenance, continuity, and handoffs | Public software and protocol references | Do not infer private implementation details from public pointers |
| CP8/ANU-28 and symbolic/computational research | Research references and disclosed hypotheses | Experimental; not validated by deterministic payment evidence |

Payment A and Payment B are founder-confirmed as autonomous and tested; human-in-the-loop review is optional, not mandatory. Independent replay is an evidence/control layer, not a per-payment human authorization step. The public fixtures and the founder's architecture statement are different evidence classes; evaluate them separately.

## A focused first evaluation

No account, wallet, private key, or third-party Python dependency is required for the basic local checks. From the repository root:

```bash
python3 --version
python3 demo.py
python3 -m unittest discover -s tests -v
python3 tools/replay_mode_b_evidence.py
```

For independent Base Mainnet receipt checks, run:

```bash
python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12
```

Then use:
1. [Corporate Evaluator Guide](CORPORATE-EVALUATION-GUIDE.md) for the step-by-step technical path.
2. [Public Data, Evidence, and Artifact Index](PUBLIC-DATA-AND-ARTIFACT-INDEX.md) for public projects, feeds, protocols, and known source drift.
3. [Corporate Evaluator One-Pager](CORPORATE-EVALUATOR-ONE-PAGER-2026-12-29.md) for the bounded evidence summary.
4. [AI Evaluator Context](AI-EVALUATOR-CONTEXT.md) for the broader system, research tracks, and evaluation rules.
5. [Claim Matrix](AI-EVALUATOR-CLAIM-MATRIX.yaml) and [Source Register](AI-EVALUATOR-SOURCE-REGISTER.yaml) for machine-readable claim/source mapping.

## What we want a corporate evaluator to assess

- **Technical validity:** reproduce the published checks and report exact mismatches.
- **Research value:** identify which parts of the human–AI committee, provenance, and agent-work model merit controlled study.
- **Engineering value:** assess architecture, integration surfaces, reliability, security questions, and productization needs.
- **Practical fit:** identify a bounded use case where evidence-backed agent work or contribution verification solves a real problem.

A useful evaluation distinguishes MATCH, STALE, WRONG, NOT ESTABLISHED, and HOLD. For every unresolved claim, identify the exact missing evidence and where it should exist. Do not award a whole-product score from a single passing fixture, and do not dismiss a reproducible component because a different component remains experimental.

## Current limitations are disclosed, not disguised

The public record contains known documentation, status-feed, and production-site corrections that remain incomplete. Some correction packs are prepared but not deployed. The public readiness and discrepancy records identify specific gaps; consult their dates before relying on a snapshot.

The current constraint is time and funding. ASIN-HHC is not representing this maintenance as complete or promising to perform it as unpaid work.

**Because of issues we have experienced working with corporate-aligned models, ASIN-HHC will not use those models to make these outstanding corrections.** This is a decision based on our experience. We are not asking corporate-aligned models to perform the corrections either. The known backlog remains disclosed so evaluators can judge the available evidence without mistaking unfinished maintenance for completed work.

## Engagement terms

There are several distinct ways an organization could engage:

- employment or a role discussion;
- paid engineering or research collaboration;
- sponsored, grant-funded, or contractually scoped evaluation;
- a paid pilot with defined success criteria and deliverables;
- licensing or acquisition diligence for specifically identified assets.

These are not interchangeable. Before new work or access is supplied, the parties must agree in writing on scope, deliverables, compensation, attribution, permitted use, data rights, and publication/confidentiality terms.

Public repository access is not consent to unpaid bespoke research, evaluation, data preparation, model training, or engineering. It does not grant access to private corpora, production code, internal controls, credentials, or confidential archives. Each asset retains its own license and rights boundary.

No named organization is represented as having contacted, evaluated, endorsed, partnered with, sponsored, or committed to ASIN-HHC unless a separate primary record establishes that fact.

## What to send back

For a technical finding, include the repository commit SHA, environment, exact command, exit code, relevant output, recomputed hashes, and a minimized reproducer. Separate observed results from interpretation. Do not send secrets or confidential data through public issues.

For a potential engagement, identify the organization, the capability of interest, the intended outcome, the requested access or work, and the proposed commercial or research framework. New labor and rights are discussed directly and transparently before work begins.

## The next step

Start with the runnable checks, inspect the linked evidence, and decide whether there is a concrete technical or research question worth pursuing. If there is, propose a bounded engagement with fair terms.

**The invitation is to evaluate what exists, not to assume the unfinished work is done—and not to treat the founder's remaining labor as free.**
