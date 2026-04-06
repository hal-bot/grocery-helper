"""Notification helpers – console, desktop, and optional email alerts."""

from __future__ import annotations

import logging
import smtplib
import textwrap
from email.message import EmailMessage

log = logging.getLogger(__name__)


def notify(message: str, config=None) -> None:
    """Deliver *message* via all configured channels.

    Always prints to the console.  Optionally sends a desktop notification
    and/or an email if the relevant config values are set.
    """
    _console(message)
    _desktop(message)
    if config and config.notify_email:
        _email(message, config)


# ── channels ─────────────────────────────────────────────────────────────────


def _console(message: str) -> None:
    border = "=" * 60
    print(f"\n{border}")
    for line in textwrap.wrap(message, width=58):
        print(f"  {line}")
    print(f"{border}\n")


def _desktop(message: str) -> None:
    """Attempt a desktop notification; silently skip if unavailable."""
    try:
        from plyer import notification  # type: ignore

        notification.notify(
            title="Grocery Helper",
            message=message,
            timeout=15,
        )
    except Exception:
        # plyer may not be installed or the desktop environment may not support
        # notifications – that's fine, the console message is always shown.
        pass


def _email(message: str, config) -> None:
    """Send an email notification using the SMTP settings in *config*."""
    try:
        msg = EmailMessage()
        msg["Subject"] = "Grocery Helper – Cart Ready"
        msg["From"] = config.smtp_user
        msg["To"] = config.notify_email
        msg.set_content(message)

        with smtplib.SMTP(config.smtp_host, config.smtp_port) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(config.smtp_user, config.smtp_pass)
            smtp.send_message(msg)

        log.info("Email notification sent to %s", config.notify_email)
    except Exception as exc:
        log.warning("Could not send email notification: %s", exc)
