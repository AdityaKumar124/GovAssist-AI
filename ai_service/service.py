"""
GovAssist AI — Central AI & RAG Service Layer
Connects Unified Policy Registry, Hybrid Search Engine, Policy Guardrails,
and Deterministic Eligibility Engine.
"""

import json
import os
from typing import Dict, Any, List, Optional
from ai_service.retrieval.hybrid_search import HybridSchemeSearchEngine
from ai_service.guardrails.safety_rules import PolicySafetyGuardrails
from ai_service.eligibility.engine import DeterministicEligibilityEngine

class GovAssistAIService:
    """Core RAG & Policy Orchestration Service."""

    def __init__(self, registry_path: str = "data/processed/unified_policy_registry.json"):
        if not os.path.exists(registry_path):
            raise FileNotFoundError(f"Registry not found at {registry_path}")

        with open(registry_path, "r", encoding="utf-8") as f:
            registry_data = json.load(f)

        self.metadata = registry_data.get("metadata", {})
        self.schemes = registry_data.get("schemes", [])
        self.schemes_by_id = {s["id"]: s for s in self.schemes}
        self.search_engine = HybridSchemeSearchEngine(self.schemes)
        self.guardrails = PolicySafetyGuardrails()
        self.eligibility_engine = DeterministicEligibilityEngine()

    def get_health(self) -> Dict[str, Any]:
        return {
            "status": "healthy",
            "version": self.metadata.get("version", "2.11.0"),
            "total_schemes": len(self.schemes),
            "central_schemes": sum(1 for s in self.schemes if s.get("level") == "Central"),
            "state_schemes": sum(1 for s in self.schemes if s.get("level") == "State"),
            "verified_official_sources": True
        }

    def retrieve(self, query: str, top_k: int = 5, state_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        scored = self.search_engine.search(query=query, top_k=top_k, state_filter=state_filter)
        results = []
        for s, score in scored:
            results.append({
                "scheme": s,
                "relevance_score": score
            })
        return results

    def evaluate_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        return self.eligibility_engine.evaluate_all(self.schemes, profile)

    def answer_query(self, query: str, profile: Optional[Dict[str, Any]] = None, language: str = "en") -> Dict[str, Any]:
        """
        End-to-End RAG Query Pipeline:
        1. Query classification and hybrid retrieval
        2. Domicile and eligibility filtering
        3. Anti-hallucination guardrail validation
        4. Statutory citation compilation
        5. Multilingual synthesis
        """
        profile = profile or {}
        user_state = profile.get("state")
        is_hindi = (language == "hi") or any('\u0900' <= c <= '\u097F' for c in query)

        # 1. Retrieve relevant schemes
        retrieved = self.retrieve(query, top_k=6, state_filter=user_state)
        matched_schemes = [r["scheme"] for r in retrieved]

        # 2. Filter schemes through domicile guardrails
        valid_schemes = []
        for s in matched_schemes:
            allowed, _ = self.guardrails.enforce_state_domicile_guardrail(s, user_state)
            if allowed:
                valid_schemes.append(s)

        # Fallback if no specific schemes matched
        if not valid_schemes:
            if is_hindi:
                reply = (
                    "नमस्ते! मुझे आपके प्रश्न से संबंधित कोई विशिष्ट सरकारी योजना नहीं मिली। "
                    "कृपया अपने बारे में अधिक विवरण प्रदान करें (जैसे कि आपकी आयु, वार्षिक आय, व्यवसाय या राज्य) "
                    "ताकि हम आपके लिए सबसे उपयुक्त कल्याणकारी योजनाओं की पहचान कर सकें।"
                )
            else:
                reply = (
                    "Namaste! I couldn't find specific schemes matching your exact query. "
                    "Please provide more details about yourself (such as your age, annual household income, "
                    "occupation, or home state) so I can identify the most relevant welfare schemes for you."
                )
            return {
                "reply": reply,
                "matched_schemes": [],
                "citations": [],
                "language": "hi" if is_hindi else "en"
            }

        # 3. Format primary response text
        if is_hindi:
            reply_lines = [
                f"आपके प्रश्न के आधार पर, यहाँ {len(valid_schemes)} महत्वपूर्ण सरकारी योजनाएं हैं जिनके विवरण आधिकारिक सरकारी स्रोतों से सत्यापित हैं:\n"
            ]
            for idx, s in enumerate(valid_schemes[:4], 1):
                name = s.get("name_hi") or s.get("name")
                desc = s.get("description", "")
                benefits = s.get("financial_assistance", {}).get("nature") or s.get("benefits", "")
                reply_lines.append(f"{idx}. **{name}**\n   • विवरण: {desc}\n   • लाभ: {benefits}")
        else:
            reply_lines = [
                f"Based on your query, here are {len(valid_schemes)} verified government schemes matching your needs:\n"
            ]
            for idx, s in enumerate(valid_schemes[:4], 1):
                name = s.get("name")
                desc = s.get("description", "")
                benefits = s.get("financial_assistance", {}).get("nature") or s.get("benefits", "")
                reply_lines.append(f"{idx}. **{name}**\n   • Description: {desc}\n   • Key Benefit: {benefits}")

        base_reply = "\n\n".join(reply_lines)

        # 4. Apply Policy Safety Guardrails (PMAY-U 2.0 & PMUY)
        _, _, base_reply = self.guardrails.validate_pmay_u_response(query, base_reply)
        _, _, base_reply = self.guardrails.validate_pmuy_response(query, base_reply)

        # 5. Attach Official Statutory Citations
        citations = self.guardrails.attach_source_citations(valid_schemes[:4])

        return {
            "reply": base_reply,
            "matched_schemes": valid_schemes[:4],
            "citations": citations,
            "language": "hi" if is_hindi else "en"
        }
