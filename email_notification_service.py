import logging
import smtplib
import ssl
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from threading import Event, Thread
from typing import Any, Dict, Optional


class EmailNotificationService:
    """Background service to send email alerts based on API / DB health."""

    DEFAULT_COOLDOWN_SECONDS = 900  # Reduced to 15 minutes for critical alerts
    API_FAILURE_COOLDOWN = 300  # 5 minutes for API failures
    DATA_STALL_COOLDOWN = 1800  # 30 minutes for data stalls

    def __init__(self, db_manager, api_manager, logger: Optional[logging.Logger] = None):
        self.db_manager = db_manager
        self.api_manager = api_manager
        self.logger = logger or logging.getLogger(__name__)

        self._stop_event = Event()
        self._thread: Optional[Thread] = None
        self._last_check: Optional[datetime] = None
        self._cooldowns: Dict[str, datetime] = {}

    # ---------------------- Public API ----------------------

    def start(self) -> None:
        """Start background monitoring thread."""
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self.logger.info("EmailNotificationService started")

    def stop(self) -> None:
        """Stop background monitoring thread."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        self.logger.info("EmailNotificationService stopped")

    # ---------------------- Core loop ----------------------

    def _run_loop(self) -> None:
        """Periodic health check loop."""
        while not self._stop_event.is_set():
            try:
                self._check_and_notify()
            except Exception as exc:  # noqa: BLE001
                self.logger.error("Error in EmailNotificationService loop: %s", exc)
            # Sleep 60s; finer interval is controlled by DB check_interval
            self._stop_event.wait(60)

    def _check_and_notify(self) -> None:
        settings = self.db_manager.get_notification_settings()
        if not settings:
            return

        interval_minutes = settings.get("check_interval") or 15
        now = datetime.now()

        if self._last_check and now - self._last_check < timedelta(minutes=interval_minutes):
            return

        self._last_check = now

        # 1) API health based on APIManager state / last check
        api_ok, api_error = self._evaluate_api_health()

        # 2) Data flow health: ensure new terminal_data rows are coming
        data_ok, data_error = self._evaluate_data_flow()

        if not api_ok:
            self._send_alert_once(
                key="api_failure",
                subject="API stopped or failing",
                html_body=f"""
                    <p>The API appears to be stopped or failing.</p>
                    <p><b>Details:</b> {api_error or 'No additional details.'}</p>
                    <p>Time: {now.strftime('%Y-%m-%d %H:%M:%S')}</p>
                """,
            )

        if not data_ok:
            self._send_alert_once(
                key="data_stalled",
                subject="No new data received",
                html_body=f"""
                    <p>No new terminal data has been written to SQL for at least {interval_minutes} minutes.</p>
                    <p><b>Details:</b> {data_error or 'No additional details.'}</p>
                    <p>Time: {now.strftime('%Y-%m-%d %H:%M:%S')}</p>
                """,
            )

    # ---------------------- Health evaluation ----------------------

    def _evaluate_api_health(self) -> tuple[bool, Optional[str]]:
        """Use APIManager state / response history to guess health."""
        try:
            if self.api_manager.api_paused:
                return False, "API is paused in APIManager."

            # If we have response history, check last entry
            if getattr(self.api_manager, "response_history", None):
                last = self.api_manager.response_history[-1]
                status = last.get("status")
                code = last.get("status_code")
                if status != "Success" or code != 200:
                    return False, f"Last API call status: {status}, code: {code}"

            # Also check authentication flag
            if not self.api_manager.is_authenticated:
                return False, "APIManager is not authenticated."

            return True, None
        except Exception as exc:  # noqa: BLE001
            return False, f"Error while checking API health: {exc}"

    def _evaluate_data_flow(self) -> tuple[bool, Optional[str]]:
        """Use DB stats latest_terminal_timestamp to detect stalls / blank data."""
        try:
            stats = self.db_manager.get_db_stats()
            latest_ts_str = stats.get("latest_terminal_timestamp")
            if not latest_ts_str:
                return False, "No terminal_data records found in database."

            latest_ts = datetime.strptime(latest_ts_str, "%Y-%m-%d %H:%M:%S")
            now = datetime.now()
            minutes_since = (now - latest_ts).total_seconds() / 60.0

            settings = self.db_manager.get_notification_settings() or {}
            interval_minutes = settings.get("check_interval") or 15

            if minutes_since >= interval_minutes:
                return False, f"Last terminal_data at {latest_ts_str} (~{int(minutes_since)} minutes ago)."

            return True, None
        except Exception as exc:  # noqa: BLE001
            return False, f"Error while checking data flow: {exc}"

    # ---------------------- Email sending ----------------------

    def _send_alert_once(self, key: str, subject: str, html_body: str) -> None:
        """Send alert if cooldown for this key has passed."""
        now = datetime.now()
        last = self._cooldowns.get(key)
        
        # Use different cooldown periods based on alert type
        if key == "api_failure":
            cooldown_seconds = self.API_FAILURE_COOLDOWN
        elif key == "data_stalled":
            cooldown_seconds = self.DATA_STALL_COOLDOWN
        else:
            cooldown_seconds = self.DEFAULT_COOLDOWN_SECONDS
        
        if last and (now - last).total_seconds() < cooldown_seconds:
            self.logger.info(
                f"Alert '{key}' in cooldown period. Last sent: {last.strftime('%Y-%m-%d %H:%M:%S')}, "
                f"Cooldown: {cooldown_seconds}s remaining"
            )
            return

        # Send the alert
        self._notify_all(subject, html_body, notification_type=key)
        self._cooldowns[key] = now
        self.logger.info(f"Alert sent for key: {key}")

    def _notify_all(self, subject: str, html_body: str, notification_type: str) -> None:
        recipients = self.db_manager.get_active_recipients()
        if not recipients:
            return

        settings = self.db_manager.get_notification_settings()
        if not settings:
            return

        for rec in recipients:
            ok, err = self._send_single(
                settings=settings,
                to_email=rec.get("email"),
                subject=subject,
                html_body=f"<p>Hello {rec.get('name')},</p>" + html_body,
            )

            self.db_manager.log_notification(
                recipient_id=rec.get("id"),
                notification_type=notification_type,
                subject=subject,
                message=html_body,
                status="success" if ok else "failed",
                error_message=err,
            )

    def _send_single(
        self,
        *,
        settings: Dict[str, Any],
        to_email: str,
        subject: str,
        html_body: str,
    ) -> tuple[bool, Optional[str]]:
        """Low-level SMTP send using DB settings."""
        try:
            if not to_email:
                return False, "Empty recipient email"

            smtp_server = settings.get("smtp_server")
            smtp_port = settings.get("smtp_port") or 587
            smtp_user = settings.get("smtp_username")
            smtp_pass = settings.get("smtp_password")
            use_tls = bool(settings.get("smtp_use_tls", True))
            from_email = settings.get("from_email") or smtp_user

            if not smtp_server or not from_email:
                return False, "SMTP server or from_email not configured"

            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = to_email
            msg["Subject"] = f"[API Monitor] {subject}"
            msg.attach(MIMEText(html_body, "html"))

            context = ssl.create_default_context()
            with smtplib.SMTP(smtp_server, int(smtp_port)) as server:
                if use_tls:
                    server.starttls(context=context)
                if smtp_user and smtp_pass:
                    server.login(smtp_user, smtp_pass)
                server.send_message(msg)

            return True, None
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to send email to %s: %s", to_email, exc)
            return False, str(exc)

    def __del__(self) -> None:
        try:
            self.stop()
        except Exception:
            pass
