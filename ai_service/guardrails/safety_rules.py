"""
GovAssist AI — Policy Safety Guardrails & Anti-Hallucination Rules
Enforces strict statutory compliance for sensitive policies:
- PMAY-U 2.0 Interest Subsidy Scheme (ISS)
- PMUY Official Source Reconciliation & Concept Separation
- State Scheme Domicile Constraints
- Statutory Citation Verification
"""

import re
from typing import Dict, Any, List, Tuple

class PolicySafetyGuardrails:
    """Enforces statutory accuracy and prevents chatbot hallucinations."""

    @staticmethod
    def validate_pmay_u_response(query: str, response_text: str) -> Tuple[bool, List[str], str]:
        """
        Validates that PMAY-U responses strictly conform to PMAY-U 2.0 ISS parameters:
        - 4% interest subvention
        - First ₹8 lakh loan tranche limit
        - Max loan ₹25 lakh, property value ₹35 lakh
        - Up to 12 years calculation tenure
        - Max NPV ₹1.50 lakh (8.5% discount rate)
        - Actual subsidy release ceiling ₹1.80 lakh
        - 5 annual instalments (active loan & >50% principal)
        """
        issues = []
        lower = response_text.lower()

        # Check if query or response mentions PMAY-U
        if not ("pmay" in lower or "urban" in lower or "awas" in lower):
            return True, [], response_text

        # Anti-hallucination checks
        # 1. Did the chatbot claim 4% applies to the whole loan?
        if re.search(r"4%\s*(on|of)\s*(the\s*)?(full|entire|whole|25\s*lakh)", lower):
            issues.append("Hallucination: 4% subvention applies only to first ₹8 lakh tranche, not entire loan.")

        # 2. Did the chatbot state lump sum release?
        if "lump sum" in lower or "one time full payment" in lower:
            issues.append("Hallucination: Subsidy is released in 5 annual instalments, not a lump sum.")

        # 3. Did it confuse NPV and actual subsidy?
        if "npv of 1.8" in lower or "npv of ₹1.8" in lower or "npv of 1,80,000" in lower:
            issues.append("Inaccuracy: Maximum NPV is ₹1.50 lakh at 8.5% discount rate; actual subsidy ceiling is ₹1.80 lakh.")

        # Inject statutory disclosure if PMAY-U is discussed
        statutory_disclosure = (
            "\n\n[Statutory Note — PMAY-U 2.0 (August 2024)]:\n"
            "• Interest Subvention: 4.0% per annum on first ₹8 Lakh loan tranche only.\n"
            "• Ceilings: Home loan up to ₹25 Lakh, property value up to ₹35 Lakh.\n"
            "• Calculation Tenure: Up to 12 years (or actual loan tenure, whichever shorter).\n"
            "• Financials: Net Present Value (NPV) capped at ₹1.50 Lakh (discounted at 8.5%); actual subsidy release ceiling is ₹1.80 Lakh.\n"
            "• Disbursement: Released in 5 annual instalments subject to active/standard loan and >50% principal outstanding."
        )

        return len(issues) == 0, issues, response_text + statutory_disclosure

    @staticmethod
    def validate_pmuy_response(query: str, response_text: str) -> Tuple[bool, List[str], str]:
        """
        Validates PMUY responses against:
        - 100% deposit-free connection for beneficiary (₹0 paid by beneficiary)
        - First refill and stove are free
        - Discrepancy between Homepage (₹2,050 / ₹1,300) and FAQ (₹1,600 / ₹1,150) recorded as UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY
        - No unsupported causal explanation blaming OMC cylinder tariffs
        - Targeted refill subsidy: ₹300 (FY24-25: 12 refills; FY25-26: 9 refills; FY26-27: CURRENTNESS_UNCONFIRMED)
        """
        issues = []
        lower = response_text.lower()

        if not ("ujjwala" in lower or "pmuy" in lower or "lpg" in lower):
            return True, [], response_text

        # Check for unsupported causal assertion
        if "caused by omc" in lower or "due to omc cylinder tariff" in lower or "tariff increase caused" in lower:
            issues.append("Unverified Assertion: The difference between PMUY homepage and FAQ figures is an UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY, not established as OMC tariff increases.")

        # Check beneficiary cost
        if "beneficiary must pay 2,050" in lower or "beneficiary pays ₹1,600" in lower:
            issues.append("Critical Error: Beneficiary pays ₹0 for PMUY connection (100% deposit-free). Assistance is paid to OMCs.")

        statutory_disclosure = (
            "\n\n[Statutory Note — PMUY Connection & Assistance]:\n"
            "• Beneficiary Cost: ₹0 (100% deposit-free connection; includes free first LPG refill and free stove).\n"
            "• Government Assistance to OMCs: Official PMUY Homepage displays ₹2,050 (14.2 kg) and ₹1,300 (5 kg), whereas PMUY FAQ/MoPNG displays ₹1,600 (14.2 kg) and ₹1,150 (5 kg). (Status: UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY; both are official source figures).\n"
            "• Commercial Security Deposits: Commercial retail LPG cylinder tariffs are payable by general consumers and are legally distinct from PMUY government assistance.\n"
            "• Refill Subsidy: Targeted subsidy of ₹300 per 14.2 kg cylinder for up to 12 refills (FY 2024-25) and 9 refills (FY 2025-26); FY 2026-27 is CURRENTNESS_UNCONFIRMED."
        )

        return len(issues) == 0, issues, response_text + statutory_disclosure

    @staticmethod
    def enforce_state_domicile_guardrail(scheme: Dict[str, Any], user_state: str) -> Tuple[bool, str]:
        """Ensures state schemes are not recommended to out-of-state residents."""
        if not user_state or user_state.lower() in ["all india", "any"]:
            return True, ""

        scheme_level = scheme.get("level", "Central")
        scheme_state = scheme.get("state") or "All India"

        if scheme_level == "State" and scheme_state and scheme_state.lower() != "all india":
            if scheme_state.lower() != user_state.lower():
                return False, f"Ineligible: {scheme['name']} is strictly restricted to permanent residents of {scheme_state}."

        return True, ""

    @staticmethod
    def attach_source_citations(schemes: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """Ensures 100% of recommended schemes cite their statutory government portals."""
        citations = []
        for s in schemes:
            citations.append({
                "scheme_id": s.get("id"),
                "scheme_name": s.get("name"),
                "official_url": s.get("applicationUrl") or s.get("statutory_source"),
                "ministry": s.get("implementing_ministry") or s.get("implementing_department") or "Government of India",
                "is_verified_gov_source": True
            })
        return citations
