#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.6: Live Source Verification Engine
Validates live HTTP availability, redirects, latency, and status codes of official government sources.
Does NOT mark schemes factually verified based on HTTP 200 alone.
"""

import argparse
import json
import logging
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import certifi

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("LiveSourceVerifier")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 GovAssist-AI/1.0"
)

DEFAULT_TIMEOUT = 10
DEFAULT_MAX_WORKERS = 5


def get_configured_session(user_agent: str = DEFAULT_USER_AGENT) -> requests.Session:
    """
    Create a configured requests.Session with realistic headers, limited retries,
    and strict SSL certificate verification anchored to certifi CA bundle.
    """
    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    })
    
    # Strict SSL verification enabled via certifi CA bundle (default verify=True)
    session.verify = certifi.where()
    
    # Configure retry adapter with exponential backoff for transient connection errors
    retry_strategy = Retry(
        total=2,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def is_valid_url(url: Optional[str]) -> bool:
    """Validate that the URL string has a valid HTTP/HTTPS scheme and network location."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def probe_url(
    url: str,
    session: requests.Session,
    timeout: int = DEFAULT_TIMEOUT,
) -> Dict[str, Any]:
    """
    Perform a live HTTP probe on the given URL:
    1. Attempts HTTP HEAD request first.
    2. Falls back to streaming GET if HEAD is rejected (405, 403, 501, or error).
    3. Tracks redirection, latency, status code, and content type.
    """
    url = url.strip()
    if not is_valid_url(url):
        return {
            "source_url": url,
            "final_url": url,
            "http_status": None,
            "is_reachable": False,
            "redirected": False,
            "response_time_ms": None,
            "content_type": "",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "error": "Invalid URL structure or non-HTTP scheme",
            "verification_status": "invalid_url",
        }

    start_time = time.perf_counter()
    checked_at = datetime.now(timezone.utc).isoformat()
    response = None
    used_method = "HEAD"
    last_error: Optional[str] = None

    try:
        # Step 1: Attempt HTTP HEAD
        try:
            head_resp = session.head(
                url,
                timeout=timeout,
                allow_redirects=True,
            )
            # Many gov portals return 405 Method Not Allowed or 403 Forbidden for HEAD
            if head_resp.status_code in (405, 403, 501, 500):
                used_method = "GET_FALLBACK"
            else:
                response = head_resp
        except (requests.exceptions.RequestException, Exception):
            used_method = "GET_FALLBACK"

        # Step 2: Fallback to streaming GET if HEAD wasn't conclusive
        if used_method == "GET_FALLBACK" or response is None:
            # stream=True ensures we only read headers initially, respecting server bandwidth
            response = session.get(
                url,
                timeout=timeout,
                allow_redirects=True,
                stream=True,
            )
            used_method = "GET"

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        status_code = response.status_code
        final_url = response.url
        content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()

        # Determine redirection
        # Compare normalized initial URL and final URL, or inspect response history
        has_redirect_history = bool(response.history and len(response.history) > 0)
        url_changed = final_url.rstrip("/") != url.rstrip("/")
        is_redirected = has_redirect_history or url_changed

        # Determine verification status honestly
        # Status categories: reachable, redirected, blocked, timeout, unreachable, invalid_url, pending
        if 200 <= status_code < 300:
            if is_redirected:
                # Differentiate cross-origin/path redirect vs minor trailing slash
                parsed_orig = urlparse(url)
                parsed_final = urlparse(final_url)
                if parsed_orig.netloc.lower() != parsed_final.netloc.lower() or parsed_orig.path.rstrip("/") != parsed_final.path.rstrip("/"):
                    v_status = "redirected"
                else:
                    v_status = "reachable"
            else:
                v_status = "reachable"
            is_reachable = True
        elif status_code in (401, 403, 429):
            v_status = "blocked"
            is_reachable = False
        elif status_code in (301, 302, 303, 307, 308):
            v_status = "redirected"
            is_reachable = True
        else:
            v_status = "unreachable"
            is_reachable = False

        return {
            "source_url": url,
            "final_url": final_url,
            "http_status": status_code,
            "is_reachable": is_reachable,
            "redirected": is_redirected,
            "response_time_ms": elapsed_ms,
            "content_type": content_type,
            "checked_at": checked_at,
            "error": None,
            "verification_status": v_status,
            "method_used": used_method,
        }

    except requests.exceptions.Timeout as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "source_url": url,
            "final_url": url,
            "http_status": None,
            "is_reachable": False,
            "redirected": False,
            "response_time_ms": elapsed_ms,
            "content_type": "",
            "checked_at": checked_at,
            "error": f"Timeout after {timeout}s: {type(exc).__name__}",
            "verification_status": "timeout",
        }

    except requests.exceptions.SSLError as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "source_url": url,
            "final_url": url,
            "http_status": None,
            "is_reachable": False,
            "redirected": False,
            "response_time_ms": elapsed_ms,
            "content_type": "",
            "checked_at": checked_at,
            "error": f"SSL / Certificate Verification Error: {str(exc)[:180]}",
            "verification_status": "unreachable",
        }

    except requests.exceptions.ConnectionError as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "source_url": url,
            "final_url": url,
            "http_status": None,
            "is_reachable": False,
            "redirected": False,
            "response_time_ms": elapsed_ms,
            "content_type": "",
            "checked_at": checked_at,
            "error": f"Connection / DNS Resolution Failure: {str(exc)[:180]}",
            "verification_status": "unreachable",
        }

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "source_url": url,
            "final_url": url,
            "http_status": None,
            "is_reachable": False,
            "redirected": False,
            "response_time_ms": elapsed_ms,
            "content_type": "",
            "checked_at": checked_at,
            "error": f"Unexpected error: {type(exc).__name__}: {str(exc)[:180]}",
            "verification_status": "unreachable",
        }


