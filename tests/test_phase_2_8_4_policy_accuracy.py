#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.4 Policy Accuracy Regression Test Suite
Role: Senior Government Policy Auditor & Python Backend Engineer

Tests:
1. PMAY-U 2.0 NPV discount rate is 8.5%
2. Maximum NPV is ₹1.50 Lakh
3. Maximum subsidy release is ₹1.80 Lakh
4. Five annual instalments are not represented as universally fixed ₹36,000 payments
5. 12-year calculation period remains distinct from the 5-instalment release schedule
6. Loan-account release conditions (>50% principal outstanding, active loan) are represented
7. PMUY ₹1,600 is not incorrectly represented as a universally current connection amount
8. First refill and stove are one-time new-connection benefits (non-recurring)
9. FY 2024-25 (12 refills) and FY 2025-26 (9 refills) historical limits remain correct
10. FY 2026-27 remains unconfirmed unless new official evidence is found (with caveat)
11. Historical policy versions are preserved in versioning registry
12. All protected baseline SHA-256 hashes remain unchanged
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestPhase284PolicyAccuracy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.corr_path = cls.base_dir / "data/reports/phase_2_8_4_final_correction.json"
        cls.evid_path = cls.base_dir / "data/reports/phase_2_8_4_evidence_matrix.json"
        cls.curr_path = cls.base_dir / "data/reports/phase_2_8_4_currentness_report.json"
        cls.vers_path = cls.base_dir / "data/reports/phase_2_8_3_policy_versioning.json"

        # Assert report files exist
        assert cls.corr_path.exists(), f"Missing deliverable: {cls.corr_path}"
        assert cls.evid_path.exists(), f"Missing deliverable: {cls.evid_path}"
        assert cls.curr_path.exists(), f"Missing deliverable: {cls.curr_path}"
        assert cls.vers_path.exists(), f"Missing deliverable: {cls.vers_path}"

        with open(cls.corr_path, "r", encoding="utf-8") as f:
            cls.correction_data = json.load(f)

        with open(cls.evid_path, "r", encoding="utf-8") as f:
            cls.evidence_data = json.load(f)

        with open(cls.curr_path, "r", encoding="utf-8") as f:
            cls.currentness_data = json.load(f)

        with open(cls.vers_path, "r", encoding="utf-8") as f:
            cls.versioning_data = json.load(f)

    def test_01_pmay_u_npv_discount_rate_is_8_point_5(self):
        """Test 1: Verify PMAY-U 2.0 NPV discount rate is exactly 8.5%."""
        pmay = self.correction_data["pmay_u_2_0_corrections"]
        self.assertEqual(pmay["npv_discount_rate"], 8.5)
        self.assertIn("8.5%", pmay["npv_discount_rate_display"])

        # Also assert against evidence matrix
        mappings = {m["parameter_name"]: m for m in self.evidence_data["evidence_mappings"]}
        self.assertIn("PMAY_U_NPV_DISCOUNT_RATE", mappings)
        self.assertEqual(mappings["PMAY_U_NPV_DISCOUNT_RATE"]["statutory_value"], 8.5)

    def test_02_pmay_u_maximum_npv_is_1_point_50_lakh(self):
        """Test 2: Verify PMAY-U 2.0 maximum Net Present Value (NPV) is ₹1.50 Lakh."""
        pmay = self.correction_data["pmay_u_2_0_corrections"]
        self.assertEqual(pmay["maximum_npv"], 150000)
        self.assertIn("1.50", pmay["maximum_npv_display"])

        # Ensure NPV ceiling is not conflated with release ceiling
        self.assertNotEqual(pmay["maximum_npv"], 180000)

        # Assert in evidence matrix
        mappings = {m["parameter_name"]: m for m in self.evidence_data["evidence_mappings"]}
        self.assertEqual(mappings["PMAY_U_MAXIMUM_NPV"]["statutory_value"], 150000)

    def test_03_pmay_u_maximum_subsidy_release_is_1_point_80_lakh(self):
        """Test 3: Verify PMAY-U 2.0 actual subsidy release ceiling is ₹1.80 Lakh."""
        pmay = self.correction_data["pmay_u_2_0_corrections"]
        self.assertEqual(pmay["actual_subsidy_release_ceiling"], 180000)
        self.assertIn("1.80", pmay["actual_subsidy_release_ceiling_display"])

        # Ensure release ceiling is not conflated with NPV ceiling
        self.assertNotEqual(pmay["actual_subsidy_release_ceiling"], 150000)

        # Assert in evidence matrix
        mappings = {m["parameter_name"]: m for m in self.evidence_data["evidence_mappings"]}
        self.assertEqual(mappings["PMAY_U_ACTUAL_SUBSIDY_RELEASE_CEILING"]["statutory_value"], 180000)

    def test_04_five_annual_instalments_not_universally_fixed_36000(self):
        """Test 4: Verify five annual instalments are not represented as universally fixed ₹36,000 payments."""
        schedule = self.correction_data["pmay_u_2_0_corrections"]["subsidy_release_schedule"]

        self.assertEqual(schedule["number_of_annual_instalments"], 5)
        self.assertTrue(schedule["universal_fixed_instalment_assertion_removed"])
        self.assertFalse(schedule["guaranteed_36000_per_instalment"])
        self.assertIn("dependent on the applicable calculation", schedule["actual_beneficiary_subsidy_determination"])

    def test_05_calculation_period_distinct_from_release_schedule(self):
        """Test 5: Verify 12-year calculation period remains distinct from the 5-instalment release schedule."""
        pmay = self.correction_data["pmay_u_2_0_corrections"]
        distinctions = pmay["critical_policy_distinctions"]

        # Calculation tenure is up to 12 years
        self.assertEqual(pmay["subsidy_calculation_period_years"], 12)
        # Release schedule is 5 annual instalments
        self.assertEqual(pmay["subsidy_release_schedule"]["number_of_annual_instalments"], 5)

        # Assert mathematical distinction
        self.assertNotEqual(
            pmay["subsidy_calculation_period_years"],
            pmay["subsidy_release_schedule"]["number_of_annual_instalments"]
        )

        # Check explicit distinction dictionary
        self.assertEqual(distinctions["distinction_3_subsidy_calculation_period"]["value"], 12)
        self.assertEqual(distinctions["distinction_4_subsidy_release_schedule"]["value"], 5)

    def test_06_loan_account_release_conditions_represented(self):
        """Test 6: Verify loan-account release conditions (active loan, >50% principal outstanding) are enforced."""
        schedule = self.correction_data["pmay_u_2_0_corrections"]["subsidy_release_schedule"]
        conditions = schedule["release_conditions"]

        # Must specify active / standard loan account
        self.assertTrue(any("active" in c.lower() or "standard" in c.lower() or "non-npa" in c.lower() for c in conditions))
        # Must specify principal outstanding exceeding 50%
        self.assertTrue(any("50%" in c and "outstanding" in c.lower() for c in conditions))

    def test_07_pmuy_1600_not_represented_as_universally_current(self):
        """Test 7: Verify PMUY ₹1,600 is not incorrectly represented as a universally current connection amount."""
        pmuy = self.correction_data["pmuy_connection_assistance_corrections"]

        self.assertTrue(pmuy["universal_1600_assertion_removed"])
        breakdown = pmuy["connection_assistance_breakdown"]

        # 14.2 kg breakdown verification
        b14 = breakdown["14_2_kg_connection"]
        self.assertEqual(b14["statutory_baseline_total"], 1600)
        self.assertEqual(b14["cylinder_security_deposit"], 1250)
        self.assertEqual(b14["pressure_regulator"], 150)
        self.assertEqual(b14["lpg_hose"], 100)
        self.assertEqual(b14["domestic_gas_consumer_card_dgcc"], 25)
        self.assertEqual(b14["installation_and_demonstration_charges"], 75)
        # Verify components sum to statutory baseline
        self.assertEqual(1250 + 150 + 100 + 25 + 75, 1600)

        # 5 kg breakdown verification
        b5 = breakdown["5_kg_connection"]
        self.assertEqual(b5["statutory_baseline_total"], 1150)
        self.assertEqual(b5["cylinder_security_deposit"], 800)
        self.assertEqual(b5["pressure_regulator"], 150)
        self.assertEqual(b5["lpg_hose"], 100)
        self.assertEqual(b5["domestic_gas_consumer_card_dgcc"], 25)
        self.assertEqual(b5["installation_and_demonstration_charges"], 75)
        # Verify components sum to statutory baseline
        self.assertEqual(800 + 150 + 100 + 25 + 75, 1150)

        # Assert conflict/discrepancy quarantine is logged
        quarantine = pmuy["portal_conflict_and_discrepancy_quarantine"]
        self.assertTrue(quarantine["conflict_detected"])

    def test_08_first_refill_and_stove_are_one_time_benefits(self):
        """Test 8: Verify first refill and stove are represented as one-time new-connection benefits."""
        pmuy = self.correction_data["pmuy_connection_assistance_corrections"]
        one_time = pmuy["one_time_new_connection_benefits"]

        # First refill is one-time, not recurring
        self.assertEqual(one_time["free_first_lpg_refill"]["classification"], "ONE_TIME_NEW_CONNECTION_BENEFIT")
        self.assertFalse(one_time["free_first_lpg_refill"]["is_recurring"])

        # Stove is one-time, not recurring
        self.assertEqual(one_time["free_stove_hotplate"]["classification"], "ONE_TIME_NEW_CONNECTION_BENEFIT")
        self.assertFalse(one_time["free_stove_hotplate"]["is_recurring"])

    def test_09_historical_refill_limits_remain_correct(self):
        """Test 9: Verify FY 2024-25 (12 refills) and FY 2025-26 (9 refills) limits remain correct."""
        curr = self.currentness_data["pmuy_subsidy_currentness_evaluation"]["financial_year_records"]

        # FY 2024-25
        fy24 = curr["fy_2024_25"]
        self.assertEqual(fy24["subsidy_amount_inr"], 300)
        self.assertEqual(fy24["refill_limit"], 12)
        self.assertEqual(fy24["verification_status"], "VERIFIED_EXPIRED_HISTORICAL_POLICY")

        # FY 2025-26
        fy25 = curr["fy_2025_26"]
        self.assertEqual(fy25["subsidy_amount_inr"], 300)
        self.assertEqual(fy25["refill_limit"], 9)
        self.assertEqual(fy25["verification_status"], "VERIFIED_EXPIRED_HISTORICAL_POLICY")

    def test_10_fy_2026_27_remains_unconfirmed_with_methodological_caveat(self):
        """Test 10: Verify FY 2026-27 is CURRENTNESS_UNCONFIRMED and caveat notes lack of evidence != absence."""
        curr_eval = self.currentness_data["pmuy_subsidy_currentness_evaluation"]
        fy26 = curr_eval["financial_year_records"]["fy_2026_27"]

        self.assertEqual(fy26["verification_status"], "CURRENTNESS_UNCONFIRMED")
        self.assertIsNone(fy26["subsidy_amount_inr"])
        self.assertIsNone(fy26["refill_limit"])

        # Assert search methodology is recorded
        methodology = curr_eval["search_methodology"]
        self.assertGreaterEqual(len(methodology["sources_searched"]), 4)
        self.assertEqual(curr_eval["evaluation_date"], "2026-11-29")

        # Assert methodological caveat that failure to find extension is NOT proof of non-existence
        caveat = curr_eval["methodological_caveat"]
        self.assertIn("NOT proof", caveat)

    def test_11_historical_policy_versions_preserved(self):
        """Test 11: Verify historical policy versions are intact in the versioning registry."""
        versions = self.versioning_data["policy_versions"]
        self.assertGreaterEqual(len(versions), 10)

        benefit_ids = [v["benefit_id"] for v in versions]
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy24_25", benefit_ids)
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy25_26", benefit_ids)
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy26_27", benefit_ids)
        self.assertIn("pmay_u_interest_subsidy_scheme_iss", benefit_ids)

    def test_12_protected_baseline_sha256_immutability(self):
        """Test 12: Verify all 6 protected baseline datasets remain byte-for-byte immutable."""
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
                f"Byte-level modification detected in protected file: {path_str}!"
            )


if __name__ == "__main__":
    unittest.main()
