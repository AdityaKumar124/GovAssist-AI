#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8.1 Automated Test Execution & Results Logger
Runs unittest suite tests/test_batch_1_policy_regression.py and generates:
data/reports/phase_2_8_1_test_results.json
"""

import json
import os
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

# Add workspace to path
sys.path.insert(0, str(Path(".").resolve()))

from tests.test_batch_1_policy_regression import TestBatch1PolicyRegression


def run_tests_and_log():
    suite = unittest.TestLoader().loadTestsFromTestCase(TestBatch1PolicyRegression)
    total_tests = suite.countTestCases()
    
    test_results_list = []
    passed_count = 0
    failed_count = 0
    error_count = 0

    class CustomResult(unittest.TestResult):
        def __init__(self):
            super().__init__()
            self.start_times = {}

        def startTest(self, test):
            super().startTest(test)
            self.start_times[test.id()] = time.time()

        def addSuccess(self, test):
            super().addSuccess(test)
            elapsed = time.time() - self.start_times.get(test.id(), time.time())
            test_results_list.append({
                "test_name": test._testMethodName,
                "docstring": test._testMethodDoc.strip() if test._testMethodDoc else "",
                "status": "PASSED",
                "duration_seconds": round(elapsed, 4),
                "error": None
            })

        def addFailure(self, test, err):
            super().addFailure(test, err)
            elapsed = time.time() - self.start_times.get(test.id(), time.time())
            test_results_list.append({
                "test_name": test._testMethodName,
                "docstring": test._testMethodDoc.strip() if test._testMethodDoc else "",
                "status": "FAILED",
                "duration_seconds": round(elapsed, 4),
                "error": self._exc_info_to_string(err, test)
            })

        def addError(self, test, err):
            super().addError(test, err)
            elapsed = time.time() - self.start_times.get(test.id(), time.time())
            test_results_list.append({
                "test_name": test._testMethodName,
                "docstring": test._testMethodDoc.strip() if test._testMethodDoc else "",
                "status": "ERROR",
                "duration_seconds": round(elapsed, 4),
                "error": self._exc_info_to_string(err, test)
            })

    result = CustomResult()
    start_all = time.time()
    suite.run(result)
    total_duration = time.time() - start_all

    passed_count = len(result.successes) if hasattr(result, 'successes') else (total_tests - len(result.failures) - len(result.errors))
    failed_count = len(result.failures)
    error_count = len(result.errors)

    report = {
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "test_suite": "tests/test_batch_1_policy_regression.py",
            "phase": "Phase 2.8.1 - Automated Policy Regression & Evidence Testing",
            "python_version": sys.version,
            "total_execution_duration_seconds": round(total_duration, 4)
        },
        "summary": {
            "total_tests": total_tests,
            "passed": passed_count,
            "failed": failed_count,
            "errors": error_count,
            "success_rate_percentage": round((passed_count / total_tests) * 100, 2) if total_tests > 0 else 0
        },
        "detailed_results": test_results_list
    }

    out_path = Path("data/reports/phase_2_8_1_test_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"Executed {total_tests} tests: {passed_count} passed, {failed_count} failed, {error_count} errors.")
    print(f"Results written to: {out_path}")
    return failed_count == 0 and error_count == 0


if __name__ == "__main__":
    success = run_tests_and_log()
    sys.exit(0 if success else 1)
