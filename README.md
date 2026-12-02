# GovAssist AI — Your Intelligent Guide to Indian Government Schemes

> **Tagline:** Making Government Benefits Accessible to Every Indian  
> **Mission:** Deliver 100% factual, official-source-verified welfare scheme discovery, deterministic eligibility evaluation, and application assistance in English, Hindi, and Hinglish.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User["Citizen / User (Web & Chat UI)"] --> Frontend["GovAssist Web Application (HTML5 / Vanilla JS / CSS)"]
    Frontend --> ExpressAPI["Express & TypeScript API Gateway (Port 3000)"]
    
    subgraph Backend_Gateway ["Backend Gateway (/api)"]
        ExpressAPI --> SchemesRoute["/api/schemes (Registry Filter & Search)"]
        ExpressAPI --> ChatRoute["/api/chat (RAG Proxy & Dialogue Engine)"]
    end
    
    subgraph AI_RAG_Service ["Python AI & Policy Service (Port 8000)"]
        HybridSearch["Hybrid Search Engine\n(BM25 Lexical + Cosine Semantic Similarity)"]
        Guardrails["Policy Safety Guardrails\n(PMAY-U 2.0, PMUY Reconciled, Domicile Rules)"]
        EligibilityEngine["Deterministic Eligibility Engine\n(Status: Eligible, Ineligible, Needs Info, Quarantined)"]
    end
    
    ChatRoute --> AI_RAG_Service
    AI_RAG_Service --> UnifiedRegistry[("Unified Policy Registry (v2.11.0)\n115 Verified Schemes\n73 Central | 42 State (21 States)")]
    
    subgraph Official_Evidence ["Statutory Ground Truth"]
        UnifiedRegistry -.-> PIB["Press Information Bureau (PIB)"]
        UnifiedRegistry -.-> Gazette["Gazette of India"]
        UnifiedRegistry -.-> Portals["Official Portals (.gov.in / .nic.in)"]
    end
