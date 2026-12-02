#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.5 PMUY Source Reconciliation Test Suite
Role: Senior Government Policy Auditor & Python Backend Architect

Tests:
1. PMUY homepage values: ₹2,050 (14.2 kg) and ₹1,300 (5 kg)
2. PMUY FAQ values: ₹1,600 (14.2 kg) and ₹1,150 (5 kg)
3. Official-source discrepancy is explicitly represented
4. No invented effective date (None / unestablished where appropriate)
5. Historical values are preserved with source references
6. Chatbot does not present conflicting amounts as universally settled
7. Refill subsidy (₹300) is separated from connection assistance (₹2,050 / ₹1,600)
8. PMAY-U NPV (₹1.50L @ 8.5%) and release limits (₹1.80L, 5 instalments, conditions) remain correct
9. Baseline datasets remain unchanged (SHA-256 hashes)
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestPhase285SourceReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.reconcil_path = cls.base_dir / "data/reports/phase_2_8_5_pmuy_source_reconciliation.json"
        cls.evid_path = cls.base_dir / "data/reports/phase_2_8_5_evidence_matrix.json"

        assert cls.reconcil_path.exists(), f"Missing report: {cls.reconcil_path}"
        assert cls.evid_path.exists(), f"Missing report: {cls.evid_path}"

        with open(cls.reconcil_path, "r", encoding="utf-8") as f:
            cls.reconcil_data = json.load(f)

        with open(cls.evid_path, "r", encoding="utf-8") as f:
            cls.evidence_data = json.load(f)

    def test_01_pmuy_homepage_values(self):
        """Test 1: Verify PMUY homepage values are ₹2,050 (14.2 kg) and ₹1,300 (5 kg)."""
        summary = self.reconcil_data["task_1_reconciliation_summary"]["homepage_figures_verified"]
        self.assertEqual(summary["14_2_kg_total"], 2050)
        self.assertEqual(summary["5_kg_total"], 1300)

        # Verify component breakdowns on homepage
        b14 = summary["14_2_kg_breakdown"]
        self.assertEqual(b14["cylinder_deposit"], 1700)
        self.assertEqual(b14["pressure_regulator"], 150)
        self.assertEqual(b14["lpg_hose"], 100)
        self.assertEqual(b14["consumer_card"], 25)
        self.assertEqual(b14["installation_demonstration"], 75)
        self.assertEqual(sum(b14.values()), 2050)

        b5 = summary["5_kg_breakdown"]
        self.assertEqual(b5["cylinder_deposit"], 950)
        self.assertEqual(b5["pressure_regulator"], 150)
        self.assertEqual(b5["lpg_hose"], 100)
        self.assertEqual(b5["consumer_card"], 25)
        self.assertEqual(b5["installation_demonstration"], 75)
        self.assertEqual(sum(b5.values()), 1300)

    def test_02_pmuy_faq_values(self):
        """Test 2: Verify PMUY FAQ values are ₹1,600 (14.2 kg) and ₹1,150 (5 kg)."""
        summary = self.reconcil_data["task_1_reconciliation_summary"]["faq_and_mopng_figures_verified"]
        self.assertEqual(summary["14_2_kg_total"], 1600)
        self.assertEqual(summary["5_kg_total"], 1150)

        # Verify component breakdowns on FAQ
        b14 = summary["14_2_kg_breakdown"]
        self.assertEqual(b14["cylinder_deposit"], 1250)
        self.assertEqual(b14["pressure_regulator"], 150)
        self.assertEqual(b14["lpg_hose"], 100)
        self.assertEqual(b14["consumer_card"], 25)
        self.assertEqual(b14["installation_demonstration"], 75)
        self.assertEqual(sum(b14.values()), 1600)

        b5 = summary["5_kg_breakdown"]
        self.assertEqual(b5["cylinder_deposit"], 800)
        self.assertEqual(b5["pressure_regulator"], 150)
        self.assertEqual(b5["lpg_hose"], 100)
        self.assertEqual(b5["consumer_card"], 25)
        self.assertEqual(b5["installation_demonstration"], 75)
        self.assertEqual(sum(b5.values()), 1150)

    def test_03_official_source_discrepancy_explicitly_represented(self):
        """Test 3: Verify the official source discrepancy is explicitly captured with manual review required."""
        records = self.reconcil_data["task_2_source_level_versioning"]["records"]
        self.assertGreaterEqual(len(records), 10)

        discrepancy_statuses = {r["discrepancy_status"] for r in records}
        self.assertIn("OFFICIAL_SOURCE_DISCREPANCY_ACTIVE", discrepancy_statuses)
        self.assertIn("STALE_PORTAL_PAGE", discrepancy_statuses)

        # Every record must mandate manual review
        for r in records:
            self.assertTrue(r["manual_review_required"], f"Record {r['benefit_id']} did not flag manual review!")

    def test_04_no_invented_effective_date(self):
        """Test 4: Verify no effective date is invented where official sources do not publish one."""
        records = self.reconcil_data["task_2_source_level_versioning"]["records"]
        homepage_records = [r for r in records if "homepage" in r["benefit_id"]]

        self.assertGreater(len(homepage_records), 0)
        for hr in homepage_records:
            # Must be None, not an invented date string!
            self.assertIsNone(
                hr["source_effective_date"],
                f"Invented effective date detected on homepage record: {hr['benefit_id']}"
            )
            self.assertIsNone(
                hr["policy_effective_date"],
                f"Invented policy effective date detected on homepage record: {hr['benefit_id']}"
            )

    def test_05_historical_values_preserved(self):
        """Test 5: Verify historical values ₹1,600 and ₹1,150 are preserved alongside homepage figures."""
        records = self.reconcil_data["task_2_source_level_versioning"]["records"]
        amounts_14 = {r["amount"] for r in records if r["connection_type"] == "14.2 kg" and r["component"] == "total_connection_assistance"}
        amounts_5 = {r["amount"] for r in records if r["connection_type"] == "5 kg" and r["component"] == "total_connection_assistance"}

        # Both current homepage and historical FAQ figures must coexist
        self.assertIn(2050, amounts_14)
        self.assertIn(1600, amounts_14)
        self.assertIn(1300, amounts_5)
        self.assertIn(1150, amounts_5)

    def test_06_chatbot_safety_conflicting_amounts_not_settled(self):
        """Test 6: Verify chatbot safety rules forbid claiming the discrepancy is settled."""
        chatbot_rules = self.reconcil_data["task_3_chatbot_response_safety"]
        mandatory = " ".join(chatbot_rules["mandatory_response_rules"]).lower()
        forbidden = " ".join(chatbot_rules["forbidden_hallucinations"]).lower()

        # Must mention both figures
        self.assertIn("2,050", mandatory)
        self.assertIn("1,600", mandatory)
        self.assertIn("1,300", mandatory)
        self.assertIn("1,150", mandatory)

        # Must state discrepancy is not settled / resolved
        self.assertIn("avoid claiming", mandatory)
        self.assertIn("resolved", mandatory)
        self.assertIn("distributor", mandatory)

        # Forbidden rules must prevent asserting universal settlement
        self.assertIn("sole universally confirmed", forbidden)

    def test_07_refill_subsidy_separated_from_connection_assistance(self):
        """Test 7: Verify targeted refill subsidy (₹300) is strictly separated from connection assistance."""
        chatbot_rules = self.reconcil_data["task_3_chatbot_response_safety"]
        mandatory = " ".join(chatbot_rules["mandatory_response_rules"]).lower()
        forbidden = " ".join(chatbot_rules["forbidden_hallucinations"]).lower()

        # Must explicitly mention separation of ₹300 refill subsidy
        self.assertIn("300", mandatory)
        self.assertIn("refill subsidy", mandatory)
        self.assertIn("conflating connection setup assistance with the ₹300", forbidden)

    def test_08_pmay_u_npv_and_release_limits_remain_correct(self):
        """Test 8: Verify PMAY-U 2.0 actuarial NPV and release limits remain correct."""
        pmay = self.reconcil_data["task_4_pmay_u_final_consistency_check"]["actuarial_and_release_parameters"]

        self.assertEqual(pmay["npv_discount_rate"], 8.5)
        self.assertEqual(pmay["maximum_npv"], 150000)
        self.assertEqual(pmay["actual_subsidy_release_ceiling"], 180000)
        self.assertEqual(pmay["subsidy_calculation_period_years"], 12)
        self.assertEqual(pmay["eligible_calculation_loan_tranche"], 800000)
        self.assertEqual(pmay["maximum_loan_amount_ceiling"], 2500000)
        self.assertEqual(pmay["maximum_property_value_ceiling"], 3500000)
        self.assertEqual(pmay["release_schedule_instalments"], 5)
        self.assertFalse(pmay["instalments_treated_as_guaranteed_equal_payments"])

        # Check release conditions
        conditions = pmay["loan_account_release_conditions"]
        self.assertTrue(any("active" in c.lower() or "standard" in c.lower() for c in conditions))
        self.assertTrue(any("50%" in c for c in conditions))

    def test_09_baseline_dataset_immutability(self):
        """Test 9: Verify SHA-256 byte-for-byte immutability across all protected baseline datasets."""
        expected_hashes = {
            "schemes.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            "schemes.backup.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            "data/raw/schemes_original.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            "data/processed/schemes_standardized.json": "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a",
            "data/processed/schemes_pilot_corrected.json": "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d",
            "data/processed/schemes_batch_1_corrected.json": "5d5a8321abcda267f8d8ed3eb12020bf0ad03fdcb0b296a029db54f6599588b3"
        }

        for path_str, exp_hash in expected_hashes.items():
            p = self.base_dir / path_str
            self.assertTrue(p.exists(), f"Protected file missing: {path_str}")
            actual_hash = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(
                actual_hash,
                exp_hash,
                f"Byte modification detected in protected file: {path_str}!"
            )


if __name__ == "__main__":
    unittest.main()
