# Non-synthetic Mode B evidence replay

Run from the repository root:

```bash
python3 tools/replay_mode_b_evidence.py
python3 -m unittest discover -s tests -v
python3 tools/verify_base_receipts.py --rpc https://base-rpc.publicnode.com --confirmations 12
```

The replay command consumes the two published production ledger fixtures, not the in-memory synthetic escrow model:

- Release: `job_20261225_118dc5`, sequences 875–880.
- Refund: `job_20261225_f510d6`, sequences 887–890.

It verifies the fixture hash-chain using the existing ledger verifier, exact event order, job binding, funding-to-settlement linkage, policy sequence reference, escrow conservation, fee allocation, checker payout amount, and refund classification/amount/recipient. It prints each fixture's SHA-256 so an evaluator can pin the exact input bytes.

The separate Base RPC command checks five transaction receipts recorded by those fixtures: both job-funding transfers, worker settlement, checker payment, and poster-cancel refund. It verifies the pinned transaction and Transfer-log expectations, including exact log indexes, senders, recipients, amounts, canonical block inclusion, and confirmation depth. The replay command itself does not pretend that ledger payloads prove chain execution. A MATCH from fixture replay is not a substitute for a successful live RPC replay.

## Evidence interpretation

- **Reproduced from published data:** event order, hash-chain integrity, job association, recorded policy outcome, recorded payout arithmetic, recorded transaction references, and refund reason.
- **Requires live Base RPC:** receipt existence/status, canonical block inclusion, HHC Transfer logs, recipient, amount, and confirmation depth.
- **Not established by these public fixtures alone:** ledger publisher identity, transaction signer identity, absence of off-ledger human involvement, current production ingress/readiness, or correctness of private production source.
- The December 25 release event sequence contains no human-approval event. The project operator separately identifies that execution as fully autonomous/no-HITL. These are distinct evidence types.
- The December 25 refund is `poster_cancel`, not verifier refusal.

No production source, private credentials, private controls, or proprietary mechanisms are included. This addition does not remove or replace any existing file or historical artifact.


## Chain-receipt coverage correction

The Base RPC verifier checks five transaction receipts, not three: the funding transfer for each job (including its published log index, sender, and amount), the worker settlement, the checker payment, and the poster-cancel refund. The funding destination is derived from the actual matching Transfer log rather than guessed from the ledger's funding-address field.
