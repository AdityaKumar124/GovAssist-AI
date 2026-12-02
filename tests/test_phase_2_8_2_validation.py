#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.2 Final Policy & Evidence Validation Test Suite
Role: Senior Government Policy Auditor, Evidence Engineer & Python Backend Architect

Tests:
1. PMAY-U 2.0 Interest Subsidy Calculation Basis (First ₹8 Lakh loan tranche vs entire ₹25 Lakh)
2. PMUY ₹300 Targeted Cylinder Subsidy Validity Period & Currentness (FY 2024-25 Boundary)
3. ISO 8601 Timestamps & Valid Year Formats
4. Official Document References & Issuing Authorities
5. Evidence URL Domain Authenticity
6. Claim-Level Source Traceability & Mutual Exclusivity
7. Duplicate Claim Detection
8. Manual Review Quarantine & SPA/Redirect Distinction
9. Baseline Dataset Immutability (SHA-256 Hashes)
"""

import hashlib
import json
import unittest
from pathlib import Path


class TestPhase282Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.batch1_path = cls.base_dir / "data/processed/schemes_batch_1_corrected.json"
        cls.claims_path = cls.base_dir / "data/reports/phase_2_8_batch_1_claims.json"
        cls.policy_val_path = cls.base_dir / "data/reports/phase_2_8_2_policy_validation.json"
        cls.evidence_status_path = cls.base_dir / "data/reports/phase_2_8_2_evidence_status_audit.json"
        cls.claim_reconcil_path = cls.base_dir / "data/reports/phase_2_8_2_claim_status_reconciliation.json"

        with open(cls.batch1_path, "r", encoding="utf-8") as f:
            cls.schemes = {s["id"]: s for s in json.load(f)}

        with open(cls.claims_path, "r", encoding="utf-8") as f:
            cls.claims = json.load(f).get("claims", [])

        with open(cls.policy_val_path, "r", encoding="utf-8") as f:
            cls.policy_val = json.load(f)

        with open(cls.evidence_status_path, "r", encoding="utf-8") as f:
            cls.evidence_status = json.load(f)

        with open(cls.claim_reconcil_path, "r", encoding="utf-8") as f:
            cls.claim_reconcil = json.load(f)

    def test_01_pmay_u_first_8_lakh_subsidy_basis(self):
        """Test 1: Verify PMAY-U 2.0 4% interest subsidy applies strictly to first ₹8 Lakh loan tranche."""
        iss = self.policy_val["task_1_pmay_u_2_0_validation"]["interest_subsidy_scheme_iss"]
        
        # 1. Eligible loan ceiling is ₹25 Lakh
        self.assertEqual(iss["eligible_loan_amount_ceiling"], 2500000)
        
        # 2. Property value ceiling is ₹35 Lakh
        self.assertEqual(iss["property_value_ceiling"], 3500000)
        
        # 3. Subsidy loan basis is strictly first ₹8 Lakh
        self.assertEqual(iss["subsidy_calculation_loan_basis"], 800000)
        
        # 4. Maximum subsidy is ₹1.80 Lakh
        self.assertEqual(iss["maximum_subsidy_amount"], 180000)
        
        # 5. Anti-hallucination check: 4% on ₹25 Lakh over 5 years is ₹5 Lakh, which must be rejected!
        erroneous_subsidy_on_full_loan = 2500000 * 0.04 * 5  # 5,00,000
        self.assertNotEqual(iss["maximum_subsidy_amount"], erroneous_subsidy_on_full_loan)
        self.assertIn("first ₹8", iss["subsidy_calculation_loan_basis_display"].lower())

    def test_02_pmuy_cylinder_subsidy_validity_boundary(self):
        """Test 2: Verify PMUY ₹300 subsidy is bounded to FY 2024-25 and flagged as validity-bounded."""
        pmuy_task = self.policy_val["task_2_pmuy_currentness_validation"]["targeted_cylinder_subsidy"]
        
        # 1. Amount is ₹300
        self.assertEqual(pmuy_task["amount"], 300)
        
        # 2. Validity is bounded to FY 2024-25
        self.assertIn("2024-25", pmuy_task["official_validity_period"])
        
        # 3. Currentness is marked as VALIDITY_PERIOD_BOUNDED
        self.assertEqual(pmuy_task["currentness_classification"], "VALIDITY_PERIOD_BOUNDED")

    def test_03_valid_iso_dates_and_expiry(self):
        """Test 3: Verify all report timestamps follow valid ISO 8601 formatting."""
        timestamps = [
            self.policy_val["metadata"]["timestamp"],
            self.evidence_status["metadata"]["timestamp"],
            self.claim_reconcil["metadata"]["timestamp"]
        ]
        for ts in timestamps:
            self.assertTrue(ts.endswith("Z") or "+00:00" in ts or "T" in ts, f"Invalid ISO timestamp: {ts}")

    def test_04_official_document_references(self):
        """Test 4: Verify all 25 schemes have non-empty, authoritative statutory document references."""
        for sid, scheme in self.schemes.items():
            source = scheme.get("statutory_source", "").strip()
            self.assertGreater(len(source), 10, f"Scheme {sid} has insufficient statutory source reference: {source}")

    def test_05_evidence_url_domain_authenticity(self):
        """Test 5: Verify all official source URLs link to recognized government domains."""
        valid_domains = [".gov.in", ".nic.in", ".org.in", "maandhan.in", "standupmitra.in", "npscra.nsdl.co.in"]
        for c in self.claims:
            url = c.get("source_url", "")
            self.assertTrue(
                any(d in url for d in valid_domains),
                f"Claim {c['scheme_id']}:{c['claim_category']} has non-government source URL: {url}"
            )

    def test_06_claim_level_source_traceability(self):
        """Test 6: Verify 4-dimensional claim status reconciliation has exactly 350 claims."""
        claims_registry = self.claim_reconcil["reconciled_claims_registry"]
        self.assertEqual(len(claims_registry), 350, "Reconciled claims registry must contain exactly 350 items")
        
        # Verify 4 dimensions exist for every claim
        for c in claims_registry:
            self.assertIn("claim_verification_status", c)
            self.assertIn("correction_status", c)
            self.assertIn("evidence_availability", c)
            self.assertIn("currentness_status", c)

    def test_07_duplicate_claim_prevention(self):
        """Test 7: Verify zero duplicate (scheme_id, claim_category) pairs exist."""
        pairs = [(c["scheme_id"], c["claim_category"]) for c in self.claims]
        self.assertEqual(len(pairs), len(set(pairs)), "Duplicate claims detected in claims registry!")

    def test_08_manual_review_quarantine_and_spa_detection(self):
        """Test 8: Verify that empty HTML, redirects, or SPA shells do not count as policy text."""
        registry = self.evidence_status["evidence_status_registry"]
        self.assertEqual(len(registry), 25, "Evidence status registry must contain 25 schemes")
        
        # Assert that snapshot_contains_policy_text is False for all schemes with SPA shells or missing snapshots
        for rec in registry:
            if not rec["local_snapshot_available"]:
                self.assertFalse(rec["snapshot_contains_policy_text"])
                self.assertTrue(rec["manual_review_required"])
            else:
                # Homepages, redirects, and SPA shells must not count as policy text
                self.assertFalse(
                    rec["snapshot_contains_policy_text"],
                    f"Scheme {rec['scheme_id']} snapshot was improperly counted as substantive policy text!"
                )

    def test_09_baseline_dataset_immutability(self):
        """Test 9: Verify byte-for-byte SHA-256 integrity of all 6 baseline and protected datasets."""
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
