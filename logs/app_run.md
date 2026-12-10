# Running the application

Updated: 2026-12-09. Run these commands in PowerShell.

## 1. Prerequisites

- Python 3.13 (the existing backend environment uses this version).
- Node.js 24 and npm.
- PostgreSQL 16, either native or through Docker Desktop with Compose.
- Redis is not required for local `DEBUG=True` account development. Hosting with `DEBUG=False` requires it for shared throttling.

Use PostgreSQL for development and hosting. Isolated tests can use SQLite.
Do not use the old `db.sqlite3` as the development database for this custom-user schema.

## 2. Start PostgreSQL

From the repository root:

```powershell
Set-Location D:\Projects\blood_donation
docker compose up -d db
docker compose ps
```

This starts PostgreSQL 16 with database `bdk`, user `bdk`, password
`bdk_local_only`, and port `5432` on localhost. These credentials are for local
development only. If Docker is unavailable, install native PostgreSQL and create
a database/user, then update `DATABASE_URL` accordingly.

## 3. Backend first-time setup

If the existing virtual environment works, skip its creation:

```powershell
Set-Location D:\Projects\blood_donation
py -3.13 -m venv backend/venv
backend/venv/Scripts/python.exe -m pip install -r backend/requirements.lock.txt
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
backend/venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

Put the generated value into `SECRET_KEY` in `backend/.env`. The placeholder
is intentionally rejected by Django. Keep this file private.

```dotenv
SECRET_KEY=your-generated-random-secret
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://bdk:bdk_local_only@localhost:5432/bdk
CORS_ALLOWED_ORIGINS=http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173
```

Apply migrations; this also seeds all 14 Kerala districts:

```powershell
Set-Location D:\Projects\blood_donation\backend\blood_donation_backend
../venv/Scripts/python.exe manage.py migrate
../venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000
```

Leave this terminal running. Check `http://localhost:8000/healthz` and
`http://localhost:8000/api/v1/districts` in a browser.

## 4. Frontend setup and startup (second terminal)

```powershell
Set-Location D:\Projects\blood_donation\frontend
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev -- --host localhost --port 5173 --strictPort
```

`frontend/.env` should contain:

```dotenv
VITE_API_URL=http://localhost:8000/api/v1
```

Open `http://localhost:5173`. Use localhost consistently; a different frontend
origin such as `http://127.0.0.1:5173` needs to be added to backend CORS settings.
Restart Vite after changing frontend environment variables, and restart Django
after changing backend environment values.

## 5. Use the app

1. Open `/register`. Select a district loaded from Django, enter your name,
   international-format phone (`+91...`), DOB and blood group. Prior donation
   counts are optional defaults of zero; WhatsApp opt-in is unchecked by default.
2. Registration redirects to `/login` with confirmation. Sign in using the same
   phone and DOB. Donor login does not use email/password.
3. `/dashboard` shows your saved profile. Edit name, address, district and
   contact preferences; click **Save profile**. Reload to verify persistence.
4. **Find hospitals** opens `/centers`. Only verified hospitals are shown; an
   empty directory is expected until an administrator adds them.
5. **Sign out** clears this tab's login session. Protected pages return to login.

Tokens survive a reload in the current tab via sessionStorage. Existing mock
`lifeflow_user` data is not used for authentication. Do not deploy DOB login
publicly with sensitive donor information before upgrading authentication.

## 6. Administrator account and hospital data

In another backend terminal:

```powershell
Set-Location D:\Projects\blood_donation\backend\blood_donation_backend
../venv/Scripts/python.exe manage.py createsuperuser
```

Provide a phone, name, DOB, blood group, existing district ID and strong password.
Get district IDs from `/api/v1/districts`. Open `http://localhost:8000/admin/`;
administrators sign in with phone/password, not the donor DOB form. Add hospitals
and mark reviewed records as verified. The React `/admin` route links here.

## 7. Verification commands

Frontend:

```powershell
Set-Location D:\Projects\blood_donation\frontend
npm test
npm run lint
npm run build
```

Backend isolated tests (no PostgreSQL required, no local records changed):

```powershell
Set-Location D:\Projects\blood_donation\backend\blood_donation_backend
../venv/Scripts/python.exe manage.py test --settings=blood_donation_backend.test_settings
```

To verify against local PostgreSQL, run `manage.py test` without the settings
override. The configured development database user must be allowed to create
the separate test database. Never use production credentials for this command.

## 8. Troubleshooting and shutdown

| Symptom | Fix |
| --- | --- |
| API cannot be reached / district loading fails | Start Django, verify `/healthz`, confirm the API URL and CORS origin. Use the screen's Retry button. |
| Database connection refused | Start Docker/PostgreSQL and check port 5432 and `DATABASE_URL`. |
| SECRET_KEY error | Replace the template placeholder with a generated secret. |
| Phone rejected | Include `+` and country code, with digits only after the plus. |
| Invalid phone or DOB | Use the exact registered details; staff accounts use Django admin. |
| Too many requests (429) | Wait for the login/registration throttle window before trying again. |
| Port 5173 in use | Stop your other Vite instance, or explicitly configure another port and allow that frontend origin in Django. |
| Session check fails during outage | Start the API and choose Retry; choose Sign out to clear the local session. |

Stop Vite and Django with Ctrl+C in their terminals. `docker compose stop db`
stops PostgreSQL while retaining the named database volume. Do not remove the
volume unless you intentionally want to discard all local database records.

## 9. Hosting later

Host React's `dist` as a static SPA with an `index.html` fallback, Django on a
Linux Python service, PostgreSQL as the permanent database, and Redis for shared
throttling. Set `DEBUG=False`, fresh secrets, production hostnames, exact HTTPS
CORS/CSRF origins and the provider's TLS database/Redis URLs. Set `VITE_API_URL`
at frontend build time. Never place backend secrets in frontend variables.

See the root README for Gunicorn/migration/static commands. Celery/WhatsApp
services are future work. This integration is not a completed production deployment.
