"""
Unit Tests for Phase 3 & 4: Multilingual RAG Engine & Eligibility Evaluator
"""

import unittest
from ai_service.service import GovAssistAIService

class TestAIService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = GovAssistAIService()

    def test_01_health_check(self):
        health = self.service.get_health()
        self.assertEqual(health["status"], "healthy")
        self.assertEqual(health["total_schemes"], 115)
        self.assertEqual(health["central_schemes"], 73)
        self.assertEqual(health["state_schemes"], 42)

    def test_02_hybrid_search_english(self):
        results = self.service.retrieve("farmer crop insurance assistance", top_k=5)
        self.assertTrue(len(results) > 0)
        scheme_ids = [r["scheme"]["id"] for r in results]
        # Should retrieve PM-KISAN or PMFBY
        self.assertTrue(any(sid in ["pm-kisan", "pm-fby", "kisan-credit-card"] for sid in scheme_ids))

    def test_03_hybrid_search_hindi(self):
        results = self.service.retrieve("किसान सम्मान निधि योजना", top_k=3)
        self.assertTrue(len(results) > 0)
        top_scheme = results[0]["scheme"]
        self.assertEqual(top_scheme["id"], "pm-kisan")

    def test_04_hybrid_search_hinglish(self):
        results = self.service.retrieve("ghar banane ke liye loan ya subsidy chahiye", top_k=5)
        self.assertTrue(len(results) > 0)
        scheme_ids = [r["scheme"]["id"] for r in results]
        self.assertTrue(any(sid in ["pm-awas-yojana", "pmay-gramin", "pmay-g"] for sid in scheme_ids))

    def test_05_pmay_u_guardrail(self):
        res = self.service.answer_query("Tell me about PMAY Urban home loan interest subsidy")
        self.assertIn("pm-awas-yojana", [s["id"] for s in res["matched_schemes"]])
        reply = res["reply"]
        # Verify 4% on first 8 lakh and 5 instalments
        self.assertIn("4.0%", reply)
        self.assertIn("8 Lakh", reply)
        self.assertIn("1.80 Lakh", reply)
        self.assertIn("5 annual instalments", reply)
        self.assertTrue(len(res["citations"]) > 0)

    def test_06_pmuy_guardrail(self):
        res = self.service.answer_query("How much do I need to pay for PM Ujjwala connection?")
        reply = res["reply"]
        self.assertIn("UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY", reply)
        self.assertIn("2,050", reply)
        self.assertIn("1,600", reply)
        self.assertIn("deposit-free", reply)
        self.assertIn("₹0", reply)

    def test_07_state_domicile_filtering(self):
        # User in Karnataka asking for schemes
        res_karnataka = self.service.answer_query("women empowerment financial assistance", profile={"state": "Karnataka"})
        karnataka_schemes = [s["id"] for s in res_karnataka["matched_schemes"] if s.get("level") == "State"]
        # Karnataka state schemes should only be from Karnataka
        for sid in karnataka_schemes:
            scheme = self.service.schemes_by_id[sid]
            self.assertEqual(scheme["state"], "Karnataka")

    def test_08_deterministic_eligibility_engine(self):
        # Test farmer profile
        farmer_profile = {
            "age": 35,
            "occupation": "farmer",
            "income": 120000,
            "state": "Uttar Pradesh",
            "is_tax_payee": False
        }
        eval_res = self.service.evaluate_profile(farmer_profile)
        summary = eval_res["summary"]
        self.assertTrue(summary["likely_eligible_count"] > 0)
        eligible_ids = [item["scheme"]["id"] for item in eval_res["evaluations"]["LIKELY_ELIGIBLE"]]
        self.assertIn("pm-kisan", eligible_ids)

    def test_09_high_income_disqualification(self):
        # Ultra high income profile
        high_income_profile = {
            "age": 40,
            "occupation": "salaried",
            "income": 2500000,  # 25 lakh/year
            "state": "Delhi",
            "is_tax_payee": True
        }
        eval_res = self.service.evaluate_profile(high_income_profile)
        ineligible_ids = [item["scheme"]["id"] for item in eval_res["evaluations"]["LIKELY_INELIGIBLE"]]
        # Schemes with low income ceiling should be ineligible
        self.assertIn("jan-dhan", ineligible_ids)

if __name__ == "__main__":
    unittest.main()
