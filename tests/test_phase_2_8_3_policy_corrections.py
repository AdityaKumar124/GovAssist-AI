#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.3 Policy Corrections & Versioning Test Suite
Role: Senior Government Policy Auditor, Evidence Engineer & Python Backend Architect

Tests:
1. PMAY-U 2.0 first ₹8 Lakh subsidy calculation basis (strict loan tranche ceiling vs ₹25L total loan)
2. PMAY-U 2.0 up-to-12-year subsidy calculation tenure (vs 5-year payout schedule)
3. PMAY-U 2.0 five annual instalments release schedule (5 x ₹36,000 = ₹1,80,000 via DBT)
4. PMUY FY 2024-25 refill limit (up to 12 refills, CCEA March 7, 2024)
5. PMUY FY 2025-26 refill limit (up to 9 refills, Cabinet August 8, 2025, PIB PRID 2154132)
6. PMUY historical vs currentness status (expired historical vs active statutory benefits)
7. No unsupported FY 2026-27 extension (flagged strictly as CURRENTNESS_UNCONFIRMED)
8. Historical policy versions preserved (complete 11-field schema, non-destructive versioning)
9. Baseline dataset immutability (SHA-256 hash byte-for-byte immutability across all baseline datasets)
10. Chatbot safety guardrails & canonical QA structures
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestPhase283PolicyCorrections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.corr_path = cls.base_dir / "data/reports/phase_2_8_3_policy_correction.json"
        cls.vers_path = cls.base_dir / "data/reports/phase_2_8_3_policy_versioning.json"

        # Assert report files exist
        assert cls.corr_path.exists(), f"Missing deliverable: {cls.corr_path}"
        assert cls.vers_path.exists(), f"Missing deliverable: {cls.vers_path}"

        with open(cls.corr_path, "r", encoding="utf-8") as f:
            cls.correction_data = json.load(f)

        with open(cls.vers_path, "r", encoding="utf-8") as f:
            cls.versioning_data = json.load(f)

    def test_01_pmay_u_first_8_lakh_calculation_basis(self):
        """Test 1: Verify PMAY-U 2.0 4% interest subsidy applies strictly to first ₹8 Lakh tranche only."""
        iss = self.correction_data["task_1_pmay_u_2_0_interest_subsidy_correction"]["interest_subsidy_scheme_iss"]

        # Eligible loan ceiling is ₹25 Lakh
        self.assertEqual(iss["eligible_loan_amount_ceiling"], 2500000)
        # Property value ceiling is ₹35 Lakh
        self.assertEqual(iss["property_value_ceiling"], 3500000)
        # Subsidy calculation basis is strictly first ₹8 Lakh
        self.assertEqual(iss["subsidy_calculation_loan_basis"], 800000)
        # Interest subvention rate is 4.0%
        self.assertEqual(iss["interest_subvention_rate"], 4.0)
        # Maximum subsidy is ₹1.80 Lakh
        self.assertEqual(iss["maximum_subsidy_amount"], 180000)

        # Anti-hallucination check: 4% on full ₹25 Lakh over 5 years is ₹5,00,000, which must be strictly rejected
        erroneous_subsidy_on_full_loan = 2500000 * 0.04 * 5
        self.assertNotEqual(iss["maximum_subsidy_amount"], erroneous_subsidy_on_full_loan)
        self.assertIn("first ₹8", iss["subsidy_calculation_loan_basis_display"].lower())

    def test_02_pmay_u_up_to_12_year_subsidy_period(self):
        """Test 2: Verify PMAY-U 2.0 subsidy calculation tenure is up to 12 years (not 5 years)."""
        iss = self.correction_data["task_1_pmay_u_2_0_interest_subsidy_correction"]["interest_subsidy_scheme_iss"]

        # Tenure is up to 12 years
        self.assertEqual(iss["subsidy_calculation_tenure_years"], 12)
        self.assertIn("12 years", iss["subsidy_calculation_tenure_display"])

        # Must explicitly distinguish calculation tenure from 5-year disbursement
        self.assertNotEqual(iss["subsidy_calculation_tenure_years"], 5)
        self.assertIn("up to 12 years", iss["critical_tenure_vs_disbursement_distinction"].lower())

    def test_03_pmay_u_five_annual_instalments_release_schedule(self):
        """Test 3: Verify PMAY-U 2.0 release schedule is 5 equal annual instalments of ₹36,000."""
        iss = self.correction_data["task_1_pmay_u_2_0_interest_subsidy_correction"]["interest_subsidy_scheme_iss"]

        # 5 equal annual instalments
        self.assertEqual(iss["disbursement_total_instalments"], 5)
        self.assertEqual(iss["disbursement_annual_instalment_amount"], 36000)

        # Total released across 5 instalments must equal maximum subsidy (5 * 36,000 = 1,80,000)
        total_released = iss["disbursement_total_instalments"] * iss["disbursement_annual_instalment_amount"]
        self.assertEqual(total_released, iss["maximum_subsidy_amount"])
        self.assertIn("5 equal annual instalments", iss["disbursement_release_schedule"])

    def test_04_pmuy_fy_2024_25_refill_limit(self):
        """Test 4: Verify PMUY FY 2024-25 subsidy is ₹300 for up to 12 refills under CCEA sanction."""
        history = self.correction_data["task_2_pmuy_subsidy_history_and_currentness"]["targeted_cylinder_subsidy_history"]
        fy24 = history["fy_2024_25"]

        self.assertEqual(fy24["financial_year"], "2024-25")
        self.assertEqual(fy24["amount"], 300)
        self.assertEqual(fy24["refill_cap_per_year"], 12)
        self.assertEqual(fy24["effective_from"], "2024-04-01")
        self.assertEqual(fy24["effective_until"], "2025-03-31")
        self.assertIn("Cabinet Committee on Economic Affairs", fy24["sanctioning_authority"])
        self.assertEqual(fy24["sanction_date"], "2024-03-07")

    def test_05_pmuy_fy_2025_26_refill_limit(self):
        """Test 5: Verify PMUY FY 2025-26 subsidy is ₹300 for up to 9 refills per Cabinet Aug 8, 2025."""
        history = self.correction_data["task_2_pmuy_subsidy_history_and_currentness"]["targeted_cylinder_subsidy_history"]
        fy25 = history["fy_2025_26"]

        self.assertEqual(fy25["financial_year"], "2025-26")
        self.assertEqual(fy25["amount"], 300)
        # Modified refill cap: 9 refills per year (not 12!)
        self.assertEqual(fy25["refill_cap_per_year"], 9)
        self.assertEqual(fy25["effective_from"], "2025-04-01")
        self.assertEqual(fy25["effective_until"], "2026-03-31")
        self.assertEqual(fy25["sanction_date"], "2025-08-08")
        self.assertEqual(fy25["official_source"], "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2154132")
        self.assertTrue(any("942" in q for q in fy25["parliamentary_evidence"]))
        self.assertTrue(any("3491" in q for q in fy25["parliamentary_evidence"]))

    def test_06_pmuy_historical_vs_currentness_status(self):
        """Test 6: Verify PMUY historical subsidies are expired while deposit waiver remains active."""
        pmuy_task = self.correction_data["task_2_pmuy_subsidy_history_and_currentness"]
        permanent = pmuy_task["permanent_statutory_benefits"]
        history = pmuy_task["targeted_cylinder_subsidy_history"]

        # Permanent benefits remain active
        self.assertEqual(permanent["permanency_status"], "ACTIVE_STATUTORY_POLICY")
        self.assertEqual(permanent["connection_deposit_waiver"], 1600)

        # FY 2024-25 and FY 2025-26 are expired historical policies
        self.assertEqual(history["fy_2024_25"]["currentness_status"], "EXPIRED_HISTORICAL_POLICY")
        self.assertEqual(history["fy_2025_26"]["currentness_status"], "EXPIRED_HISTORICAL_POLICY")

    def test_07_no_unsupported_fy_2026_27_extension(self):
        """Test 7: Verify FY 2026-27 has no unsupported extension and is CURRENTNESS_UNCONFIRMED."""
        history = self.correction_data["task_2_pmuy_subsidy_history_and_currentness"]["targeted_cylinder_subsidy_history"]
        fy26 = history["fy_2026_27"]

        self.assertEqual(fy26["currentness_status"], "CURRENTNESS_UNCONFIRMED")
        self.assertIsNone(fy26["amount"])
        self.assertIsNone(fy26["refill_cap_per_year"])
        self.assertIn("must NOT be presented as a confirmed active benefit", fy26["consumer_advisory_guardrail"])

    def test_08_historical_policy_versions_preserved(self):
        """Test 8: Verify policy versioning registry preserves all versions with mandatory 11-field schema."""
        required_fields = [
            "scheme_id",
            "benefit_id",
            "amount",
            "unit",
            "financial_year",
            "effective_from",
            "effective_until",
            "official_source",
            "issuing_authority",
            "verification_date",
            "currentness_status"
        ]

        versions = self.versioning_data["policy_versions"]
        self.assertGreaterEqual(len(versions), 10, "Policy versions registry must contain at least 10 versions")

        benefit_ids = [v["benefit_id"] for v in versions]
        # Assert non-destructive presence of both PMUY versions
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy24_25", benefit_ids)
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy25_26", benefit_ids)
        self.assertIn("pmuy_targeted_cylinder_subsidy_fy26_27", benefit_ids)
        self.assertIn("pmay_u_interest_subsidy_scheme_iss", benefit_ids)

        # Verify all 11 fields exist in each version
        for v in versions:
            for field in required_fields:
                self.assertIn(field, v, f"Policy version {v.get('benefit_id')} missing field: {field}")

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
                f"Byte modification detected in protected dataset: {path_str}!"
            )

    def test_10_chatbot_safety_guardrails(self):
        """Test 10: Verify chatbot safety guardrails and anti-hallucination rules for PMUY and PMAY-U."""
        guardrails = self.correction_data["task_4_chatbot_safety_and_guardrails"]

        pmuy_rules = guardrails["pmuy_chatbot_safety_rules"]
        self.assertIn("How much LPG subsidy", pmuy_rules["canonical_user_query"])
        self.assertGreaterEqual(len(pmuy_rules["mandatory_response_structure"]), 3)
        self.assertGreaterEqual(len(pmuy_rules["forbidden_hallucinations"]), 3)

        pmay_rules = guardrails["pmay_u_chatbot_safety_rules"]
        self.assertIn("interest subsidy under PMAY-U", pmay_rules["canonical_user_query"])
        self.assertGreaterEqual(len(pmay_rules["mandatory_response_structure"]), 5)
        self.assertGreaterEqual(len(pmay_rules["forbidden_hallucinations"]), 2)


if __name__ == "__main__":
    unittest.main()
