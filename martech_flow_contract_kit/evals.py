"""Golden evals: build the report and check it against pinned expectations.

The report is deterministic — fixed synthetic batch, sorted keys, no
timestamps — so eval_report.json is byte-stable across runs. Every planted
break is pinned by name with its exact affected count and pipeline-$
impact, and the clean run is pinned at ZERO findings (false-alarm
control): if a check starts firing on clean data, or a break stops being
caught, the golden check fails loudly instead of drifting.
"""
import json

from .breaks import BREAK_NAMES, run_broken
from .checks import build_report
from .flow import run_clean
from .generator import build_source_records

# Pinned by construction (see generator.py / breaks.py):
# amount = 100 + (i % 5) * 50 over 100 records -> true pipeline $20,000.
PINNED = {
    "FIELD_REMAPPED": {"affected_count": 100, "pipeline_impact_usd": -20000},
    "CONSENT_DROPPED": {"affected_count": 20, "pipeline_impact_usd": -3000},
    "RECORDS_DROPPED": {"affected_count": 10, "pipeline_impact_usd": -2500},
    "DUPLICATE_SYNC": {"affected_count": 10, "pipeline_impact_usd": 2000},
}
PINNED_TRUE_PIPELINE_USD = 20000
PINNED_N_RECORDS = 100


def build_eval_report():
    source = build_source_records()
    crm, warehouse = run_clean(source)
    clean = build_report(source, crm, warehouse)
    breaks = {}
    for name in BREAK_NAMES:
        crm_b, wh_b = run_broken(source, name)
        report_b = build_report(source, crm_b, wh_b)
        breaks[name] = {
            "counts": report_b["counts"],
            "findings": report_b["findings"],
            "total_misreported_usd": report_b["total_misreported_usd"],
        }
    return {
        "kit": "martech-flow-contract-kit",
        "n_records": len(source),
        "true_pipeline_usd": clean["true_pipeline_usd"],
        "clean": {"counts": clean["counts"], "findings": clean["findings"],
                  "total_misreported_usd": clean["total_misreported_usd"]},
        "breaks": breaks,
    }


def report_bytes():
    return json.dumps(build_eval_report(), indent=2, sort_keys=True) + "\n"


def golden_checks(report=None):
    """Return (ok, failures). Expectations are exact, not thresholds."""
    r = report if report is not None else build_eval_report()
    failures = []

    def expect(cond, msg):
        if not cond:
            failures.append(msg)

    expect(r["n_records"] == PINNED_N_RECORDS,
           f"n_records {r['n_records']} != {PINNED_N_RECORDS}")
    expect(r["true_pipeline_usd"] == PINNED_TRUE_PIPELINE_USD,
           f"true_pipeline {r['true_pipeline_usd']} != "
           f"{PINNED_TRUE_PIPELINE_USD}")

    # False-alarm control: the clean run must produce ZERO findings.
    expect(r["clean"]["findings"] == [],
           f"clean run produced findings: {r['clean']['findings']}")
    expect(r["clean"]["total_misreported_usd"] == 0,
           "clean run misreported != 0")
    expect(r["clean"]["counts"] == {
        "source_count": 100, "crm_count": 100,
        "warehouse_count": 100, "warehouse_unique_ids": 100},
        f"clean counts drifted: {r['clean']['counts']}")

    # Each planted break is caught by name, alone, with its pinned impact.
    for name, pinned in PINNED.items():
        findings = r["breaks"][name]["findings"]
        expect(len(findings) == 1,
               f"{name}: expected exactly 1 finding, got {len(findings)}")
        if len(findings) != 1:
            continue
        f = findings[0]
        expect(f["code"] == name,
               f"{name}: caught as {f['code']} instead")
        expect(f["affected_count"] == pinned["affected_count"],
               f"{name}: affected {f['affected_count']} != "
               f"{pinned['affected_count']}")
        expect(f["pipeline_impact_usd"] == pinned["pipeline_impact_usd"],
               f"{name}: impact {f['pipeline_impact_usd']} != "
               f"{pinned['pipeline_impact_usd']}")
        expect(r["breaks"][name]["total_misreported_usd"]
               == pinned["pipeline_impact_usd"],
               f"{name}: total misreported drifted")
    return (not failures, failures)
