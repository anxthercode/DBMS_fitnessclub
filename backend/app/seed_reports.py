"""Add a week of fictional sales and attendance to the local coursework database."""

import asyncio
import secrets
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5

import asyncpg

from app.auth.repository import audit
from app.auth.service import digest, hasher
from app.core.config import Settings
from app.memberships.products import MINSK, amount, zone_codes
from app.payments.repository import issue

DAY = timedelta(days=1)
HOUR = timedelta(hours=1)
NAMES = [
    ("Анна", "Соколова"),
    ("Илья", "Кравцов"),
    ("Вера", "Лебедева"),
    ("Павел", "Романов"),
    ("Мария", "Орлова"),
    ("Артём", "Новик"),
    ("Полина", "Волкова"),
    ("Дмитрий", "Морозов"),
    ("Елена", "Петрова"),
    ("Никита", "Громов"),
    ("Алина", "Зайцева"),
    ("Роман", "Белов"),
]


async def insert_item(conn, order_id, offer, day, *, training=False):
    kind = "training" if training else offer["access_kind"]
    months = None if training else offer["duration_months"]
    start = end = None
    if not training:
        start = datetime.combine(day, time.min, MINSK)
        next_day = await conn.fetchval(
            """SELECT ($1::date + CASE WHEN $2::int IS NULL THEN interval '1 day'
                       ELSE make_interval(months => $2) END)::date""",
            day,
            months,
        )
        end = datetime.combine(next_day, time.min, MINSK)
    item = await conn.fetchrow(
        """INSERT INTO order_items(order_id,access_offer_id,training_offer_id,offer_revision,
           access_kind,duration_months,selected_date,price_byn,starts_at,ends_at)
           VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) RETURNING *""",
        order_id,
        None if training else offer["id"],
        offer["id"] if training else None,
        offer["revision"],
        kind,
        months,
        None if training else day,
        offer["price_byn"],
        start,
        end,
    )
    await conn.executemany(
        "INSERT INTO order_item_zones VALUES($1,$2)",
        [(item["id"], zone_id) for zone_id in offer["zone_ids"]],
    )
    return item


async def add_slots(conn, trainer_id, zone, day):
    slots = []
    for hour in (16, 18, 19, 20, 15, 21):
        start = datetime.combine(day, time(hour), MINSK)
        # Respect existing slots, including cancellations, and the exclusion constraint.
        slot = await conn.fetchrow(
            """INSERT INTO training_slots(trainer_id,zone,title_ru,title_en,starts_at,
               ends_at,status)
               SELECT $1,$2,'Персональная тренировка','Personal training',$3,$4,'completed'
               WHERE NOT EXISTS(
                   SELECT 1 FROM training_slots WHERE trainer_id=$1
                   AND starts_at<$4 AND ends_at>$3
               ) ON CONFLICT DO NOTHING RETURNING id,starts_at,ends_at""",
            trainer_id,
            zone,
            start,
            start + HOUR,
        )
        if slot:
            slots.append(slot)
        if len(slots) == 2:
            return slots
    raise RuntimeError(f"No two free historical slots for trainer {trainer_id} on {day}.")


