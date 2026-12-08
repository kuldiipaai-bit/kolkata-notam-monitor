import unittest
from unittest.mock import patch, MagicMock
from src.parser import NotamFilter
from src.notifier import NotamNotifier, WhatsAppNotifier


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

    def test_telegram_html_escaping_and_send(self):
        raw = (
            "A0209/26 NOTAMN\n"
            "Q) VECC/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250400 C) 2611250800\n"
            "E) RWY 19L/01R CLSD FOR AGL_CABLE & VIS <1200M."
        )
        parsed = self.filter.parse_raw_notam(raw)
        eval_res = self.filter.evaluate_notam(parsed)

        notifier = NotamNotifier(
            telegram_token="123:test_token",
            telegram_chat_id="987654321",
            ntfy_topic="",
            dry_run=False,
        )
        html_msg = notifier.format_telegram_html(eval_res)
        self.assertIn("<b>KOLKATA AIRPORT (VECC) NOTAM ALERT</b>", html_msg)
        self.assertIn("AGL_CABLE &amp; VIS &lt;1200M.", html_msg)

        mock_resp = MagicMock(status_code=200)
        with patch("src.notifier.requests.post", return_value=mock_resp) as mock_post:
            ok = notifier.send_alert(eval_res)
            self.assertTrue(ok)
            mock_post.assert_called_once()
            _, kwargs = mock_post.call_args
            self.assertEqual(kwargs["json"]["parse_mode"], "HTML")
            self.assertEqual(kwargs["json"]["chat_id"], "987654321")

    def test_real_vecc_notams_accuracy(self):
        # G1398/26: ILS unserviceable, runway itself is NOT closed
        ils_outage = (
            "G1398/26 NOTAMR G1033/26\n"
            "Q) VECF/QISAS/I/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611250940 C) 2702242359EST\n"
            "E) ILS RWY 19R IDENT IOKL (LOC 111.300MHZ, GP 332.300MHZ, DME IOKL\n"
            "CH50X) NOT AVBL DUE DISPLACEMENT OF THRESHOLD."
        )
        res_ils = self.filter.evaluate_notam(self.filter.parse_raw_notam(ils_outage))
        self.assertFalse(res_ils["is_match"])

        # A2212/26: Taxiway left turn restriction onto RWY 19L, NOT runway closure
        twy_turn = (
            "A2212/26 NOTAMR A1655/26\n"
            "Q) VECF/QMRXX/IV/NBO/A/000/999/2239N08827E025\n"
            "A) VECC B) 2611020705 C) 2701301030\n"
            "E) LEFT TURN FM TWY P ON RWY 19L NOT AVBL."
        )
        res_twy = self.filter.evaluate_notam(self.filter.parse_raw_notam(twy_turn))
        self.assertFalse(res_twy["is_match"])

        # A2232/26: Primary RWY 19L/01R scheduled closure + D) schedule
        rwy_primary = (
            "A2232/26 NOTAMN\n"
            "Q) VECF/QMRLC/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2611100530 C) 2701291030\n"
            "D) TUE WED THU FRI 0530-1030\n"
            "E) RWY 19L/01R NOT AVBL FOR OPS DUE MAINT WIP WHEN VIS 1200M AND ABV."
        )
        parsed_p = self.filter.parse_raw_notam(rwy_primary)
        res_p = self.filter.evaluate_notam(parsed_p)
        self.assertTrue(res_p["is_match"])
        self.assertEqual(res_p["categories"], ["PRIMARY_RUNWAY_CLOSED"])
        self.assertEqual(parsed_p["schedule"], "TUE WED THU FRI 0530-1030")

        # A1862/26: Secondary RWY 19R/01L portion unavailable; RMK mentions TWY A BTN 19R/01L AND 19L/01R
        rwy_sec = (
            "A1862/26 NOTAMN\n"
            "Q) VECF/QMRXX/IV/NBO/A/000/999/2239N08827E005\n"
            "A) VECC B) 2610010000 C) 2612292359\n"
            "E) PORTION OF RWY 19R/01L FM BEGINNING OF RWY 19R TO 130M SOUTH OF ITS\n"
            "INT WITH TWY A NOT AVBL FOR OPS.\n"
            "RMK: TWY Q1 TWY Q2, TWY K, RWY 19R-N HOLDING POINT AND PORTION OF\n"
            "TWY A BTN RWY 19R/01L AND 19L/01R NOT AVBL FOR OPS."
        )
        res_s = self.filter.evaluate_notam(self.filter.parse_raw_notam(rwy_sec))
        self.assertTrue(res_s["is_match"])
        self.assertEqual(res_s["categories"], ["SECONDARY_RUNWAY_CLOSED"])

        # A1864/26: ALS of RWY 19R not available -> Electrical work ONLY (runway IS available)
        als_only = (
            "A1864/26 NOTAMN\n"
            "Q) VECF/QMRXX/IV/NBO/A/000/999/2239N08827E025\n"
            "A) VECC B) 2610010000 C) 2612292359\n"
            "E) RWY 19R AVBL FOR OPS WITH VOR Y APCH PROC ONLY. RMK:ALS OF RWY 19R\n"
            "NOT AVBL."
        )
        res_als = self.filter.evaluate_notam(self.filter.parse_raw_notam(als_only))
        self.assertTrue(res_als["is_match"])
        self.assertEqual(res_als["categories"], ["ELECTRICAL_WORK"])


if __name__ == "__main__":
    unittest.main()
