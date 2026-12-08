from datetime import datetime, timedelta

import pytest

from app.auth.service import hasher
from app.memberships.products import MINSK
from app.prepare_local import account_templates, prepare_slots, prepare_staff

pytestmark = pytest.mark.integration


async def test_staff_login_slots_and_rerun_preserve_password_and_cancellations(
    connection, client, letters
):
    credentials = {a["email"]: "Local-test-2026!" for a in account_templates()}
    async with connection.transaction():
        trainers = await prepare_staff(connection, credentials)
        count = await prepare_slots(connection, trainers)
    assert count > 0
    for account in account_templates():
        login = {"email": account["email"], "password": credentials[account["email"]]}
        initial = await client.post("/api/v1/auth/login", json=login)
        assert initial.status_code == 403 and initial.json()["code"] == "email_unverified"
        assert (await client.post("/api/v1/auth/verification-email", json=login)).status_code == 204
        token = letters[-1]["token"]
        assert (
            await client.post("/api/v1/auth/verify-email", json={"token": token})
        ).status_code == 204
        response = await client.post("/api/v1/auth/login", json=login)
        assert response.status_code == 200
        assert response.json()["role"] == account["role"]
        await client.post("/api/v1/auth/logout")
    user = trainers[0]
    digest = hasher.hash("Changed-local-password!")
    await connection.execute("UPDATE users SET password_hash=$1 WHERE id=$2", digest, user["id"])
    await connection.execute(
        "UPDATE training_slots SET status='cancelled' WHERE trainer_id=$1", user["id"]
    )
    async with connection.transaction():
        trainers = await prepare_staff(connection, credentials)
        assert await prepare_slots(connection, trainers) == 0
    assert (
        await connection.fetchval("SELECT password_hash FROM users WHERE id=$1", user["id"])
        == digest
    )
    assert await connection.fetchval("SELECT count(*) FROM training_slots") == count
    assert not await connection.fetchval(
        "SELECT 1 FROM training_slots WHERE starts_at<$1",
        datetime.now(MINSK) + timedelta(minutes=1),
    )


async def test_existing_staff_collision_is_not_adopted(connection):
    from app.prepare_local import ADMIN_EMAIL

    await connection.execute(
        "INSERT INTO users(email,password_hash,first_name,last_name,role) "
        "VALUES($1,'preserved','Existing','Admin','ADMIN')",
        ADMIN_EMAIL,
    )
    with pytest.raises(ValueError, match="Existing staff login preserved"):
        async with connection.transaction():
            await prepare_staff(
                connection, {a["email"]: "Test-password-2026!" for a in account_templates()}
            )
    assert (
        await connection.fetchval("SELECT password_hash FROM users WHERE email=$1", ADMIN_EMAIL)
        == "preserved"
    )


async def test_local_email_overrides_preserve_existing_staff(connection):
    credentials = {a["email"]: "Local-test-2026!" for a in account_templates()}
    async with connection.transaction():
        await prepare_staff(connection, credentials)
    before = await connection.fetchval("SELECT count(*) FROM users")
    overrides = {}
    renamed_credentials = {}
    for index, account in enumerate(account_templates()):
        email = f"local+staff-{index}@example.com"
        overrides[account["portrait_key"] or "ADMIN"] = email
        renamed_credentials[email] = credentials[account["email"]]
        await connection.execute(
            "UPDATE users SET email=$1 WHERE email=$2", email, account["email"]
        )
    async with connection.transaction():
        trainers = await prepare_staff(connection, renamed_credentials, overrides)
    assert len(trainers) == 3
    assert await connection.fetchval("SELECT count(*) FROM users") == before
    for email in renamed_credentials:
        digest = await connection.fetchval("SELECT password_hash FROM users WHERE email=$1", email)
        assert hasher.verify(digest, renamed_credentials[email])
