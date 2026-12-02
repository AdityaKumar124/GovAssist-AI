#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.9 Batch 2 Policy Regression Test Suite
Role: Senior Government Policy Data Auditor & Python QA Engineer

Tests:
1. Exact coverage of 25 unique Central schemes (zero collision with Pilot or Batch 1)
2. Exactly 350 claims in claims registry (14 categories per scheme)
3. PMEGP project ceilings (₹50L manufacturing, ₹20L service) and subsidy brackets (15-35%)
4. PMKVY 4.0 age bracket (15-45 years) and 100% free training with post-placement support
5. Janani Suraksha Yojana cash assistance rates (LPS rural ₹1,400, LPS urban ₹1,000, HPS ₹700)
6. Rashtriya Arogya Nidhi ceilings (up to ₹15L general, up to ₹50L rare diseases)
7. CGTMSE credit guarantee ceiling (₹5.00 Crore) and collateral-free guarantee
8. Post-Matric SC Scholarship income restriction (₹2.50 Lakh per annum ceiling)
9. Mahila Samman Savings Certificate (7.5% interest, quarterly compounding, ₹2.00 Lakh max)
10. Senior Citizens Savings Scheme (8.2% interest, quarterly payout, ₹30.00 Lakh max, 5 years)
11. Khelo India athlete financial scholarship (₹5.00 Lakh per annum for 8 years)
12. NAPS-2 stipend reimbursement (25% up to ₹1,500 per month via DBT)
13. Protected baseline datasets byte-for-byte SHA-256 immutability
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

# Ensure workspace root in sys.path
sys.path.insert(0, str(Path(".").resolve()))


