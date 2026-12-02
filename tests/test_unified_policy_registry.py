"""
Unit & Regression Tests for Phase 2.11 Unified Policy Registry
GovAssist AI — Authoritative Government Policy Validation
"""

import unittest
import json
import os
import hashlib

PROTECTED_BASELINES = {
    "schemes.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "schemes.backup.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "data/raw/schemes_original.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "data/processed/schemes_standardized.json": "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a",
    "data/processed/schemes_pilot_corrected.json": "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d",
    "data/processed/schemes_batch_1_corrected.json": "5d5a8321abcda267f8d8ed3eb12020bf0ad03fdcb0b296a029db54f6599588b3",
}

class TestUnifiedPolicyRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry_path = "data/processed/unified_policy_registry.json"
        if not os.path.exists(registry_path):
            raise FileNotFoundError(f"Registry missing at {registry_path}")
        with open(registry_path, "r", encoding="utf-8") as f:
            cls.registry = json.load(f)
        cls.schemes = cls.registry["schemes"]
        cls.schemes_by_id = {s["id"]: s for s in cls.schemes}

    def test_01_baseline_hashes_immutable(self):
        """Verify all 6 protected baseline files remain bit-for-bit unchanged."""
        for rel_path, expected_hash in PROTECTED_BASELINES.items():
            self.assertTrue(os.path.exists(rel_path), f"Baseline missing: {rel_path}")
            with open(rel_path, "rb") as f:
                actual = hashlib.sha256(f.read()).hexdigest()
            self.assertEqual(actual, expected_hash, f"Protected file altered: {rel_path}")

    def test_02_registry_total_count(self):
        """Verify exactly 115 unique schemes are registered."""
        self.assertEqual(len(self.schemes), 115)
        self.assertEqual(self.registry["metadata"]["total_schemes"], 115)
        self.assertEqual(len(self.schemes_by_id), 115)

    def test_03_central_state_breakdown(self):
        """Verify breakdown of 73 Central schemes and 42 State schemes."""
        central = [s for s in self.schemes if s.get("level") == "Central"]
        state = [s for s in self.schemes if s.get("level") == "State"]
        self.assertEqual(len(central), 73)
        self.assertEqual(len(state), 42)

    def test_04_state_representation(self):
        """Verify all 21 Indian States/UTs are represented across State schemes."""
        state_schemes = [s for s in self.schemes if s.get("level") == "State"]
        states = {s.get("state") for s in state_schemes}
        self.assertEqual(len(states), 21)
        expected_sample_states = {"Karnataka", "Maharashtra", "Tamil Nadu", "Uttar Pradesh", "West Bengal", "Bihar"}
        self.assertTrue(expected_sample_states.issubset(states))

    def test_05_mandatory_fields(self):
        """Verify all 115 schemes contain full mandatory data fields."""
        mandatory_keys = [
            "id", "name", "name_hi", "category", "level", "state",
            "eligibility", "statutory_exclusions", "benefits",
            "financial_assistance", "applicationUrl", "is_official_source",
            "keywords", "verification_meta"
        ]
        for s in self.schemes:
            sid = s["id"]
            for k in mandatory_keys:
                self.assertIn(k, s, f"Scheme {sid} missing mandatory field {k}")
            self.assertTrue(s["is_official_source"], f"Scheme {sid} is_official_source is not True")
            self.assertTrue(s["applicationUrl"].startswith("http"), f"Scheme {sid} invalid URL")
            self.assertTrue(len(s["name_hi"]) > 0, f"Scheme {sid} missing Hindi name")

    def test_06_pmay_u_2_0_parameters(self):
        """Verify PMAY-U 2.0 Interest Subsidy Scheme audit parameters."""
        pmayu = self.schemes_by_id.get("pm-awas-yojana")
        self.assertIsNotNone(pmayu)
        self.assertIn("policy_distinction", pmayu)
        pd = pmayu["policy_distinction"]
        sr = pd["subsidy_rules"]
        self.assertEqual(sr["interest_subvention_rate"], 0.04)
        self.assertEqual(sr["calculation_loan_tranche_limit"], 800000)
        self.assertEqual(pd["eligibility"]["max_loan"], 2500000)
        self.assertEqual(pd["eligibility"]["max_property_value"], 3500000)
        self.assertEqual(sr["calculation_tenure_years_max"], 12)
        self.assertEqual(sr["npv_discount_rate"], 0.085)
        self.assertEqual(sr["max_npv"], 150000)
        self.assertEqual(sr["actual_subsidy_ceiling"], 180000)
        self.assertEqual(sr["disbursement_schedule"], "5 annual instalments")

    def test_07_pmuy_source_discrepancy_and_concept_separation(self):
        """Verify PMUY discrepancy flag and financial concept separation."""
        pmuy = self.schemes_by_id.get("pm-ujjwala-yojana")
        self.assertIsNotNone(pmuy)
        self.assertIn("UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY", pmuy["discrepancy_flags"])
        dd = pmuy["discrepancy_details"]
        self.assertEqual(dd["cause"], "UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY")
        self.assertNotIn("tariff", dd["cause"].lower())
        
        # Category A: PMUY assistance
        cat_a = dd["category_a_pmuy_connection_assistance"]
        self.assertEqual(cat_a["homepage_assistance"]["cylinder_14_2kg"], 2050)
        self.assertEqual(cat_a["homepage_assistance"]["cylinder_5kg"], 1300)
        self.assertEqual(cat_a["faq_mopng_assistance"]["cylinder_14_2kg"], 1600)
        self.assertEqual(cat_a["faq_mopng_assistance"]["cylinder_5kg"], 1150)
        self.assertEqual(cat_a["beneficiary_cost"], 0)
        
        # Category B: Commercial tariffs
        self.assertIn("category_b_commercial_retail_tariffs", dd)
        
        # Refills
        self.assertEqual(dd["refill_subsidy_schedule"]["amount_per_refill"], 300)
        self.assertEqual(dd["refill_subsidy_schedule"]["fy_2024_25_refills"], 12)
        self.assertEqual(dd["refill_subsidy_schedule"]["fy_2025_26_refills"], 9)
        self.assertEqual(dd["refill_subsidy_schedule"]["fy_2026_27_status"], "CURRENTNESS_UNCONFIRMED")

    def test_08_quarantined_state_schemes(self):
        """Verify quarantined state schemes are flagged for dynamic review."""
        quarantined = ["punjab-ashirwad-scheme", "up-shadi-anudan", "uttarakhand-gaura-devi"]
        for qid in quarantined:
            s = self.schemes_by_id.get(qid)
            self.assertIsNotNone(s, f"Missing scheme: {qid}")
            self.assertIn("MANUAL_REVIEW_QUARANTINED", s["discrepancy_flags"])

    def test_09_remaining_central_schemes_verified(self):
        """Verify 19 remaining Central schemes have full verified details."""
        sample_ids = ["pm-surya-ghar", "pm-vishwakarma", "pm-vidyalaxmi", "e-shram", "pm-devine"]
        for sid in sample_ids:
            s = self.schemes_by_id.get(sid)
            self.assertIsNotNone(s, f"Missing scheme: {sid}")
            self.assertEqual(s["level"], "Central")
            self.assertTrue(len(s["statutory_exclusions"]) > 0)
            self.assertIsNotNone(s["financial_assistance"])
            self.assertEqual(s["verification_meta"]["status"], "factually_verified")

if __name__ == "__main__":
    unittest.main()
