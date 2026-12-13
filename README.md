# Thankses

Phase 1 runs the stack and the database. Product screens, sign-in, and payments come in later phases.

## Run

```powershell
docker compose up --build
```

Compose reads `.env`. Start from `.env.example` if you do not already have one. `fire-base.json` and `.env` stay on this machine.

When the stack is up:

- API liveness: http://localhost:8000/api/v1/health/live
- API readiness (Postgres and Redis): http://localhost:8000/api/v1/health/ready
- The same routes through the web app: http://localhost:3000/api/v1/health/ready
- Sign in: http://localhost:3000/signin
- Account: http://localhost:3000/account
- OpenAPI: http://localhost:8000/api/v1/docs

Sign in with Google, or ask for an email link. The session cookie survives a refresh. Apple stays hidden unless `APPLE_SIGN_IN_ENABLED=true`.

The first admin is granted from the API container after that person has an account, or on their next sign-in if they do not yet:

```powershell
docker compose run --rm api python -m app.cli create-admin --email you@example.com
```

`SESSION_COOKIE_SECURE` stays `false` on local HTTP. Set it to `true` wherever the site is served over HTTPS.

## Checks

Backend tests expect Postgres on localhost:5432 and Redis on localhost:6379. With the stack running:

```powershell
cd backend
python -m pip install -e ".[dev]"
python -m ruff check .
python -m mypy
python -m pytest
```

On the host, tests rewrite the Compose hostnames `postgres` and `redis` to `localhost` when those names do not resolve. This Windows machine's Application Control blocks the local SQLAlchemy module, so `pytest` and `alembic` run in CI or inside the API container. `ruff` and `mypy` still run on the host.

Frontend:

```powershell
cd frontend
npm ci
npm run lint
npm run typecheck
npm run build
```
