"""martech-flow-contract-kit: contract validation for marketing-system
data flows (source web events -> CRM -> warehouse). Stdlib only."""
from .breaks import BREAK_NAMES, run_broken
from .checks import Finding, build_report, reconcile_counts, validate_flow
from .contract import FieldMapping, FlowContract
from .flow import run_clean, to_crm, to_warehouse
from .generator import build_source_records, true_pipeline

__all__ = [
    "BREAK_NAMES", "FieldMapping", "Finding", "FlowContract",
    "build_report", "build_source_records", "reconcile_counts",
    "run_broken", "run_clean", "to_crm", "to_warehouse", "true_pipeline",
    "validate_flow",
]
