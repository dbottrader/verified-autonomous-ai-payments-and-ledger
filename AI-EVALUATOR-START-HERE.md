# Independent AI Evaluation — Start Here

**Purpose:** let any AI model or corporate engineering team evaluate the same public ASIN-HHC evidence without a private invitation, account, or privileged access.

This is an open evaluation path, not a claim that OpenAI, Anthropic, Google, NVIDIA, xAI, or any other organization has agreed to evaluate, endorse, partner with, or buy ASIN-HHC.

## 1. What to give the evaluator

Give the evaluator this repository URL:

the public evaluation repository

Then provide the complete instructions in [AI-EVALUATOR-PROMPT.md](AI-EVALUATOR-PROMPT.md). The prompt is provider-neutral: use it with GPT, Claude, Gemini, DeepSeek, or another capable model. Each model should perform its own pass, identify its model/version, and preserve disagreements rather than averaging them away.

For a meaningful technical evaluation, the model needs:
- access to the public repository at a pinned commit;
- web access to the live primary sources listed below;
- a local execution environment if it is expected to verify code and tests rather than perform a desk review.

If the model cannot browse, clone, execute, or inspect a source, it must say so. It must not claim to have run commands it only read about.

## 2. Pin the evaluation target

From a fresh clone:

```bash
git clone the public evaluation repository.git
cd verified-autonomous-ai-payments-and-ledger
git rev-parse HEAD
python3 --version
```

Record the full commit SHA. Do not compare model reports unless they evaluated the same commit and substantially the same evidence window.

## 3. Run the public checks

Basic, offline-capable checks:

```bash
python3 demo.py
python3 -m unittest discover -s tests -v
python3 tools/replay_mode_b_evidence.py
```

Independent Base Mainnet receipt verification:

```bash
python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12
```

Live public evidence acquisition and historical receipt replay:

```bash
python3 tools/acquire_live_evidence.py --rpc https://base-rpc.publicnode.com --outdir build/live-evidence
```

The live acquisition command requires network access and may take longer. Record exact command, exit code, environment, output, timestamps, and artifact hashes. A past green CI run is historical evidence, not proof that a new run passed.

## 4. Read the source register and claim matrix

- [Machine-readable source register](AI-EVALUATOR-SOURCE-REGISTER.yaml)
- [Machine-readable claim matrix](AI-EVALUATOR-CLAIM-MATRIX.yaml)
- [Live public-source reconciliation — 2026-12-30](LIVE-PUBLIC-SOURCE-RECONCILIATION-2026-12-30.md)
- [Corporate readiness evidence addendum](CORPORATE-READINESS-EVIDENCE-ADDENDUM-2026-12-30.md)
- [Public historical evidence register](ASIN-HHC-PUBLIC-HISTORICAL-EVIDENCE-REGISTER.md)
- [Non-synthetic Mode B replay disclosure](NON-SYNTHETIC-MODE-B-REPLAY.md)
- [IP and engagement boundary](IP-AND-ENGAGEMENT-BOUNDARY.md)

Re-fetch live sources at evaluation time. Important public source doors:
- https://asin-hhc.org/live-state.json — current live ledger head and reconciled settlement rows.
- https://asin-hhc.org/ledger/head — snapshot head; do not mistake it for the live head.
- https://asin-hhc.org/ops.json — timestamped operations snapshot; check generated_at.
- https://asin-hhc.org/status.json — currently observed to return a redirect-style stub with mixed-date counts.
- https://asin-hhc.org/status — rendered status page; inspect its current wording and data.
- https://asin-hhc.org/checkpoint/status — heartbeat surface; inspect the actual timestamp and whether it is independently probed.

**Known current-source warning (observed 2026-12-30; see the [full source reconciliation](LIVE-PUBLIC-SOURCE-RECONCILIATION-2026-12-30.md)):** /live-state.json reports live ledger seq 891; /ledger/head reports snapshot head seq 853 and points to live seq 891; /ops.json was generated 2026-12-29T22:44:04Z; /status.json returns a redirect-style stub carrying a mixed-date count string; and /status still says manual review is required for Mode B even though the founder's governing Payment A/B statement says both are autonomous with optional HITL. The status page also retains a “Refusal-refunded” label for the poster-cancel job. Re-fetch and grade these surfaces; do not assume this warning remains current forever.

## 5. Grade claims, not vibes

Use these verdicts:
- **MATCH** — independently recomputed against identified primary evidence, within a stated scope.
- **STALE** — was true or source-backed at an earlier time but is not current.
- **WRONG** — contradicted by primary evidence.
- **NOT ESTABLISHED** — required evidence is missing; name the exact artifact and where it should live.
- **HOLD** — primary sources conflict materially and the evaluator cannot yet resolve the conflict.

Use **FOUNDER-ASSERTED** for a founder's architecture or provenance attestation that is not independently established by public artifacts. Do not promote it to MATCH merely because it is in a repository.

Do not turn a component-level MATCH into a whole-project readiness verdict. Do not let a known gap erase independently reproducible components.

## 6. Return format

Return:
1. a human-readable report using [AI-EVALUATION-REPORT-TEMPLATE.md](AI-EVALUATION-REPORT-TEMPLATE.md);
2. a machine-readable JSON result conforming to [AI-EVALUATION-RESULT-SCHEMA.json](AI-EVALUATION-RESULT-SCHEMA.json);
3. exact reproduction evidence, including command output and hashes where execution was possible.

The JSON schema is the common interchange format. Each evaluator should submit a separate result file. Do not combine model outputs into a consensus score; preserve each evaluator's independent findings and disagreements.

## 7. Independence, access, and rights

The public kit is a bounded demonstration. It does not expose private production source, private committee mechanisms, credentials, keys, customer data, or proprietary archives. Do not infer the contents of private materials from a path or pointer.

Public access is not consent to model training, dataset extraction beyond the published license, resale of separately held assets, or unpaid bespoke research, data preparation, evaluation, or engineering. Any additional work, private access, licensing, or transfer of rights requires separate written terms. See [IP-AND-ENGAGEMENT-BOUNDARY.md](IP-AND-ENGAGEMENT-BOUNDARY.md).

No evaluator is asked to certify legal ownership, production security, signer identity, or the absence of off-ledger activity from the public fixtures. If the evidence does not establish those matters, leave them NOT ESTABLISHED and specify what would establish them.
