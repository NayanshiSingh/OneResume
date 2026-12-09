"""Outgoing email goes through SMTP when configured, and to the log otherwise."""

import smtplib

import pytest

from app.config import settings
from app.services import mailer
from tests.conftest import signup


class FakeSMTP:
    instances: list["FakeSMTP"] = []
    fail_with: Exception | None = None

    def __init__(self, host, port, timeout):
        self.host, self.port, self.timeout = host, port, timeout
        self.calls, self.messages = [], []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.calls.append("quit")

    def starttls(self):
        self.calls.append("starttls")

    def login(self, username, password):
        self.calls.append(("login", username, password))

    def send_message(self, message):
        if FakeSMTP.fail_with:
            raise FakeSMTP.fail_with
        self.messages.append(message)


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.instances, FakeSMTP.fail_with = [], None
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(settings, "SMTP_PORT", 587)
    monkeypatch.setattr(settings, "SMTP_USERNAME", "mailer")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "app-password")
    monkeypatch.setattr(settings, "SMTP_SECURITY", "starttls")
    return FakeSMTP


def test_without_smtp_host_emails_go_to_the_log(monkeypatch, caplog):
    monkeypatch.setattr(smtplib, "SMTP", lambda *a, **k: pytest.fail("no SMTP connection expected"))
    with caplog.at_level("INFO", logger="app.services.mailer"):
        mailer.send_email("a@example.com", "Hi", "Body text")
    assert "Body text" in caplog.text


def test_smtp_send_uses_starttls_and_login(smtp):
    mailer.send_password_reset("a@example.com", "http://localhost:3000/reset-password?token=abc")
    [server] = smtp.instances
    assert (server.host, server.port, server.timeout) == ("smtp.example.com", 587, settings.SMTP_TIMEOUT_SECONDS)
    assert server.calls[:2] == ["starttls", ("login", "mailer", "app-password")]
    [message] = server.messages
    assert message["To"] == "a@example.com" and message["From"] == settings.SMTP_FROM
    assert "token=abc" in message.get_content()


def test_ssl_mode_skips_starttls_and_no_username_skips_login(smtp, monkeypatch):
    monkeypatch.setattr(settings, "SMTP_SECURITY", "ssl")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "")
    mailer.send_email("a@example.com", "Hi", "Body")
    assert smtp.instances[0].calls == ["quit"]


def test_reset_request_hides_a_mail_server_failure(smtp, anon_client, caplog):
    signup(anon_client, "owner@example.com")
    smtp.fail_with = smtplib.SMTPRecipientsRefused({"owner@example.com": (550, b"no such user")})
    with caplog.at_level("ERROR", logger="app.services.auth_service"):
        resp = anon_client.post("/api/auth/password-reset/request", json={"email": "owner@example.com"})
    assert resp.status_code == 202
    assert "Could not send the password reset email" in caplog.text
    assert "token=" not in caplog.text
