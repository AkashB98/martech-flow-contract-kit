import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from martech_flow_contract_kit.breaks import BREAK_NAMES, run_broken
from martech_flow_contract_kit.checks import (
    build_report, reconcile_counts, validate_flow)
from martech_flow_contract_kit.contract import FlowContract
from martech_flow_contract_kit.evals import golden_checks
from martech_flow_contract_kit.flow import run_clean, to_crm, to_warehouse
from martech_flow_contract_kit.generator import build_source_records


class TestGenerator(unittest.TestCase):
    def test_batch_shape_and_total(self):
        src = build_source_records()
        self.assertEqual(len(src), 100)
        self.assertEqual(sum(r["pipeline_amount"] for r in src), 20000)
        self.assertTrue(all(r["consent"] for r in src))

    def test_deterministic(self):
        self.assertEqual(build_source_records(), build_source_records())

    def test_hashes_distinct_per_field(self):
        for r in build_source_records():
            self.assertNotEqual(r["email_hash"], r["phone_hash"])


class TestContractAndFlow(unittest.TestCase):
    def test_contract_declares_types(self):
        types = {m.source_field: m.field_type
                 for m in FlowContract().mappings}
        self.assertEqual(types["consent"], "bool")
        self.assertEqual(types["pipeline_amount"], "int")
        self.assertEqual(types["email_hash"], "str")

    def test_clean_hop_renames_only(self):
        src = build_source_records()
        crm = to_crm(src)
        self.assertEqual(crm[0]["contact_id"], src[0]["record_id"])
        self.assertEqual(crm[0]["marketing_consent"], src[0]["consent"])
        self.assertEqual(crm[0]["campaign_source"], src[0]["campaign"])
        wh = to_warehouse(crm)
        self.assertEqual(wh[3]["email_hash"], src[3]["email_hash"])


class TestCleanRun(unittest.TestCase):
    def test_clean_run_zero_findings(self):
        src = build_source_records()
        crm, wh = run_clean(src)
        self.assertEqual(validate_flow(src, crm, wh), [])

    def test_clean_reconciliation(self):
        src = build_source_records()
        crm, wh = run_clean(src)
        self.assertEqual(reconcile_counts(src, crm, wh), {
            "source_count": 100, "crm_count": 100,
            "warehouse_count": 100, "warehouse_unique_ids": 100})
        rep = build_report(src, crm, wh)
        self.assertEqual(rep["reported_pipeline_usd"], 20000)
        self.assertEqual(rep["total_misreported_usd"], 0)


class TestBreaks(unittest.TestCase):
    def _only_finding(self, name):
        src = build_source_records()
        crm, wh = run_broken(src, name)
        findings = validate_flow(src, crm, wh)
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0].code, name)
        return src, crm, wh, findings[0]

    def test_field_remapped(self):
        _, _, _, f = self._only_finding("FIELD_REMAPPED")
        self.assertEqual(f.affected_count, 100)
        self.assertEqual(f.pipeline_impact_usd, -20000)

    def test_consent_dropped(self):
        _, _, _, f = self._only_finding("CONSENT_DROPPED")
        self.assertEqual(f.affected_count, 20)
        self.assertEqual(f.pipeline_impact_usd, -3000)
        self.assertTrue(all(i.endswith("1") or int(i.split("-")[1]) % 5 == 1
                            for i in f.affected_ids))

    def test_records_dropped(self):
        src, crm, wh, f = self._only_finding("RECORDS_DROPPED")
        self.assertEqual(f.affected_count, 10)
        self.assertEqual(f.pipeline_impact_usd, -2500)
        counts = reconcile_counts(src, crm, wh)
        self.assertEqual(counts["warehouse_count"], 90)

    def test_duplicate_sync(self):
        src, crm, wh, f = self._only_finding("DUPLICATE_SYNC")
        self.assertEqual(f.affected_count, 10)
        self.assertEqual(f.pipeline_impact_usd, 2000)
        counts = reconcile_counts(src, crm, wh)
        self.assertEqual(counts["warehouse_count"], 110)
        self.assertEqual(counts["warehouse_unique_ids"], 100)

    def test_each_break_reported_pipeline(self):
        expected = {"FIELD_REMAPPED": 0, "CONSENT_DROPPED": 17000,
                    "RECORDS_DROPPED": 17500, "DUPLICATE_SYNC": 22000}
        for name in BREAK_NAMES:
            src = build_source_records()
            crm, wh = run_broken(src, name)
            rep = build_report(src, crm, wh)
            self.assertEqual(rep["reported_pipeline_usd"], expected[name],
                             name)

    def test_unknown_break_rejected(self):
        with self.assertRaises(ValueError):
            run_broken(build_source_records(), "NOPE")


class TestGoldenEvals(unittest.TestCase):
    def test_golden_checks_pass(self):
        ok, failures = golden_checks()
        self.assertTrue(ok, failures)


if __name__ == "__main__":
    unittest.main()
