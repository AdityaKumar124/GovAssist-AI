#!/usr/bin/env python3
"""
GovAssist AI - India.gov.in (National Portal of India) Scraper
Collects schemes published across ministries from the official government portal.
"""

import logging
from typing import List, Dict, Any
from urllib.parse import urljoin
from base_scraper import BaseScraper


class IndiaGovScraper(BaseScraper):
    """Scraper targeting National Portal of India (india.gov.in)."""

    def __init__(self):
        super().__init__(
            portal_name="indiagov",
            base_url="https://www.india.gov.in",
            rate_limit_seconds=1.5,
            timeout=12,
        )

    def discover_schemes(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Discover schemes from india.gov.in/my-government/schemes."""
        schemes = []
        target_url = f"{self.base_url}/my-government/schemes"
        logging.info(f"Connecting to {target_url}...")

        soup = self.fetch_soup(target_url)
        if not soup:
            logging.error("Failed to load india.gov.in schemes index")
            return schemes

        # Parse links and articles
        items = soup.select(".view-content .views-row") or soup.select(".content article") or soup.find_all("div", class_="views-row")
        logging.info(f"Found {len(items)} scheme entries on index page")

        for idx, item in enumerate(items[:limit]):
            title_tag = item.select_one("h3 a") or item.select_one("a")
            if not title_tag:
                continue

            name = title_tag.get_text(strip=True)
            link = urljoin(self.base_url, title_tag.get("href", ""))
            desc_tag = item.select_one(".field-content") or item.select_one("p")
            desc = desc_tag.get_text(strip=True) if desc_tag else f"Official scheme: {name}"

            scheme_id = f"in-gov-{idx + 1}"
            record = self.create_scheme_record(
                scheme_id=scheme_id,
                name=name,
                description=desc,
                category="general",
                benefits="Refer to official government portal details",
                eligibility={"occupations": []},
                application_url=link,
                source_url=target_url,
                documents=["Aadhaar Card"],
                keywords=[name.lower(), "government scheme", "india.gov.in"],
            )
            schemes.append(record)

        return schemes


if __name__ == "__main__":
    scraper = IndiaGovScraper()
    results = scraper.discover_schemes(limit=5)
    print(f"Extracted {len(results)} schemes from India.gov.in")
