# Auth — Identity & Access Service

[![CI](https://github.com/Furasfast346/Auth/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Furasfast346/Auth/actions/workflows/tests.yml)

An asynchronous authentication and role-based access control demo. Users sign in, manage their profile and access a small product catalog according to permissions stored in the database.

**Python · FastAPI · SQLAlchemy · JWT · SQLite · Docker**

## Try it

```bash
cp .env.example .env
# Set SECRET_KEY (32+ characters) and DEMO_ADMIN_PASSWORD in .env
docker compose up --build
```

Generate a random secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

Open [the demo](http://localhost:8000) or [Swagger](http://localhost:8000/docs). Seeding creates roles and example products. If a demo administrator password was configured before the first run, sign in as `admin@example.com`. Otherwise register a regular user.

## Access model

| Role | Example permissions |
| --- | --- |
| User | Read the product catalog |
| Manager | Modify products |
| Administrator | Assign roles and manage users |

Permission changes take effect on subsequent requests. Logging out revokes the current Bearer token server-side without signing out other sessions. The database stores a SHA-256 digest of the revoked token, not its raw value; expired records are cleaned up on logout.

```mermaid
flowchart LR
    C[Client] --> A[Authentication]
    A --> T[JWT validation]
    T --> V[Revocation check]
    V --> R[Roles and permissions]
    R --> P[Protected endpoint]
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))" > app/.env
python -m app.seed
python -m uvicorn app.main:app --reload
```

Set `DEMO_ADMIN_PASSWORD` before seeding if needed. The JWT lifetime defaults to 30 minutes; override it with `ACCESS_TOKEN_EXPIRE_MINUTES`. Configure storage with `DATABASE_URL`.

```bash
python -m pytest -q
```

Tests cover registration, login, permissions and session revocation using a temporary database. CI also exercises login, profile and logout inside the built container.

## Trade-offs

Local demo, not a hardened identity provider. Public deployment needs rate limits, database migrations and a secure browser token strategy. Keep local secrets out of version control.
