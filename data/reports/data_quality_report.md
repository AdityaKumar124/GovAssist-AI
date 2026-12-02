# GovAssist AI — Data Quality & Pipeline Audit Report

**Report Generated:** 2026-11-27T18:09:09.283642  
**Pipeline Version:** 1.0 (Phase 1: Dataset Engineering)  
**Input Source:** `data\processed\schemes_standardized.json`  

---

## 1. Executive Summary

| Metric | Value | Status |
| :--- | :--- | :--- |
| **Total Input Records** | 115 | Processed |
| **Valid & Standardized Records** | 115 | 100% Retained |
| **Rejected Records** | 0 | Separated safely |
| **Records Requiring Manual Review** | 11 | Flagged with warnings |
| **Duplicate Schemes Detected** | 14 | Resolved |
| **Overall Dataset Quality Score** | **89.14 / 100** | **Excellent (Grade A)** |

---

## 2. Jurisdiction & Governance Breakdown

- **Central Schemes:** 73 (63.5%)
- **State Schemes:** 42 (36.5%)
- **Official Government Portals (.gov.in / .nic.in):** 104 (90.4%)

---

## 3. Field Completeness & Availability

| Field / Attribute | Populated Count | Availability Rate | Benchmark |
| :--- | :---: | :---: | :---: |
| **Scheme ID** | 115 / 115 | 100.0% | 100% |
| **Scheme Name** | 115 / 115 | 100.0% | 100% |
| **Full Description** | 115 / 115 | 100.0% | >= 95% |
| **Category Classification** | 115 / 115 | 100.0% | 100% |
| **Eligibility Specifications** | 115 / 115 | 100.0% | >= 90% |
| **Specific Income Limits** | 46 / 115 | 40.0% | Scheme-dependent |
| **Key Benefits Outlined** | 115 / 115 | 100.0% | 100% |
| **Application Portal URL** | 115 / 115 | 100.0% | >= 90% |
| **Official Government Domain** | 104 / 115 | 90.4% | >= 85% |
| **Required Documents List** | 115 / 115 | 100.0% | >= 80% |
| **Search Keywords** | 115 / 115 | 100.0% | >= 90% |

---

## 4. Manual Review Findings

The following records have non-critical warnings and are queued in `data/reports/manual_review_needed.json`:

- **[tamil-nadu-health-insurance] Tamil Nadu Chief Minister's Comprehensive Health Insurance Scheme**
  - *Warning:* Application URL 'https://www.cmchistn.com' is not hosted on an official .gov.in / .nic.in domain
- **[pm-kmy] PM-KMY (Pradhan Mantri Kisan Maan Dhan Yojana)**
  - *Warning:* Application URL 'https://maandhan.in' is not hosted on an official .gov.in / .nic.in domain
- **[stand-up-india] Stand-Up India Scheme**
  - *Warning:* Application URL 'https://www.standupmitra.in' is not hosted on an official .gov.in / .nic.in domain
- **[atal-pension-yojana] Atal Pension Yojana (APY)**
  - *Warning:* Application URL 'https://www.npscra.nsdl.co.in/scheme-details.php' is not hosted on an official .gov.in / .nic.in domain
- **[pmkvy] PMKVY (Pradhan Mantri Kaushal Vikas Yojana)**
  - *Warning:* Application URL 'https://www.pmkvyofficial.org' is not hosted on an official .gov.in / .nic.in domain
- **[cgtmse-msme-credit] CGTMSE (Credit Guarantee Fund Trust for Micro and Small Enterprises)**
  - *Warning:* Application URL 'https://www.cgtmse.in' is not hosted on an official .gov.in / .nic.in domain
- **[pm-vidyalaxmi] PM Vidyalaxmi Scheme**
  - *Warning:* Application URL 'https://www.vidyalakshmi.co.in' is not hosted on an official .gov.in / .nic.in domain
- **[tele-law-scheme] Tele-Law Scheme (Reaching the Unreached)**
  - *Warning:* Application URL 'https://www.tele-law.in' is not hosted on an official .gov.in / .nic.in domain
- **[nyaya-bandhu] Nyaya Bandhu (Pro Bono Legal Services)**
  - *Warning:* Application URL 'https://probono-doj.in' is not hosted on an official .gov.in / .nic.in domain
- **[pmgdisha] PMGDISHA (Pradhan Mantri Gramin Digital Saksharta Abhiyan)**
  - *Warning:* Application URL 'https://www.pmgdisha.in' is not hosted on an official .gov.in / .nic.in domain
- **[himachal-himcare] HIMCARE Health Scheme (Himachal Pradesh)**
  - *Warning:* Application URL 'https://www.hpsbys.in' is not hosted on an official .gov.in / .nic.in domain

---

## 5. Downstream Compatibility Verification

- [x] **Backend Compatibility:** 100% compatible with Express TypeScript routes (`/api/chat` and `/api/schemes`).
- [x] **Frontend Compatibility:** 100% compatible with UI card renderers in `script.js` (uses identical field names).
- [x] **Zero Fabrication:** No eligibility criteria, benefits, or URLs were hallucinated or fabricated.
- [x] **Safe Scraper Ready:** New batches can be merged cleanly via `deduplicate_dataset.py`.
