import asyncio

import pytest

from app.auth import mail
from app.auth.repository import new_session
from app.auth.service import digest
from app.core.config import Settings
from app.core.errors import DomainError
from tests.test_auth_commerce import PASSWORD, register

pytestmark = pytest.mark.integration


async def test_verification_resend_replay_and_token_purpose(client, connection, letters):
    user = await register(client, letters, verify=False)
    credentials = {"email": user["email"], "password": PASSWORD}
    assert "northside_session" not in client.cookies
    assert (await client.get("/api/v1/auth/session")).status_code == 401
    assert (await client.post("/api/v1/auth/login", json=credentials)).status_code == 403
    assert (await client.get("/api/v1/orders")).status_code == 401
    await new_session(
        connection, await connection.fetchval("SELECT id FROM users"), digest("old"), 1
    )
    client.cookies.set("northside_session", "old")
    assert (await client.get("/api/v1/auth/session")).status_code == 401
    old = letters[-1]["token"]
    assert await connection.fetchval("SELECT token_hash FROM email_verification_tokens") == digest(
        old
    )
    wrong = {**credentials, "password": "wrong"}
    assert (await client.post("/api/v1/auth/verification-email", json=wrong)).status_code == 401
    assert letters[-1]["token"] == old
    assert (
        await client.post("/api/v1/auth/verification-email", json=credentials)
    ).status_code == 204
    current = letters[-1]["token"]
    assert current != old
    assert (await client.post("/api/v1/auth/verify-email", json={"token": old})).status_code == 400
    assert (
        await client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": current,
                "password": "Another-password!",
            },
        )
    ).status_code == 400
    results = await asyncio.gather(
        *[client.post("/api/v1/auth/verify-email", json={"token": current}) for _ in range(2)]
    )
    assert sorted(r.status_code for r in results) == [204, 400]
    count = len(letters)
    assert (await client.get("/api/v1/auth/session")).status_code == 401
    assert (
        await client.post("/api/v1/auth/verification-email", json=credentials)
    ).status_code == 409
    assert len(letters) == count
    client.cookies.clear()
    assert (await client.post("/api/v1/auth/login", json=credentials)).status_code == 200
    assert (await client.get("/api/v1/auth/session")).json()["email_verified_at"]


async def test_password_recovery_is_generic_revokes_sessions_and_cannot_replay(
    client,
    connection,
    letters,
):
    user = await register(client, letters)
    old_cookie = client.cookies["northside_session"]
    known = await client.post("/api/v1/auth/forgot-password", json={"email": user["email"]})
    token = letters[-1]["token"]
    count = len(letters)
    unknown = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "missing@example.com"}
    )
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json() == {"status": "accepted"}
    assert len(letters) == count
    assert await connection.fetchval("SELECT token_hash FROM password_reset_tokens") == digest(
        token
    )
    new_password = "Changed-password-2026!"
    results = await asyncio.gather(
        *[
            client.post(
                "/api/v1/auth/reset-password", json={"token": token, "password": new_password}
            )
            for _ in range(2)
        ]
    )
    assert sorted(r.status_code for r in results) == [204, 400]
    assert letters[-1]["purpose"] == "password_changed"
    client.cookies.set("northside_session", old_cookie)
    assert (await client.get("/api/v1/auth/session")).status_code == 401
    client.cookies.clear()
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={
                "email": user["email"],
                "password": PASSWORD,
            },
        )
    ).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={
                "email": user["email"],
                "password": new_password,
            },
        )
    ).status_code == 200


async def test_expired_tokens_inactive_users_and_request_protection(client, connection, letters):
    user = await register(client, letters)
    await client.post("/api/v1/auth/forgot-password", json={"email": user["email"]})
    token = letters[-1]["token"]
    await connection.execute(
        "UPDATE password_reset_tokens SET created_at=clock_timestamp()-interval '2 hours', "
        "expires_at=clock_timestamp()-interval '1 hour'",
    )
    assert (
        await client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": token,
                "password": "New-password-2026!",
            },
        )
    ).status_code == 400
    assert (await client.get("/api/v1/auth/session")).status_code == 200
    count = len(letters)
    await connection.execute("UPDATE users SET is_active=false WHERE id=$1", int(user["id"]))
    assert (
        await client.post("/api/v1/auth/forgot-password", json={"email": user["email"]})
    ).status_code == 202
    assert len(letters) == count
    assert (
        await client.post(
            "/api/v1/auth/forgot-password",
            json={"email": user["email"]},
            headers={"Origin": "https://untrusted.example"},
        )
    ).status_code == 403


async def test_smtp_failure_preserves_signup_and_does_not_disclose_recovery(
    client, connection, monkeypatch
):
    async def unavailable(*args):
        raise DomainError("mail_unavailable", 503)

    monkeypatch.setattr(mail, "send", unavailable)
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "outage@example.com",
            "password": PASSWORD,
            "first_name": "Test",
            "last_name": "Client",
        },
    )
    assert response.status_code == 201 and response.json()["email_delivery"] == "failed"
    assert (await client.get("/api/v1/auth/session")).status_code == 401
    credentials = {"email": "outage@example.com", "password": PASSWORD}
    assert (
        await client.post("/api/v1/auth/verification-email", json=credentials)
    ).status_code == 503
    for email in ("outage@example.com", "unknown@example.com"):
        assert (
            await client.post("/api/v1/auth/forgot-password", json={"email": email})
        ).status_code == 202
    assert await connection.fetchval("SELECT count(*) FROM users") == 1


async def test_recovery_rate_limit_applies_to_unknown_addresses(client):
    codes = [
        (
            await client.post(
                "/api/v1/auth/forgot-password",
                json={
                    "email": "unknown@example.com",
                },
            )
        ).status_code
        for _ in range(11)
    ]
    assert codes == [202] * 10 + [429]


async def test_smtp_message_uses_tls_and_fragment_links(monkeypatch):
    messages = []
    events = []

    class SMTP:
        def __init__(self, host, port, timeout):
            events.append((host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def starttls(self, context):
            events.append("tls")

        def login(self, user, password):
            assert user == "sender@gmail.com" and password == "test-app-password"
            events.append("login")

        def send_message(self, message):
            messages.append(message)

    monkeypatch.setattr(mail.smtplib, "SMTP", SMTP)
    settings = Settings(
        _env_file=None,
        database_url="postgresql://localhost/northside_test",
        smtp_host="smtp.gmail.com",
        smtp_user="sender@gmail.com",
        smtp_password="test-app-password",
        smtp_from="sender@gmail.com",
    )
    await mail.send(settings, "recipient@example.com", "verify", "test-token", "ru")
    message = messages[0]
    assert events[1:] == ["tls", "login"]
    assert (
        "/verify-email#token=test-token"
        in message.get_body(preferencelist=("plain",)).get_content()
    )
    assert "test-app-password" not in message.as_string()
    assert message.get_body(preferencelist=("html",)) is not None
