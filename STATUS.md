# Environment verification - 16 October 2026

## Created and installed

- Joshua: independent Python 3.12.9 virtual environment; 39 locked packages; PostgreSQL 17.5 database on 127.0.0.1:5451; Redis 8.8.0 on 127.0.0.1:6391.
- Stephen: independent Python 3.12.9 virtual environment; the same 39-package lock; PostgreSQL 17.5 database on 127.0.0.1:5452; Redis 8.8.0 on 127.0.0.1:6392.
- Jonathan: independent Node dependency tree and exact npm lock; Node 22.23.2 recorded in .nvmrc; frontend port 5173 reserved; separate mocked wallet/merchant API configuration.

## Checks passed

- Both backend virtual environments import all requested dependencies.
- Both backend dependency compatibility checks pass.
- Each PostgreSQL instance accepts its own generated credentials and returns the expected database/user.
- Each Redis instance accepts its own generated password and responds to PING.
- drf-yasg generates a Swagger 2.0 schema with the installed Django/DRF versions.
- Simple JWT TokenBackend configured with each environment's signing key, issuer and audience accepts its own test token and rejects a token for the other environment. This checks the supplied settings, not application authentication that trainees have yet to implement.
- Backend dependency locks are identical; signing keys, issuers, audiences and service passwords are distinct.
- Local .env files have owner-only permissions and are ignored; frontend variables contain no private credentials.
- Jonathan's Vite, TypeScript, Vitest and Playwright CLIs execute under Node 22.23.2.
- Frontend dependencies use exact versions, and package.json agrees with package-lock.json.
- npm audit after excluding the optional shadcn generator reports zero known vulnerabilities.

## Important boundaries

Only environment tooling, local services, templates and setup documentation were created. There is no Django or React application, implemented authentication, migrated business schema, running API/UI server, Celery application/worker or assessment solution. A frontend build or test suite is not claimed to pass before Jonathan creates the application, configs and tests.

Native PostgreSQL/Redis processes are running with data under each backend's ignored .local directory. Start/stop commands are in the individual READMEs. Docker Desktop was started, but Docker Hub image downloads timed out, so no trainee Compose services were started. Compose files are retained as an alternative and must not be started on ports already occupied by native services.

The optional shadcn generator was removed because its dependency tree introduced seven high-severity npm advisories without a suitable patched generator resolution. UI integration helpers remain installed, and Jonathan may use official component documentation or a future patched generator through a reviewed update.

## Browser tooling

Chromium, Chromium Headless Shell and FFmpeg are installed in `jonathan/.local/playwright`. A real headless Chromium launch, page creation and JavaScript evaluation passed under Node 22.23.2. Jonathan’s `test:e2e` script uses that local browser path.

## Main backend versions

Django 5.2.18; Django REST Framework 3.18.3; Simple JWT 5.5.1; django-filter 26.2; django-cors-headers 4.9.0; psycopg2-binary 2.9.13; Celery 5.6.3; redis Python client 8.1.0; drf-yasg 1.21.18.

## Official setup references

- Django release/support information: https://www.djangoproject.com/download/
- drf-yasg compatibility: https://github.com/axnsan12/drf-yasg
- Vite setup/runtime requirements: https://vite.dev/guide/
- Docker Compose environment handling: https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/
