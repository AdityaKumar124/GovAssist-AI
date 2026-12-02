#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.1 Batch 1 Evidence Integrity & Policy Audit Test Suite
Role: Senior Government Policy Auditor, Data Quality Engineer and Python Backend Architect

Tests:
1. Evidence completeness
2. Source authority authenticity
3. Date validity
4. Claim-count consistency
5. Correction traceability
6. Dataset integrity (SHA-256 baseline hashes)
7. Absence of silent unrestricted defaults
8. Missing evidence tracking
9. Policy-sensitive assertions (PMAY-G, NSAP, SBM-G, PMUY, PMAY-U 2.0, PMJJBY/PMSBY, APY, PMMVY)
"""

import hashlib
import json
import unittest
from pathlib import Path


class TestBatch1EvidenceIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_dir = Path(".")
        cls.batch1_path = cls.base_dir / "data/processed/schemes_batch_1_corrected.json"
        cls.pilot_path = cls.base_dir / "data/processed/schemes_pilot_corrected.json"
        cls.std_path = cls.base_dir / "data/processed/schemes_standardized.json"
        cls.schemes_path = cls.base_dir / "schemes.json"
        cls.schemes_backup_path = cls.base_dir / "schemes.backup.json"
        cls.orig_raw_path = cls.base_dir / "data/raw/schemes_original.json"

        cls.claims_path = cls.base_dir / "data/reports/phase_2_8_batch_1_claims.json"
        cls.corrections_path = cls.base_dir / "data/reports/phase_2_8_batch_1_corrections.json"
        cls.evidence_inv_path = cls.base_dir / "data/reports/source_evidence_inventory.json"
        cls.independent_review_path = cls.base_dir / "data/reports/phase_2_8_1_independent_review.json"

        # Load datasets
        with open(cls.batch1_path, "r", encoding="utf-8") as f:
            cls.batch1_schemes = {s["id"]: s for s in json.load(f)}

        with open(cls.claims_path, "r", encoding="utf-8") as f:
            cls.raw_claims = json.load(f).get("claims", [])

        with open(cls.corrections_path, "r", encoding="utf-8") as f:
            cls.corrections = json.load(f).get("corrections", [])

        with open(cls.evidence_inv_path, "r", encoding="utf-8") as f:
            cls.evidence_records = {
                r.get("scheme_id"): r for r in json.load(f).get("evidence_records", []) if r.get("scheme_id")
            }

        with open(cls.independent_review_path, "r", encoding="utf-8") as f:
            cls.review_doc = json.load(f)
            cls.structured_claims = cls.review_doc.get("structured_claims_inventory", [])

    def test_01_claim_count_consistency(self):
        """Test 1: Verify exactly 25 schemes and 350 claims (14 categories per scheme)."""
        self.assertEqual(len(self.batch1_schemes), 25, "Batch 1 must contain exactly 25 schemes")
        self.assertEqual(len(self.raw_claims), 350, "Total raw claims must be exactly 350")
        self.assertEqual(len(self.structured_claims), 350, "Total structured claims must be exactly 350")

        # Verify claims per scheme = 14
        claims_per_scheme = {}
        for c in self.structured_claims:
            sid = c["scheme_id"]
            claims_per_scheme[sid] = claims_per_scheme.get(sid, 0) + 1

        for sid, count in claims_per_scheme.items():
            self.assertEqual(count, 14, f"Scheme {sid} has {count} claims instead of 14")

    def test_02_evidence_completeness(self):
        """Test 2: Verify all 350 structured claims have non-empty evidence excerpts, URLs, and status."""
        for c in self.structured_claims:
            sid = c["scheme_id"]
            ctype = c["claim_type"]
            self.assertTrue(c["official_source_url"], f"Scheme {sid} claim {ctype} missing source URL")
            self.assertTrue(c["exact_evidence_excerpt"], f"Scheme {sid} claim {ctype} missing evidence excerpt")
            self.assertIn(
                c["verification_status"],
                ["VERIFIED", "PARTIALLY_VERIFIED", "CONTRADICTED", "OUTDATED", "MISSING_IN_DATASET"],
                f"Scheme {sid} claim {ctype} has invalid status {c['verification_status']}",
            )

    def test_03_source_authority_authenticity(self):
        """Test 3: Verify 100% of claims cite official Union Ministries or statutory bodies."""
        valid_authority_keywords = [
            "ministry", "government", "pfrda", "dfpd", "dac", "dof", "mnre",
            "mord", "mohua", "wcd", "lic", "rbi", "nabard", "sfac"
        ]
        for c in self.structured_claims:
            auth = c.get("source_authority", "").lower()
            self.assertTrue(
                any(kw in auth for kw in valid_authority_keywords),
                f"Claim {c['scheme_id']}:{c['claim_type']} has non-official authority: {c['source_authority']}",
            )

    def test_04_date_validity(self):
        """Test 4: Verify all claims have recorded publication or effective dates."""
        for c in self.structured_claims:
            self.assertIsNotNone(c.get("effective_date"), f"Claim {c['scheme_id']}:{c['claim_type']} missing effective date")
            self.assertGreater(len(str(c.get("effective_date")).strip()), 0)

    def test_05_correction_traceability(self):
        """Test 5: Verify all applied corrections in scheme records are backed by logged corrections."""
        logged_by_scheme = {}
        for corr in self.corrections:
            logged_by_scheme.setdefault(corr["scheme_id"], set()).add(corr["claim_category"])

        for sid, s in self.batch1_schemes.items():
            applied = s.get("verification_meta", {}).get("corrections_applied", [])
            logged = logged_by_scheme.get(sid, set())
            for c in applied:
                self.assertIn(c, logged, f"Scheme {sid} applied unlogged correction: {c}")

    def test_06_dataset_integrity_hashes(self):
        """Test 6: Verify byte-for-byte cryptographic integrity of all baseline datasets."""
        def get_sha256(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    h.update(chunk)
            return h.hexdigest()

        expected_hashes = {
            self.schemes_path: "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.schemes_backup_path: "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.orig_raw_path: "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
            self.std_path: "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a",
            self.pilot_path: "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d",
            self.batch1_path: "5d5a8321abcda267f8d8ed3eb12020bf0ad03fdcb0b296a029db54f6599588b3",
        }

        for path, expected in expected_hashes.items():
            actual = get_sha256(path)
            self.assertEqual(actual, expected, f"File {path} hash mismatch! Expected {expected}, got {actual}")

    def test_07_no_silent_unrestricted_defaults(self):
        """Test 7: Ensure no scheme was assigned unrestricted eligibility without negative criteria."""
        for sid, scheme in self.batch1_schemes.items():
            elig = scheme["eligibility"]
            excl = scheme.get("statutory_exclusions", [])
            is_unconstrained = (
                (elig.get("minAge") is None or elig.get("minAge") == 0)
                and elig.get("maxAge") is None
                and elig.get("maxIncome") is None
                and len(elig.get("occupations", [])) == 0
                and len(excl) == 0
            )
            self.assertFalse(is_unconstrained, f"Scheme {sid} was silently converted to unrestricted eligibility")

    def test_08_missing_evidence_tracking(self):
        """Test 8: Verify exactly 10 schemes lacking local HTML snapshots are flagged in manual review."""
        missing_count = sum(1 for c in self.review_doc.get("scheme_verdicts", []) if c["classification"] == "MANUAL_REVIEW_REQUIRED")
        self.assertEqual(missing_count, 10, f"Expected 10 schemes in MANUAL_REVIEW_REQUIRED, found {missing_count}")

    def test_09_policy_sensitive_rechecks(self):
        """Test 9: Independently assert policy compliance on all key sensitive schemes."""
        # 1. PMAY-G
        pmayg = self.batch1_schemes["pmay-gramin"]
        self.assertIsNone(pmayg["eligibility"]["maxIncome"])
        self.assertEqual(pmayg["financial_assistance"]["plains_grant"], 120000)
        self.assertEqual(pmayg["financial_assistance"]["hilly_difficult_grant"], 130000)
        self.assertGreaterEqual(len(pmayg["statutory_exclusions"]), 6)

        # 2. NSAP
        igndps = self.batch1_schemes["nsap-igndps"]
        self.assertEqual(igndps["eligibility"]["minAge"], 18)
        self.assertEqual(igndps["eligibility"]["maxAge"], 79)
        self.assertTrue(any("80%" in ex for ex in igndps["statutory_exclusions"]))

        # 3. SBM-G
        sbmg = self.batch1_schemes["swachh-bharat-gramin"]
        self.assertEqual(sbmg["financial_assistance"]["ihhl_incentive"], 12000)
        self.assertIn("60:40", sbmg["financial_assistance"]["central_state_sharing"])

        # 4. PMUY (Ujjwala 2.0)
        pmuy = self.batch1_schemes["pm-ujjwala-yojana"]
        self.assertEqual(pmuy["financial_assistance"]["connection_subsidy"], 1600)
        self.assertIn("300", pmuy["financial_assistance"]["targeted_cylinder_subsidy"])

        # 5. PMAY-U 2.0
        pmayu = self.batch1_schemes["pm-awas-yojana"]
        self.assertEqual(pmayu["financial_assistance"]["blc_assistance"], 150000)
        self.assertEqual(pmayu["financial_assistance"]["max_interest_subsidy"], 180000)

        # 6. PMJJBY & PMSBY
        self.assertEqual(self.batch1_schemes["pmjjby"]["financial_assistance"]["annual_premium"], 436)
        self.assertEqual(self.batch1_schemes["pmsby"]["financial_assistance"]["annual_premium"], 20)

        # 7. APY & PMMVY
        apy = self.batch1_schemes["atal-pension-yojana"]
        self.assertTrue(any("income tax" in ex.lower() for ex in apy["statutory_exclusions"]))

        pmmvy = self.batch1_schemes["pmmvy"]
        self.assertEqual(pmmvy["financial_assistance"]["first_child_grant"], 5000)
        self.assertIn("6,000", pmmvy["financial_assistance"]["second_child_girl_grant"])


if __name__ == "__main__":
    unittest.main()
