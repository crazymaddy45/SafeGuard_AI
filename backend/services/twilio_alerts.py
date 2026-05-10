"""
SafeGuard AI - Twilio WhatsApp Alert Service
============================================

SETUP CHECKLIST (WhatsApp Sandbox):
────────────────────────────────────────────────────────────────
1. Your phone MUST have joined the Twilio WhatsApp Sandbox:
   → Open WhatsApp and send "join <your-sandbox-code>" to +14155238886
   → Find your code at: https://console.twilio.com/us1/develop/sms/try-it-out/whatsapp-learn
   → You will see a confirmation: "You are now connected to the sandbox."

2. WhatsApp Sandbox messages ONLY work within a 24-hour session window.
   After 24 hours since the last inbound message, you must send another
   message FROM your phone TO the sandbox number to reopen the window.

3. Run the sandbox verifier before starting the system:
   cd backend && python -m services.twilio_alerts

COMMON ERRORS:
────────────────────────────────────────────────────────────────
  error_code=63019  → Recipient NOT opted-in to WhatsApp Sandbox
                      (or 24-hour session window has expired)
  error_code=63016  → Invalid WhatsApp number format
  error_code=21211  → Invalid 'To' phone number

Environment variables (set in backend/.env):
    TWILIO_ACCOUNT_SID   – Account SID from console.twilio.com
    TWILIO_AUTH_TOKEN    – Auth Token from console.twilio.com
    TWILIO_FROM_NUMBER   – whatsapp:+14155238886 (Sandbox sender)
    TWILIO_TO_NUMBER     – whatsapp:+91XXXXXXXXXX (your number)
    BASE_SERVER_URL      – Publicly reachable HTTPS URL of this server
"""
import os
import time
import threading
import logging
from datetime import datetime
from typing import Optional

try:
    from twilio.rest import Client as TwilioClient
    from twilio.base.exceptions import TwilioRestException
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False

from config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_FROM_NUMBER,
    TWILIO_TO_NUMBER,
    ALERT_COOLDOWN_SECONDS,
    BASE_SERVER_URL,
    ALERTS_LOG_PATH,
)

# ── Logger setup ─────────────────────────────────────────────────────────────
_log = logging.getLogger("safeguard.alerts")
_log.setLevel(logging.DEBUG)

_file_handler = logging.FileHandler(ALERTS_LOG_PATH, encoding="utf-8")
_file_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S"))
_log.addHandler(_file_handler)

_console_handler = logging.StreamHandler()
_console_handler.setFormatter(logging.Formatter("[TwilioAlert] %(levelname)s | %(message)s"))
_log.addHandler(_console_handler)

# ── Error code explanations ───────────────────────────────────────────────────
_WHATSAPP_ERROR_HELP = {
    63019: (
        "RECIPIENT NOT OPTED-IN (error 63019)\n"
        "  The number {to} has not joined the WhatsApp Sandbox, "
        "or the 24-hour session window has expired.\n"
        "  FIX: Open WhatsApp on your phone and send the opt-in message to +14155238886:\n"
        "       'join <your-sandbox-code>'\n"
        "  Find your code at: https://console.twilio.com/us1/develop/sms/try-it-out/whatsapp-learn\n"
        "  After joining, you MUST also send a test message FROM your phone TO ensure\n"
        "  the 24-hour session window is open."
    ),
    63016: "INVALID NUMBER FORMAT (error 63016): Use whatsapp:+<country-code><number>",
    21211: "INVALID 'TO' NUMBER (error 21211): Check TWILIO_TO_NUMBER in .env",
    21214: "INVALID 'FROM' NUMBER (error 21214): Check TWILIO_FROM_NUMBER in .env",
}

# ── Event metadata ────────────────────────────────────────────────────────────
_EVENT_META = {
    "FALL":  {"emoji": "🚨", "label": "Man Down – Worker Fallen",  "severity": "CRITICAL"},
    "PPE":   {"emoji": "⚠️",  "label": "PPE Violation Detected",    "severity": "HIGH"},
    "FIRE":  {"emoji": "🔥", "label": "Fire / Smoke Detected",      "severity": "CRITICAL"},
    "SMOKE": {"emoji": "🔥", "label": "Fire / Smoke Detected",      "severity": "CRITICAL"},
}
_DEFAULT_META = {"emoji": "⚠️", "label": "Safety Event Detected", "severity": "HIGH"}


