#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.1 Batch 1 Automated Regression Test Suite
Expanded to include:
- Source evidence mapping
- Missing evidence detection
- Unsupported corrections detection
- All 11 critical policy rechecks
- Dataset baseline hash preservation
"""

import hashlib
import json
import unittest
from pathlib import Path


class TestBatch1PolicyRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.batch1_corrected_path = cls.base_dir / "data/processed/schemes_batch_1_corrected.json"
        cls.pilot_corrected_path = cls.base_dir / "data/processed/schemes_pilot_corrected.json"
        cls.standardized_path = cls.base_dir / "data/processed/schemes_standardized.json"
        cls.schemes_json_path = cls.base_dir / "schemes.json"
        cls.schemes_backup_path = cls.base_dir / "schemes.backup.json"
        cls.evidence_inv_path = cls.base_dir / "data/reports/source_evidence_inventory.json"
        cls.corrections_path = cls.base_dir / "data/reports/phase_2_8_batch_1_corrections.json"

        if not cls.batch1_corrected_path.exists():
            raise FileNotFoundError(f"Batch 1 corrected dataset missing: {cls.batch1_corrected_path}")

        with open(cls.batch1_corrected_path, "r", encoding="utf-8") as f:
            schemes_list = json.load(f)
        cls.schemes = {s["id"]: s for s in schemes_list}

        if cls.evidence_inv_path.exists():
            with open(cls.evidence_inv_path, "r", encoding="utf-8") as f:
                inv_data = json.load(f)
            cls.evidence_records = {
                r.get("scheme_id"): r for r in inv_data.get("evidence_records", []) if r.get("scheme_id")
            }
        else:
            cls.evidence_records = {}

        if cls.corrections_path.exists():
            with open(cls.corrections_path, "r", encoding="utf-8") as f:
                corr_data = json.load(f)
            cls.corrections = corr_data.get("corrections", [])
        else:
            cls.corrections = []

    def test_01_batch_1_count_and_scope(self):
        """Test 1: Verify exactly 25 schemes were processed and exclude pilot schemes."""
        self.assertEqual(len(self.schemes), 25, "Batch 1 must contain exactly 25 central schemes")
        pilot_ids = {"pm-kisan", "pm-mudra-yojana", "ayushman-bharat", "sukanya-samriddhi", "up-kanya-sumangala"}
        for pid in pilot_ids:
            self.assertNotIn(pid, self.schemes, f"Pilot scheme {pid} should not be re-included in Batch 1")

    def test_02_no_spurious_income_limits(self):
        """Test 2: Verify spurious flat income limits were removed from universal/SECC schemes."""
        schemes_with_no_flat_income = [
            "nrega",
            "pmay-gramin",
            "jan-dhan",
            "pm-ujjwala-yojana",
            "pm-gkay-food-security",
            "pm-svanidhi",
            "swachh-bharat-gramin",
            "nsap-ignops",
            "nsap-ignwps",
            "nsap-igndps",
        ]
        for sid in schemes_with_no_flat_income:
            scheme = self.schemes.get(sid)
            self.assertIsNotNone(scheme, f"Scheme {sid} missing in Batch 1 dataset")
            self.assertIsNone(
                scheme["eligibility"]["maxIncome"],
                f"Regression failure: Scheme {sid} has flat income limit ({scheme['eligibility']['maxIncome']}), which violates official statutory rules.",
            )

    def test_03_statutory_exclusions_presence(self):
        """Test 3: Verify all 25 schemes have explicit, non-empty statutory exclusions."""
        for sid, scheme in self.schemes.items():
            self.assertIn("statutory_exclusions", scheme, f"Scheme {sid} missing statutory_exclusions key")
            exclusions = scheme["statutory_exclusions"]
            self.assertIsInstance(exclusions, list, f"Scheme {sid} statutory_exclusions must be a list")
            self.assertGreater(len(exclusions), 0, f"Scheme {sid} statutory_exclusions must not be empty")

    def test_04_apy_income_tax_exclusion(self):
        """Test 4: Verify APY explicitly documents October 2022 Income Tax payer exclusion."""
        apy = self.schemes.get("atal-pension-yojana")
        self.assertIsNotNone(apy, "APY missing in Batch 1")
        excl_text = " ".join(apy["statutory_exclusions"]).lower()
        self.assertIn("income tax", excl_text, "APY must statutorily exclude Income Tax payers as per 2022 notification")

    def test_05_pmjjby_pmsby_revised_premiums(self):
        """Test 5: Verify PMJJBY (₹436) and PMSBY (₹20) revised premiums and ₹2L covers."""
        pmjjby = self.schemes.get("pmjjby")
        pmsby = self.schemes.get("pmsby")
        self.assertEqual(pmjjby["financial_assistance"].get("annual_premium"), 436, "PMJJBY annual premium must be ₹436 (revised June 2022)")
        self.assertEqual(pmjjby["financial_assistance"].get("sum_insured"), 200000, "PMJJBY sum insured must be ₹2,00,000")
        self.assertEqual(pmsby["financial_assistance"].get("annual_premium"), 20, "PMSBY annual premium must be ₹20 (revised June 2022)")
        self.assertEqual(pmsby["financial_assistance"].get("accidental_death_cover"), 200000, "PMSBY accidental death cover must be ₹2,00,000")

    def test_06_pmay_gramin_statutory_grants(self):
        """Test 6: Verify PMAY-G financial assistance structure (₹1.20L plains, ₹1.30L hilly, MGNREGA labour, SBM toilet)."""
        pmayg = self.schemes.get("pmay-gramin")
        fin = pmayg.get("financial_assistance", {})
        self.assertEqual(fin.get("plains_grant"), 120000, "PMAY-G plains assistance must be ₹1,20,000")
        self.assertEqual(fin.get("hilly_difficult_grant"), 130000, "PMAY-G hilly assistance must be ₹1,30,000")
        self.assertEqual(fin.get("toilet_assistance_sbm"), 12000, "PMAY-G toilet incentive under SBM must be ₹12,000")

    def test_07_kcc_concessional_rates(self):
        """Test 7: Verify KCC 7% normal interest and 4% prompt repayment subvention rate."""
        kcc = self.schemes.get("kisan-credit-card")
        fin = kcc.get("financial_assistance", {})
        self.assertEqual(fin.get("standard_subvention_credit_limit"), 300000, "KCC subvention limit must be ₹3,00,000")
        self.assertIn("4.0%", fin.get("effective_interest_rate", ""), "KCC prompt repayment effective interest must be 4.0%")

    def test_08_pmmvy_two_child_benefits(self):
        """Test 8: Verify PMMVY maternity benefits: ₹5,000 for 1st child and ₹6,000 for 2nd girl child."""
        pmmvy = self.schemes.get("pmmvy")
        fin = pmmvy.get("financial_assistance", {})
        self.assertEqual(fin.get("first_child_grant"), 5000, "PMMVY first child grant must be ₹5,000")
        self.assertIn("6,000", fin.get("second_child_girl_grant", ""), "PMMVY second child (girl) grant must be ₹6,000")

    def test_09_no_silent_unrestricted_defaults(self):
        """Test 9: Verify no scheme has unconstrained dummy values without documented eligibility."""
        for sid, scheme in self.schemes.items():
            elig = scheme["eligibility"]
            is_dummy_unconstrained = (
                elig.get("minAge") == 0
                and elig.get("maxAge") is None
                and elig.get("maxIncome") is None
                and len(elig.get("occupations", [])) == 0
                and len(scheme.get("statutory_exclusions", [])) == 0
            )
            self.assertFalse(is_dummy_unconstrained, f"Scheme {sid} was silently converted to dummy unconstrained eligibility")

    def test_10_dataset_baseline_hashes_unmodified(self):
        """Test 10: Verify baseline datasets remain 100% byte-for-byte unmodified."""
        def file_sha256(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    h.update(chunk)
            return h.hexdigest()

        # schemes.json
        expected_schemes = "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5"
        self.assertEqual(file_sha256(self.schemes_json_path), expected_schemes, "schemes.json was illegally modified!")

        # schemes_standardized.json
        expected_std = "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a"
        self.assertEqual(file_sha256(self.standardized_path), expected_std, "schemes_standardized.json was illegally modified!")

        # schemes_pilot_corrected.json
        expected_pilot = "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d"
        self.assertEqual(file_sha256(self.pilot_corrected_path), expected_pilot, "schemes_pilot_corrected.json was modified!")

    def test_11_source_evidence_mapping(self):
        """Test 11: Verify all 25 schemes map to authoritative government domains in applicationUrl."""
        valid_domains = [".gov.in", ".nic.in", ".org.in", "maandhan.in", "standupmitra.in", "npscra.nsdl.co.in"]
        for sid, scheme in self.schemes.items():
            app_url = scheme.get("applicationUrl", "")
            self.assertTrue(
                any(d in app_url for d in valid_domains),
                f"Scheme {sid} has applicationUrl '{app_url}' not matching official domains",
            )
            self.assertTrue(scheme.get("is_official_source"), f"Scheme {sid} must have is_official_source=True")

    def test_12_missing_evidence_detection(self):
        """Test 12: Detect and verify that exactly 10 schemes lacking local HTML snapshots are flagged."""
        missing_evidence_schemes = []
        for sid in self.schemes.keys():
            inv_rec = self.evidence_records.get(sid, {})
            has_valid = inv_rec.get("is_valid_evidence", False) and Path(inv_rec.get("evidence_file", "")).exists()
            if not has_valid:
                missing_evidence_schemes.append(sid)

        expected_missing = {
            "pmay-gramin", "pm-poshan", "nsap-ignops", "nsap-ignwps", "nsap-igndps",
            "stand-up-india", "kisan-credit-card", "pm-kmy", "pmmvy", "e-nam"
        }
        self.assertEqual(
            set(missing_evidence_schemes),
            expected_missing,
            f"Missing evidence detection mismatch: found {missing_evidence_schemes}, expected {expected_missing}",
        )
        self.assertEqual(len(missing_evidence_schemes), 10, "Exactly 10 schemes should lack local HTML evidence")

    def test_13_unsupported_corrections_detection(self):
        """Test 13: Detect unsupported corrections - ensure all applied corrections are backed by logged claims."""
        logged_corrections_by_scheme = {}
        for c in self.corrections:
            logged_corrections_by_scheme.setdefault(c["scheme_id"], set()).add(c["claim_category"])

        for sid, scheme in self.schemes.items():
            applied = scheme.get("verification_meta", {}).get("corrections_applied", [])
            logged = logged_corrections_by_scheme.get(sid, set())
            for corr in applied:
                self.assertIn(
                    corr,
                    logged,
                    f"Scheme {sid} applied correction '{corr}' which has no backing in logged corrections report!",
                )

    def test_14_mgnrega_statutory_rights(self):
        """Test 14: MGNREGA demand-driven statutory guarantee of 100 days unskilled manual work."""
        nrega = self.schemes.get("nrega")
        self.assertIn("100 days", nrega.get("benefits", ""))
        self.assertEqual(nrega["eligibility"].get("minAge"), 18)
        self.assertIsNone(nrega["eligibility"].get("maxIncome"))

    def test_15_pmgkay_free_foodgrain_extension_2028(self):
        """Test 15: PMGKAY NFSA entitlement (5kg PHH, 35kg AAY) extended to 2028."""
        gkay = self.schemes.get("pm-gkay-food-security")
        fin = gkay.get("financial_assistance", {})
        self.assertIn("5 kg", fin.get("phh_entitlement", ""))
        self.assertIn("35 kg", fin.get("aay_entitlement", ""))
        self.assertIn("2028", gkay.get("benefits", ""))

    def test_16_pmjdy_overdraft_criteria(self):
        """Test 16: PMJDY overdraft rules: age 18-65, up to ₹10,000."""
        jmdy = self.schemes.get("jan-dhan")
        fin = jmdy.get("financial_assistance", {})
        self.assertEqual(fin.get("overdraft_facility"), 10000)
        self.assertIn("18 to 65", fin.get("overdraft_age_bracket", ""))

    def test_17_pmuy_ujjwala_2_0_subsidy_and_waiver(self):
        """Test 17: PMUY 2.0 deposit waiver of ₹1,600 and targeted subsidy of ₹300/cylinder."""
        pmuy = self.schemes.get("pm-ujjwala-yojana")
        b = pmuy.get("benefits", "")
        self.assertIn("1,600", b)
        self.assertIn("300", b)
        self.assertIn("refill", b.lower())

    def test_18_pmay_urban_2_0_income_brackets(self):
        """Test 18: PMAY-U 2.0 (Aug 2024 Cabinet) ₹1.80L interest subsidy and BLC ₹1.50L."""
        pmayu = self.schemes.get("pm-awas-yojana")
        fin = pmayu.get("financial_assistance", {})
        self.assertEqual(fin.get("blc_assistance"), 150000)
        self.assertEqual(fin.get("max_interest_subsidy"), 180000)
        self.assertIn("EWS", pmayu.get("benefits", ""))

    def test_19_nsap_severe_disability_threshold(self):
        """Test 19: NSAP IGNDPS disability threshold (80% severe disability, age 18-79)."""
        igndps = self.schemes.get("nsap-igndps")
        self.assertEqual(igndps["eligibility"].get("minAge"), 18)
        self.assertEqual(igndps["eligibility"].get("maxAge"), 79)
        excl_str = " ".join(igndps.get("statutory_exclusions", []))
        self.assertIn("80%", excl_str)


if __name__ == "__main__":
    unittest.main()