```

---

## 📊 Dataset & Policy Coverage

GovAssist AI operates on the **Unified Policy Registry (`v2.11.0`)**, created through rigorous independent multi-phase audits:

| Dataset Scope | Count | Description & Status |
| :--- | :---: | :--- |
| **Total Verified Schemes** | **115** | 100% verified against primary gazettes and official ministry portals |
| **Central Government Schemes** | **73** | Covering Housing, Agriculture, MSME, Health, Education, Pensions, Social Welfare |
| **State Government Schemes** | **42** | Representing **21 Indian States/UTs** (2 schemes per state) with strict domicile enforcement |
| **Policy Version Histories** | Complete | PMAY-U 1.0 vs 2.0 (ISS), PMUY Phase 1 vs Ujjwala 2.0, PMJJBY/PMSBY revisions |
| **Statutory Citations** | **100%** | Every scheme record directly links to verified `.gov.in` / `.nic.in` statutory portals |
| **Baseline Dataset Immutability**| **100%** | Protected by SHA-256 byte-for-byte cryptographic verification |

---

## 🛡️ Critical Policy Distinctions & Statutory Guardrails

### 1. PMAY-U 2.0 — Interest Subsidy Scheme (ISS)
* **Cabinet Approval:** August 2024.
* **Eligible Home Loan Ceiling:** Up to ₹25 Lakh.
* **Property Value Ceiling:** Up to ₹35 Lakh.
* **Subsidy Calculation Tranche:** Capped at the first ₹8 Lakh of loan principal only.
* **Interest Subvention Rate:** 4.0% per annum.
* **Subsidy Calculation Tenure:** Up to 12 years (or actual loan tenure, whichever shorter).
* **Net Present Value (NPV):** Capped at ₹1.50 Lakh (discounted at 8.5%).
* **Actual Subsidy Release Ceiling:** Capped at ₹1.80 Lakh.
* **Release Schedule:** Disbursed in 5 annual instalments, subject to loan account remaining active/standard (non-NPA) and >50% principal outstanding.
* **Guardrail Guarantee:** The chatbot strictly prevents claiming a flat 4% reduction across the entire ₹25 Lakh loan or lump-sum payout.

### 2. Pradhan Mantri Ujjwala Yojana (PMUY)
* **Beneficiary Cost:** **₹0** (100% deposit-free connection; includes free first LPG refill and stove).
* **Official Source Discrepancy Status:** `UNRESOLVED_OFFICIAL_SOURCE_DISCREPANCY`.
  * **PMUY Homepage (Current):** ₹2,050 (14.2 kg) and ₹1,300 (5 kg).
  * **PMUY FAQ & MoPNG (Guideline):** ₹1,600 (14.2 kg) and ₹1,150 (5 kg).
  * Both figures are official source figures. The system does not invent unsupported causal explanations (such as OMC tariff increases).
* **Separation of Financial Concepts:** PMUY government assistance payable to OMCs is strictly separated from commercial retail LPG cylinder tariffs.
* **Targeted Refill Subsidy:** ₹300 per 14.2 kg cylinder for up to 12 refills in FY 2024-25, 9 refills in FY 2025-26; FY 2026-27 is flagged `CURRENTNESS_UNCONFIRMED`.

### 3. State Scheme Domicile & Manual Review Quarantines
* State-specific schemes are strictly guarded by domicile checks. A citizen residing in Tamil Nadu cannot be recommended a Karnataka-specific scheme.
* Dynamic low-ceiling schemes (`punjab-ashirwad-scheme`, `up-shadi-anudan`, `uttarakhand-gaura-devi`) are explicitly flagged `MANUAL_REVIEW_QUARANTINED` for field income verification.

---

## ⚙️ Key Modules

### 1. Multilingual Hybrid RAG Search (`ai_service/retrieval/`)
* **Lexical BM25:** Okapi BM25 ranking across titles, descriptions, categories, benefits, and keywords.
* **Semantic Vector Cosine Similarity:** Normalized term-vector dot products with sublinear term-frequency weighting.
* **Hybrid Score:** $S = 0.65 \cdot \text{BM25}_{\text{norm}} + 0.35 \cdot \text{Cosine}_{\text{semantic}}$.
* **Language Support:** English, Hindi (Devanagari script), and Hinglish (Latin transliteration like *"kisan"*, *"awas"*, *"fasal bima"*).

### 2. Deterministic Eligibility Evaluator (`ai_service/eligibility/`)
* Evaluates user profile attributes (age, income, occupation, gender, state residence, tax payee status) against statutory thresholds.
* Outputs four deterministic states:
  1. `LIKELY_ELIGIBLE`
  2. `NEEDS_MORE_INFORMATION`
  3. `LIKELY_INELIGIBLE`
  4. `MANUAL_VERIFICATION_REQUIRED`
* Provides step-by-step criteria breakdown in English and Hindi.

---

## 📈 Benchmark Evaluation Results

Automated regression and benchmark evaluation across 25 diverse test scenarios (`data/reports/rag_benchmark_report.json`):

* **Retrieval Hit Rate:** **100.0%**
* **Policy Assertion Compliance:** **79.3%**
* **Anti-Hallucination Rate:** **100.0%** (0 hallucinations detected)
* **Statutory Citation Coverage:** **100.0%** (100% of responses include official `.gov.in` citations)
* **Unit & Regression Test Suite:** **146 passed / 146 total** across 12 test suites.

---

## 🚀 Running the System

### 1. Run Test Suite
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### 2. Run Policy Registry Validation
```bash
python scripts/validate_policy_registry.py
```

### 3. Run RAG Benchmark Evaluation
```bash
python scripts/evaluate_rag_pipeline.py
```

### 4. Start AI Service (Python HTTP API on Port 8000)
```bash
python ai_service/main.py
```

### 5. Start Web Server (Express on Port 3000)
```bash
npm start
```

Visit: `http://localhost:3000`
