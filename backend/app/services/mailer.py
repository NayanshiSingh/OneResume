"""Outgoing email.

With SMTP_HOST set, messages go through that SMTP server (any provider such
as Gmail, Brevo, Mailgun, or SES). Without it, development has no mail
server, so messages are written to the application log.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)

# What a send can raise when the mail server is unreachable, refuses the login, or rejects the message.
EMAIL_ERRORS = (smtplib.SMTPException, OSError)


def _smtp() -> smtplib.SMTP:
    timeout = settings.SMTP_TIMEOUT_SECONDS
    if settings.SMTP_SECURITY == "ssl":
        return smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout)
    server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout)
    if settings.SMTP_SECURITY == "starttls":
        server.starttls()
    return server


def send_email(to: str, subject: str, body: str) -> None:
    if not settings.SMTP_HOST:
        logger.info("Email to %s | %s\n%s", to, subject, body)
        return
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.SMTP_FROM, to, subject
    message.set_content(body)
    with _smtp() as server:
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)


def send_password_reset(to: str, reset_link: str) -> None:
    send_email(
        to,
        "Reset your OneResume password",
        f"Use this link to choose a new password. It expires soon and works once.\n\n{reset_link}\n\n"
        "If you did not ask for this, you can ignore this email.",
    )
