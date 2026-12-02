#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.6: Source Evidence Collection Engine
Fetches authoritative source page snapshots (HTML, text, or PDF) for verified reachable URLs.
Calculates SHA-256 hashes, stores raw artifacts in data/raw/evidence/, and produces evidence inventory and Phase 2.6 summary reports.
Does NOT save empty, corrupt, or failed responses as valid evidence.
"""

import argparse
import hashlib
import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import certifi

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("EvidenceCollector")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 GovAssist-AI/1.0"
)

DEFAULT_TIMEOUT = 12
DEFAULT_MAX_WORKERS = 5


def get_configured_session(user_agent: str = DEFAULT_USER_AGENT) -> requests.Session:
    """
    Create a configured session for downloading raw evidence with strict SSL verification
    using the certifi trusted CA certificate bundle.
    """
    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
        "Connection": "keep-alive",
    })
    
    # Strict SSL verification enabled via certifi CA bundle (default verify=True)
    session.verify = certifi.where()
    
    retry_strategy = Retry(
        total=2,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def compute_sha256_bytes(data: bytes) -> str:
    """Compute SHA-256 hash of byte content."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def fetch_and_store_evidence(
    scheme_id: str,
    target_url: str,
    evidence_dir: Path,
    session: requests.Session,
    timeout: int = DEFAULT_TIMEOUT,
) -> Dict[str, Any]:
    """
    Download source page snapshot, validate content, save to evidence dir, and return metadata.
    Refuses to save empty, error, or failed responses.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    if not target_url or not target_url.startswith(("http://", "https://")):
        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": target_url,
            "evidence_file": None,
            "file_size_bytes": 0,
            "sha256": None,
            "http_status": None,
            "content_type": "",
            "collected_at": timestamp,
            "is_valid_evidence": False,
            "error": "Missing or invalid URL",
        }

    try:
        resp = session.get(target_url, timeout=timeout, allow_redirects=True)
        status_code = resp.status_code
        final_url = resp.url
        raw_content = resp.content
        content_type = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()

        # Validation: Never save empty or failed responses
        if status_code < 200 or status_code >= 300:
            return {
                "scheme_id": scheme_id,
                "original_url": target_url,
                "final_url": final_url,
                "evidence_file": None,
                "file_size_bytes": len(raw_content),
                "sha256": None,
                "http_status": status_code,
                "content_type": content_type,
                "collected_at": timestamp,
                "is_valid_evidence": False,
                "error": f"HTTP status {status_code} is not a successful response",
            }

        if len(raw_content) < 100:
            return {
                "scheme_id": scheme_id,
                "original_url": target_url,
                "final_url": final_url,
                "evidence_file": None,
                "file_size_bytes": len(raw_content),
                "sha256": None,
                "http_status": status_code,
                "content_type": content_type,
                "collected_at": timestamp,
                "is_valid_evidence": False,
                "error": f"Content payload too small ({len(raw_content)} bytes); likely blank or blocked response",
            }

        # Determine extension based on content type
        if "pdf" in content_type:
            ext = ".pdf"
        elif "html" in content_type:
            ext = ".html"
        elif "json" in content_type:
            ext = ".json"
        elif "text" in content_type or "plain" in content_type:
            ext = ".txt"
        else:
            ext = ".html"

        # Sanitize filename
        safe_sid = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in scheme_id)
        evidence_filename = f"{safe_sid}{ext}"
        evidence_file_path = evidence_dir / evidence_filename

        # Write binary evidence
        with open(evidence_file_path, "wb") as f_out:
            f_out.write(raw_content)

        file_sha256 = compute_sha256_bytes(raw_content)
        file_size = len(raw_content)

        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": final_url,
            "evidence_file": str(evidence_file_path.as_posix()),
            "file_size_bytes": file_size,
            "sha256": file_sha256,
            "http_status": status_code,
            "content_type": content_type,
            "collected_at": timestamp,
            "is_valid_evidence": True,
            "error": None,
        }

    except requests.exceptions.Timeout as exc:
        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": target_url,
            "evidence_file": None,
            "file_size_bytes": 0,
            "sha256": None,
            "http_status": None,
            "content_type": "",
            "collected_at": timestamp,
            "is_valid_evidence": False,
            "error": f"Timeout after {timeout}s: {type(exc).__name__}",
        }
    except requests.exceptions.SSLError as exc:
        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": target_url,
            "evidence_file": None,
            "file_size_bytes": 0,
            "sha256": None,
            "http_status": None,
            "content_type": "",
            "collected_at": timestamp,
            "is_valid_evidence": False,
            "error": f"SSL Error: {str(exc)[:180]}",
        }
    except requests.exceptions.ConnectionError as exc:
        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": target_url,
            "evidence_file": None,
            "file_size_bytes": 0,
            "sha256": None,
            "http_status": None,
            "content_type": "",
            "collected_at": timestamp,
            "is_valid_evidence": False,
            "error": f"Connection Error: {str(exc)[:180]}",
        }
    except Exception as exc:
        return {
            "scheme_id": scheme_id,
            "original_url": target_url,
            "final_url": target_url,
            "evidence_file": None,
            "file_size_bytes": 0,
            "sha256": None,
            "http_status": None,
            "content_type": "",
            "collected_at": timestamp,
            "is_valid_evidence": False,
            "error": f"Unexpected error: {type(exc).__name__}: {str(exc)[:180]}",
        }


def collect_evidence_and_summarize(
    verification_report_path: Path = Path("data/reports/live_http_verification.json"),
    dataset_path: Path = Path("data/processed/schemes_standardized.json"),
    batch_path: Optional[Path] = Path("data/raw/acquired_schemes_batch_phase2.json"),
    evidence_dir: Path = Path("data/raw/evidence"),
    inventory_output_path: Path = Path("data/reports/source_evidence_inventory.json"),
    summary_output_path: Path = Path("data/reports/phase_2_6_summary.json"),
    max_workers: int = DEFAULT_MAX_WORKERS,
    timeout: int = DEFAULT_TIMEOUT,
    sample_size: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Download source evidence snapshots for schemes, generate inventory, and produce Phase 2.6 summary.
    """
    evidence_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load verification results if available, else load dataset
    verification_records = {}
    if verification_report_path.exists():
        logger.info(f"Loading live verification results from: {verification_report_path}")
        with open(verification_report_path, "r", encoding="utf-8-sig") as f:
            v_data = json.load(f)
            for r in v_data.get("records", []):
                verification_records[r["scheme_id"]] = r

    # Load dataset schemes
    logger.info(f"Loading standardized dataset from: {dataset_path}")
    with open(dataset_path, "r", encoding="utf-8-sig") as f:
        schemes = json.load(f)

    batch_map = {}
    if batch_path and batch_path.exists():
        with open(batch_path, "r", encoding="utf-8-sig") as f:
            batch_data = json.load(f)
            for b in batch_data:
                if isinstance(b, dict) and "id" in b:
                    batch_map[b["id"]] = b

    if sample_size and sample_size > 0:
        logger.info(f"Sampling first {sample_size} schemes for evidence collection")
        schemes = schemes[:sample_size]

    total_schemes = len(schemes)

    # Prepare evidence download tasks
    tasks: List[Tuple[str, str]] = []
    for s in schemes:
        sid = s.get("id")
        v_rec = verification_records.get(sid, {})
        # Prefer final reachable/redirected URL from live verification if valid
        target_url = (
            v_rec.get("final_url")
            or v_rec.get("source_url")
            or s.get("source_url")
            or batch_map.get(sid, {}).get("source_url")
            or s.get("applicationUrl")
            or ""
        ).strip()
        tasks.append((sid, target_url))

    session = get_configured_session()

    logger.info(f"Collecting evidence for {len(tasks)} schemes (workers={max_workers}, timeout={timeout}s)...")
    inventory_items: List[Dict[str, Any]] = []

    def worker_fetch(item: Tuple[str, str]) -> Dict[str, Any]:
        sid, u = item
        v_rec = verification_records.get(sid)
        if v_rec and not v_rec.get("is_reachable", False):
            return {
                "scheme_id": sid,
                "original_url": v_rec.get("source_url") or u,
                "final_url": v_rec.get("final_url") or u,
                "evidence_file": None,
                "file_size_bytes": 0,
                "sha256": None,
                "http_status": v_rec.get("http_status"),
                "content_type": "",
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "is_valid_evidence": False,
                "error": f"Skipped download: live verification confirmed {v_rec.get('verification_status')} ({v_rec.get('error')})",
            }

        time.sleep(0.05)
        return fetch_and_store_evidence(
            scheme_id=sid,
            target_url=u,
            evidence_dir=evidence_dir,
            session=session,
            timeout=timeout,
        )

    completed = 0
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(worker_fetch, item): item for item in tasks}
        for future in as_completed(futures):
            res = future.result()
            inventory_items.append(res)
            completed += 1
            if completed % 10 == 0 or completed == len(tasks):
                logger.info(f"Evidence Progress: {completed}/{len(tasks)} collected (valid: {res['is_valid_evidence']})")

    # Sort inventory by scheme_id for stability
    inventory_items.sort(key=lambda x: x["scheme_id"])

    # Compute inventory statistics
    valid_evidence_count = sum(1 for item in inventory_items if item["is_valid_evidence"])
    total_bytes = sum(item["file_size_bytes"] for item in inventory_items if item["is_valid_evidence"])
    failed_evidence_count = sum(1 for item in inventory_items if not item["is_valid_evidence"])

    inventory_report = {
        "inventory_metadata": {
            "execution_timestamp": datetime.now(timezone.utc).isoformat(),
            "evidence_directory": str(evidence_dir.as_posix()),
            "total_schemes_processed": total_schemes,
            "valid_evidence_files_collected": valid_evidence_count,
            "failed_collections": failed_evidence_count,
            "total_bytes_collected": total_bytes,
        },
        "evidence_records": inventory_items,
    }

    # Write inventory report
    inventory_output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(inventory_output_path, "w", encoding="utf-8") as f:
        json.dump(inventory_report, f, indent=2, ensure_ascii=False)
    logger.info(f"Source evidence inventory written to: {inventory_output_path}")

    # Build Phase 2.6 Comprehensive Summary
    # Combine live HTTP metrics and evidence collection metrics
    reachable_schemes = []
    unreachable_schemes = []
    redirected_schemes = []
    failed_schemes = []
    manual_review_schemes = []

    for item in inventory_items:
        sid = item["scheme_id"]
        v_rec = verification_records.get(sid, {})
        v_status = v_rec.get("verification_status", "pending")
        http_code = v_rec.get("http_status") or item.get("http_status")
        is_reachable = v_rec.get("is_reachable", False) or item["is_valid_evidence"]
        is_redirected = v_rec.get("redirected", False)

        if is_reachable:
            reachable_schemes.append(sid)
        else:
            unreachable_schemes.append(sid)

        if is_redirected:
            redirected_schemes.append(sid)

        if not item["is_valid_evidence"] or not is_reachable:
            failed_schemes.append(sid)

        # Flag schemes requiring manual review:
        # 1. Unreachable / blocked / timeout / SSL error
        # 2. Evidence could not be collected
        # 3. HTTP status >= 400 or null
        if not item["is_valid_evidence"] or v_status in ("blocked", "timeout", "unreachable", "invalid_url") or not is_reachable:
            manual_review_schemes.append({
                "scheme_id": sid,
                "url": item.get("final_url") or item.get("original_url"),
                "verification_status": v_status,
                "http_status": http_code,
                "error": item.get("error") or v_rec.get("error"),
                "recommendation": "Manual source portal inspection required",
            })

    phase_2_6_summary = {
        "summary_metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase": "Phase 2.6 — Live Source Verification and Evidence Collection",
            "role": "Senior Python Backend Engineer & Data Verification Specialist",
            "dataset_file": str(dataset_path.as_posix()),
            "structural_quality_score": "89.14/100 (Structural integrity only; not factual verification)",
        },
        "metrics": {
            "total_schemes_checked": total_schemes,
            "reachable_urls": len(reachable_schemes),
            "unreachable_urls": len(unreachable_schemes),
            "redirected_urls": len(redirected_schemes),
            "failed_requests": len(failed_schemes),
            "evidence_files_collected": valid_evidence_count,
            "manual_review_needed_count": len(manual_review_schemes),
        },
        "schemes_requiring_manual_review": manual_review_schemes,
        "methodology_notes": [
            "HTTP 200 reachability confirms live server availability, not factual verification of scheme rules.",
            "Evidence snapshots in data/raw/evidence/ are hashed with SHA-256 to anchor baseline text for subsequent Phase 3 evaluation.",
            "Schemes with SSL certificate expiration, geoblocking, or portal redesign are categorized honestly as requiring manual review.",
        ],
    }

    summary_output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_output_path, "w", encoding="utf-8") as f:
        json.dump(phase_2_6_summary, f, indent=2, ensure_ascii=False)
    logger.info(f"Phase 2.6 summary written to: {summary_output_path}")

    return phase_2_6_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Source Evidence Collection Engine for GovAssist AI")
    parser.add_argument(
        "--verification-report",
        type=Path,
        default=Path("data/reports/live_http_verification.json"),
        help="Path to live HTTP verification report",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/schemes_standardized.json"),
        help="Path to standardized scheme dataset",
    )
    parser.add_argument(
        "--batch",
        type=Path,
        default=Path("data/raw/acquired_schemes_batch_phase2.json"),
        help="Path to raw batch file",
    )
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        default=Path("data/raw/evidence"),
        help="Directory to save collected source evidence artifacts",
    )
    parser.add_argument(
        "--inventory-output",
        type=Path,
        default=Path("data/reports/source_evidence_inventory.json"),
        help="Output destination for evidence inventory",
    )
    parser.add_argument(
        "--summary-output",
        type=Path,
        default=Path("data/reports/phase_2_6_summary.json"),
        help="Output destination for Phase 2.6 consolidated summary",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help="Collect evidence for a subset of N schemes",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_MAX_WORKERS,
        help="Concurrency workers for evidence collection",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help="Timeout in seconds for evidence collection",
    )

    args = parser.parse_args()

    summary = collect_evidence_and_summarize(
        verification_report_path=args.verification_report,
        dataset_path=args.dataset,
        batch_path=args.batch,
        evidence_dir=args.evidence_dir,
        inventory_output_path=args.inventory_output,
        summary_output_path=args.summary_output,
        max_workers=args.workers,
        timeout=args.timeout,
        sample_size=args.sample,
    )

    print("\n" + "=" * 60)
    print("PHASE 2.6 EVIDENCE COLLECTION COMPLETE")
    print(f"Total Schemes:          {summary['metrics']['total_schemes_checked']}")
    print(f"Reachable Sources:      {summary['metrics']['reachable_urls']}")
    print(f"Unreachable Sources:    {summary['metrics']['unreachable_urls']}")
    print(f"Redirected Sources:     {summary['metrics']['redirected_urls']}")
    print(f"Evidence Files Saved:   {summary['metrics']['evidence_files_collected']}")
    print(f"Manual Review Needed:   {summary['metrics']['manual_review_needed_count']}")
    print(f"Inventory Report:       {args.inventory_output}")
    print(f"Phase 2.6 Summary:      {args.summary_output}")
    print("=" * 60)


if __name__ == "__main__":
    main()
