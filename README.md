# farmer-health

IIS farmer-health repository (Django / Python).

## Contributing

All changes follow the GA pipeline: **issue → branch → PR → review → squash merge**.

See [CONTRIBUTING.md](./CONTRIBUTING.md). Agents: see [AGENTS.md](./AGENTS.md).

## Local setup

Python **3.12+** recommended (CI uses 3.12).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional local overrides
python manage.py test
python manage.py runserver
```
## Draft questionnaire questions (dev and demo only)

These ten questions are drafts for development. They will be replaced by the
validated set from the sponsor's independent study. Do not load them into a
real deployment.

```bash
python manage.py migrate
python manage.py seed_questions
```

Safe to run more than once: it updates the questions in place and never
creates duplicates.

## Container setup (Docker)

Build and run the container locally (falls back to SQLite when `DATABASE_URL` is unset):

```bash
docker build -t farmer-health .
docker run --rm -p 8080:8080 \
  -e DJANGO_SECRET_KEY=dev-secret \
  -e DJANGO_DEBUG=true \
  farmer-health
```

### Environment variables

- `DJANGO_SECRET_KEY`: Django secret key (required in production)
- `DJANGO_DEBUG`: `true` or `false` (default `false`)
- `DJANGO_ALLOWED_HOSTS`: Comma-separated list of allowed hosts
- `DJANGO_CSRF_TRUSTED_ORIGINS`: Comma-separated list of trusted origins (e.g. `https://iis.memphis.edu`)
- `DJANGO_FORCE_SCRIPT_NAME`: Optional URL sub-path prefix (e.g. `/apps/farmer-health`)
- `DATABASE_URL`: Database connection URL (defaults to local SQLite when unset)
- `PORT`: Port for Gunicorn to bind to (default `8080`)