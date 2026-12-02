#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.6 PMUY Classification & Evidence Correction Test Suite
Role: Senior Government Policy Auditor & Python Backend Architect

Tests:
1. Both official homepage values are preserved (₹2,050 and ₹1,300)
2. Both official FAQ values are preserved (₹1,600 and ₹1,150)
3. Discrepancy cause is marked UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY
4. No OMC tariff increase explanation is asserted without evidence
5. Commercial tariffs and PMUY government assistance are separate categories
6. No effective date is invented (None where unestablished)
7. Existing PMAY-U policy values remain unchanged
8. Chatbot safety behavior enforces non-conflation and deposit-free explanation
9. Protected baseline SHA-256 hashes remain unchanged
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestPhase286Classification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.report_path = cls.base_dir / "data/reports/phase_2_8_6_classification_correction.json"

        assert cls.report_path.exists(), f"Missing report: {cls.report_path}"

        with open(cls.report_path, "r", encoding="utf-8") as f:
            cls.report_data = json.load(f)

    def test_01_both_official_homepage_values_preserved(self):
        """Test 1: Verify both official homepage values (₹2,050 and ₹1,300) are preserved with breakdowns."""
        cat_a = self.report_data["task_2_separation_of_financial_concepts"]["category_a_pmuy_government_connection_assistance"]
        hp = cat_a["preserved_official_figures"]["homepage_display"]

        # 14.2 kg connection
        c14 = hp["connection_14_2_kg"]
        self.assertEqual(c14["total_amount"], 2050)
        self.assertEqual(c14["cylinder_deposit"], 1700)
        self.assertEqual(c14["pressure_regulator"], 150)
        self.assertEqual(c14["lpg_hose"], 100)
        self.assertEqual(c14["consumer_card"], 25)
        self.assertEqual(c14["installation_demonstration"], 75)
        self.assertEqual(1700 + 150 + 100 + 25 + 75, 2050)

        # 5 kg connection
        c5 = hp["connection_5_kg"]
        self.assertEqual(c5["total_amount"], 1300)
        self.assertEqual(c5["cylinder_deposit"], 950)
        self.assertEqual(c5["pressure_regulator"], 150)
        self.assertEqual(c5["lpg_hose"], 100)
        self.assertEqual(c5["consumer_card"], 25)
        self.assertEqual(c5["installation_demonstration"], 75)
        self.assertEqual(950 + 150 + 100 + 25 + 75, 1300)

    def test_02_both_official_faq_values_preserved(self):
        """Test 2: Verify both official FAQ values (₹1,600 and ₹1,150) are preserved with breakdowns."""
        cat_a = self.report_data["task_2_separation_of_financial_concepts"]["category_a_pmuy_government_connection_assistance"]
        faq = cat_a["preserved_official_figures"]["faq_and_mopng_display"]

        # 14.2 kg connection
        c14 = faq["connection_14_2_kg"]
        self.assertEqual(c14["total_amount"], 1600)
        self.assertEqual(c14["cylinder_deposit"], 1250)
        self.assertEqual(c14["pressure_regulator"], 150)
        self.assertEqual(c14["lpg_hose"], 100)
        self.assertEqual(c14["consumer_card"], 25)
        self.assertEqual(c14["installation_demonstration"], 75)
        self.assertEqual(1250 + 150 + 100 + 25 + 75, 1600)

        # 5 kg connection
        c5 = faq["connection_5_kg"]
        self.assertEqual(c5["total_amount"], 1150)
        self.assertEqual(c5["cylinder_deposit"], 800)
        self.assertEqual(c5["pressure_regulator"], 150)
        self.assertEqual(c5["lpg_hose"], 100)
        self.assertEqual(c5["consumer_card"], 25)
        self.assertEqual(c5["installation_demonstration"], 75)
        self.assertEqual(800 + 150 + 100 + 25 + 75, 1150)

    def test_03_discrepancy_cause_marked_unresolved(self):
        """Test 3: Verify the discrepancy cause is recorded as UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY."""
        task1 = self.report_data["task_1_causal_explanation_correction"]
        self.assertEqual(task1["recorded_discrepancy_cause"], "UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY")

        cat_a = self.report_data["task_2_separation_of_financial_concepts"]["category_a_pmuy_government_connection_assistance"]
        self.assertEqual(cat_a["discrepancy_classification"], "UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY")

    def test_04_no_omc_tariff_increase_causal_assertion(self):
        """Test 4: Verify the unsupported OMC tariff increase explanation was removed and downgraded."""
        task1 = self.report_data["task_1_causal_explanation_correction"]
        self.assertTrue(task1["unsupported_causal_assertion_removed"])
        self.assertEqual(task1["correction_decision"], "REMOVED_AND_DOWNGRADED")
        self.assertIn("OMC cylinder deposit tariff increases", task1["prior_assertion_evaluated"])

        # Check forbidden hallucinations prevent asserting this causal link
        forbidden = " ".join(self.report_data["task_3_chatbot_response_safety"]["forbidden_hallucinations"]).lower()
        self.assertIn("caused by omc cylinder deposit tariff increases", forbidden)

    def test_05_commercial_tariffs_and_pmuy_assistance_are_separate(self):
        """Test 5: Verify commercial tariffs and PMUY government assistance are separate categories."""
        task2 = self.report_data["task_2_separation_of_financial_concepts"]
        self.assertTrue(task2["concept_separation_enforced"])

        cat_a = task2["category_a_pmuy_government_connection_assistance"]
        cat_b = task2["category_b_ordinary_commercial_lpg_connection_tariffs"]

        self.assertEqual(cat_a["category_id"], "PMUY_GOVERNMENT_CONNECTION_ASSISTANCE")
        self.assertEqual(cat_b["category_id"], "COMMERCIAL_LPG_CONNECTION_TARIFFS")
        self.assertTrue(cat_a["commercial_tariff_proxy_prohibited"])

        # PMUY beneficiary obligation is 100% deposit-free without payment to distributor
        self.assertIn("deposit-free", cat_a["beneficiary_financial_obligation"].lower())
        self.assertIn("without paying the distributor", cat_a["beneficiary_financial_obligation"].lower())

    def test_06_no_effective_date_invented(self):
        """Test 6: Verify no effective dates are invented and formal supersession is not asserted."""
        cat_a = self.report_data["task_2_separation_of_financial_concepts"]["category_a_pmuy_government_connection_assistance"]
        hp = cat_a["preserved_official_figures"]["homepage_display"]
        faq = cat_a["preserved_official_figures"]["faq_and_mopng_display"]

        self.assertIsNone(hp["source_effective_date"])
        self.assertIsNone(hp["policy_effective_date"])
        self.assertIsNone(faq["source_effective_date"])
        self.assertIsNone(faq["policy_effective_date"])
        self.assertFalse(cat_a["formal_supersession_asserted"])

    def test_07_existing_pmay_u_policy_values_unchanged(self):
        """Test 7: Verify PMAY-U 2.0 actuarial NPV, discount rate, and release parameters remain unchanged."""
        pmay = self.report_data["task_4_pmay_u_2_0_consistency_verification"]["actuarial_and_release_parameters"]

        self.assertEqual(pmay["npv_discount_rate"], 8.5)
        self.assertEqual(pmay["maximum_npv"], 150000)
        self.assertEqual(pmay["actual_subsidy_release_ceiling"], 180000)
        self.assertEqual(pmay["subsidy_calculation_period_years"], 12)
        self.assertEqual(pmay["eligible_calculation_loan_tranche"], 800000)
        self.assertEqual(pmay["maximum_loan_amount_ceiling"], 2500000)
        self.assertEqual(pmay["maximum_property_value_ceiling"], 3500000)
        self.assertEqual(pmay["release_schedule_instalments"], 5)
        self.assertFalse(pmay["guaranteed_equal_payments"])

        conditions = pmay["loan_account_release_conditions"]
        self.assertTrue(any("active" in c.lower() or "standard" in c.lower() for c in conditions))
        self.assertTrue(any("50%" in c for c in conditions))

    def test_08_chatbot_safety_and_non_conflation(self):
        """Test 8: Verify chatbot behavior mandates explaining deposit-free nature and non-conflation."""
        rules = self.report_data["task_3_chatbot_response_safety"]
        mandatory = " ".join(rules["mandatory_response_structure"]).lower()
        forbidden = " ".join(rules["forbidden_hallucinations"]).lower()

        # Mandatory elements
        self.assertIn("2,050", mandatory)
        self.assertIn("1,300", mandatory)
        self.assertIn("1,600", mandatory)
        self.assertIn("1,150", mandatory)
        self.assertIn("unresolved_official_source_discrepancy", mandatory)
        self.assertIn("deposit-free", mandatory)
        self.assertIn("without paying the distributor", mandatory)
        self.assertIn("commercial lpg connection", mandatory)
        self.assertIn("300", mandatory)

        # Forbidden hallucinations
        self.assertIn("omc cylinder deposit tariff increases", forbidden)
        self.assertIn("formally supersedes", forbidden)
        self.assertIn("inventing an effective date", forbidden)

    def test_09_protected_baseline_sha256_immutability(self):
        """Test 9: Verify all 6 protected baseline datasets remain byte-for-byte immutable."""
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
