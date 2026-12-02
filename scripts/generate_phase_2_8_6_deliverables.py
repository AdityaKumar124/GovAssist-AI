#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.6 PMUY Assistance Classification and Evidence Correction Generator
Role: Senior Government Policy Auditor & Python Backend Architect

Generates:
1. data/reports/phase_2_8_6_classification_correction.json

Key mandates:
1. Correct unsupported causal explanation: remove assertion that homepage reflects OMC tariff increases.
   Record cause as UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY.
2. Separate two distinct financial concepts:
   A. PMUY government connection assistance payable to OMCs (deposit-free for beneficiaries).
   B. Ordinary commercial LPG connection security deposits/tariffs payable by consumers.
   Do not use commercial tariffs as evidence for PMUY assistance.
3. Preserve official figures from Homepage (₹2,050 and ₹1,300) and FAQ/MoPNG (₹1,600 and ₹1,150) without inventing effective dates or supersession.
4. Codify chatbot response behavior enforcing non-conflation and unestablished discrepancy status.
5. Re-verify PMAY-U 2.0 actuarial and release parameters (NPV ₹1.50L @ 8.5%, release ₹1.80L, 12 years, 5 instalments, conditions).
"""

import json
from datetime import datetime, timezone
from pathlib import Path


def generate_deliverables():
    base_dir = Path(".")
    reports_dir = base_dir / "data" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp_iso = datetime.now(timezone.utc).isoformat()
    audit_date_iso = "2026-11-29"

    classification_report = {
        "metadata": {
            "timestamp": timestamp_iso,
            "report_name": "Phase 2.8.6 PMUY Assistance Classification and Evidence Correction Report",
            "phase": "Phase 2.8.6",
            "auditor_role": "Senior Government Policy Auditor & Python Backend Architect",
            "status": "COMPLETED",
            "verdict": "CONDITIONAL PASS",
            "claim_100_percent_factual_accuracy": False,
            "batch_2_status": "PAUSED_AWAITING_EXPLICIT_USER_APPROVAL"
        },
        "task_1_causal_explanation_correction": {
            "prior_assertion_evaluated": "Homepage reflects OMC cylinder deposit tariff increases.",
            "correction_decision": "REMOVED_AND_DOWNGRADED",
            "audit_rationale": "The causal hypothesis that the PMUY homepage connection assistance table was updated directly due to commercial OMC domestic cylinder deposit tariff revisions is unestablished by primary statutory evidence. Neither MoPNG nor PMUY publishes an official circular linking commercial retail deposit schedules to government budgetary assistance per connection.",
            "unsupported_causal_assertion_removed": True,
            "recorded_discrepancy_cause": "UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY",
            "official_status": "The difference between the PMUY homepage table and the PMUY FAQ / MoPNG table represents an active intra-agency web portal conflict with no established causal explanation published in official gazettes."
        },
        "task_2_separation_of_financial_concepts": {
            "concept_separation_enforced": True,
            "category_a_pmuy_government_connection_assistance": {
                "category_id": "PMUY_GOVERNMENT_CONNECTION_ASSISTANCE",
                "definition": "Budgetary grant / financial assistance funded by the Central Government and transferred to Public Sector Oil Marketing Companies (IOCL, BPCL, HPCL) to establish deposit-free LPG connections for eligible adult women from poor households.",
                "beneficiary_financial_obligation": "100% Deposit-Free. The official PMUY FAQ explicitly states that eligible beneficiaries receive a deposit-free connection without paying the distributor for the listed components (cylinder, regulator, hose, card, installation/demonstration).",
                "commercial_tariff_proxy_prohibited": True,
                "preserved_official_figures": {
                    "homepage_display": {
                        "source_url": "https://www.pmuy.gov.in/index.aspx",
                        "page_title": "Pradhan Mantri Ujjwala Yojana 2.0 - Official Portal Home",
                        "last_checked": audit_date_iso,
                        "source_effective_date": None,  # Not published in page text; DO NOT INVENT
                        "policy_effective_date": None,  # Not published in page text; DO NOT INVENT
                        "connection_14_2_kg": {
                            "total_amount": 2050,
                            "cylinder_deposit": 1700,
                            "pressure_regulator": 150,
                            "lpg_hose": 100,
                            "consumer_card": 25,
                            "installation_demonstration": 75
                        },
                        "connection_5_kg": {
                            "total_amount": 1300,
                            "cylinder_deposit": 950,
                            "pressure_regulator": 150,
                            "lpg_hose": 100,
                            "consumer_card": 25,
                            "installation_demonstration": 75
                        }
                    },
                    "faq_and_mopng_display": {
                        "source_urls": [
                            "https://www.pmuy.gov.in/faq.html",
                            "https://mopng.gov.in/en/page/46"
                        ],
                        "page_titles": [
                            "Pradhan Mantri Ujjwala Yojana - Frequently Asked Questions",
                            "Ministry of Petroleum and Natural Gas - PMUY Norms Table 1"
                        ],
                        "last_checked": audit_date_iso,
                        "source_effective_date": None,  # Not date-stamped in FAQ HTML; DO NOT INVENT
                        "policy_effective_date": None,  # Specific supersession date unestablished; DO NOT INVENT
                        "connection_14_2_kg": {
                            "total_amount": 1600,
                            "cylinder_deposit": 1250,
                            "pressure_regulator": 150,
                            "lpg_hose": 100,
                            "consumer_card": 25,
                            "installation_demonstration": 75
                        },
                        "connection_5_kg": {
                            "total_amount": 1150,
                            "cylinder_deposit": 800,
                            "pressure_regulator": 150,
                            "lpg_hose": 100,
                            "consumer_card": 25,
                            "installation_demonstration": 75
                        }
                    }
                },
                "formal_supersession_asserted": False,
                "discrepancy_classification": "UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY"
            },
            "category_b_ordinary_commercial_lpg_connection_tariffs": {
                "category_id": "COMMERCIAL_LPG_CONNECTION_TARIFFS",
                "definition": "General market equipment security deposits, connection charges, and retail tariffs paid directly out-of-pocket by ordinary retail/commercial non-PMUY consumers to LPG distributorships.",
                "beneficiary_financial_obligation": "Full retail equipment security deposit and inspection charges borne directly by the retail consumer.",
                "treatment_in_pmuy_audit": "EXCLUDED. Ordinary commercial LPG tariffs must NOT be used as evidence or explanatory rationale for PMUY government assistance amounts."
            }
        },
        "task_3_chatbot_response_safety": {
            "canonical_query": "How much PMUY connection assistance is provided?",
            "mandatory_response_structure": [
                "1. State Current Homepage Figures: Explain that the current official PMUY homepage (pmuy.gov.in) displays cash assistance of ₹2,050 for a 14.2 kg connection (with ₹1,700 cylinder deposit) and ₹1,300 for a 5 kg connection (with ₹950 cylinder deposit).",
                "2. State FAQ / Ministry Figures: Explain that the official PMUY FAQ and Ministry of Petroleum web pages still display older figures of ₹1,600 (for 14.2 kg) and ₹1,150 (for 5 kg).",
                "3. State Discrepancy is Unresolved: State clearly that the reason for the difference between these official pages has not been conclusively established by any published government notification (marked as UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY).",
                "4. Clarify Deposit-Free Nature: Explain that under PMUY, eligible beneficiaries receive deposit-free connections without paying the distributor for the listed setup components.",
                "5. Distinct from Commercial Tariffs: Do not confuse PMUY government assistance with ordinary commercial LPG connection deposits or tariffs paid by general retail consumers.",
                "6. Distinct from Refill Subsidy: Do not confuse connection assistance with the separate ₹300 targeted refill subsidy provided on subsequent cylinder refills."
            ],
            "forbidden_hallucinations": [
                "Asserting that the homepage figures are caused by OMC cylinder deposit tariff increases.",
                "Claiming that one official page formally supersedes the other without citing a Gazette notification.",
                "Inventing an effective date for the homepage or FAQ tables.",
                "Conflating PMUY deposit-free assistance with ordinary commercial LPG connection fees.",
                "Conflating connection setup assistance with subsequent cylinder refill subsidies."
            ]
        },
        "task_4_pmay_u_2_0_consistency_verification": {
            "scheme_id": "pm-awas-yojana",
            "scheme_name": "PMAY (Pradhan Mantri Awas Yojana - Urban / PMAY-U 2.0)",
            "primary_guidelines_source": "https://pmaymis.gov.in/PMAYMIS2_2024/Operational-Guidelines-of-PMAY-U-2.pdf",
            "iss_portal_source": "https://pmaymis.gov.in/PMAYMIS2_2024/interest-subsidy-scheme-ISS.html",
            "actuarial_and_release_parameters": {
                "npv_discount_rate": 8.5,
                "npv_discount_rate_display": "8.5% per annum statutory discount rate",
                "maximum_npv": 150000,
                "maximum_npv_display": "₹1.50 Lakh maximum Net Present Value",
                "actual_subsidy_release_ceiling": 180000,
                "actual_subsidy_release_ceiling_display": "₹1.80 Lakh statutory release ceiling",
                "subsidy_calculation_period_years": 12,
                "subsidy_calculation_period_display": "Up to 12 years (or actual loan tenure, whichever shorter)",
                "eligible_calculation_loan_tranche": 800000,
                "eligible_calculation_loan_tranche_display": "First ₹8.00 Lakh of home loan only",
                "maximum_loan_amount_ceiling": 2500000,
                "maximum_property_value_ceiling": 3500000,
                "release_schedule_instalments": 5,
                "guaranteed_equal_payments": False,
                "loan_account_release_conditions": [
                    "Home loan account must remain Active and Standard (Non-NPA) asset classification",
                    "Principal outstanding must exceed 50% at the time of each annual instalment release"
                ]
            },
            "status": "VERIFIED_AND_UNMODIFIED"
        }
    }

    out_file = reports_dir / "phase_2_8_6_classification_correction.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(classification_report, f, indent=2, ensure_ascii=False)
    print(f"Created: {out_file}")


if __name__ == "__main__":
    generate_deliverables()