def run_synthetic_tests() -> bool:
    """Run verification on edge cases: invalid URLs, timeouts, redirects, 404s, missing URLs."""
    print("=" * 60)
    print("RUNNING SYNTHETIC VERIFICATION EDGE-CASE TESTS")
    print("=" * 60)

    test_cases = [
        ("Invalid Scheme", "ftp://invalid-scheme.gov.in/test", "invalid_url"),
        ("Missing / Malformed URL", "http://", "invalid_url"),
        ("None / Empty URL", "", "invalid_url"),
        ("Localhost Non-Existent", "http://127.0.0.1:59999/non-existent", "unreachable"),
        ("Official India Portal (Reachable)", "https://www.india.gov.in", ["reachable", "redirected"]),
    ]

    session = get_configured_session()
    all_passed = True

    for label, test_url, expected_status in test_cases:
        res = probe_url(test_url, session, timeout=3)
        actual_status = res["verification_status"]
        if isinstance(expected_status, list):
            passed = actual_status in expected_status
        else:
            passed = actual_status == expected_status

        status_icon = "✓" if passed else "✗"
        print(f"[{status_icon}] Test '{label}': URL='{test_url}' -> status='{actual_status}' (is_reachable={res['is_reachable']})")
        if not passed:
            print(f"    Expected: {expected_status}, Got: {actual_status}, Error: {res.get('error')}")
            all_passed = False

    print("=" * 60)
    print("Edge-case tests completed. Success:", all_passed)
    print("=" * 60)
    return all_passed


