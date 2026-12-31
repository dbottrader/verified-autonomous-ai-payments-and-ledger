# Public escrow reference lifecycle

This package adds a locally reproducible escrow lifecycle to the corporate evaluation kit. It is a **synthetic reference model**, not the production AVN-ESCROW implementation.

## Run

```bash
python -m unittest discover -s tests -v
```

No third-party packages, wallet, RPC endpoint, API key, network connection, or production credential is required.

## Lifecycle

```text
CREATED
  └─ poster funds simulated adapter → FUNDED
       └─ worker submits artifact SHA-256 → SUBMITTED
            └─ independent actor records replay MATCH/REFUSAL + digest → REPLAYED
                 └─ distinct human reviewer decides:
                      MATCH + RELEASE → RELEASED to worker
                      REFUSAL + REFUND → REFUNDED to poster
                      either verdict + DISPUTE → DISPUTED
                           └─ a new independent resolver → RELEASED or REFUNDED
```

Every accepted transition appends an event to a SHA-256 hash-chained audit trail. The verifier recomputes sequence numbers, previous-hash links, and event hashes. Tampering is detectable.

## Public integration contract

`EscrowPort` defines the low-level adapter effects used by the lifecycle engine:

- `_fund(job_id, amount_units, asset)`
- `_release(job_id, recipient, amount_units, asset)`
- `_refund(job_id, recipient, amount_units, asset)`

`SimulatedEscrowPort` is the included in-memory implementation. It records locked and terminal funds in process memory only. An integrator can implement the same protocol for a sandbox adapter. The protocol is an integration seam, not a grant of production authority; keep low-level adapter methods private to the engine and enforce authorization in the integrating service.

## Controls and limitations

- Poster and worker identities must differ.
- The replay actor must differ from poster and worker.
- The manual reviewer must differ from poster, worker, and replay actor.
- A release requires replay `MATCH` and a separate manual reviewer decision.
- A refund requires replay `REFUSAL` and a separate manual reviewer decision.
- Dispute resolution requires a new actor who did not participate earlier.
- Invalid transitions fail closed.
- The demo adapter does not move money or HHC, call Base, or create a chain receipt.
- Distinct actor strings demonstrate role separation in this harness; they do **not** cryptographically authenticate identities or prove real-world independence.
- The supplied replay verdict and digest are inputs. This model does not itself execute an independent replay.
- The audit hash chain establishes internal consistency only; it does not authenticate authorship.
- No fee, production risk control, committee mechanism, or production escrow code is reproduced.

A passing test establishes only that this reference implementation behaves as tested. It does not establish production correctness, legal escrow status, security certification, or transaction finality. This synthetic model's manual-review requirement is not a description of production Mode B. The completed Mode B path uses automated verification, an independent checker, and an autonomous release/settlement path without a human-in-the-loop approval step.

## License and IP boundary

The repository license applies to this public evaluation implementation only. No production source, private credentials, keys, committee orchestration, customer data, or patent-sensitive production mechanism is included. Publication does not transfer rights to ASIN-HHC production technology or marks.
