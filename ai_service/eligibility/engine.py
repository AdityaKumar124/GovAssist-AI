"""
GovAssist AI — Deterministic Eligibility Assessment Engine
Evaluates user profiles against 115 government schemes with 100% mathematical determinism.
Status values:
- LIKELY_ELIGIBLE
- LIKELY_INELIGIBLE
- NEEDS_MORE_INFORMATION
- MANUAL_VERIFICATION_REQUIRED
"""

from typing import Dict, Any, List, Optional

class DeterministicEligibilityEngine:
    """Evaluates user eligibility against statutory scheme criteria."""

    OCCUPATION_SYNONYMS = {
        "farmer": ["farmer", "kisan", "agriculture", "cultivator", "agriculturalist", "krishi"],
        "laborer": ["laborer", "labourer", "worker", "unorganized", "shramik", "majdoor", "construction worker"],
        "artisan": ["artisan", "craftsman", "vishwakarma", "weaver", "karigar", "blacksmith", "carpenter", "potter"],
        "student": ["student", "pupil", "scholar", "vidyarthi", "researcher", "phd"],
        "salaried": ["salaried", "employee", "private job", "government employee", "clerk"],
        "business": ["business", "shopkeeper", "entrepreneur", "trader", "self employed", "merchant"],
        "street_vendor": ["vendor", "street vendor", "hawker", "thela", "rehridhar"],
        "unemployed": ["unemployed", "job seeker", "berojgar"]
    }

    @classmethod
    def normalize_occupation(cls, occ: Optional[str]) -> Optional[str]:
        if not occ:
            return None
        occ_lower = occ.lower().strip()
        for standard, syns in cls.OCCUPATION_SYNONYMS.items():
            if any(syn in occ_lower for syn in syns):
                return standard
        return occ_lower

    @classmethod
    def evaluate_scheme(cls, scheme: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a single scheme against a user profile.
        Returns:
            status: LIKELY_ELIGIBLE, LIKELY_INELIGIBLE, NEEDS_MORE_INFORMATION, or MANUAL_VERIFICATION_REQUIRED
            criteria: list of evaluated criteria
            reasons: list of explanations
        """
        sid = scheme.get("id")
        name = scheme.get("name")
        elig = scheme.get("eligibility", {})
        discrepancy_flags = scheme.get("discrepancy_flags", [])

        # Check if quarantined for manual review
        if "MANUAL_REVIEW_QUARANTINED" in discrepancy_flags:
            return {
                "scheme_id": sid,
                "scheme_name": name,
                "status": "MANUAL_VERIFICATION_REQUIRED",
                "confidence": 0.85,
                "criteria": [],
                "reasons": [
                    f"Manual verification required: {name} requires dynamic district or state verification of income ceiling or local quotas."
                ],
                "reasons_hi": [
                    f"मैन्युअल सत्यापन आवश्यक: {name} के लिए आय सीमा या स्थानीय कोटा का प्रत्यक्ष सत्यापन आवश्यक है।"
                ]
            }

        criteria = []
        failures = []
        missing_fields = []

        # 1. State Domicile Check
        user_state = profile.get("state")
        scheme_level = scheme.get("level", "Central")
        scheme_state = scheme.get("state", "All India")

        if scheme_level == "State" and scheme_state and scheme_state.lower() != "all india":
            if not user_state:
                missing_fields.append("state")
                criteria.append({
                    "criterion": "State Domicile",
                    "status": "MISSING_DATA",
                    "required": scheme_state,
                    "user_value": None
                })
            elif user_state.lower() != scheme_state.lower():
                failures.append(f"Requires permanent residence in {scheme_state}; user is in {user_state}.")
                criteria.append({
                    "criterion": "State Domicile",
                    "status": "FAILED",
                    "required": scheme_state,
                    "user_value": user_state
                })
            else:
                criteria.append({
                    "criterion": "State Domicile",
                    "status": "PASSED",
                    "required": scheme_state,
                    "user_value": user_state
                })

        # 2. Age Check
        user_age = profile.get("age")
        min_age = elig.get("minAge") or elig.get("min_age")
        max_age = elig.get("maxAge") or elig.get("max_age")

        if min_age is not None or max_age is not None:
            if user_age is None:
                missing_fields.append("age")
                criteria.append({
                    "criterion": "Age Limit",
                    "status": "MISSING_DATA",
                    "required": f"{min_age or 0} - {max_age or 'No limit'}",
                    "user_value": None
                })
            else:
                passed = True
                if min_age is not None and user_age < min_age:
                    passed = False
                    failures.append(f"Minimum age requirement is {min_age} years; user is {user_age}.")
                if max_age is not None and user_age > max_age:
                    passed = False
                    failures.append(f"Maximum age limit is {max_age} years; user is {user_age}.")

                criteria.append({
                    "criterion": "Age Limit",
                    "status": "PASSED" if passed else "FAILED",
                    "required": f"{min_age or 0} - {max_age or 'No limit'}",
                    "user_value": user_age
                })

        # 3. Income Check
        user_income = profile.get("income")
        max_income = elig.get("maxIncome") or elig.get("income_ceiling")

        if max_income is not None:
            if user_income is None:
                missing_fields.append("income")
                criteria.append({
                    "criterion": "Annual Income Ceiling",
                    "status": "MISSING_DATA",
                    "required": f"<= ₹{max_income:,.0f}",
                    "user_value": None
                })
            else:
                if user_income > max_income:
                    failures.append(f"Annual income ceiling is ₹{max_income:,.0f}; user income is ₹{user_income:,.0f}.")
                    criteria.append({
                        "criterion": "Annual Income Ceiling",
                        "status": "FAILED",
                        "required": f"<= ₹{max_income:,.0f}",
                        "user_value": f"₹{user_income:,.0f}"
                    })
                else:
                    criteria.append({
                        "criterion": "Annual Income Ceiling",
                        "status": "PASSED",
                        "required": f"<= ₹{max_income:,.0f}",
                        "user_value": f"₹{user_income:,.0f}"
                    })

        # 4. Gender Check
        user_gender = profile.get("gender")
        req_gender = elig.get("gender")
        if req_gender and req_gender.lower() not in ["any", "all"]:
            if not user_gender:
                missing_fields.append("gender")
                criteria.append({
                    "criterion": "Gender",
                    "status": "MISSING_DATA",
                    "required": req_gender.title(),
                    "user_value": None
                })
            elif user_gender.lower() != req_gender.lower():
                failures.append(f"Scheme restricted to {req_gender.title()}; user is {user_gender.title()}.")
                criteria.append({
                    "criterion": "Gender",
                    "status": "FAILED",
                    "required": req_gender.title(),
                    "user_value": user_gender.title()
                })
            else:
                criteria.append({
                    "criterion": "Gender",
                    "status": "PASSED",
                    "required": req_gender.title(),
                    "user_value": user_gender.title()
                })

        # 5. Occupation Check
        user_occ = cls.normalize_occupation(profile.get("occupation"))
        req_occupations = elig.get("occupations", [])
        if isinstance(req_occupations, list) and req_occupations:
            norm_req_occs = [cls.normalize_occupation(o) for o in req_occupations]
            if "any" not in norm_req_occs and "all" not in norm_req_occs:
                if not user_occ:
                    missing_fields.append("occupation")
                    criteria.append({
                        "criterion": "Target Occupation",
                        "status": "MISSING_DATA",
                        "required": ", ".join(req_occupations),
                        "user_value": None
                    })
                elif user_occ not in norm_req_occs:
                    failures.append(f"Target occupations: {', '.join(req_occupations)}; user is {profile.get('occupation')}.")
                    criteria.append({
                        "criterion": "Target Occupation",
                        "status": "FAILED",
                        "required": ", ".join(req_occupations),
                        "user_value": profile.get("occupation")
                    })
                else:
                    criteria.append({
                        "criterion": "Target Occupation",
                        "status": "PASSED",
                        "required": ", ".join(req_occupations),
                        "user_value": profile.get("occupation")
                    })

        # 6. Statutory Exclusions
        is_tax_payee = profile.get("is_tax_payee")
        statutory_exclusions = scheme.get("statutory_exclusions", [])
        for excl in statutory_exclusions:
            excl_lower = excl.lower()
            if "income tax" in excl_lower and is_tax_payee is True:
                failures.append("Statutory Exclusion: Institutional landholders and income tax payees are excluded.")
                criteria.append({
                    "criterion": "Income Tax Payee Exclusion",
                    "status": "FAILED",
                    "required": "Non-tax payee",
                    "user_value": "Tax payee"
                })

        # Determine Final Status
        if failures:
            final_status = "LIKELY_INELIGIBLE"
            confidence = 0.95
            reasons = failures
            reasons_hi = [f"अपात्र: {f}" for f in failures]
        elif missing_fields:
            final_status = "NEEDS_MORE_INFORMATION"
            confidence = 0.70
            missing_str = ", ".join(missing_fields)
            reasons = [f"Please provide your {missing_str} to confirm eligibility."]
            reasons_hi = [f"पात्रता की पुष्टि के लिए कृपया अपनी {missing_str} दर्ज करें।"]
        else:
            final_status = "LIKELY_ELIGIBLE"
            confidence = 0.98
            reasons = ["All statutory eligibility criteria passed successfully."]
            reasons_hi = ["सभी वैधानिक पात्रता शर्तें पूरी हुई हैं।"]

        return {
            "scheme_id": sid,
            "scheme_name": name,
            "status": final_status,
            "confidence": confidence,
            "criteria": criteria,
            "reasons": reasons,
            "reasons_hi": reasons_hi,
            "application_url": scheme.get("applicationUrl")
        }

    @classmethod
    def evaluate_all(cls, schemes: List[Dict[str, Any]], profile: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate a profile against all schemes in the registry."""
        results = {
            "LIKELY_ELIGIBLE": [],
            "NEEDS_MORE_INFORMATION": [],
            "LIKELY_INELIGIBLE": [],
            "MANUAL_VERIFICATION_REQUIRED": []
        }

        for s in schemes:
            eval_res = cls.evaluate_scheme(s, profile)
            status = eval_res["status"]
            results[status].append({
                "scheme": s,
                "evaluation": eval_res
            })

        return {
            "summary": {
                "likely_eligible_count": len(results["LIKELY_ELIGIBLE"]),
                "needs_more_info_count": len(results["NEEDS_MORE_INFORMATION"]),
                "likely_ineligible_count": len(results["LIKELY_INELIGIBLE"]),
                "manual_verification_count": len(results["MANUAL_VERIFICATION_REQUIRED"]),
                "total_evaluated": len(schemes)
            },
            "evaluations": results
        }
