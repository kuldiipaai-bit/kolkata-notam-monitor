import unittest
import os
from src.parser import NotamFilter
from src.notifier import WhatsAppNotifier


class TestNotamFilter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.filter = NotamFilter()

    def test_primary_runway_closure_detection(self):
        # Case 1: Primary RWY 19L/01R CLSD
        raw = (
            "A0201/26 NOTAMN\n"
            "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250400 C) 2611250800\n"
            "E) RWY 19L/01R CLSD DUE MAINTENANCE WORK."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        self.assertTrue(eval_res["is_match"])
        self.assertIn("PRIMARY_RUNWAY_CLOSED", eval_res["categories"])
        self.assertEqual(parsed["notam_id"], "A0201/26")
        self.assertIn("2026-11-25 04:00 UTC", parsed["valid_from"])
        self.assertIn("09:30 AM IST", parsed["valid_from"])
        self.assertIn("2026-11-25 08:00 UTC", parsed["valid_to"])
        self.assertIn("01:30 PM IST", parsed["valid_to"])

    def test_secondary_runway_unavailable_detection(self):
        # Case 2: Secondary RWY 19R/01L NOT AVBL
        raw = (
            "A0202/26 NOTAMN\n"
            "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250600 C) 2611251000\n"
            "E) RUNWAY 19R/01L NOT AVBL FOR LDG AND TKOF DUE WIP."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        self.assertTrue(eval_res["is_match"])
        self.assertIn("SECONDARY_RUNWAY_CLOSED", eval_res["categories"])

    def test_electrical_and_agl_work_detection(self):
        # Case 3: Electrical / AGL works without runway closure
        raw = (
            "A0203/26 NOTAMN\n"
            "Q) VECC/QLEAS/IV/BO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250100 C) 2611250500\n"
            "E) AGL CABLE REPAIR AND RUNWAY EDGE LIGHT TESTING WIP. MAIN SUBSTATION POWER ON DIESEL GENERATOR."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        self.assertTrue(eval_res["is_match"])
        self.assertIn("ELECTRICAL_WORK", eval_res["categories"])

    def test_combined_primary_runway_and_electrical_work(self):
        # Case 4: Both Primary Runway closed and Electrical work
        raw = (
            "A0204/26 NOTAMN\n"
            "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250500 C) 2611250900\n"
            "E) RWY 19L/01R CLSD DUE REPLACEMENT OF AGL PRIMARY CABLES."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        self.assertTrue(eval_res["is_match"])
        self.assertIn("PRIMARY_RUNWAY_CLOSED", eval_res["categories"])
        self.assertIn("ELECTRICAL_WORK", eval_res["categories"])

    def test_irrelevant_notam_filtered_out(self):
        # Case 5: Irrelevant NOTAM (e.g., Bird hazard, crane, taxiway issue)
        raw = (
            "A0205/26 NOTAMN\n"
            "Q) VECC/QOBCE/IV/M/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250000 C) 2611302359\n"
            "E) TEMPORARY CRANE ERECTED AT CO-ORD 223905N 0882701E, HGT 35M AGL."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        self.assertFalse(eval_res["is_match"])
        self.assertEqual(len(eval_res["categories"]), 0)

    def test_whatsapp_formatting(self):
        raw = (
            "A0201/26 NOTAMN\n"
            "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250400 C) 2611250800\n"
            "E) RWY 19L/01R CLSD DUE ELECTRICAL CABLE REPAIR."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        notifier = WhatsAppNotifier(dry_run=True)
        msg = notifier.format_message(eval_res)

        self.assertIn("KOLKATA AIRPORT (VECC) NOTAM ALERT", msg)
        self.assertIn("PRIMARY RUNWAY (19L/01R) CLOSED", msg)
        self.assertIn("ELECTRICAL / AGL WORK", msg)
        self.assertIn("A0201/26", msg)


if __name__ == "__main__":
    unittest.main()
