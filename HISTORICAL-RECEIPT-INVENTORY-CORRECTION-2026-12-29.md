# Historical settlement inventory correction — seq 827 (2026-12-29)

## Discrepancy

The first version of `fixtures/historical-settlement-inventory.json` contained the wrong seq 827 transaction hash:

- WRONG inventory value: `0xc3cdd00d3b59e993ae10ebef99afded5c10cd118a0e6ea88c7c4f1bafcc2b75e`
- MATCH value from primary records: `0xc3cdd00d3b59e993ae10ebef99afded5c10cd118a0e6ea88b7c4f1bafcc2b75e`

The difference is one hexadecimal character at zero-based index 50: the inventory had `c`; the public ledger has `b`.

## Primary evidence and recomputation

The correct value is present in:
- `/live-state.json`, settlement row seq 827;
- the raw `/ledger?since=...` entry seq 827 payload;
- the captured `/status` HTML table;
- the recovered-data settlement receipt and decision-sciences source documents.

The wrong `c7c4` value was not found in the accessible recovered-data GitHub repository search. It was introduced in the new corporate inventory fixture, not in the public primary records. The CI failure at run 52466739724 exposed the mismatch before any receipt could be promoted.

The corrected transaction was then independently verified on Base Mainnet by CI run 52467042875:
- chain ID 8453;
- block 72,981,516;
- successful receipt and canonical block hash;
- HHC Transfer from `0xF4a8e0815cBb0A385455B7b0ae67809839fA1Ae1` to `0x46E8C3FF865FA8841990Aea9e60523cefF057Ac6`;
- amount 5 HHC;
- exact matching Transfer log index 0;
- 1,040,000 confirmations at capture.

The inventory now pins the correct `b7c4` hash, recipient, sender, amount, and block. The raw CI RPC transcript and source captures are retained in artifact 18122820254 (run 52467042875).

## Grade

- Earlier inventory tx hash: WRONG.
- Correct live ledger and live-state tx hash: MATCH.
- Base receipt, block, HHC token, sender, recipient, amount and log: MATCH.
- Public Status page tx row: MATCH; the raw captured HTML contains the correct `b7c4` hash.
