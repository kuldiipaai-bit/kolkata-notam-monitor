import html
import os
import logging
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger("NotamNotifier")


class NotamNotifier:
    """
    Multi-channel notification dispatcher:
      1. Telegram Bot API: 100% FREE, reliable instant alerts with chat history
      2. ntfy.sh: Instant mobile push alert (optional, configured via NTFY_TOPIC)
      3. WhatsApp (CallMeBot): Webhook-based WhatsApp alerts (optional)
    """

    def __init__(
        self,
        phone: Optional[str] = None,
        callmebot_key: Optional[str] = None,
        ntfy_topic: Optional[str] = None,
        telegram_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        dry_run: bool = False,
    ):
        self.dry_run = dry_run

        # WhatsApp settings
        self.phone = phone or os.getenv("CALLMEBOT_PHONE", "")
        self.callmebot_key = callmebot_key or os.getenv("CALLMEBOT_API_KEY", "")
        if self.phone:
            self.phone = self.phone.replace(" ", "").replace("-", "")

        # ntfy.sh settings (optional backup push channel)
        self.ntfy_topic = (
            ntfy_topic if ntfy_topic is not None else os.getenv("NTFY_TOPIC", "")
        )

        # Telegram settings (Primary channel)
        self.telegram_token = (
            telegram_token
            if telegram_token is not None
            else os.getenv("TELEGRAM_BOT_TOKEN", "")
        ).strip()
        self.telegram_chat_id = (
            telegram_chat_id
            if telegram_chat_id is not None
            else os.getenv("TELEGRAM_CHAT_ID", "")
        ).strip()

    def format_message(self, evaluation: Dict[str, Any]) -> str:
        """
        Formats a structured alert with both UTC and Indian Standard Time (IST).
        """
        notam = evaluation["notam"]
        categories = evaluation["categories"]
        reasons = evaluation["reasons"]

        # Category icons and headers
        category_labels = []
        if "PRIMARY_RUNWAY_CLOSED" in categories:
            category_labels.append("🔴 PRIMARY RUNWAY (19L/01R) CLOSED")
        if "SECONDARY_RUNWAY_CLOSED" in categories:
            category_labels.append("🟠 SECONDARY RUNWAY (19R/01L) CLOSED")
        if "ELECTRICAL_WORK" in categories:
            category_labels.append("⚡ ELECTRICAL / AGL WORK")

        cat_header = "\n".join(category_labels) if category_labels else "⚠️ NOTAM ALERT"
        schedule_line = (
            f"📅 *Schedule:* {notam['schedule']}\n" if notam.get("schedule") else ""
        )

        msg = (
            f"✈️ *KOLKATA AIRPORT (VECC) NOTAM ALERT*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"{cat_header}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🆔 *NOTAM ID:* {notam.get('notam_id', 'N/A')}\n"
            f"📍 *Airport:* {notam.get('location', 'VECC')}\n"
            f"🕒 *Valid From:* {notam.get('valid_from', 'N/A')}\n"
            f"🏁 *Valid To:* {notam.get('valid_to', 'N/A')}\n"
            f"{schedule_line}"
            f"\n"
            f"📋 *Summary:* \n{chr(10).join(['• ' + r for r in reasons])}\n"
            f"\n"
            f"📜 *Message Body:*\n"
            f"_{notam.get('body', '').strip()}_\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🤖 _Automated Alert via GitHub Actions_"
        )
        return msg

    def format_telegram_html(self, evaluation: Dict[str, Any]) -> str:
        """
        Formats an HTML-safe Telegram alert with both UTC and IST timestamps.
        Escaping prevents underscores/asterisks in raw NOTAM text from breaking Telegram parsing.
        """
        notam = evaluation["notam"]
        categories = evaluation["categories"]
        reasons = evaluation["reasons"]

        category_labels = []
        if "PRIMARY_RUNWAY_CLOSED" in categories:
            category_labels.append("🔴 <b>PRIMARY RUNWAY (19L/01R) CLOSED</b>")
        if "SECONDARY_RUNWAY_CLOSED" in categories:
            category_labels.append("🟠 <b>SECONDARY RUNWAY (19R/01L) CLOSED</b>")
        if "ELECTRICAL_WORK" in categories:
            category_labels.append("⚡ <b>ELECTRICAL / AGL WORK</b>")

        cat_header = "\n".join(category_labels) if category_labels else "⚠️ <b>NOTAM ALERT</b>"
        reasons_html = "\n".join([f"• {html.escape(r)}" for r in reasons])
        body_text = html.escape(notam.get("body", "").strip())
        schedule_line = (
            f"📅 <b>Schedule:</b> {html.escape(str(notam['schedule']))}\n"
            if notam.get("schedule")
            else ""
        )

        return (
            f"✈️ <b>KOLKATA AIRPORT (VECC) NOTAM ALERT</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"{cat_header}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🆔 <b>NOTAM ID:</b> <code>{html.escape(str(notam.get('notam_id', 'N/A')))}</code>\n"
            f"📍 <b>Airport:</b> {html.escape(str(notam.get('location', 'VECC')))}\n"
            f"🕒 <b>Valid From:</b> {html.escape(str(notam.get('valid_from', 'N/A')))}\n"
            f"🏁 <b>Valid To:</b> {html.escape(str(notam.get('valid_to', 'N/A')))}\n"
            f"{schedule_line}"
            f"\n"
            f"📋 <b>Summary:</b>\n{reasons_html}\n"
            f"\n"
            f"📜 <b>Message Body:</b>\n"
            f"<pre>{body_text}</pre>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🤖 <i>Automated Alert via GitHub Actions</i>"
        )

    def send_alert(self, evaluation: Dict[str, Any]) -> bool:
        """
        Dispatches alerts across enabled channels.
        """
        message = self.format_message(evaluation)
        notam_id = evaluation["notam"].get("notam_id", "N/A")
        categories = ", ".join(evaluation.get("categories", []))

        if self.dry_run:
            logger.info("[DRY-RUN] Alert for NOTAM %s:\n%s", notam_id, message)
            return True

        any_success = False

        # Channel 1: Telegram (Primary)
        if self.telegram_token and self.telegram_chat_id:
            tg_ok = self._send_telegram(notam_id, evaluation)
            if tg_ok:
                any_success = True
        else:
            logger.info("Telegram not configured (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing). Skipping.")

        # Channel 2: ntfy.sh (Optional mobile push)
        if self.ntfy_topic:
            ntfy_ok = self._send_ntfy(notam_id, categories, message)
            if ntfy_ok:
                any_success = True

        # Channel 3: WhatsApp (CallMeBot, optional)
        if self._is_whatsapp_configured():
            wa_ok = self._send_whatsapp(notam_id, message)
            if wa_ok:
                any_success = True

        return any_success

    def _send_ntfy(self, notam_id: str, categories: str, message: str) -> bool:
        """
        Sends high-priority mobile push alert via ntfy.sh.
        Requires zero signup or API keys. User just opens topic in app/browser!
        """
        url = f"https://ntfy.sh/{self.ntfy_topic}"
        headers = {
            "Title": f"VECC Alert: {notam_id} ({categories})",
            "Priority": "urgent",
            "Tags": "airplane,warning",
        }
        try:
            logger.info("Dispatching mobile push alert via ntfy.sh (Topic: %s)...", self.ntfy_topic)
            resp = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=15)
            if resp.status_code == 200:
                logger.info("ntfy.sh mobile push alert dispatched successfully!")
                return True
            else:
                logger.warning("ntfy.sh returned HTTP %s: %s", resp.status_code, resp.text)
                return False
        except Exception as e:
            logger.error("Failed to send ntfy alert: %s", e)
            return False

    def _is_whatsapp_configured(self) -> bool:
        return bool(self.phone and self.callmebot_key and "YOUR_" not in self.callmebot_key)

    def _send_whatsapp(self, notam_id: str, message: str) -> bool:
        """
        Attempts WhatsApp dispatch via CallMeBot.
        """
        api_url = "https://api.callmebot.com/whatsapp.php"
        params = {
            "phone": self.phone,
            "text": message,
            "apikey": self.callmebot_key,
        }
        try:
            logger.info("Sending WhatsApp alert for NOTAM %s to %s...", notam_id, self.phone)
            resp = requests.get(api_url, params=params, timeout=20)
            if resp.status_code == 200 and "error" not in resp.text.lower():
                logger.info("WhatsApp alert sent successfully!")
                return True
            else:
                logger.warning("WhatsApp API response: HTTP %s - %s", resp.status_code, resp.text)
                return False
        except Exception as e:
            logger.warning("WhatsApp dispatch error: %s", e)
            return False

    def _send_telegram(self, notam_id: str, evaluation: Dict[str, Any]) -> bool:
        """
        Sends Telegram alert using HTML parse_mode so special characters in NOTAMs never fail.
        """
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        payload = {
            "chat_id": self.telegram_chat_id,
            "text": self.format_telegram_html(evaluation),
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        try:
            logger.info("Sending Telegram alert for NOTAM %s...", notam_id)
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                logger.info("Telegram alert sent successfully!")
                return True
            logger.error(
                "Failed to send Telegram message. HTTP %s: %s",
                resp.status_code,
                resp.text,
            )
            return False
        except Exception as e:
            logger.error("Telegram dispatch error: %s", e)
            return False


# Backward compatibility alias
WhatsAppNotifier = NotamNotifier

