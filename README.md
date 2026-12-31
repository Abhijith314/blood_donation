# BDK blood donor platform

React + Vite frontend, Django REST backend, PostgreSQL database.
Donor registration, login, profile updates, hospital lookup, donation history and dashboard charts are connected to the API. Registration/login use a separate country code defaulting to +91.
See [current progress](logs/progress.md) and [application run guide](logs/app_run.md).

## Development environment

| Component | Use |
| --- | --- |
| Python 3.13 + virtual environment | Django API; matches the existing project environment |
| Node.js 24 + npm | Existing React/Vite frontend |
| PostgreSQL 16 | Local and production application database |
| Docker Desktop with Compose | Easiest local PostgreSQL setup; native PostgreSQL also works |
| Redis | Required for shared production API throttling; later Celery jobs |

Docker was not available during initial implementation. Install Docker Desktop
and start it, or install PostgreSQL 16 locally and create a `bdk` user/database.
Do not point this new schema at an existing database containing unrelated data.

## Local setup (PowerShell, from repository root)

Start the local database using the supplied development-only credentials:

```powershell
docker compose up -d db
```

Create a virtual environment if `backend/venv` does not already work:

```powershell
py -3.13 -m venv backend/venv
```

Install the tested dependencies and create environment files. Copy each example
only on first setup; preserve any existing `.env` values.

```powershell
backend/venv/Scripts/python.exe -m pip install -r backend/requirements.lock.txt
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
backend/venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the generated secret into `SECRET_KEY` in `backend/.env`. Then:

```powershell
cd backend/blood_donation_backend
../venv/Scripts/python.exe manage.py migrate
../venv/Scripts/python.exe manage.py createsuperuser
../venv/Scripts/python.exe manage.py runserver
```

For `createsuperuser`, provide an international phone number, name, DOB, blood
group and an existing district ID. Migration seeds all 14 districts; inspect
`http://localhost:8000/api/v1/districts` for IDs after starting the server.
Open `http://localhost:8000/admin/` for password-protected administration.

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

The frontend runs on `http://localhost:5173`. `VITE_API_URL` connects the account
and hospital screens to Django. Donation history and health charts use authenticated APIs. Case APIs remain future work.

## Required environment variables

Backend reads `backend/.env` locally; host-provided environment values take precedence.

| Variable | Development | Hosting |
| --- | --- | --- |
| `SECRET_KEY` | Generated random secret | Separate strong secret stored in host secret manager |
| `DEBUG` | `True` | `False` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | API hostnames, comma-separated; no URL scheme |
| `DATABASE_URL` | `postgresql://bdk:bdk_local_only@localhost:5432/bdk` | Managed PostgreSQL connection URL with provider-required TLS |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Exact HTTPS frontend origins |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:5173` | Trusted HTTPS origins including admin origin as appropriate |
| `REDIS_URL` | Optional; process-local throttle cache otherwise | Required shared Redis URL, TLS where required |
| `VITE_API_URL` (frontend) | `http://localhost:8000/api/v1` | Public HTTPS API URL set when building frontend |

Never put secrets into `VITE_*` variables: frontend values are public.
`.env` files, databases and virtual environments are ignored by Git.
Future notification features will add `WA_TOKEN`, `WA_PHONE_ID`,
`WA_VERIFY_TOKEN`, Meta app secret for signatures and task configuration;
none is needed for this milestone. `SENTRY_DSN` is also deferred.

## Tests

Fast tests use an isolated in-memory SQLite database, not your local data:

```powershell
cd backend/blood_donation_backend
../venv/Scripts/python.exe manage.py test --settings=blood_donation_backend.test_settings
../venv/Scripts/python.exe manage.py makemigrations --check --dry-run --settings=blood_donation_backend.test_settings
```

Once local PostgreSQL is running, also execute `manage.py test` with normal
development settings. Django creates a separate `test_bdk` database; the local
database user needs permission to create test databases. Do not run tests using
production database credentials. PostgreSQL-specific execution has not yet been
verified on this machine.

## Hosting later

Use a Linux Python web service for Django, a static host for the Vite build,
managed PostgreSQL 16, and managed Redis. The database technology stays the
same; only credentials/URLs change. Do not use SQLite for the hosted application.
Choose a provider when the core workflows are ready; provider pricing in the
original docs is only a planning estimate.

Backend working directory: `backend/blood_donation_backend`. Install dependencies
from `../requirements.lock.txt`, run `python manage.py migrate` and
`python manage.py collectstatic --noinput`, then start
`gunicorn blood_donation_backend.wsgi:application --bind 0.0.0.0:8000`.
Frontend build: `npm ci` then `npm run build`; serve `frontend/dist` with an SPA
fallback to `index.html`. These are deployment preparation instructions, not a
completed production deployment.

Configure HTTPS and the host's trusted reverse proxy before launch (secure
redirects are enabled when DEBUG is false). If TLS ends at a proxy, configure
`SECURE_PROXY_SSL_HEADER` only when that trusted proxy strips and sets the header.
Verify `manage.py check --deploy`, donor authentication, database backups and a
restore. Add separate Celery worker and beat services when notifications exist.