class TwilioAlerter:
    """
    Thread-safe WhatsApp/SMS alert dispatcher for SafeGuard AI.

    On every sent message, polls Twilio after a short delay to verify the
    ACTUAL delivery status is not 'failed'. If failed, logs the error code
    with a clear actionable explanation.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._last_sent: dict[str, float] = {}
        self._enabled = self._init_client()

    # ── Init ──────────────────────────────────────────────────────────────────

    def _init_client(self) -> bool:
        if not TWILIO_AVAILABLE:
            _log.error("twilio SDK not installed. Run: pip install twilio")
            return False

        missing = [k for k, v in {
            "TWILIO_ACCOUNT_SID": TWILIO_ACCOUNT_SID,
            "TWILIO_AUTH_TOKEN": TWILIO_AUTH_TOKEN,
            "TWILIO_FROM_NUMBER": TWILIO_FROM_NUMBER,
            "TWILIO_TO_NUMBER": TWILIO_TO_NUMBER,
        }.items() if not v]

        if missing:
            _log.error(
                f"Missing Twilio credentials: {', '.join(missing)}\n"
                "  → Set them in backend/.env and restart the server."
            )
            return False

        try:
            self._client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

            masked_sid = TWILIO_ACCOUNT_SID[:6] + "..." + TWILIO_ACCOUNT_SID[-4:]
            _log.info(
                f"Twilio client initialised. Alerts ENABLED.\n"
                f"  SID   : {masked_sid}\n"
                f"  FROM  : {TWILIO_FROM_NUMBER}\n"
                f"  TO    : {TWILIO_TO_NUMBER}\n"
                f"  Media : {BASE_SERVER_URL}"
            )

            is_whatsapp = "whatsapp" in TWILIO_FROM_NUMBER.lower()
            if is_whatsapp:
                _log.warning(
                    "WhatsApp Sandbox mode.\n"
                    f"  → Recipient {TWILIO_TO_NUMBER} MUST have sent 'join <code>' "
                    "to +14155238886 on WhatsApp.\n"
                    "  → The 24-hour session window must be open.\n"
                    "  → Run: python -m services.twilio_alerts  to verify."
                )
            return True

        except Exception as exc:
            _log.error(f"Twilio client init failed: {exc}")
            return False

    # ── Public API ────────────────────────────────────────────────────────────

    def send_alert(
        self,
        event_type: str,
        description: str,
        snapshot_path: Optional[str] = None,
        zone: Optional[str] = None,
    ) -> bool:
        """
        WhatsApp alerts are disabled as per user request.
        """
        _log.info(f"WhatsApp alert dropped (disabled by user). Event: {event_type}")
        return False

    # ── Delivery Verification ─────────────────────────────────────────────────

    def _verify_delivery(self, sid: str, event_key: str, description: str, zone: Optional[str]):
        """
        Poll Twilio after a delay to check if the message was actually delivered.
        Logs a clear error if it failed.
        """
        time.sleep(10)  # Wait for WhatsApp to process
        try:
            msg = self._client.messages(sid).fetch()
            status = msg.status
            error_code = msg.error_code

            if status in ("delivered", "read", "sent"):
                _log.info(
                    f"✅ DELIVERED [{event_key}] SID={sid} "
                    f"status={status} to={TWILIO_TO_NUMBER}"
                )
            elif status == "failed":
                _log.error(
                    f"❌ DELIVERY FAILED [{event_key}] SID={sid}\n"
                    f"  status={status}  error_code={error_code}"
                )
                self._log_twilio_error(event_key, error_code, TWILIO_TO_NUMBER)

                # If error 63019 (not opted in), reset cooldown so future alerts
                # can be retried once the user joins the sandbox
                if error_code == 63019:
                    with self._lock:
                        self._last_sent.pop(event_key, None)
                    _log.info(f"Cooldown reset for [{event_key}] — retry after opt-in.")
            else:
                _log.warning(
                    f"⚠️  UNCONFIRMED [{event_key}] SID={sid} status={status} "
                    "(message may still be in transit)"
                )

        except Exception as exc:
            _log.warning(f"Could not verify delivery for SID={sid}: {exc}")

    def _log_twilio_error(self, event_key: str, error_code: Optional[int], to: str):
        """Log a Twilio error with a human-readable explanation."""
        help_text = _WHATSAPP_ERROR_HELP.get(error_code, f"Unknown error code: {error_code}")
        help_text = help_text.format(to=to)
        _log.error(
            f"ALERT FAILED [{event_key}]\n"
            f"  {help_text}"
        )

    # ── Sandbox Verification ──────────────────────────────────────────────────

    def verify_sandbox(self) -> bool:
        """
        Send a test message to verify the WhatsApp Sandbox is configured correctly.
        Call this once from the command line to check setup before running the main app.
        Returns True if the message is delivered successfully.
        """
        if not self._enabled:
            _log.error("Cannot verify: Twilio client not enabled.")
            return False

        test_body = (
            "🔧 SafeGuard AI – Sandbox Verification\n"
            "If you receive this message, WhatsApp alerts are configured correctly!"
        )
        try:
            msg = self._client.messages.create(
                body=test_body,
                from_=TWILIO_FROM_NUMBER,
                to=TWILIO_TO_NUMBER,
            )
            _log.info(f"Verification message dispatched. SID={msg.sid}. Waiting 15s for delivery status...")
            time.sleep(15)

            result = self._client.messages(msg.sid).fetch()
            if result.status in ("delivered", "read", "sent"):
                _log.info(f"✅ SANDBOX VERIFIED. Status: {result.status}")
                return True
            else:
                _log.error(
                    f"❌ SANDBOX VERIFICATION FAILED\n"
                    f"  status={result.status}  error_code={result.error_code}"
                )
                self._log_twilio_error("TEST", result.error_code, TWILIO_TO_NUMBER)
                return False
        except TwilioRestException as exc:
            _log.error(f"Verification API error: {exc}")
            return False

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _build_message(self, event_key: str, description: str, zone: Optional[str]) -> str:
        meta = _EVENT_META.get(event_key, _DEFAULT_META)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        zone_str = zone or "Unknown Zone"
        
        msg = (
            f"{meta['emoji']} SafeGuard AI – {meta['severity']} ALERT\n"
            f"───────────────────\n"
            f"Event    : {meta['label']}\n"
            f"Detail   : {description}\n"
            f"Location : {zone_str}\n"
            f"Time     : {ts}\n"
            f"───────────────────\n"
            f"Immediate action required in {zone_str}."
        )
        return msg

    def _get_media_url(self, snapshot_path: str) -> Optional[str]:
        """Build a publicly reachable URL for the snapshot image."""
        if not snapshot_path or not os.path.isfile(snapshot_path):
            return None
        filename = os.path.basename(snapshot_path)
        # Route is /api/snapshots/file/{filename} (see routers/snapshots.py)
        url = f"{BASE_SERVER_URL.rstrip('/')}/api/snapshots/file/{filename}"
        return url

    def reset_cooldown(self, event_type: Optional[str] = None):
        """Reset cooldown for one or all event types."""
        with self._lock:
            if event_type:
                self._last_sent.pop(event_type.upper(), None)
            else:
                self._last_sent.clear()


# ── Singleton ────────────────────────────────────────────────────────────────
_alerter: Optional[TwilioAlerter] = None
_alerter_lock = threading.Lock()


def get_alerter() -> TwilioAlerter:
    """Return the module-level TwilioAlerter singleton."""
    global _alerter
    if _alerter is None:
        with _alerter_lock:
            if _alerter is None:
                _alerter = TwilioAlerter()
    return _alerter


# ── CLI Sandbox Verifier ─────────────────────────────────────────────────────
if __name__ == "__main__":
    """
    Run this script ONCE to verify your WhatsApp Sandbox setup:
        cd /Users/a.s.lokeshkannan/SafeGaurd_AI/backend
        python -m services.twilio_alerts
    """
    import sys

    print("\n" + "="*60)
    print("  SafeGuard AI — WhatsApp Sandbox Verification")
    print("="*60)
    print(f"  FROM : {TWILIO_FROM_NUMBER}")
    print(f"  TO   : {TWILIO_TO_NUMBER}")
    print(f"  URL  : {BASE_SERVER_URL}")
    print("="*60)
    print()

    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print("❌ ERROR: Twilio credentials not set in backend/.env")
        sys.exit(1)

    alerter = TwilioAlerter()
    print("Sending verification message to your WhatsApp...\n")
    success = alerter.verify_sandbox()

    if success:
        print("\n✅ SUCCESS — WhatsApp is configured correctly!")
        print("   You will now receive alerts in your WhatsApp.")
    else:
        print("\n❌ FAILED — WhatsApp messages are not being delivered.")
        print("\n📋 HOW TO FIX (error 63019 — Recipient not opted-in):")
        print("   1. Open WhatsApp on your phone (+918072333935)")
        print("   2. Send this message to +14155238886:")
        print("      join <your-sandbox-code>")
        print("   3. Get your sandbox code from:")
        print("      https://console.twilio.com/us1/develop/sms/try-it-out/whatsapp-learn")
        print("   4. You will get a reply: 'You are now connected to the sandbox.'")
        print("   5. Run this script again to verify")
        print()
        print("   NOTE: Every 24 hours you must send a new message to keep the session open.")
        sys.exit(1)
