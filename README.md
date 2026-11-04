# Stephen's backend environment

This is an environment kit, not an assessment solution. Your Python virtual environment and dependencies live in `.venv`; you create the Django project, application settings, models, APIs, jobs, migrations and tests.

## On this machine

From this folder, activate and export the existing local values:

```sh
source .venv/bin/activate
set -a
source .env
set +a
```

The shell exports are required if your application reads configuration from environment variables. Compose reads `.env` automatically. Configure PostgreSQL, Redis/Celery, CORS, Django's secret, JWT signing key/issuer/audience and simulation mode in your own application. No environment loader package is mandatory.

The database host is `POSTGRES_HOST`, port is `POSTGRES_PORT`, and credentials/database name are the `POSTGRES_*` variables. These ports are for processes running on your host; a future containerized Django process would instead use Compose service hostnames/internal ports.

## Native services on this machine

Docker Hub downloads timed out, so your isolated database and Redis are running using the installed PostgreSQL 17.5 and Redis 8.8.0 binaries. Data, logs, PID files and Redis configuration are under ignored `.local`. After exporting `.env`, check them with:

```sh
pg_isready -h 127.0.0.1 -p "$POSTGRES_PORT"
PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c 'SELECT 1'
REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli -h 127.0.0.1 -p "$REDIS_PORT" ping
```

Restart an already initialized stopped native service from this folder:

```sh
pg_ctl -D .local/postgres -l .local/postgres.log -o "-h 127.0.0.1 -p $POSTGRES_PORT -k $(pwd)/.local/socket" -w start
redis-server .local/redis.conf
```

Stop only your own native services, preserving local data:

```sh
pg_ctl -D .local/postgres -m fast -w stop
REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli -h 127.0.0.1 -p "$REDIS_PORT" shutdown save
```

These commands assume the matching PostgreSQL binaries are in PATH. They were initialized here with `/opt/homebrew/Cellar/postgresql@17/17.5/bin`. Do not copy `.local` to another machine; initialize that machine separately or use Compose.

## Alternative Docker services

Do not run these while your native services occupy the configured ports. The Compose alternative is prepared but was not started or health-verified because image downloads timed out.

Start and inspect the Compose alternative:

```sh
docker compose up -d --wait
docker compose ps
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT 1"'
docker compose exec redis sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping'
```

Run your eventual Django development server on `127.0.0.1:8001` and the Celery worker against your own application. No server or worker can run until you create the application. Use the configured dedicated queue and Redis URLs.

## Stop the Docker alternative without deleting data

```sh
docker compose stop
```

`docker compose down` removes this project's containers/network but preserves its named volumes. Do not add `--volumes` unless you intend to erase this trainee's local data.

## Fresh machine

Install Python 3.12, Docker Desktop and uv. Copy `.env.example` to `.env`, replace every secret/password placeholder, and keep the resulting file private. Then:

```sh
uv venv --python 3.12 .venv
uv pip sync --python .venv/bin/python --require-hashes requirements.txt
docker compose up -d --wait
```

Both backends use the same dependency lock but separate Python environments, services, credentials and data. Change local secrets independently. Keep PostgreSQL and Redis versions recorded in your README and update their image digests deliberately.

## Auth isolation

Use this project's `JWT_SIGNING_KEY`, issuer and audience in Simple JWT. Configure refresh rotation/blacklisting in your implementation. Reject tokens issued for the other backend. The supplied variables are not a working authentication implementation.
