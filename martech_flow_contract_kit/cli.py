"""CLI: `demo` prints clean + per-break findings with $ impact;
`report` prints the full JSON eval report."""
import json
import sys

from .breaks import BREAK_NAMES, run_broken
from .checks import build_report
from .evals import build_eval_report
from .flow import run_clean
from .generator import build_source_records


def _fmt_usd(v):
    return f"-${abs(v):,}" if v < 0 else f"+${v:,}" if v > 0 else "$0"


def demo_lines():
    source = build_source_records()
    lines = ["martech-flow-contract-kit — Lumen Trail Co. (fictional) "
             "lead flow: web events -> CRM -> warehouse",
             f"batch: {len(source)} records, true pipeline "
             f"${build_report(source, *run_clean(source))['true_pipeline_usd']:,}"]
    crm, warehouse = run_clean(source)
    clean = build_report(source, crm, warehouse)
    lines.append(f"\nCLEAN RUN: {len(clean['findings'])} findings, "
                 f"misreported {_fmt_usd(clean['total_misreported_usd'])}")
    for name in BREAK_NAMES:
        crm_b, wh_b = run_broken(source, name)
        rep = build_report(source, crm_b, wh_b)
        lines.append(f"\nBREAK {name}: counts source={rep['counts']['source_count']}"
                     f" crm={rep['counts']['crm_count']}"
                     f" warehouse={rep['counts']['warehouse_count']}")
        for f in rep["findings"]:
            lines.append(f"  [{f['code']}] hop={f['hop']} "
                         f"affected={f['affected_count']} records, "
                         f"pipeline impact {_fmt_usd(f['pipeline_impact_usd'])}")
        lines.append(f"  total misreported: "
                     f"{_fmt_usd(rep['total_misreported_usd'])}")
    return lines


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "demo"
    if cmd == "demo":
        print("\n".join(demo_lines()))
        return 0
    if cmd == "report":
        print(json.dumps(build_eval_report(), indent=2, sort_keys=True))
        return 0
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2
