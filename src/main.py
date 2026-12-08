import os
import sys
import json
import logging
import argparse
from datetime import datetime, timezone
from typing import List, Dict, Any

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.fetcher import NotamFetcher
from src.parser import NotamFilter
from src.notifier import WhatsAppNotifier

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("NotamMonitor")


class NotamMonitor:
    def __init__(self, data_file: str = "data/seen_notams.json", dry_run: bool = False):
        self.data_file = data_file
        self.dry_run = dry_run
        self.icao = os.getenv("ICAO_CODE", "VECC")

        self.fetcher = NotamFetcher(icao=self.icao)
        self.parser = NotamFilter()
        self.notifier = WhatsAppNotifier(dry_run=self.dry_run)

        self.seen_data = self._load_seen_data()

    def _load_seen_data(self) -> Dict[str, Any]:
        """
        Loads the history of previously processed NOTAMs to avoid duplicate alerts.
        """
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        data = json.loads(content)
                        if isinstance(data, list):
                            # Convert list to dict with IDs as keys
                            return {item["id"]: item for item in data if "id" in item}
                        elif isinstance(data, dict):
                            return data
            except Exception as e:
                logger.warning("Could not read seen_notams file (%s). Starting fresh.", e)
        return {}

    def _save_seen_data(self) -> None:
        """
        Saves updated seen NOTAM history.
        """
        os.makedirs(os.path.dirname(os.path.abspath(self.data_file)), exist_ok=True)
        # Format as list for readability
        data_list = list(self.seen_data.values())
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(data_list, f, indent=2)
        logger.info("Saved %d processed NOTAMs to %s", len(data_list), self.data_file)

    def run(self, mock_notams: List[str] = None) -> Dict[str, int]:
        """
        Main execution loop:
        1. Fetch NOTAMs
        2. Filter and categorize
        3. Dispatch WhatsApp notifications for new matching NOTAMs
        4. Update state store
        """
        logger.info("=== Starting NOTAM Monitoring Cycle for %s ===", self.icao)

        if mock_notams is not None:
            raw_notams = mock_notams
            logger.info("Using %d injected test NOTAMs.", len(raw_notams))
        else:
            raw_notams = self.fetcher.fetch_all()

        total_fetched = len(raw_notams)
        new_matches_count = 0
        new_non_matches_count = 0
        already_seen_count = 0

        for raw in raw_notams:
            parsed = self.parser.parse_raw_notam(raw)
            notam_id = parsed["notam_id"]

            if notam_id in self.seen_data:
                already_seen_count += 1
                continue

            # Evaluate against our 3 key criteria
            evaluation = self.parser.evaluate_notam(parsed)

            if evaluation["is_match"]:
                logger.info(
                    "MATCH FOUND: NOTAM %s matches criteria: %s",
                    notam_id,
                    evaluation["categories"],
                )
                # Dispatch Alert
                success = self.notifier.send_alert(evaluation)

                if success or self.dry_run:
                    new_matches_count += 1
                    # Record in state only after successful dispatch
                    self.seen_data[notam_id] = {
                        "id": notam_id,
                        "location": parsed["location"],
                        "matched": True,
                        "categories": evaluation["categories"],
                        "reasons": evaluation["reasons"],
                        "valid_from": parsed["valid_from"],
                        "valid_to": parsed["valid_to"],
                        "processed_at": datetime.now(timezone.utc).isoformat(),
                    }
                else:
                    logger.warning(
                        "Alert dispatch did not succeed for %s; will retry on next cycle.",
                        notam_id,
                    )
            else:
                logger.debug("NOTAM %s did not match target criteria. Skipping alert.", notam_id)
                new_non_matches_count += 1
                # Still record as seen so we don't re-process in future runs
                self.seen_data[notam_id] = {
                    "id": notam_id,
                    "location": parsed["location"],
                    "matched": False,
                    "processed_at": datetime.now(timezone.utc).isoformat(),
                }

        if not self.dry_run:
            self._save_seen_data()
        else:
            logger.info("[DRY-RUN] Skipping state file update (%s).", self.data_file)

        stats = {
            "total_fetched": total_fetched,
            "new_matches_alerted": new_matches_count,
            "new_non_matches": new_non_matches_count,
            "already_seen": already_seen_count,
        }

        logger.info(
            "Cycle completed: Fetched=%d, New Alerts=%d, Non-matches=%d, Already Seen=%d",
            total_fetched,
            new_matches_count,
            new_non_matches_count,
            already_seen_count,
        )
        return stats


def main():
    if "load_dotenv" in globals() and callable(globals()["load_dotenv"]):
        load_dotenv()

    parser = argparse.ArgumentParser(description="Kolkata Airport NOTAM Monitor")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without dispatching live WhatsApp messages",
    )
    parser.add_argument(
        "--test-sample",
        action="store_true",
        help="Run with realistic sample Kolkata NOTAMs for demonstration/testing",
    )
    args = parser.parse_args()

    monitor = NotamMonitor(dry_run=args.dry_run)

    mock_data = None
    if args.test_sample:
        # Sample realistic NOTAMs for testing
        mock_data = [
            # 1. Primary Runway 19L/01R closure
            (
                "A0101/26 NOTAMN\n"
                "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
                "A) VECC B) 2611250400 C) 2611250800\n"
                "E) RWY 19L/01R CLSD FOR SCHEDULED FRICTION TESTING AND MAINTENANCE."
            ),
            # 2. Electrical / AGL work
            (
                "A0102/26 NOTAMN\n"
                "Q) VECC/QLCAS/IV/BO/A/000/999/2239N08827E005\n"
                "A) VECC B) 2611250200 C) 2611250600\n"
                "E) RUNWAY 19R/01L CENTRELINE LIGHTS AND AGL CABLE MAINTENANCE WIP. EXERCISE CAUTION."
            ),
            # 3. Secondary Runway 19R/01L not available
            (
                "A0103/26 NOTAMN\n"
                "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
                "A) VECC B) 2611250830 C) 2611251230\n"
                "E) RWY 19R/01L NOT AVBL DUE WIP."
            ),
            # 4. Irrelevant NOTAM (Bird activity - should be filtered out)
            (
                "A0104/26 NOTAMN\n"
                "Q) VECC/QFAXX/IV/NBO/A/000/999/2239N08827E005\n"
                "A) VECC B) 2611250000 C) 2611302359\n"
                "E) BIRD ACTIVITY REPORTED IN VICINITY OF AIRFIELD DURING EARLY MORNING HOURS."
            ),
        ]

    monitor.run(mock_notams=mock_data)


if __name__ == "__main__":
    main()
