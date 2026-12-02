#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.1 Quality Gate Automated Verification Suite
Role: Senior Government Policy Data Auditor & Python Backend Architect

Tests:
1. Claim count consistency (350 total, 14 per scheme, 25 schemes)
2. Duplicate claim detection (zero duplicates)
3. Evidence URL validation (valid government domains)
4. Missing source metadata check (non-empty authorities and dates)
5. Invalid effective dates check
6. Incorrect subsidy wording check (PMAY-U 2.0 4%, PMUY ₹300, KCC 7%/4%, PMJJBY ₹436, PMSBY ₹20)
7. Manual-review quarantine check (10 schemes strictly quarantined)
8. Baseline dataset immutability check (SHA-256 integrity)
"""

import hashlib
import json
import unittest
from pathlib import Path


class TestPhase281QualityGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.batch1_path = cls.base_dir / "data/processed/schemes_batch_1_corrected.json"
        cls.claims_path = cls.base_dir / "data/reports/phase_2_8_batch_1_claims.json"
        cls.corrections_path = cls.base_dir / "data/reports/phase_2_8_batch_1_corrections.json"
        cls.evidence_inv_path = cls.base_dir / "data/reports/source_evidence_inventory.json"
        cls.consistency_audit_path = cls.base_dir / "data/reports/phase_2_8_1_consistency_audit.json"

        with open(cls.batch1_path, "r", encoding="utf-8") as f:
            cls.schemes = {s["id"]: s for s in json.load(f)}

        with open(cls.claims_path, "r", encoding="utf-8") as f:
            cls.claims = json.load(f).get("claims", [])

        with open(cls.evidence_inv_path, "r", encoding="utf-8") as f:
            cls.evidence_records = {r.get("scheme_id"): r for r in json.load(f).get("evidence_records", []) if r.get("scheme_id")}

        with open(cls.consistency_audit_path, "r", encoding="utf-8") as f:
            cls.consistency_audit = json.load(f)

    def test_01_claim_count_consistency(self):
        """Test 1: Verify exactly 25 schemes and 350 claims (14 per scheme)."""
        self.assertEqual(len(self.schemes), 25, "Must contain exactly 25 schemes")
        self.assertEqual(len(self.claims), 350, "Must contain exactly 350 claims")
        per_scheme = {}
        for c in self.claims:
            sid = c["scheme_id"]
            per_scheme[sid] = per_scheme.get(sid, 0) + 1
        for sid, count in per_scheme.items():
            self.assertEqual(count, 14, f"Scheme {sid} must have exactly 14 claims")

    def test_02_duplicate_claim_detection(self):
        """Test 2: Detect duplicate claims - ensure zero duplicate (scheme_id, claim_category) pairs."""
        pairs = [(c["scheme_id"], c["claim_category"]) for c in self.claims]
        self.assertEqual(len(pairs), len(set(pairs)), "Duplicate claims detected in claims registry!")

    def test_03_evidence_url_validation(self):
        """Test 3: Evidence URL validation - ensure all official URLs point to legitimate domains."""
        valid_domains = [".gov.in", ".nic.in", ".org.in", "maandhan.in", "standupmitra.in", "npscra.nsdl.co.in"]
        for c in self.claims:
            url = c.get("source_url", "")
            self.assertTrue(
                any(d in url for d in valid_domains),
                f"Claim {c['scheme_id']}:{c['claim_category']} has non-government source URL: {url}"
            )

    def test_04_missing_source_metadata(self):
        """Test 4: Missing source metadata check - verify no empty authorities or dates."""
        for c in self.claims:
            auth = c.get("source_authority", "").strip()
            eff_date = c.get("effective_date", "").strip()
            self.assertGreater(len(auth), 0, f"Claim {c['scheme_id']}:{c['claim_category']} has empty source_authority")
            self.assertGreater(len(eff_date), 0, f"Claim {c['scheme_id']}:{c['claim_category']} has empty effective_date")

    def test_05_invalid_effective_dates(self):
        """Test 5: Invalid effective dates check - verify presence of recognized year formats."""
        for c in self.claims:
            eff_date = c.get("effective_date", "")
            has_year = any(yr in eff_date for yr in ["19", "20"])
            self.assertTrue(has_year, f"Claim {c['scheme_id']}:{c['claim_category']} has invalid effective_date format: {eff_date}")

    def test_06_subsidy_and_monetary_wording(self):
        """Test 6: Incorrect subsidy wording check on sensitive monetary claims."""
        # PMAY-U 2.0: 4% interest subsidy, ₹1.80L max
        pmayu_fin = self.schemes["pm-awas-yojana"]["financial_assistance"]
        self.assertEqual(pmayu_fin.get("max_interest_subsidy"), 180000)
        self.assertIn("4.0%", pmayu_fin.get("interest_subsidy_percentage", ""))

        # PMUY: ₹1,600 waiver, ₹300 subsidy
        pmuy_fin = self.schemes["pm-ujjwala-yojana"]["financial_assistance"]
        self.assertEqual(pmuy_fin.get("connection_subsidy"), 1600)
        self.assertIn("300", pmuy_fin.get("targeted_cylinder_subsidy", ""))

        # KCC: 7% normal, 4% prompt repayment
        kcc_fin = self.schemes["kisan-credit-card"]["financial_assistance"]
        self.assertIn("4.0%", kcc_fin.get("effective_interest_rate", ""))
        self.assertEqual(kcc_fin.get("collateral_free_limit"), 160000)

        # PMJJBY & PMSBY
        self.assertEqual(self.schemes["pmjjby"]["financial_assistance"]["annual_premium"], 436)
        self.assertEqual(self.schemes["pmsby"]["financial_assistance"]["annual_premium"], 20)

    def test_07_manual_review_quarantine(self):
        """Test 7: Manual-review quarantine check - assert all 10 schemes lacking snapshots are held in review."""
        registry = self.consistency_audit["evidence_classification_summary"]["classification_registry"]
        missing_snapshot_ids = {r["scheme_id"] for r in registry if not r["local_snapshot_available"]}
        expected_missing = {
            "pmay-gramin", "pm-poshan", "nsap-ignops", "nsap-ignwps", "nsap-igndps",
            "stand-up-india", "kisan-credit-card", "pm-kmy", "pmmvy", "e-nam"
        }
        self.assertEqual(missing_snapshot_ids, expected_missing, "Missing snapshot quarantine mismatch!")
        for r in registry:
            if r["scheme_id"] in expected_missing:
                self.assertTrue(r["manual_review_required"], f"Scheme {r['scheme_id']} was not held in manual review!")

    def test_08_baseline_dataset_immutability(self):
        """Test 8: Baseline dataset immutability check via SHA-256 hashes."""
        def get_sha256(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    h.update(chunk)
            return h.hexdigest()

        expected = {
            self.base_dir / "schemes.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.base_dir / "schemes.backup.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.base_dir / "data/raw/schemes_original.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.base_dir / "data/processed/schemes_standardized.json": "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a",
            self.base_dir / "data/processed/schemes_pilot_corrected.json": "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d",
            self.base_dir / "data/processed/schemes_batch_1_corrected.json": "5d5a8321abcda267f8d8ed3eb12020bf0ad03fdcb0b296a029db54f6599588b3",
        }
        for path, exp in expected.items():
            self.assertEqual(get_sha256(path), exp, f"Integrity failure on {path}!")


if __name__ == "__main__":
    unittest.main()
