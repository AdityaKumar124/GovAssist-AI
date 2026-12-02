#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.10 State Government Schemes Verification Test Suite
Role: Senior Government Policy Data Auditor & Python QA Engineer

Tests:
1. Exact coverage of 42 state schemes across 21 Indian States and UTs
2. Level is strictly 'state' and state attribute is valid
3. Domicile restrictions are strictly state-specific (no central dilution)
4. Karnataka Gruha Lakshmi: ₹2,000/month (₹24,000/yr) for female head of household
5. Karnataka Yuva Nidhi: ₹3,000/month (degree), ₹1,500/month (diploma) for unemployed youth
6. Maharashtra Ladki Bahin: ₹1,500/month (₹18,000/yr), max income ₹2.50 Lakh
7. Maharashtra MJPJAY: ₹5.00 Lakh cashless cover per family per annum
8. Andhra Pradesh Aarogyasri: ₹25.00 Lakh health coverage ceiling
9. Jharkhand Abua Awas Yojana: ₹2.00 Lakh house grant + MGNREGA + toilet = ₹2.38 Lakh
10. Bihar Mukhyamantri Kanya Utthan: ₹50,000 graduation grant, ₹25,000 intermediate grant
11. Bihar Student Credit Card: education loan up to ₹4.00 Lakh (1% female, 4% male)
12. West Bengal Lakshmir Bhandar: ₹1,200/month (SC/ST), ₹1,000/month (General/OBC)
13. State source registry completeness across 21 States
14. Protected baseline SHA-256 hashes remain unchanged
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestStateSchemesVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.state_schemes_path = cls.base_dir / "data/processed/state_schemes.json"
        cls.source_reg_path = cls.base_dir / "data/reports/state_scheme_source_registry.json"
        cls.verif_path = cls.base_dir / "data/reports/state_scheme_verification.json"
        cls.manual_path = cls.base_dir / "data/reports/state_scheme_manual_review.json"

        assert cls.state_schemes_path.exists(), f"Missing: {cls.state_schemes_path}"
        assert cls.source_reg_path.exists(), f"Missing: {cls.source_reg_path}"
        assert cls.verif_path.exists(), f"Missing: {cls.verif_path}"
        assert cls.manual_path.exists(), f"Missing: {cls.manual_path}"

        with open(cls.state_schemes_path, "r", encoding="utf-8") as f:
            cls.schemes = {s["id"]: s for s in json.load(f)}

        with open(cls.source_reg_path, "r", encoding="utf-8") as f:
            cls.source_reg = json.load(f)

    def test_01_state_schemes_count_and_states_coverage(self):
        """Test 1: Verify exactly 42 state schemes covering 21 unique States and UTs."""
        self.assertEqual(len(self.schemes), 42, "State schemes dataset must contain exactly 42 schemes")

        unique_states = set(s["state"] for s in self.schemes.values())
        self.assertEqual(len(unique_states), 21, "Must cover exactly 21 unique Indian States and UTs")
        self.assertIn("karnataka", unique_states)
        self.assertIn("maharashtra", unique_states)
        self.assertIn("bihar", unique_states)
        self.assertIn("tamil nadu", unique_states)
        self.assertIn("west bengal", unique_states)
        self.assertIn("uttar pradesh", unique_states)
        self.assertIn("delhi", unique_states)

    def test_02_level_and_state_attribute_integrity(self):
        """Test 2: Verify all records have level='state' and non-empty valid state string."""
        for sid, s in self.schemes.items():
            self.assertEqual(s["level"], "state", f"Scheme {sid} has invalid level: {s['level']}")
            self.assertTrue(len(s.get("state", "").strip()) > 2, f"Scheme {sid} has invalid state: {s.get('state')}")
            self.assertTrue(s["is_official_source"], f"Scheme {sid} missing official source flag")

    def test_03_domicile_restrictions_state_specific(self):
        """Test 3: Verify domicile restrictions are strictly state-specific."""
        for sid, s in self.schemes.items():
            domicile = s["eligibility"]["domicile"].lower()
            state_name = s["state"].lower()
            # Domicile must reference the state name (or Delhi/NCT)
            if state_name == "delhi":
                self.assertTrue("delhi" in domicile)
            else:
                self.assertTrue(
                    state_name in domicile,
                    f"Scheme {sid} domicile '{domicile}' does not specify state '{state_name}'!"
                )

    def test_04_karnataka_gruha_lakshmi(self):
        """Test 4: Verify Karnataka Gruha Lakshmi ₹2,000/month (₹24,000/yr) for woman head of family."""
        gl = self.schemes.get("karnataka-gruha-lakshmi")
        self.assertIsNotNone(gl)
        fin = gl["financial_assistance"]

        self.assertEqual(fin["monthly_assistance"], 2000)
        self.assertEqual(fin["annual_total"], 24000)
        self.assertEqual(gl["state"], "karnataka")

    def test_05_karnataka_yuva_nidhi(self):
        """Test 5: Verify Karnataka Yuva Nidhi ₹3,000/month (degree) and ₹1,500/month (diploma)."""
        yn = self.schemes.get("karnataka-yuva-nidhi")
        self.assertIsNotNone(yn)
        fin = yn["financial_assistance"]

        self.assertEqual(fin["graduate_monthly_allowance"], 3000)
        self.assertEqual(fin["diploma_monthly_allowance"], 1500)
        self.assertEqual(fin["duration_months"], 24)

    def test_06_maharashtra_ladki_bahin(self):
        """Test 6: Verify Maharashtra Ladki Bahin ₹1,500/month (₹18,000/yr), income ceiling ₹2.50 Lakh."""
        lb = self.schemes.get("maharashtra-ladki-bahin")
        self.assertIsNotNone(lb)
        fin = lb["financial_assistance"]

        self.assertEqual(fin["monthly_assistance"], 1500)
        self.assertEqual(fin["annual_total"], 18000)
        self.assertEqual(lb["eligibility"]["maxIncome"], 250000)
        self.assertEqual(lb["eligibility"]["minAge"], 21)
        self.assertEqual(lb["eligibility"]["maxAge"], 65)

    def test_07_maharashtra_mjpjay(self):
        """Test 7: Verify Maharashtra MJPJAY cashless healthcare ceiling of ₹5.00 Lakh."""
        mjpjay = self.schemes.get("maharashtra-mpjay")
        self.assertIsNotNone(mjpjay)
        fin = mjpjay["financial_assistance"]

        self.assertEqual(fin["annual_health_cover_ceiling"], 500000)
        self.assertEqual(mjpjay["state"], "maharashtra")

    def test_08_andhra_pradesh_aarogyasri(self):
        """Test 8: Verify AP YSR Aarogyasri healthcare ceiling of ₹25.00 Lakh."""
        asri = self.schemes.get("ap-aarogyasri")
        self.assertIsNotNone(asri)
        fin = asri["financial_assistance"]

        self.assertEqual(fin["coverage_ceiling_per_family_per_year"], 2500000)
        self.assertEqual(asri["state"], "andhra pradesh")

    def test_09_jharkhand_abua_awas_yojana(self):
        """Test 9: Verify Jharkhand Abua Awas ₹2.00L house grant + MGNREGA + toilet = ₹2.38L."""
        aay = self.schemes.get("jharkhand-abua-awas")
        self.assertIsNotNone(aay)
        fin = aay["financial_assistance"]

        self.assertEqual(fin["house_construction_grant"], 200000)
        self.assertEqual(fin["mgnrega_unskilled_wage_component"], 26000)
        self.assertEqual(fin["sbm_toilet_assistance"], 12000)
        self.assertEqual(fin["total_effective_assistance"], 238000)

    def test_10_bihar_kanya_utthan(self):
        """Test 10: Verify Bihar Mukhyamantri Kanya Utthan ₹50,000 graduation and ₹25,000 12th grant."""
        ku = self.schemes.get("bihar-kanya-utthan")
        self.assertIsNotNone(ku)
        fin = ku["financial_assistance"]

        self.assertEqual(fin["graduation_incentive"], 50000)
        self.assertEqual(fin["intermediate_12th_incentive"], 25000)
        self.assertEqual(ku["state"], "bihar")

    def test_11_bihar_student_credit_card(self):
        """Test 11: Verify Bihar Student Credit Card loan up to ₹4.00 Lakh (1% female, 4% male)."""
        scc = self.schemes.get("bihar-student-credit-card")
        self.assertIsNotNone(scc)
        fin = scc["financial_assistance"]

        self.assertEqual(fin["maximum_loan_amount"], 400000)
        self.assertEqual(fin["female_interest_rate"], 1.0)
        self.assertEqual(fin["male_interest_rate"], 4.0)

    def test_12_west_bengal_lakshmir_bhandar(self):
        """Test 12: Verify WB Lakshmir Bhandar ₹1,200/mo (SC/ST) and ₹1,000/mo (General/OBC)."""
        lb = self.schemes.get("wb-lakshmir-bhandar")
        self.assertIsNotNone(lb)
        fin = lb["financial_assistance"]

        self.assertEqual(fin["sc_st_monthly_assistance"], 1200)
        self.assertEqual(fin["general_obc_monthly_assistance"], 1000)
        self.assertEqual(fin["sc_st_annual_total"], 14400)
        self.assertEqual(fin["general_obc_annual_total"], 12000)

    def test_13_state_source_registry_completeness(self):
        """Test 13: Verify state source registry has 42 entries across 21 states."""
        sources = self.source_reg["source_registry"]
        self.assertEqual(len(sources), 42)
        self.assertEqual(self.source_reg["metadata"]["unique_states"], 21)

        for src in sources:
            self.assertTrue(src["official_portal_url"].startswith("http"))
            self.assertEqual(src["verification_status"], "VERIFIED_PRIMARY_STATE_SOURCE")

    def test_14_protected_baseline_sha256_immutability(self):
        """Test 14: Verify byte-for-byte SHA-256 immutability across all protected baseline datasets."""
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
