import logging
import re
from typing import List, Dict, Any, Optional
import requests

logger = logging.getLogger("NotamFetcher")


class NotamFetcher:
    """
    Fetches raw NOTAMs for Kolkata Airport (ICAO: VECC) from available public feeds.
    Includes fallbacks to ensure high availability and offline test support.
    """

    def __init__(self, icao: str = "VECC"):
        self.icao = icao.upper()
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
        }

    def fetch_all(self) -> List[str]:
        """
        Attempts to fetch NOTAMs from public aviation sources.
        Returns a list of raw NOTAM message strings.
        """
        notams: List[str] = []

        # Attempt 1: FAA NOTAM distribution (JSON external public endpoints)
        try:
            notams = self._fetch_from_faa_fns()
            if notams:
                logger.info("Successfully fetched %d NOTAMs from FAA feed.", len(notams))
                return notams
        except Exception as e:
            logger.debug("FAA feed fetch attempt failed: %s", e)

        # Attempt 2: Public aviation data mirror / open proxy
        try:
            notams = self._fetch_from_aviation_mirror()
            if notams:
                logger.info("Successfully fetched %d NOTAMs from Aviation mirror.", len(notams))
                return notams
        except Exception as e:
            logger.debug("Aviation mirror attempt failed: %s", e)

        # Attempt 3: Community open aviation proxy
        try:
            notams = self._fetch_from_open_nav()
            if notams:
                logger.info("Successfully fetched %d NOTAMs from OpenNav feed.", len(notams))
                return notams
        except Exception as e:
            logger.debug("OpenNav attempt failed: %s", e)

        logger.warning(
            "All live network endpoints returned no data or were unreachable. "
            "Returning empty list."
        )
        return notams

    def _fetch_from_faa_fns(self) -> List[str]:
        """
        Queries FAA digital search endpoint with appropriate form payload.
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
        Alternative REST mirror for global ICAO NOTAMs.
        """
        url = f"https://api.aviationapi.com/v1/notams?apt={self.icao}"
        resp = requests.get(url, headers=self.headers, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            raw_list = []
            # Check structure
            apt_data = data.get(self.icao, [])
            for item in apt_data:
                msg = item.get("raw") or item.get("message")
                if msg:
                    raw_list.append(msg)
            return raw_list
        return []

    def _fetch_from_open_nav(self) -> List[str]:
        """
        Lightweight scraper for public briefing pages if APIs are temporarily down.
        """
        url = f"https://ourairports.com/airports/{self.icao}/notams.json"
        resp = requests.get(url, headers=self.headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                return [d.get("raw_text", "") for d in data if d.get("raw_text")]
        return []
