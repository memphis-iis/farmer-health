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

## Progressive Web App

The app can be installed to a phone or desktop home screen. The PWA files live in `core`:
manifest at `/manifest.webmanifest`, service worker at `/sw.js`, offline page at `/offline/`,
and icons in `core/static/core/icons/`.

- **HTTPS is required** for the service worker and install to work. `localhost` and
  `127.0.0.1` are exempt, so local development works without it.
- **Bump `CACHE_VERSION`** in `core/templates/pwa/sw.js` (for example `v1` → `v2`) whenever
  CSS, JS, or icons change. Installed copies keep serving cached files until it changes.
- **Never cache pages with user data.** The service worker only caches static files and
  the offline page. Keep it that way (HIPAA).