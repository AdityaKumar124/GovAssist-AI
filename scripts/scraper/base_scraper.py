#!/usr/bin/env python3
"""
GovAssist AI - Base Scraper Architecture
Abstract base class providing polite crawling, rate limiting,
exponential backoff, custom User-Agents, and standard scheme schema mapping.
"""

import abc
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


class BaseScraper(abc.ABC):
    """Abstract Base Scraper for Government Scheme Portals."""

    def __init__(
        self,
        portal_name: str,
        base_url: str,
        rate_limit_seconds: float = 1.5,
        timeout: int = 10,
        max_retries: int = 3,
    ):
        self.portal_name = portal_name
        self.base_url = base_url.rstrip("/")
        self.rate_limit_seconds = rate_limit_seconds
        self.timeout = timeout
        self.max_retries = max_retries

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
        })
        self._last_request_time = 0.0

    def _respect_rate_limit(self):
        """Enforce minimum delay between consecutive network requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self._last_request_time = time.time()

    def fetch(self, url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
        """Fetch URL with rate limiting, retry logic, and error handling."""
        self._respect_rate_limit()
        kwargs.setdefault("timeout", self.timeout)

        for attempt in range(1, self.max_retries + 1):
            try:
                res = self.session.request(method, url, **kwargs)
                if res.status_code == 200:
                    return res
                elif res.status_code in (429, 503):
                    backoff = 2 ** attempt
                    logging.warning(f"HTTP {res.status_code} on {url}. Backing off for {backoff}s...")
                    time.sleep(backoff)
                else:
                    logging.warning(f"HTTP {res.status_code} fetching {url}")
                    return res
            except requests.exceptions.RequestException as e:
                logging.error(f"Attempt {attempt}/{self.max_retries} failed for {url}: {e}")
                time.sleep(attempt)

        return None

    def fetch_soup(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch URL and parse HTML with BeautifulSoup."""
        res = self.fetch(url)
        if res and res.status_code == 200:
            return BeautifulSoup(res.text, "html.parser")
        return None

    def create_scheme_record(
        self,
        scheme_id: str,
        name: str,
        description: str,
        category: str,
        benefits: str,
        eligibility: Dict[str, Any],
        application_url: Optional[str] = None,
        source_url: Optional[str] = None,
        documents: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None,
        state: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Build a standardized, traceable scheme dictionary following GovAssist schema.
        Preserves source traceability and flags initial verification status.
        """
        parsed_source = urlparse(source_url) if source_url else None
        source_domain = parsed_source.netloc.lower() if parsed_source else "unknown"

        return {
            "id": scheme_id.strip().lower(),
            "name": name.strip(),
            "description": description.strip(),
            "category": category.strip().lower(),
            "level": "state" if state else "central",
            "state": state.strip().lower() if state else None,
            "eligibility": eligibility or {"occupations": []},
            "benefits": benefits.strip(),
            "applicationUrl": application_url.strip() if application_url else None,
            "documents": documents or [],
            "keywords": keywords or [],
            "source_url": source_url,
            "source_domain": source_domain,
            "collected_at": datetime.now().isoformat(),
            "verification_status": "unverified",
        }

    @abc.abstractmethod
    def discover_schemes(self) -> List[Dict[str, Any]]:
        """Discover schemes from the target portal."""
        pass

    def save_raw_batch(self, schemes: List[Dict[str, Any]], output_dir: Path = Path("data/raw")) -> Path:
        """Save extracted raw batch with timestamp."""
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        batch_file = output_dir / f"scraped_{self.portal_name}_{timestamp}.json"
        with open(batch_file, "w", encoding="utf-8") as f:
            json.dump(schemes, f, indent=2, ensure_ascii=False)
        logging.info(f"Saved {len(schemes)} raw schemes to {batch_file}")
        return batch_file
