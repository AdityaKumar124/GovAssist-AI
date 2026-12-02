#!/usr/bin/env python3
"""
GovAssist AI - myScheme (myscheme.gov.in) Scraper
Uses Selenium headless browser to interact with the Next.js Single Page Application,
rendering dynamic scheme cards, extracting structured attributes, and outputting to standard schema.
"""

import logging
import re
import time
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin

from base_scraper import BaseScraper

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class MySchemeScraper(BaseScraper):
    """Scraper targeting myscheme.gov.in using headless Chrome."""

    def __init__(self, headless: bool = True):
        super().__init__(
            portal_name="myscheme",
            base_url="https://www.myscheme.gov.in",
            rate_limit_seconds=2.0,
            timeout=15,
        )
        self.headless = headless

    def _init_driver(self) -> Optional[Any]:
        """Initialize headless Chrome WebDriver."""
        if not SELENIUM_AVAILABLE:
            logging.error("Selenium or webdriver_manager not installed")
            return None

        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )

        try:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.set_page_load_timeout(self.timeout)
            return driver
        except Exception as e:
            logging.error(f"Failed to initialize Chrome WebDriver: {e}")
            return None

    def discover_schemes(self, limit: int = 15) -> List[Dict[str, Any]]:
        """Extract schemes by rendering find-scheme page."""
        schemes = []
        driver = self._init_driver()
        if not driver:
            logging.warning("Selenium unavailable, returning empty list")
            return schemes

        try:
            target_url = f"{self.base_url}/find-scheme"
            logging.info(f"Navigating to {target_url}...")
            driver.get(target_url)

            # Wait for content
            time.sleep(4)
            driver.execute_script("window.scrollTo(0, 1000);")
            time.sleep(2)

            cards = driver.find_elements(By.CSS_SELECTOR, "a[href*='/schemes/'], div[class*='scheme-card']")
            logging.info(f"Found {len(cards)} elements matching scheme links")

            seen_urls = set()
            for card in cards[:limit]:
                try:
                    href = card.get_attribute("href")
                    if not href or href in seen_urls or "/schemes/" not in href:
                        continue
                    seen_urls.add(href)

                    text = card.text.strip()
                    lines = [line.strip() for line in text.splitlines() if line.strip()]
                    name = lines[0] if lines else "Government Scheme"
                    desc = lines[1] if len(lines) > 1 else f"Details available at {href}"

                    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

                    record = self.create_scheme_record(
                        scheme_id=f"myscheme-{slug[:40]}",
                        name=name,
                        description=desc,
                        category="general",
                        benefits="Refer to official myScheme portal for detailed benefit schedule",
                        eligibility={"occupations": []},
                        application_url=href,
                        source_url=target_url,
                        documents=["Aadhaar Card"],
                        keywords=[w.lower() for w in name.split() if len(w) > 3],
                    )
                    schemes.append(record)
                except Exception as card_err:
                    logging.warning(f"Error parsing card: {card_err}")

        except Exception as e:
            logging.error(f"Error during myScheme scraping: {e}")
        finally:
            driver.quit()

        return schemes


if __name__ == "__main__":
    scraper = MySchemeScraper(headless=True)
    results = scraper.discover_schemes(limit=5)
    print(f"Discovered {len(results)} schemes from myScheme")
