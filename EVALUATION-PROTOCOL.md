# Public evaluation protocol

## Scope

This kit tests deterministic integrity verification for (1) a synthetic receipt envelope and (2) a public ASIN-HHC ledger-record fixture. It does not expose or reproduce production payment, escrow, committee, settlement, key-management, or deployment mechanisms.

## Run

```bash
python3 demo.py
python3 -m unittest discover -s tests -v
```

## Synthetic fixed vector

The fixed vector is `fixtures/valid-receipt.json`. Canonicalization uses UTF-8 JSON, lexicographically sorted object keys at every nesting level, compact separators, non-ASCII characters emitted as UTF-8, and rejects NaN/infinity. Its expected digest is:

```
ff33daf8a52bcb002cc1d862dc07d342cb076faffb58ae6511593bdd0720b998
```

Independently compute this digest without importing `receipt_verifier.py`, then compare it with the fixture and local verifier result.

## Public ledger vector: sequence 879

The fixture `fixtures/mainnet-seq-879-receipt.json` contains the exact public ledger fields for entries 878 and 879, including the ledger's raw JSON-string payloads, published hashes, and adjacent previous-hash link.

The ledger's documented hash function is:

```python
sha256(json.dumps(
    {ts, actor, kind, payload, prev_hash},
    sort_keys=True,
    separators=(',', ':'),
    ensure_ascii=True
))
```

The verifier recomputes both entry hashes and checks:
1. sequence 878's recomputed hash equals its published hash;
2. sequence 879's recomputed hash equals its published hash;
3. sequence numbers are consecutive;
4. sequence 879's `prev_hash` equals sequence 878's published hash;
5. the settlement payload identifies the expected job and AVN-ESCROW program.

The raw `payload` value is a string in the source ledger. Do not parse and reserialize it before recomputing the outer ledger hash; doing so changes the hashed bytes.

Source: https://asin-hhc.org/ledger (entries 878–879).

**Interpretation boundary:** a MATCH verifies the two published ledger-record hashes and their adjacent linkage. It does not independently query Base, verify ERC-20 Transfer logs, authenticate a signer, or establish transaction finality/payment. The transaction hash and block are included because they are fields in the public ledger record.

## Required controls

- Synthetic fixed fixture returns MATCH.
- Synthetic payload tampering returns REFUSAL.
- Public ledger fixture returns MATCH.
- Altering the seq-879 amount or transaction field without updating its hash returns REFUSAL.
- Altering either published hash returns REFUSAL.
- Breaking the previous-hash link returns REFUSAL.
- Non-consecutive sequence numbers return REFUSAL.

## Evidence to submit

A reviewer can return runtime and Python version, exact command and exit code, full test output, independently computed digests, and any minimized counterexample. Do not submit credentials, private records, personal data, or proprietary source.

## Limits

SHA-256 verifies data consistency relative to a supplied digest; it does not authenticate authorship or truth. The public-ledger fixture is a ledger integrity vector, not an on-chain transaction verifier or security certification. Production correctness and external interoperability require separately scoped independent review.
