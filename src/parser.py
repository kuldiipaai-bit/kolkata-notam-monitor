import re
import json
import os
from typing import Dict, List, Optional, Any


class NotamFilter:
    """
    Parses and filters NOTAMs for Kolkata Airport (VECC).
    Identifies:
      1. Electrical related works (AGL, lighting, power, cables, etc.)
      2. Primary runway (19L/01R) closure / unavailability
      3. Secondary runway (19R/01L) closure / unavailability
    """

    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(base_dir, "config", "keywords.json")

        self.config = self._load_config(config_path)
        self.primary_runways = self.config["airport"]["runways"]["primary"]
        self.secondary_runways = self.config["airport"]["runways"]["secondary"]
        self.electrical_keywords = self.config["rules"]["electrical"]["keywords"]
        self.electrical_q_codes = self.config["rules"]["electrical"]["q_codes"]
        self.closure_indicators = self.config["rules"]["closure_indicators"]

    def _load_config(self, path: str) -> Dict[str, Any]:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def parse_raw_notam(self, raw_text: str) -> Dict[str, Any]:
        """
        Parses an ICAO format NOTAM into structured fields.
        """
        raw = raw_text.strip()

        # Extract NOTAM ID (e.g. A0123/24, C0456/26, etc.)
        id_match = re.search(r"\b([A-Z]\d{4}/\d{2})\b", raw)
        notam_id = id_match.group(1) if id_match else "UNKNOWN"

        # Extract Q-line if available (e.g. Q) VECC/QMRLC/IV/NBO/A/...)
        q_match = re.search(r"Q\)\s*([^/\n]+)/([A-Z]{4,5})/", raw)
        fir_or_loc = q_match.group(1).strip() if q_match else ""
        q_code = q_match.group(2).strip() if q_match else ""

        # Extract Item A (Location)
        a_match = re.search(r"A\)\s*([A-Z]{4})", raw)
        location = a_match.group(1).strip() if a_match else "VECC"

        # Extract Item B (Start time), C (End time), and optional D (Schedule)
        b_match = re.search(r"B\)\s*(\d{10})", raw)
        valid_from_raw = b_match.group(1).strip() if b_match else ""

        c_match = re.search(r"C\)\s*(\d{10}|PERM|EST)", raw)
        valid_to_raw = c_match.group(1).strip() if c_match else ""

        d_match = re.search(r"D\)\s*(.*?)(?=\s*E\))", raw, re.DOTALL)
        schedule = re.sub(r"\s+", " ", d_match.group(1)).strip() if d_match else ""

        # Extract Item E (Description body)
        e_match = re.search(r"E\)\s*(.*?)(?=\s*[F|G]\)|\Z)", raw, re.DOTALL)
        if e_match:
            body = e_match.group(1).strip()
        else:
            # Fallback if no E) tag: use full raw text
            body = raw

        # Format dates nicely (YYMMDDhhmm -> YYYY-MM-DD hh:mm UTC (IST))
        valid_from = self._format_date(valid_from_raw)
        valid_to = self._format_date(valid_to_raw)

        return {
            "notam_id": notam_id,
            "location": location,
            "q_code": q_code,
            "valid_from_raw": valid_from_raw,
            "valid_to_raw": valid_to_raw,
            "valid_from": valid_from,
            "valid_to": valid_to,
            "schedule": schedule,
            "body": body,
            "raw_text": raw,
        }

    def _format_date(self, dt_str: str) -> str:
        """
        Formats date into both UTC and Indian Standard Time (IST, UTC+05:30).
        Example: '2026-11-25 04:00 UTC (25-Nov 09:30 AM IST)'
        """
        if not dt_str:
            return "N/A"
        if dt_str in ["PERM", "EST"]:
            return dt_str
        if len(dt_str) == 10 and dt_str.isdigit():
            # Format: YYMMDDhhmm
            from datetime import datetime, timedelta, timezone

            year = int("20" + dt_str[0:2])
            month = int(dt_str[2:4])
            day = int(dt_str[4:6])
            hour = int(dt_str[6:8])
            minute = int(dt_str[8:10])

            dt_utc = datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
            # IST is UTC + 5 hours 30 minutes
            ist_offset = timedelta(hours=5, minutes=30)
            dt_ist = dt_utc + ist_offset

            utc_str = dt_utc.strftime("%Y-%m-%d %H:%M UTC")
            ist_str = dt_ist.strftime("%d-%b-%Y %I:%M %p IST")
            return f"{utc_str} ({ist_str})"
        return dt_str

    def evaluate_notam(self, notam: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyzes a parsed NOTAM and determines if it matches our criteria.
        Returns match status, triggered categories, and summary explanations.
        """
        text_to_search = f"{notam.get('q_code', '')} {notam.get('body', '')} {notam.get('raw_text', '')}".upper()

        matched_categories: List[str] = []
        reasons: List[str] = []

        # 1. Check Electrical / Lighting
        is_electrical = False
        q_code = notam.get("q_code", "").upper()
        for qc in self.electrical_q_codes:
            if q_code.startswith(qc):
                is_electrical = True
                reasons.append(f"ICAO Q-Code '{q_code}' indicates Electrical/Lighting facility.")
                break

        if not is_electrical:
            for kw in self.electrical_keywords:
                pattern = r"\b" + re.escape(kw) + r"\b"
                if kw == "AGL":
                    # In aviation, 'AGL' often means 'Above Ground Level' when used as a height measurement (e.g. '35M AGL', '100FT AGL').
                    # We only match 'AGL' if it refers to Aeronautical Ground Lighting (e.g., AGL WORK, AGL CABLE, AGL SYSTEM, AGL LIGHTING)
                    # or is not preceded by height numbers (M/FT).
                    agl_matches = list(re.finditer(r"\bAGL\b", text_to_search))
                    is_real_agl = False
                    for m in agl_matches:
                        start_idx = m.start()
                        prefix = text_to_search[max(0, start_idx - 15):start_idx].strip()
                        # If prefix ends with digits + M/FT (e.g., 35M, 100FT), it's height Above Ground Level
                        if re.search(r"\d+\s*(?:M|FT|MTR|FEET)$", prefix):
                            continue
                        is_real_agl = True
                        break
                    if is_real_agl:
                        is_electrical = True
                        reasons.append("Contains Aeronautical Ground Lighting (AGL) keyword.")
                        break
                else:
                    if re.search(pattern, text_to_search):
                        is_electrical = True
                        reasons.append(f"Contains electrical/lighting keyword: '{kw}'")
                        break

        if is_electrical:
            matched_categories.append("ELECTRICAL_WORK")

        # 2. Check Primary Runway (19L/01R) Closure / Unavailability
        body_text = (notam.get("body") or notam.get("raw_text") or "").upper()
        is_primary_closed = self._check_runway_closure(
            self.primary_runways, body_text, q_code
        )
        if is_primary_closed:
            matched_categories.append("PRIMARY_RUNWAY_CLOSED")
            reasons.append("Primary Runway (19L/01R) is closed or not available.")

        # 3. Check Secondary Runway (19R/01L) Closure / Unavailability
        is_secondary_closed = self._check_runway_closure(
            self.secondary_runways, body_text, q_code
        )
        if is_secondary_closed:
            matched_categories.append("SECONDARY_RUNWAY_CLOSED")
            reasons.append("Secondary Runway (19R/01L) is closed or not available.")

        is_match = len(matched_categories) > 0

        return {
            "is_match": is_match,
            "categories": matched_categories,
            "reasons": reasons,
            "notam": notam,
        }

    def _check_runway_closure(
        self, runway_list: List[str], body_text: str, q_code: str
    ) -> bool:
        """
        Verifies if any runway in runway_list is closed or unavailable.
        Uses clause-level matching so navaid outages (ILS/LOC/GP/DME),
        lighting-only remarks (ALS OF RWY ... NOT AVBL), and taxiway turn/link
        restrictions (TWY P ON RWY 19L, TWY A BTN RWY ...) do not trigger
        false runway-closure alerts.
        """
        q_upper = (q_code or "").upper()
        # Navaid/procedure Q-codes (QI*, QN*, QP*) are not physical runway closures
        if q_upper.startswith(("QI", "QN", "QP")):
            return False

        normalized = re.sub(r"\s+", " ", body_text).strip()
        clauses = re.split(r"(?:\.\s+|\s+RMK:\s*)", normalized)

        rwy_union = "|".join(re.escape(r) for r in sorted(runway_list, key=len, reverse=True))
        closure_union = "|".join(re.escape(ind) for ind in self.closure_indicators)

        # Phrases that reference a runway only as a landmark/attachment, not the runway itself
        non_runway_subject_re = re.compile(
            rf"(?:\b(?:ILS|LOC|GP|DME|VOR|ALS|PAPI|TWY|TAXIWAY|TURN\s+FM\s+TWY(?:\s+[A-Z0-9]+)?\s+ON|BTN)\b[^.]*?\b(?:{rwy_union})\b)"
        )
        runway_subject_re = re.compile(
            rf"\b(?:RWY|RUNWAY)\s+(?:{rwy_union})\b|\b(?:{rwy_union})\b"
        )
        closure_re = re.compile(rf"\b(?:{closure_union})\b")

        for clause in clauses:
            clause = clause.strip()
            if not clause:
                continue

            # Skip clauses where the runway is explicitly stated as available for ops
            if re.search(rf"\b(?:RWY|RUNWAY)\s+(?:{rwy_union})\s+AVBL\b", clause):
                continue

            if not closure_re.search(clause):
                continue

            # Remove landmark references like "TWY A BTN RWY 19R/01L AND 19L/01R"
            # or "ALS OF RWY 19R" or "LEFT TURN FM TWY P ON RWY 19L" before checking
            # whether this runway itself is the closed subject.
            cleaned = non_runway_subject_re.sub(" ", clause)
            # Also handle "BTN RWY A AND B" second runway after "AND"
            cleaned = re.sub(
                rf"\bBTN\s+(?:RWY|RUNWAY)?\s*[A-Z0-9/]+\s+AND\s+(?:RWY|RUNWAY)?\s*(?:{rwy_union})\b",
                " ",
                cleaned,
            )

            if runway_subject_re.search(cleaned):
                return True

        return False
