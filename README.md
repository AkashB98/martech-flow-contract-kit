# martech-flow-contract-kit

**A lead flow can pass every row count you glance at and still lose the money. This kit makes the flow sign a contract — then catches, by name, the four silent breaks that break it.**

Marketing data rarely fails loudly. A field mapping gets edited, a consent flag flips on the way into the CRM, a filter quietly eats 10% of a batch, a retried sync double-loads the warehouse — and the first symptom is a pipeline number nobody can explain. This kit models one flow — **source web events → CRM → warehouse** — declares a contract for it, and validates every batch against that contract, reporting not just *what* broke but *how many pipeline dollars it misreported*.

## The contract

A flow contract declares three things:

- **Field mappings** — source field → CRM field → warehouse field, with a declared type per field (`record_id`, `email_hash`, `phone_hash`, `consent`, `campaign`, `pipeline_amount`).
- **Consent-flag propagation** — a record's consent flag must survive every hop unchanged.
- **Record-count reconciliation** — the same record ids, exactly once, at every stage of a batch.

That is the whole surface. There is deliberately **no** generic schema-validation framework, **no** connectors to any real CRM or warehouse, and **no** "AI workflow" layer — just the contract, the checks, the reconciliation, and the $ impact report.

## The four planted breaks (each caught by name)

Synthetic batch: 100 opted-in web leads from the fictional **Lumen Trail Co.**, true attributed pipeline **$20,000** (per-record amounts are a fixed formula, $100–$300).

| break | what silently happens | affected | pipeline impact |
|---|---|---|---|
| `FIELD_REMAPPED` | the CRM mapping for `email_hash` points at the source `phone_hash` field — every identity key is wrong, nothing can be matched for attribution | 100 records | **−$20,000** (all unattributable) |
| `CONSENT_DROPPED` | consent flips True → False in the CRM hop for a subset (20 records) — they are treated as non-consented downstream | 20 records | **−$3,000** |
| `RECORDS_DROPPED` | a filter in the source → CRM hop silently drops 10% of the batch (10 records) | 10 records | **−$2,500** |
| `DUPLICATE_SYNC` | a retried sync duplicates 10 warehouse records — pipeline is double-counted | 10 records | **+$2,000** (overreported) |

Each break is applied **in isolation** so its impact is measurable on its own. The clean run produces **zero findings** — that false-alarm control is pinned in the golden evals, so a check that starts crying wolf fails the build.

## Run it

```bash
python3 demo.py        # clean run + each break, findings with $ impact
python3 check.py       # golden evals — exit 0 when all pinned expectations hold, else 1
python3 run_evals.py   # regenerate eval_report.json (byte-stable) + golden checks
python3 -m unittest discover -s tests -v
python3 -m martech_flow_contract_kit.cli report   # full JSON report
```

`check.py` follows the sibling-kit pattern: it exits 0 when the golden evals pass (clean run at zero findings, every break caught by name with its pinned impact) and 1 if any expectation drifts. It does not exit 1 merely because broken data exists — the broken flows are fixtures that are *expected* to be caught.

`eval_report.json` is deterministic: fixed synthetic batch, sorted keys, no timestamps — byte-stable across runs (verified by md5 over repeated runs).

## How it differs from ads-measurement-integration-kit

That kit reconciles **ad-platform measurement**: pixel events vs server-side events for the same conversions. This kit is about **CRM / marketing-system flows**: whether field mappings, consent flags, and record counts survive the web → CRM → warehouse journey, and what a break costs in attributed pipeline dollars. Different systems, different failure modes, different contract.

## Why this pattern matters

Field-mapping drift, consent propagation, and batch reconciliation are the everyday failure modes of marketing-systems and GTM-engineering work — the roles that own the plumbing between web analytics, CRM, and the warehouse. The transferable pattern: declare the contract *before* the flow runs, validate every batch against it, name failures precisely, and price them. A finding that says "something is off" gets ignored; one that says "`CONSENT_DROPPED`, 20 records, −$3,000 of pipeline" gets fixed.

## Honest limits

- **Synthetic data only.** Lumen Trail Co. is fictional; identifiers are constructed hashes, amounts are a formula. This is a personal portfolio project built to demonstrate the contract-validation pattern — it is not production experience with any company's marketing stack, and no real CRM or warehouse is connected.
- **Four breaks, on purpose.** Real flows break in more ways (type coercion, late-arriving records, timezone shifts). The kit covers the four named breaks completely rather than everything partially.
- **Impact model is simple.** A remapped or non-consented record is counted as fully unattributable. Real attribution is partial and messier; the kit's point is that the impact is *computed and reported*, not hand-waved.

## Layout

```
martech_flow_contract_kit/
  contract.py   the declared contract: mappings + types, consent & count promises
  generator.py  deterministic synthetic batch (100 records, $20,000 true pipeline)
  flow.py       the two hops: source -> CRM, CRM -> warehouse
  breaks.py     the four planted breaks, applied one at a time
  checks.py     mapping / consent / reconciliation checks + $ impact report
  evals.py      golden evals with pinned per-break expectations
  cli.py        demo table / JSON report
demo.py  check.py  run_evals.py  eval_report.json  tests/
```

Stdlib only. No network, no secrets, no external dependencies. MIT license.
