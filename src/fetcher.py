import logging
from typing import List
import requests

logger = logging.getLogger("NotamFetcher")


class NotamFetcher:
    """
    Fetches live NOTAMs for Kolkata Airport (ICAO: VECC).
    Uses Playwright headless browser on FAA NOTAM Search (primary) to pass
    bot/JS session checks, with lightweight HTTP endpoints as fallbacks.
    """

    def __init__(self, icao: str = "VECC"):
        self.icao = icao.upper()
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
        }

    def fetch_all(self) -> List[str]:
        """
        Attempts to fetch live NOTAMs from public aviation sources.
        Returns a list of raw ICAO NOTAM message strings.
        """
        # Attempt 1: Playwright headless browser against FAA NOTAM Search
        try:
            notams = self._fetch_from_faa_playwright()
            if notams:
                logger.info("Successfully fetched %d NOTAMs via FAA Playwright.", len(notams))
                return notams
        except Exception as e:
            logger.warning("FAA Playwright fetch failed: %s", e)

        # Attempt 2: FAA direct HTTP endpoint (fallback)
        try:
            notams = self._fetch_from_faa_fns()
            if notams:
                logger.info("Successfully fetched %d NOTAMs from FAA HTTP feed.", len(notams))
                return notams
        except Exception as e:
            logger.debug("FAA HTTP feed fetch attempt failed: %s", e)

        # Attempt 3: Public aviation data mirror
        try:
            notams = self._fetch_from_aviation_mirror()
            if notams:
                logger.info("Successfully fetched %d NOTAMs from Aviation mirror.", len(notams))
                return notams
        except Exception as e:
            logger.debug("Aviation mirror attempt failed: %s", e)

        logger.warning(
            "All live network endpoints returned no data or were unreachable. "
            "Returning empty list."
        )
        return []

    def _launch_browser(self, playwright):
        """
        Launches headless Chromium, falling back to system Chrome/Edge if
        Playwright's bundled Chromium is not installed locally.
        """
        launch_args = ["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        attempts = [
            {"headless": True, "args": launch_args},
            {"channel": "chrome", "headless": True, "args": launch_args},
            {"channel": "msedge", "headless": True, "args": launch_args},
        ]
        last_err = None
        for kwargs in attempts:
            try:
                return playwright.chromium.launch(**kwargs)
            except Exception as e:
                last_err = e
        raise RuntimeError(f"Could not launch any Chromium browser: {last_err}")

    def _fetch_from_faa_playwright(self) -> List[str]:
        """
        Uses Playwright to open notams.aim.faa.gov/notamSearch/, accept the
        disclaimer, search for self.icao, and capture the JSON response from
        /notamSearch/search.
        """
        from playwright.sync_api import sync_playwright

        captured_payloads = []

        with sync_playwright() as p:
            browser = self._launch_browser(p)
            try:
                context = browser.new_context(
                    user_agent=self.headers["User-Agent"],
                    viewport={"width": 1366, "height": 768},
                )
                page = context.new_page()

                def handle_response(resp):
                    if "/notamSearch/search" in resp.url and resp.status == 200:
                        try:
                            captured_payloads.append(resp.json())
                        except Exception as exc:
                            logger.debug("Failed parsing FAA search JSON: %s", exc)

                page.on("response", handle_response)
                page.goto("https://notams.aim.faa.gov/notamSearch/", timeout=45000)

                # Accept disclaimer if shown
                disclaimer_btn = page.locator("button", has_text="I've read and understood")
                if disclaimer_btn.count() > 0:
                    disclaimer_btn.first.click()

                loc_input = page.locator('input[name="designatorsForLocation"]')
                loc_input.wait_for(timeout=20000)
                loc_input.fill(self.icao)

                search_btn = page.locator("button.btn-primary", has_text="Search")
                search_btn.first.click()

                # Wait for either result rows or the summary banner (handles 0 results too)
                page.wait_for_selector("tr.resultRow, .panel-heading.faa-table-heading", timeout=30000)
                page.wait_for_timeout(1000)

                raw_list: List[str] = []
                for payload in captured_payloads:
                    for item in payload.get("notamList", []):
                        msg = item.get("icaoMessage") or item.get("traditionalMessage")
                        if msg and msg not in raw_list:
                            raw_list.append(msg)

                if raw_list:
                    return raw_list

                # DOM fallback if XHR listener missed the payload
                rows = page.locator("tr.resultRow")
                for i in range(rows.count()):
                    row_text = rows.nth(i).inner_text().strip()
                    if row_text:
                        raw_list.append(row_text)
                return raw_list
            finally:
                browser.close()

    def _fetch_from_faa_fns(self) -> List[str]:
        """
        Queries FAA digital search endpoint directly (fallback).
        """
        url = "https://notams.aim.faa.gov/notamSearch/search"
        payload = {
            "searchType": 0,
            "designatorsForLocation": self.icao,
        }
        resp = requests.post(
            url,
            data=payload,
            headers={
                **self.headers,
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": "https://notams.aim.faa.gov/notamSearch/",
                "X-Requested-With": "XMLHttpRequest",
            },
            timeout=15,
        )

        if resp.status_code == 200:
            data = resp.json()
            raw_list = []
            for item in data.get("notamList", []):
                msg = item.get("icaoMessage") or item.get("traditionalMessage")
                if msg:
                    raw_list.append(msg)
            return raw_list
        return []

    def _fetch_from_aviation_mirror(self) -> List[str]:
        """
        Alternative REST mirror for global ICAO NOTAMs (fallback).
        """
        url = f"https://api.aviationapi.com/v1/notams?apt={self.icao}"
        resp = requests.get(url, headers=self.headers, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            raw_list = []
            apt_data = data.get(self.icao, [])
            for item in apt_data:
                msg = item.get("raw") or item.get("message")
                if msg:
                    raw_list.append(msg)
            return raw_list
        return []
