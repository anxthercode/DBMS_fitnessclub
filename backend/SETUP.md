# Local PostgreSQL setup

Use the installed PostgreSQL Windows service on `127.0.0.1:5432`; no Docker or separate database process is needed. Keep automatic service startup enabled. pgAdmin is only a management interface.

## First setup on another machine

Install Python dependencies using the root README, then run from `backend/`:

```powershell
New-Item -ItemType Directory -Force .local
notepad .local/admin.password
```

Save the local `postgres` administrator password as one line in that ignored file. Do not send or commit it. Then:

```powershell
.\.venv\Scripts\python.exe scripts/setup_existing_db.py
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed
```

The setup script creates `northside_app` without superuser/role/database-creation privileges, its databases `northside` and `northside_test`, and an ignored `.env` with a generated application password. It checks existing ownership/credentials, preserves unrelated databases and clears the administrator password file after success. Seed reruns preserve existing catalogue entries. Do not delete `.env` after provisioning: it holds the generated application credentials.

For an already provisioned database, configure `.env` from `.env.example` instead. URL-encode special characters in passwords. Never expose database credentials through frontend `VITE_*` variables.

## Configuration

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Required PostgreSQL application connection URL |
| `TEST_DATABASE_URL` | Dedicated local `northside_test`; tests migrate and reset its application data |
| `CORS_ORIGINS` | JSON list of exact frontend origins, default localhost/127.0.0.1 port 5173 |
| `DB_POOL_MIN_SIZE` / `DB_POOL_MAX_SIZE` | Shared asyncpg pool bounds, defaults 1 / 5 |
| `DB_COMMAND_TIMEOUT` | Query timeout in seconds, default 10 |
| `FRONTEND_URL` | Trusted email-link origin (HTTPS outside localhost), default `http://127.0.0.1:5173` |
| `COOKIE_SECURE` / `SESSION_HOURS` | Local HTTP: false / 168; HTTPS deployment requires secure cookies |

`/api/v1/health/live` checks the API process; `/api/v1/health/ready` checks catalogue availability. `/docs` lists auth, catalogue, cart, order, payment, access and notification endpoints. `/api/v1/auth/session` returns the signed-in user or 401.

In pgAdmin, connect to localhost:5432 and inspect **Databases → northside → Schemas → public → Tables**. Migrations through `0006_trainer_portraits` create 30 application tables; `alembic_version` records migrations. Restart FastAPI after changing its environment. Stop development servers with Ctrl+C; leave the PostgreSQL service running.

## Accounts and future availability

Registration creates the account and attempts to send a confirmation link. All clients, trainers and administrators must confirm their email before signing in. Old sessions created before confirmation cannot authorize requests. An SMTP outage preserves the new account and allows another delivery attempt from the registration or login screen.

On the local `northside` database, prepare one administrator, the three seeded trainers and the next two weeks of availability:

```powershell
.\.venv\Scripts\python.exe -m app.prepare_local
```

Credentials are stored only in ignored `.local/staff-access.md` and `.local/staff-credentials.json`. Open the Markdown file locally; never commit or share it. The command activates only untouched seeded trainer identities, refuses unrelated account collisions, preserves changed passwords and never reopens cancelled slots. Local renamed staff identities can be mapped in ignored `.local/staff-identities.json` using `ADMIN` and trainer portrait keys. Repeating it adds only missing future times. It does not create purchases or bookings.

For another database, create an administrator explicitly and enter the password at the prompt:

```powershell
.\.venv\Scripts\python.exe -m app.operator create-admin --email admin@example.com
.\.venv\Scripts\python.exe -m app.operator reset-password --email trainer@example.com
```

Use staff addresses that can receive mail. For a fresh local setup, supply deliverable emails in the staff-identity overrides or create the administrator with an address you control. On first sign-in through `/login`, submit the password, request the confirmation email, open the link, then sign in again. Administrators are redirected to `/admin`; trainers to `/trainer`. Create further trainer accounts through the administrator's Trainers section. Trainers manage their availability, requests, attendance, profile and notifications. The public timetable displays future times grouped by day and trainer.

## Coursework report data

After preparing the three active coursework trainers, run `.\.venv\Scripts\python.exe -m app.seed_reports` from `backend/`. This adds four fictional paid orders per day, training attendance and spare trainer slots for the preceding seven complete Minsk days in local `northside`. Rerunning for the same dates adds no duplicates. In **Reports**, select the printed date range and download DOCX, XLSX or PDF. Use **Data exchange** to export the catalogue as JSON.

## Verification

Run `python -m pytest -q` with the backend virtual environment. Integration tests migrate and reset only local `northside_test`, never `northside`. Browser HTTP tests use this same test database, so run them after pytest, not concurrently. Tests cover permissions, purchases, duplicate payments, access periods, bookings, concurrency, cancellations, first visits and pass redemption.

## Gmail confirmation and password recovery

1. Enable Google two-step verification and create an [app password](https://myaccount.google.com/apppasswords) named `NORTHSIDE` in the Gmail account that sends messages. Use the app password, not the ordinary Google password. See [Google instructions](https://support.google.com/accounts/answer/185833).
2. Create ignored `backend/.local/smtp.env` (paths below assume the repository root):

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_USER=your-address@gmail.com
SMTP_FROM=your-address@gmail.com
SMTP_PASSWORD=
```

Paste the generated app password after `SMTP_PASSWORD=`, without spaces. Never send it in chat or commit this file. The settings loader reads `.env`, then `.local/smtp.env`; process environment variables take precedence. Gmail also supports port 465 with `SMTP_SECURITY=ssl`; see [Google SMTP documentation](https://developers.google.com/workspace/gmail/imap/imap-smtp).

3. Stop the root launcher with Ctrl+C, then run `npm.cmd run dev` again. Environment-file changes require a restart. `FRONTEND_URL` must match the browser origin; locally use `http://127.0.0.1:5173`. Local links only work on the computer running the site.
4. Register or sign in with the correct password and choose **Resend verification email**. Open the received link, confirm explicitly and sign in. **Forgot password?** on `/login` sends a one-hour recovery link. Confirmation links last 24 hours. Both are single-use; requesting a replacement invalidates older links. Successful password recovery revokes all sessions and sends a change notification.

Recovery always returns the same response for known and unknown addresses. Mail is sent after that response; delivery failure is logged without secrets. A successful SMTP response proves provider acceptance, not inbox delivery. Automated tests intercept mail and never use real Gmail credentials.

To start services separately for debugging, run `.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --reload` from `backend/`, and `npm.cmd run dev` from `frontend/`. Ordinary local use needs only the root command.
