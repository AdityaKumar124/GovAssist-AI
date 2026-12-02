#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.7.1 Automated Regression Test Suite
Ensures that:
1. Incorrect flat income limits (e.g. ₹2L for PM-KISAN, ₹2.5L for PM-JAY, ₹10L for PMMY) are NOT reintroduced.
2. PMMY Tarun Plus conditions (₹20L limit, previous repayment condition) are preserved.
3. PM-JAY age-70+ universal eligibility is NOT confused with general SECC deprivation criteria.
4. Statutory exclusions are explicitly structured and non-empty.
5. Unknown eligibility values are never silently treated as unrestricted eligibility.
6. MKSY documents all 6 stages totaling ₹25,000 and ₹3.00 Lakh family income limit.
7. SSY documents age <= 10, 8.2% rate, and deposit range (₹250 - ₹1.5L).
8. Original baseline datasets remain 100% byte-for-byte unmodified.
"""

import hashlib
import json
import unittest
from pathlib import Path


class TestPilotPolicyRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.corrected_path = cls.base_dir / "data/processed/schemes_pilot_corrected.json"
        cls.original_standardized_path = cls.base_dir / "data/processed/schemes_standardized.json"
        cls.schemes_json_path = cls.base_dir / "schemes.json"

        # Ensure corrected dataset exists
        self_assert_exists = cls.corrected_path.exists()
        if not self_assert_exists:
            raise FileNotFoundError(f"Corrected dataset not found: {cls.corrected_path}")

        with open(cls.corrected_path, "r", encoding="utf-8") as f:
            schemes_list = json.load(f)
        cls.schemes = {s["id"]: s for s in schemes_list}

    def test_no_incorrect_flat_income_limits(self):
        """Regression Test 1: Verify flat spurious income limits are NOT reintroduced."""
        # PM-KISAN must not have flat ₹2 Lakh income ceiling
        pm_kisan = self.schemes.get("pm-kisan")
        self.assertIsNotNone(pm_kisan, "PM-KISAN record missing in corrected dataset")
        self.assertIsNone(
            pm_kisan["eligibility"]["maxIncome"],
            "Regression failure: PM-KISAN still has a flat income limit (should be None; governed by Income Tax exclusion)",
        )

        # Ayushman Bharat must not have flat ₹2.5 Lakh income ceiling
        pmjay = self.schemes.get("ayushman-bharat")
        self.assertIsNotNone(pmjay, "Ayushman Bharat record missing in corrected dataset")
        self.assertIsNone(
            pmjay["eligibility"]["maxIncome"],
            "Regression failure: Ayushman Bharat still has a flat income limit (should be None; governed by SECC deprivation)",
        )

        # PMMY must not have flat ₹10 Lakh personal income ceiling
        pmmy = self.schemes.get("pm-mudra-yojana")
        self.assertIsNotNone(pmmy, "PMMY record missing in corrected dataset")
        self.assertIsNone(
            pmmy["eligibility"]["maxIncome"],
            "Regression failure: PMMY still has a personal income limit (should be None; business cashflow appraisal)",
        )

        # UP Kanya Sumangala MUST preserve genuine ₹3.00 Lakh family income ceiling
        mksy = self.schemes.get("up-kanya-sumangala")
        self.assertIsNotNone(mksy, "MKSY record missing in corrected dataset")
        self.assertEqual(
            mksy["eligibility"]["maxIncome"],
            300000,
            "Regression failure: MKSY income limit should be 300000 (₹3.00 Lakh)",
        )

    def test_pmmy_tarun_plus_conditions(self):
        """Regression Test 2: Verify PMMY Tarun Plus conditions and ₹20 Lakh limit."""
        pmmy = self.schemes.get("pm-mudra-yojana")
        self.assertIn("Tarun Plus", pmmy["benefits"], "PMMY benefits must mention Tarun Plus category")
        self.assertIn("20 lakh", pmmy["benefits"].lower(), "PMMY benefits must mention enhanced ₹20 Lakh ceiling")

        fin_assist = pmmy.get("financial_assistance", {})
        self.assertEqual(fin_assist.get("tarun_plus_limit"), 2000000, "Tarun Plus limit must be ₹20,00,000")

        # Must record the repayment prerequisite
        tarun_condition = fin_assist.get("tarun_plus_eligibility_condition", "")
        self.assertTrue(
            "repaid" in tarun_condition.lower() or "tarun" in tarun_condition.lower(),
            "Tarun Plus must specify condition of having availed and repaid previous Tarun loan",
        )

        # Must record collateral-free nature
        self.assertFalse(pmmy["eligibility"].get("collateral_required"), "PMMY must be collateral-free")

    def test_pmjay_age_70_distinction(self):
        """Regression Test 3: Verify PM-JAY Age-70+ universal cover is distinguished from general SECC criteria."""
        pmjay = self.schemes.get("ayushman-bharat")
        elig = pmjay.get("eligibility", {})

        # General population uses SECC criteria
        self.assertIn("entitlement_criteria", elig, "PM-JAY must specify SECC deprivation entitlement criteria")
        self.assertIn("SECC 2011", elig["entitlement_criteria"])

        # Senior citizen 70+ expansion must be separately documented
        self.assertIn("senior_citizen_universal_coverage", elig, "PM-JAY must separately document senior citizen 70+ cover")
        senior_cover = elig["senior_citizen_universal_coverage"]
        self.assertEqual(senior_cover.get("eligible_age"), "70 years and above")
        self.assertTrue(
            "universal" in senior_cover.get("income_limit", "").lower() or "none" in senior_cover.get("income_limit", "").lower(),
            "Senior citizen 70+ cover must be universal irrespective of income",
        )

    def test_statutory_exclusions_presence(self):
        """Regression Test 4: Verify statutory exclusions are explicitly structured and non-empty."""
        for sid in ["pm-kisan", "pm-mudra-yojana", "ayushman-bharat", "sukanya-samriddhi", "up-kanya-sumangala"]:
            scheme = self.schemes.get(sid)
            self.assertIn("statutory_exclusions", scheme, f"Scheme {sid} must have statutory_exclusions key")
            exclusions = scheme["statutory_exclusions"]
            self.assertIsInstance(exclusions, list, f"Scheme {sid} exclusions must be a list")
            self.assertGreater(len(exclusions), 0, f"Scheme {sid} exclusions list must not be empty")

        # Specific statutory exclusion checks
        pm_kisan_ex = " ".join(self.schemes["pm-kisan"]["statutory_exclusions"]).lower()
        self.assertIn("income tax", pm_kisan_ex, "PM-KISAN must exclude Income Tax payers")
        self.assertIn("institutional", pm_kisan_ex, "PM-KISAN must exclude Institutional landholders")

        pmjay_ex = " ".join(self.schemes["ayushman-bharat"]["statutory_exclusions"]).lower()
        self.assertTrue("motorized" in pmjay_ex or "cghs" in pmjay_ex, "PM-JAY exclusions must document motorized vehicles or CGHS/ECHS")

    def test_no_unrestricted_silent_conversion(self):
        """Regression Test 5: Verify unknown eligibility values are not silently converted to unrestricted."""
        for sid, scheme in self.schemes.items():
            elig = scheme["eligibility"]
            # A scheme must not have unconstrained dummy values
            is_dummy_unrestricted = (
                elig.get("minAge") == 0
                and elig.get("maxAge") is None
                and elig.get("maxIncome") is None
                and len(elig.get("occupations", [])) == 0
                and len(scheme.get("statutory_exclusions", [])) == 0
            )
            self.assertFalse(is_dummy_unrestricted, f"Scheme {sid} was silently converted to dummy unrestricted eligibility")

        # Specific scheme constraints
        self.assertTrue(self.schemes["pm-kisan"]["eligibility"].get("landholding_required"), "PM-KISAN must mandate landholding")
        self.assertEqual(self.schemes["sukanya-samriddhi"]["eligibility"].get("gender"), "female", "SSY must require female gender")
        self.assertEqual(self.schemes["sukanya-samriddhi"]["eligibility"].get("maxAge"), 10, "SSY must require maxAge 10")
        self.assertIn("uttar pradesh", self.schemes["up-kanya-sumangala"]["eligibility"].get("domicile_required", "").lower())

    def test_kanya_sumangala_six_stages(self):
        """Regression Test 6: Verify MKSY documents all 6 stages totaling ₹25,000."""
        mksy = self.schemes.get("up-kanya-sumangala")
        fin = mksy.get("financial_assistance", {})
        self.assertEqual(fin.get("total_grant_amount"), 25000, "MKSY total grant must be ₹25,000")

        stages = fin.get("six_payment_stages", [])
        self.assertEqual(len(stages), 6, "MKSY must have exactly 6 developmental payment stages")

        total_stage_sum = sum(s.get("grant_amount", 0) for s in stages)
        self.assertEqual(total_stage_sum, 25000, "Sum of all 6 MKSY stage amounts must equal exactly 25,000 (5k+2k+3k+3k+5k+7k)")

    def test_sukanya_samriddhi_statutory_rules(self):
        """Regression Test 7: Verify SSY interest rate 8.2%, deposit bounds, and family limits."""
        ssy = self.schemes.get("sukanya-samriddhi")
        fin = ssy.get("financial_assistance", {})
        self.assertEqual(fin.get("interest_rate_p_a"), "8.2%", "SSY interest rate must be 8.2%")
        self.assertEqual(fin.get("minimum_annual_deposit"), 250, "SSY minimum deposit must be ₹250")
        self.assertEqual(fin.get("maximum_annual_deposit"), 150000, "SSY maximum deposit must be ₹1,50,000")
        self.assertEqual(fin.get("maturity_years"), 21, "SSY maturity must be 21 years")
        self.assertEqual(ssy["eligibility"].get("family_account_limit"), 2, "SSY family limit must be 2 accounts")

    def test_original_datasets_unmodified(self):
        """Regression Test 8: Verify baseline datasets remain 100% byte-for-byte unmodified."""
        def file_sha256(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    h.update(chunk)
            return h.hexdigest()

        # schemes.json
        expected_schemes_hash = "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5"
        self.assertEqual(file_sha256(self.schemes_json_path), expected_schemes_hash, "schemes.json was illegally modified!")

        # schemes_standardized.json
        expected_std_hash = "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a"
        self.assertEqual(file_sha256(self.original_standardized_path), expected_std_hash, "schemes_standardized.json was illegally modified!")


if __name__ == "__main__":
    unittest.main()
