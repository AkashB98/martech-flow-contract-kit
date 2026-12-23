"""Contract checks: field mapping, consent propagation, count reconciliation.

Each check emits findings named after the break it catches. A finding
carries the pipeline-$ impact of that break: the signed difference it
causes between reported pipeline and true pipeline for the affected
records (negative = underreported / lost attribution, positive =
overreported / double-counted).

Impact rules (per break, records identified from the source batch):
- FIELD_REMAPPED: a record whose warehouse email_hash differs from its
  source email_hash cannot be matched for attribution -> its full amount
  is misreported (lost).
- CONSENT_DROPPED: a record whose consent was True at source but is not
  True at a later hop is treated as non-consented -> its amount drops out
  of attributed pipeline.
- RECORDS_DROPPED: a source record missing from the warehouse -> its
  amount is never reported.
- DUPLICATE_SYNC: each extra warehouse copy of a record -> its amount is
  reported one extra time.
"""
from collections import Counter
from dataclasses import dataclass

from .contract import FlowContract
from .generator import true_pipeline


@dataclass
class Finding:
    code: str            # one of the four break names
    hop: str             # where the break is observed
    affected_ids: list   # sorted record ids
    pipeline_impact_usd: int  # signed: reported minus true, for these records

    @property
    def affected_count(self):
        return len(self.affected_ids)

    def to_dict(self):
        return {
            "code": self.code,
            "hop": self.hop,
            "affected_count": self.affected_count,
            "affected_ids": list(self.affected_ids),
            "pipeline_impact_usd": self.pipeline_impact_usd,
        }


def _by_id(records, id_field):
    return {r[id_field]: r for r in records}


def validate_flow(source_records, crm_records, warehouse_records,
                  contract=None):
    """Return the list of findings for one batch, sorted by code.

    A clean flow returns an empty list — that is the false-alarm control
    pinned by the golden evals.
    """
    contract = contract or FlowContract()
    id_map = contract.mapping_for("record_id")
    email_map = contract.mapping_for("email_hash")
    consent_map = contract.mapping_for("consent")
    amount_by_id = {r["record_id"]: r["pipeline_amount"]
                    for r in source_records}
    findings = []

    crm_by_id = _by_id(crm_records, id_map.crm_field)
    wh_by_id = _by_id(warehouse_records, id_map.warehouse_field)

    # 1. FIELD_REMAPPED — identity field value must survive both hops.
    remapped = sorted(
        rid for rid, s in _by_id(source_records, "record_id").items()
        if rid in wh_by_id
        and wh_by_id[rid][email_map.warehouse_field] != s["email_hash"])
    if remapped:
        findings.append(Finding(
            code="FIELD_REMAPPED", hop="source->crm",
            affected_ids=remapped,
            pipeline_impact_usd=-sum(amount_by_id[r] for r in remapped)))

    # 2. CONSENT_DROPPED — consent flag must survive every hop unchanged.
    consent_lost = sorted(
        rid for rid, s in _by_id(source_records, "record_id").items()
        if s["consent"] and (
            (rid in crm_by_id
             and crm_by_id[rid][consent_map.crm_field] is not True)
            or (rid in wh_by_id
                and wh_by_id[rid][consent_map.warehouse_field] is not True)))
    if consent_lost:
        findings.append(Finding(
            code="CONSENT_DROPPED", hop="source->crm",
            affected_ids=consent_lost,
            pipeline_impact_usd=-sum(amount_by_id[r] for r in consent_lost)))

    # 3. RECORDS_DROPPED — count / id reconciliation per batch.
    missing = sorted(set(amount_by_id) - set(wh_by_id))
    if missing:
        hop = "source->crm" if any(r not in crm_by_id for r in missing) \
            else "crm->warehouse"
        findings.append(Finding(
            code="RECORDS_DROPPED", hop=hop, affected_ids=missing,
            pipeline_impact_usd=-sum(amount_by_id[r] for r in missing)))

    # 4. DUPLICATE_SYNC — no record id may appear twice in the warehouse.
    counts = Counter(r[id_map.warehouse_field] for r in warehouse_records)
    dup_ids = sorted(rid for rid, c in counts.items() if c > 1)
    if dup_ids:
        extra = sum(amount_by_id[r] * (counts[r] - 1) for r in dup_ids)
        findings.append(Finding(
            code="DUPLICATE_SYNC", hop="crm->warehouse",
            affected_ids=dup_ids, pipeline_impact_usd=extra))

    return sorted(findings, key=lambda f: f.code)


def reconcile_counts(source_records, crm_records, warehouse_records):
    """Per-batch record-count reconciliation across the three stages."""
    return {
        "source_count": len(source_records),
        "crm_count": len(crm_records),
        "warehouse_count": len(warehouse_records),
        "warehouse_unique_ids": len({r["contact_id"]
                                     for r in warehouse_records}),
    }


def build_report(source_records, crm_records, warehouse_records,
                 contract=None):
    findings = validate_flow(source_records, crm_records, warehouse_records,
                             contract)
    true_usd = true_pipeline(source_records)
    total_impact = sum(f.pipeline_impact_usd for f in findings)
    return {
        "counts": reconcile_counts(source_records, crm_records,
                                   warehouse_records),
        "true_pipeline_usd": true_usd,
        "total_misreported_usd": total_impact,
        "reported_pipeline_usd": true_usd + total_impact,
        "findings": [f.to_dict() for f in findings],
    }
