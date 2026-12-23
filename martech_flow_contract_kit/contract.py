"""The flow contract: what a marketing-system data flow promises.

A contract declares, for one flow (source web events -> CRM -> warehouse):

- field mappings: source field -> CRM field -> warehouse field, with a type
  for each mapped field;
- consent propagation: a record's consent flag must survive every hop
  unchanged;
- record-count reconciliation: the same record ids must be present, exactly
  once, at every stage of a batch.

This is deliberately NOT a generic schema-validation framework: the contract
is a small declared mapping table plus the two propagation promises above,
and the checks in checks.py test exactly those promises.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class FieldMapping:
    source_field: str
    crm_field: str
    warehouse_field: str
    field_type: str  # "str", "bool" or "int" — the declared type at every hop


# The canonical contract for the synthetic Lumen Trail Co. lead flow.
# Every record in the batch is a marketing-consented web lead, so `consent`
# starts True at the source and must still be True in the warehouse.
DEFAULT_MAPPINGS = (
    FieldMapping("record_id", "contact_id", "contact_id", "str"),
    FieldMapping("email_hash", "email_hash", "email_hash", "str"),
    FieldMapping("phone_hash", "phone_hash", "phone_hash", "str"),
    FieldMapping("consent", "marketing_consent", "marketing_consent", "bool"),
    FieldMapping("campaign", "campaign_source", "campaign_source", "str"),
    FieldMapping("pipeline_amount", "pipeline_amount", "pipeline_amount", "int"),
)


@dataclass(frozen=True)
class FlowContract:
    name: str = "lumen-trail-lead-flow"
    mappings: tuple = DEFAULT_MAPPINGS

    def mapping_for(self, source_field):
        for m in self.mappings:
            if m.source_field == source_field:
                return m
        raise KeyError(source_field)

    def with_mapping(self, field_name, **changes):
        """Return a copy of the contract with one mapping altered."""
        out = []
        for m in self.mappings:
            if m.source_field == field_name:
                data = dict(source_field=m.source_field, crm_field=m.crm_field,
                            warehouse_field=m.warehouse_field,
                            field_type=m.field_type)
                data.update(changes)
                out.append(FieldMapping(**data))
            else:
                out.append(m)
        return FlowContract(name=self.name, mappings=tuple(out))
