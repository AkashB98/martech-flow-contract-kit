"""The two hops of the flow: source -> CRM and CRM -> warehouse.

Each hop renames fields exactly as the contract declares. Nothing else
happens in a clean hop: no filtering, no deduplication, no value edits —
so any difference between stages is a break, not normal processing.
"""
from .contract import FlowContract


def _hop(records, contract, from_stage, to_stage):
    out = []
    for r in records:
        row = {}
        for m in contract.mappings:
            src = m.source_field if from_stage == "source" else m.crm_field
            dst = m.crm_field if to_stage == "crm" else m.warehouse_field
            row[dst] = r[src]
        out.append(row)
    return out


def to_crm(source_records, contract=None):
    return _hop(source_records, contract or FlowContract(), "source", "crm")


def to_warehouse(crm_records, contract=None):
    return _hop(crm_records, contract or FlowContract(), "crm", "warehouse")


def run_clean(source_records, contract=None):
    contract = contract or FlowContract()
    crm = to_crm(source_records, contract)
    warehouse = to_warehouse(crm, contract)
    return crm, warehouse
