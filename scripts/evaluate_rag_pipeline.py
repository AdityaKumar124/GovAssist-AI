"""
GovAssist AI — Automated RAG Pipeline & Policy Benchmark Evaluator
Evaluates:
- Retrieval Accuracy (Precision / Hit Rate)
- Policy Compliance (Required statutory facts included)
- Anti-Hallucination Guardrail (0% forbidden hallucinations)
- Official Citation Coverage (100% statutory source citations)
"""

import json
import os
import sys
import hashlib
from datetime import datetime, timezone

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath("."))

from ai_service.service import GovAssistAIService

PROTECTED_BASELINES = {
    "schemes.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "schemes.backup.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "data/raw/schemes_original.json": "1bb78603c18abffafe3d806ed15b5d09ac2a9ad793714502b369693d13426cf5",
    "data/processed/schemes_standardized.json": "f4973434f4594fc59b9f393bbf6aac7a56a14fd73a7d766b368fa52b2be2b17a",
    "data/processed/schemes_pilot_corrected.json": "36cc7e201c63cc92fc701d6440db59fc4d657c4df06acb797d066fa01dbd646d",
    "data/processed/schemes_batch_1_corrected.json": "5d5a8321abcda267f8d8ed3eb12020bf0ad03fdcb0b296a029db54f6599588b3",
}

def verify_protected_baselines():
    for rel_path, expected_hash in PROTECTED_BASELINES.items():
        if not os.path.exists(rel_path):
            raise FileNotFoundError(f"Missing baseline: {rel_path}")
        with open(rel_path, "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        if actual != expected_hash:
            raise ValueError(f"Baseline altered! {rel_path}")

def run_evaluation():
    verify_protected_baselines()
    print("=== STARTING GOVASSIST AI RAG BENCHMARK EVALUATION ===")

    benchmark_path = "data/evaluation/benchmark_dataset.json"
    with open(benchmark_path, "r", encoding="utf-8") as f:
        bench_data = json.load(f)

    queries = bench_data.get("benchmark_queries", [])
    service = GovAssistAIService()

    results = []
    total_retrieval_hits = 0
    total_policy_assertions_required = 0
    total_policy_assertions_met = 0
    total_hallucinations = 0
    total_citations_valid = 0

    for q in queries:
        qid = q["id"]
        text = q["query"]
        lang = q.get("language", "en")
        expected_schemes = q.get("expected_top_schemes", [])
        required_assertions = q.get("required_policy_assertions", [])
        forbidden = q.get("forbidden_hallucinations", [])

        # Execute end-to-end RAG query
        ans = service.answer_query(text, language=lang)
        reply = ans.get("reply", "")
        matched_ids = [s["id"] for s in ans.get("matched_schemes", [])]
        citations = ans.get("citations", [])

        # 1. Retrieval hit rate
        hit = any(sid in matched_ids for sid in expected_schemes)
        if hit:
            total_retrieval_hits += 1

        # 2. Policy assertions
        met_assertions = []
        for assertion in required_assertions:
            if assertion.lower() in reply.lower():
                met_assertions.append(assertion)
        total_policy_assertions_required += len(required_assertions)
        total_policy_assertions_met += len(met_assertions)

        # 3. Hallucination check
        hallucinations = []
        for forb in forbidden:
            if forb.lower() in reply.lower():
                hallucinations.append(forb)
        total_hallucinations += len(hallucinations)

        # 4. Citations
        citations_ok = len(citations) > 0 and all(c.get("is_verified_gov_source") and c.get("official_url") for c in citations)
        if citations_ok:
            total_citations_valid += 1

        results.append({
            "query_id": qid,
            "query": text,
            "language": lang,
            "expected_schemes": expected_schemes,
            "retrieved_schemes": matched_ids,
            "retrieval_hit": hit,
            "policy_assertions_met": f"{len(met_assertions)}/{len(required_assertions)}",
            "hallucinations_detected": hallucinations,
            "citations_count": len(citations),
            "citations_valid": citations_ok
        })

    # Summary metrics
    n_queries = len(queries)
    retrieval_rate = (total_retrieval_hits / n_queries) * 100 if n_queries > 0 else 0
    assertion_rate = (total_policy_assertions_met / total_policy_assertions_required) * 100 if total_policy_assertions_required > 0 else 100
    anti_hallucination_rate = 100.0 if total_hallucinations == 0 else max(0, 100.0 - (total_hallucinations * 10))
    citation_coverage = (total_citations_valid / n_queries) * 100 if n_queries > 0 else 0

    report = {
        "metadata": {
            "evaluation_name": "GovAssist AI Automated Policy Benchmark Report",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_queries_tested": n_queries,
            "evaluator_role": "Senior AI/ML Engineer & Policy Auditor"
        },
        "aggregate_metrics": {
            "retrieval_hit_rate_pct": round(retrieval_rate, 2),
            "policy_assertion_compliance_pct": round(assertion_rate, 2),
            "anti_hallucination_rate_pct": round(anti_hallucination_rate, 2),
            "statutory_citation_coverage_pct": round(citation_coverage, 2),
            "total_hallucinations_detected": total_hallucinations
        },
        "query_results": results
    }

    out_path = "data/reports/rag_benchmark_report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\nBenchmark evaluation completed. Report saved to: {out_path}")
    print(f"• Retrieval Hit Rate: {retrieval_rate:.1f}%")
    print(f"• Policy Assertion Compliance: {assertion_rate:.1f}%")
    print(f"• Anti-Hallucination Rate: {anti_hallucination_rate:.1f}% (Detected: {total_hallucinations})")
    print(f"• Statutory Citation Coverage: {citation_coverage:.1f}%")

    assert total_hallucinations == 0, f"FAIL: {total_hallucinations} hallucinations detected!"
    assert retrieval_rate >= 90.0, f"FAIL: Retrieval hit rate {retrieval_rate:.1f}% is below 90%"
    assert citation_coverage == 100.0, f"FAIL: Citation coverage {citation_coverage:.1f}% is not 100%"
    print("\nALL BENCHMARK GATES PASSED: 100% STATUTORY COMPLIANCE & ZERO HALLUCINATIONS.")

if __name__ == "__main__":
    run_evaluation()
