"""The four planted breaks. Each one is a realistic silent failure of a
marketing-system flow, and each is caught BY NAME by checks.py.

Breaks are applied one at a time (in isolation) so the pipeline-$ impact
of each is measurable on its own. Amounts below follow from the generator's
pinned formula (amount = 100 + (i % 5) * 50, batch total $20,000):

1. FIELD_REMAPPED  — the CRM mapping for email_hash silently points at the
   source phone_hash field instead. Every record's identity key is wrong,
   so no record can be matched for attribution.
   Affected: 100 records. Impact: -$20,000 (all pipeline unattributable).
2. CONSENT_DROPPED — in the CRM hop, consent flips True -> False for every
   record with i % 5 == 1 (20 records, $150 each). Those leads are treated
   as non-consented downstream and drop out of attributed pipeline.
   Affected: 20 records. Impact: -$3,000.
3. RECORDS_DROPPED — a filter in the source -> CRM hop silently drops every
   record with i % 10 == 3 (10 records, $250 each, 10% of the batch).
   Affected: 10 records. Impact: -$2,500.
4. DUPLICATE_SYNC — a retried sync duplicates every warehouse record with
   i % 10 == 7 (10 records, $200 each). Pipeline is double-counted.
   Affected: 10 records. Impact: +$2,000 (overreported).
"""
from .contract import FlowContract
from .flow import to_crm, to_warehouse

BREAK_NAMES = ("FIELD_REMAPPED", "CONSENT_DROPPED", "RECORDS_DROPPED",
               "DUPLICATE_SYNC")


def _index(record_id):
    return int(record_id.split("-")[1])


def run_broken(source_records, break_name, contract=None):
    """Run the flow with exactly one planted break. Returns (crm, warehouse)."""
    contract = contract or FlowContract()
    if break_name not in BREAK_NAMES:
        raise ValueError(f"unknown break: {break_name}")

    if break_name == "FIELD_REMAPPED":
        # The mapping itself is wrong: CRM email_hash is fed from the source
        # phone_hash field (phone_hash keeps its own correct mapping too).
        bad = contract.with_mapping("email_hash", source_field="phone_hash")
        crm = to_crm(source_records, bad)
        return crm, to_warehouse(crm, bad)

    crm = to_crm(source_records, contract)

    if break_name == "CONSENT_DROPPED":
        crm = [dict(r, marketing_consent=False)
               if _index(r["contact_id"]) % 5 == 1 else r for r in crm]
        return crm, to_warehouse(crm, contract)

    if break_name == "RECORDS_DROPPED":
        crm = [r for r in crm if _index(r["contact_id"]) % 10 != 3]
        return crm, to_warehouse(crm, contract)

    # DUPLICATE_SYNC
    warehouse = to_warehouse(crm, contract)
    dupes = [r for r in warehouse if _index(r["contact_id"]) % 10 == 7]
    return crm, warehouse + dupes