class TestBatch2PolicyRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.batch2_schemes_path = cls.base_dir / "data/processed/schemes_batch_2_corrected.json"
        cls.claims_path = cls.base_dir / "data/reports/phase_2_9_batch_2_claims.json"
        cls.corrections_path = cls.base_dir / "data/reports/phase_2_9_batch_2_corrections.json"
        cls.evidence_path = cls.base_dir / "data/reports/phase_2_9_batch_2_evidence.json"
        cls.summary_path = cls.base_dir / "data/reports/phase_2_9_batch_2_summary.json"

        assert cls.batch2_schemes_path.exists(), f"Missing: {cls.batch2_schemes_path}"
        assert cls.claims_path.exists(), f"Missing: {cls.claims_path}"
        assert cls.corrections_path.exists(), f"Missing: {cls.corrections_path}"
        assert cls.evidence_path.exists(), f"Missing: {cls.evidence_path}"
        assert cls.summary_path.exists(), f"Missing: {cls.summary_path}"

        with open(cls.batch2_schemes_path, "r", encoding="utf-8") as f:
            cls.schemes = {s["id"]: s for s in json.load(f)}

        with open(cls.claims_path, "r", encoding="utf-8") as f:
            cls.claims = json.load(f).get("claims", [])

        with open(cls.summary_path, "r", encoding="utf-8") as f:
            cls.summary = json.load(f)

    def test_01_batch_2_scheme_coverage_and_zero_collision(self):
        """Test 1: Verify exactly 25 schemes in Batch 2 with zero collision with Pilot or Batch 1."""
        self.assertEqual(len(self.schemes), 25, "Batch 2 must contain exactly 25 schemes")

        pilot_path = self.base_dir / "data/processed/schemes_pilot_corrected.json"
        batch1_path = self.base_dir / "data/processed/schemes_batch_1_corrected.json"

        with open(pilot_path, "r", encoding="utf-8") as f:
            pilot_ids = set(s["id"] for s in json.load(f))
        with open(batch1_path, "r", encoding="utf-8") as f:
            batch1_ids = set(s["id"] for s in json.load(f))
        batch2_ids = set(self.schemes.keys())

        # Zero collision checks
        self.assertEqual(len(batch2_ids.intersection(pilot_ids)), 0, "Collision between Batch 2 and Pilot!")
        self.assertEqual(len(batch2_ids.intersection(batch1_ids)), 0, "Collision between Batch 2 and Batch 1!")

    def test_02_claims_registry_size_and_completeness(self):
        """Test 2: Verify exactly 350 claims (14 per scheme) in Batch 2 claims report."""
        self.assertEqual(len(self.claims), 350, "Batch 2 claims report must contain exactly 350 claims")
        self.assertEqual(self.summary["metrics"]["total_claims_audited"], 350)
        self.assertEqual(self.summary["metrics"]["total_schemes_processed"], 25)

    def test_03_pmegp_policy_parameters(self):
        """Test 3: Verify PMEGP maximum project ceilings (₹50L mfg, ₹20L service) and subsidy rules."""
        pmegp = self.schemes.get("pm-egp")
        self.assertIsNotNone(pmegp)
        fin = pmegp["financial_assistance"]

        self.assertEqual(fin["max_project_cost_mfg"], 5000000)
        self.assertEqual(fin["max_project_cost_service"], 2000000)
        self.assertEqual(fin["max_subsidy_amount"], 1750000)
        self.assertIn("15%", fin["subsidy_rates"])
        self.assertIn("35%", fin["subsidy_rates"])

    def test_04_pmkvy_age_bracket_and_benefits(self):
        """Test 4: Verify PMKVY 4.0 age bracket (15 to 45 years) and free training with support."""
        pmkvy = self.schemes.get("pmkvy")
        self.assertIsNotNone(pmkvy)

        self.assertEqual(pmkvy["eligibility"]["minAge"], 15)
        self.assertEqual(pmkvy["eligibility"]["maxAge"], 45)
        self.assertEqual(pmkvy["financial_assistance"]["training_cost"], 0)
        self.assertEqual(pmkvy["financial_assistance"]["post_placement_support"], 500)

    def test_05_janani_suraksha_yojana_cash_assistance(self):
        """Test 5: Verify JSY cash transfers (LPS rural ₹1,400, LPS urban ₹1,000, HPS rural ₹700)."""
        jsy = self.schemes.get("janani-suraksha-yojana")
        self.assertIsNotNone(jsy)
        fin = jsy["financial_assistance"]

        self.assertEqual(fin["lps_rural_assistance"], 1400)
        self.assertEqual(fin["lps_urban_assistance"], 1000)
        self.assertEqual(fin["hps_rural_assistance"], 700)
        self.assertEqual(fin["hps_urban_assistance"], 600)
        self.assertEqual(fin["bpl_home_delivery_assistance"], 500)

    def test_06_rashtriya_aarogya_nidhi_limits(self):
        """Test 6: Verify RAN assistance limits (up to ₹15L general, up to ₹50L rare diseases)."""
        ran = self.schemes.get("rashtriya-aarogya-nidhi")
        self.assertIsNotNone(ran)
        fin = ran["financial_assistance"]

        self.assertEqual(fin["max_general_assistance"], 1500000)
        self.assertEqual(fin["max_rare_disease_assistance"], 5000000)

    def test_07_cgtmse_credit_guarantee_ceiling(self):
        """Test 7: Verify CGTMSE maximum guarantee ceiling of ₹5.00 Crore and collateral-free terms."""
        cgtmse = self.schemes.get("cgtmse-msme-credit")
        self.assertIsNotNone(cgtmse)
        fin = cgtmse["financial_assistance"]

        self.assertEqual(fin["maximum_credit_guarantee_ceiling"], 50000000)
        self.assertIn("75% to 85%", fin["guarantee_coverage_percentage"])
        self.assertIn("collateral-free", fin["collateral_requirement"].lower())

    def test_08_post_matric_sc_scholarship_income_ceiling(self):
        """Test 8: Verify Post-Matric SC Scholarship has annual parental income ceiling of ₹2.50 Lakh."""
        sc_schol = self.schemes.get("post-matric-sc")
        self.assertIsNotNone(sc_schol)

        self.assertEqual(sc_schol["eligibility"]["maxIncome"], 250000)
        self.assertEqual(sc_schol["financial_assistance"]["annual_income_ceiling"], 250000)
        self.assertIn("100%", sc_schol["financial_assistance"]["tuition_fee_coverage"])

    def test_09_mahila_samman_savings_certificate(self):
        """Test 9: Verify MSSC interest rate (7.5%), quarterly compounding, and ₹2.00 Lakh max deposit."""
        mssc = self.schemes.get("mahila-samman-certificate")
        self.assertIsNotNone(mssc)
        fin = mssc["financial_assistance"]

        self.assertEqual(fin["interest_rate_percentage"], 7.5)
        self.assertEqual(fin["compounding_frequency"], "Quarterly")
        self.assertEqual(fin["maximum_deposit_limit"], 200000)
        self.assertEqual(fin["minimum_deposit_limit"], 1000)
        self.assertEqual(fin["tenure_years"], 2)

    def test_10_senior_citizens_savings_scheme(self):
        """Test 10: Verify SCSS interest rate (8.2%), quarterly payout, and ₹30.00 Lakh max deposit."""
        scss = self.schemes.get("senior-citizen-savings")
        self.assertIsNotNone(scss)
        fin = scss["financial_assistance"]

        self.assertEqual(scss["eligibility"]["minAge"], 60)
        self.assertEqual(fin["interest_rate_percentage"], 8.2)
        self.assertEqual(fin["payment_frequency"], "Quarterly")
        self.assertEqual(fin["maximum_deposit_limit"], 3000000)
        self.assertEqual(fin["tenure_years"], 5)

    def test_11_khelo_india_athlete_scholarship(self):
        """Test 11: Verify Khelo India annual athlete scholarship of ₹5.00 Lakh for up to 8 years."""
        khelo = self.schemes.get("khelo-india")
        self.assertIsNotNone(khelo)
        fin = khelo["financial_assistance"]

        self.assertEqual(fin["annual_athlete_scholarship"], 500000)
        self.assertEqual(fin["support_duration_years"], 8)
        self.assertEqual(fin["maximum_cumulative_benefit"], 4000000)

    def test_12_naps_stipend_reimbursement(self):
        """Test 12: Verify NAPS-2 stipend reimbursement (25% up to ₹1,500/month via DBT)."""
        naps = self.schemes.get("national-apprenticeship-promotion")
        self.assertIsNotNone(naps)
        fin = naps["financial_assistance"]

        self.assertEqual(fin["stipend_reimbursement_percentage"], 25.0)
        self.assertEqual(fin["maximum_monthly_subsidy"], 1500)
        self.assertIn("DBT", fin["disbursement_mode"])

    def test_13_protected_baseline_sha256_immutability(self):
        """Test 13: Verify byte-for-byte SHA-256 immutability across all protected baseline datasets."""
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