def verify_dataset_sources(
    dataset_path: Path,
    batch_path: Optional[Path] = None,
    sample_size: Optional[int] = None,
    max_workers: int = DEFAULT_MAX_WORKERS,
    timeout: int = DEFAULT_TIMEOUT,
    output_path: Path = Path("data/reports/live_http_verification.json"),
) -> Dict[str, Any]:
    """
    Execute live source verification across dataset schemes.
    Avoids duplicate network queries for identical URLs via in-memory probe cache.
    """
    logger.info(f"Loading standardized dataset from: {dataset_path}")
    with open(dataset_path, "r", encoding="utf-8-sig") as f:
        schemes = json.load(f)

    # Optional lookup from raw batch for original source_url if not present in processed dataset
    batch_map = {}
    if batch_path and batch_path.exists():
        logger.info(f"Loading source_url mappings from batch: {batch_path}")
        with open(batch_path, "r", encoding="utf-8-sig") as f:
            batch_data = json.load(f)
            for b in batch_data:
                if isinstance(b, dict) and "id" in b:
                    batch_map[b["id"]] = b

    if sample_size and sample_size > 0:
        logger.info(f"Subsetting to first {sample_size} schemes for sample testing")
        schemes = schemes[:sample_size]

    total_schemes = len(schemes)
    logger.info(f"Total schemes to verify: {total_schemes}")

    # Build unique URL list to avoid redundant requests
    # URL -> probe_result
    url_cache: Dict[str, Dict[str, Any]] = {}
    
    # Collect scheme items to inspect
    scheme_targets: List[Dict[str, Any]] = []
    for s in schemes:
        sid = s.get("id")
        batch_record = batch_map.get(sid, {})
        # Prefer explicit source_url from batch/scheme; fallback to applicationUrl
        src_url = s.get("source_url") or batch_record.get("source_url") or s.get("applicationUrl") or ""
        app_url = s.get("applicationUrl") or batch_record.get("applicationUrl") or ""
        scheme_targets.append({
            "scheme_id": sid,
            "name": s.get("name"),
            "source_url": src_url.strip(),
            "application_url": app_url.strip(),
        })

    # Find unique non-empty source URLs
    unique_urls = list(set(target["source_url"] for target in scheme_targets if target["source_url"]))
    logger.info(f"Identified {len(unique_urls)} unique source URLs across {total_schemes} schemes")

    session = get_configured_session()

    # Worker task for thread pool
    def worker_probe(u: str) -> Tuple[str, Dict[str, Any]]:
        # Gentle inter-request pacing
        time.sleep(0.05)
        return u, probe_url(u, session, timeout=timeout)

    logger.info(f"Probing {len(unique_urls)} unique URLs with concurrency={max_workers}, timeout={timeout}s...")
    completed_count = 0
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(worker_probe, u): u for u in unique_urls}
        for future in as_completed(futures):
            u, probe_res = future.result()
            url_cache[u] = probe_res
            completed_count += 1
            if completed_count % 10 == 0 or completed_count == len(unique_urls):
                logger.info(f"Progress: {completed_count}/{len(unique_urls)} URLs verified ({probe_res['verification_status']})")

    # Construct final record list per scheme exactly matching required schema
    records: List[Dict[str, Any]] = []
    status_counts: Dict[str, int] = {
        "reachable": 0,
        "redirected": 0,
        "blocked": 0,
        "timeout": 0,
        "unreachable": 0,
        "invalid_url": 0,
        "pending": 0,
    }

    for target in scheme_targets:
        sid = target["scheme_id"]
        src_url = target["source_url"]
        
        if not src_url:
            record = {
                "scheme_id": sid,
                "source_url": "",
                "final_url": "",
                "http_status": None,
                "is_reachable": false,
                "redirected": false,
                "response_time_ms": null,
                "content_type": "",
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "error": "No source URL provided",
                "verification_status": "invalid_url",
            }
        else:
            cached_probe = url_cache.get(src_url)
            if cached_probe:
                record = {
                    "scheme_id": sid,
                    "source_url": src_url,
                    "final_url": cached_probe["final_url"],
                    "http_status": cached_probe["http_status"],
                    "is_reachable": cached_probe["is_reachable"],
                    "redirected": cached_probe["redirected"],
                    "response_time_ms": cached_probe["response_time_ms"],
                    "content_type": cached_probe["content_type"],
                    "checked_at": cached_probe["checked_at"],
                    "error": cached_probe["error"],
                    "verification_status": cached_probe["verification_status"],
                }
            else:
                record = {
                    "scheme_id": sid,
                    "source_url": src_url,
                    "final_url": src_url,
                    "http_status": None,
                    "is_reachable": False,
                    "redirected": False,
                    "response_time_ms": None,
                    "content_type": "",
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "error": "Unprocessed probe",
                    "verification_status": "pending",
                }

        v_stat = record["verification_status"]
        status_counts[v_stat] = status_counts.get(v_stat, 0) + 1
        records.append(record)

    # Compile report structure
    reachable_count = sum(1 for r in records if r["is_reachable"])
    unreachable_count = sum(1 for r in records if not r["is_reachable"])
    redirected_count = sum(1 for r in records if r["redirected"])
    failed_requests_count = sum(1 for r in records if r["verification_status"] in ("timeout", "unreachable", "invalid_url"))

    report = {
        "verification_metadata": {
            "execution_timestamp": datetime.now(timezone.utc).isoformat(),
            "target_dataset": str(dataset_path),
            "total_schemes_checked": total_schemes,
            "unique_urls_probed": len(unique_urls),
            "max_concurrency": max_workers,
            "timeout_seconds": timeout,
            "user_agent": session.headers.get("User-Agent"),
        },
        "summary": {
            "total_schemes": total_schemes,
            "reachable_urls": reachable_count,
            "unreachable_urls": unreachable_count,
            "redirected_urls": redirected_count,
            "failed_requests": failed_requests_count,
            "status_distribution": status_counts,
        },
        "records": records,
    }

    # Save output report
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    logger.info(f"Verification report successfully written to: {output_path}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Live Source Verification Engine for GovAssist AI")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/processed/schemes_standardized.json"),
        help="Path to standardized scheme dataset",
    )
    parser.add_argument(
        "--batch-input",
        type=Path,
        default=Path("data/raw/acquired_schemes_batch_phase2.json"),
        help="Path to raw batch containing original source_url mappings",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/reports/live_http_verification.json"),
        help="Output report destination",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help="Test verification on a subset of N schemes",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_MAX_WORKERS,
        help="Maximum concurrent probe threads",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help="HTTP request timeout in seconds",
    )
    parser.add_argument(
        "--test-cases",
        action="store_true",
        help="Run edge-case synthetic tests before execution",
    )

    args = parser.parse_args()

    if args.test_cases:
        passed = run_synthetic_tests()
        if not passed:
            logger.warning("One or more synthetic edge cases failed!")

    report = verify_dataset_sources(
        dataset_path=args.input,
        batch_path=args.batch_input,
        sample_size=args.sample,
        max_workers=args.workers,
        timeout=args.timeout,
        output_path=args.output,
    )

    print("\n" + "=" * 60)
    print("LIVE SOURCE VERIFICATION COMPLETE")
    print(f"Total Checked:      {report['summary']['total_schemes']}")
    print(f"Reachable URLs:     {report['summary']['reachable_urls']}")
    print(f"Unreachable URLs:   {report['summary']['unreachable_urls']}")
    print(f"Redirected URLs:    {report['summary']['redirected_urls']}")
    print(f"Failed Requests:    {report['summary']['failed_requests']}")
    print(f"Status Breakdown:   {report['summary']['status_distribution']}")
    print(f"Report Output:      {args.output}")
    print("=" * 60)


if __name__ == "__main__":
    main()