async def seed_reports(conn, start: date, end: date):
    password_hash = await asyncio.to_thread(hasher.hash, secrets.token_urlsafe(48))
    totals = dict(orders=0, bookings=0, slots=0)
    async with conn.transaction():
        # Coordinate with local staff preparation and real schedule changes.
        await conn.execute("SELECT pg_advisory_xact_lock(73410903)")
        offers = {
            offer["code"]: offer
            for offer in await conn.fetch(
                """SELECT o.*,array_agg(z.id) AS zone_ids,array_agg(z.code) AS zone_codes
               FROM access_offers o JOIN access_offer_zones oz ON oz.access_offer_id=o.id
               JOIN zones z ON z.id=oz.zone_id WHERE o.is_active AND z.is_active
               GROUP BY o.id"""
            )
        }
        training = {
            row["code"]: row
            for row in await conn.fetch(
                """SELECT t.*, z.code, ARRAY[z.id] AS zone_ids FROM training_offers t
               JOIN zones z ON z.id=t.zone_id WHERE t.is_active AND z.is_active"""
            )
        }
        trainers = await conn.fetch(
            """SELECT p.user_id,p.zones FROM trainer_profiles p JOIN users u ON u.id=p.user_id
               WHERE p.portrait_key IS NOT NULL AND u.is_active ORDER BY p.portrait_key LIMIT 3"""
        )
        if len(trainers) != 3:
            raise RuntimeError("Three active coursework trainers are required.")
        promo = await conn.fetchrow(
            "SELECT kind,value FROM discounts WHERE code='NORTHSIDE10' AND is_active"
        )
        for offset in range((end - start).days + 1):
            day = start + offset * DAY
            for index in range(4):
                tag = f"reports-{day:%Y%m%d}-{index + 1}"
                email = f"{tag}@northside.invalid"
                key = uuid5(NAMESPACE_URL, f"https://northside.invalid/{tag}")
                client = await conn.fetchval("SELECT id FROM users WHERE email=$1", email)
                if client is not None:
                    if not await conn.fetchval(
                        "SELECT EXISTS(SELECT 1 FROM orders WHERE client_id=$1 "
                        "AND idempotency_key=$2 AND status='paid')",
                        client,
                        key,
                    ):
                        raise RuntimeError(f"Existing account conflicts with demo identity {tag}.")
                    continue
                first, last = NAMES[(day.toordinal() * 4 + index) % len(NAMES)]
                bought_at = datetime.combine(day, time(9 + index, index * 7), MINSK)
                client = await conn.fetchval(
                    """INSERT INTO users(email,password_hash,first_name,last_name,created_at)
                       VALUES($1,$2,$3,$4,$5) RETURNING id""",
                    email,
                    password_hash,
                    first,
                    last,
                    bought_at - timedelta(minutes=30),
                )
                trainer = trainers[index] if index < len(trainers) else None
                variant = day.toordinal() + index
                session_offer = None
                if trainer:
                    zone = "pool" if trainer["zones"] == "pool" else "gym"
                    prefix = "BOTH" if variant % 3 == 0 else zone.upper()
                    months = (1, 3, 12)[(variant // 2) % 3]
                    code = f"{prefix}_{months}"
                    session_offer = training[zone_codes(zone)[0]]
                else:
                    code = ("GYM_VISIT", "POOL_VISIT", "BOTH_VISIT")[variant % 3]
                offer = offers[code]
                subtotal = offer["price_byn"]
                if session_offer:
                    if not set(zone_codes(zone)).issubset(offer["zone_codes"]):
                        raise RuntimeError(f"Membership {code} does not cover trainer zone {zone}.")
                    subtotal += session_offer["price_byn"]
                discount = Decimal(0)
                if promo and variant % 4 == 0:
                    reduction = (
                        subtotal * promo["value"] / 100
                        if promo["kind"] == "percent"
                        else promo["value"]
                    )
                    discount = min(subtotal, Decimal(amount(reduction)))
                order_id = await conn.fetchval(
                    """INSERT INTO orders(client_id,status,cart_version,idempotency_key,
                       request_hash,subtotal_byn,discount_byn,total_byn,promo_code,currency,
                       total_currency,byn_per_unit,created_at)
                       VALUES($1,'paid',0,$2,$3,$4,$5,$6,$7,'BYN',$6,1,$8) RETURNING id""",
                    client,
                    key,
                    digest(tag),
                    subtotal,
                    discount,
                    subtotal - discount,
                    "NORTHSIDE10" if discount else None,
                    bought_at,
                )
                item = await insert_item(conn, order_id, offer, day)
                await issue(conn, client, item)
                await conn.execute(
                    """INSERT INTO payments(order_id,idempotency_key,requested_success,
                       status,created_at) VALUES($1,$2,true,'succeeded',$3)""",
                    order_id,
                    key,
                    bought_at + timedelta(minutes=2),
                )
                await audit(conn, client, "demo_purchase_seeded", order_id)
                totals["orders"] += 1
                if session_offer:
                    session_item = await insert_item(
                        conn, order_id, session_offer, day, training=True
                    )
                    await issue(conn, client, session_item)
                    slot, _free_slot = await add_slots(conn, trainer["user_id"], zone, day)
                    await conn.execute(
                        """WITH credit AS (
                               UPDATE training_credits SET consumed_at=$4 WHERE order_item_id=$1
                               RETURNING id
                           )
                           INSERT INTO bookings(membership_id,training_credit_id,training_slot_id,
                               status,created_at,decided_at,decided_by)
                           SELECT m.membership_id,c.id,$3,$5,$6,$4,$7 FROM credit c
                           CROSS JOIN membership_issuances m WHERE m.order_item_id=$2""",
                        session_item["id"],
                        item["id"],
                        slot["id"],
                        slot["ends_at"],
                        "no_show" if variant % 5 == 0 else "attended",
                        bought_at + timedelta(minutes=5),
                        trainer["user_id"],
                    )
                    totals["bookings"] += 1
                    totals["slots"] += 2
    return totals


async def main():
    url = Settings().database_url.get_secret_value()
    parsed = urlsplit(url)
    if parsed.hostname not in ("localhost", "127.0.0.1") or parsed.path != "/northside":
        raise SystemExit(
            "This command adds fictional history only to the local northside database."
        )
    end = datetime.now(MINSK).date() - DAY
    start = end - 6 * DAY
    conn = await asyncpg.connect(url, timeout=5)
    try:
        totals = await seed_reports(conn, start, end)
    finally:
        await conn.close()
    print(f"{start} to {end} (Minsk): added {totals}.")


if __name__ == "__main__":
    asyncio.run(main())
