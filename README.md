# AgentOS

AgentOS is a workflow automation platform in active development. It combines a graph editor, a validated execution engine, PostgreSQL-backed execution records, and Celery workers.

## Quick start

```powershell
Copy-Item .env.example .env
docker compose up --build
```

- Frontend: http://localhost
- API: http://localhost/api/v1
- API docs: http://localhost/docs

On macOS/Linux, use `cp .env.example .env` to copy the environment file.

## Production deployment

This repository deploys as a Docker Compose stack. The Nginx container is the
only public-facing service; PostgreSQL, Redis, the API, and the frontend stay on
the internal Compose network. Keep the Nginx port behind a TLS-enabled reverse
proxy or load balancer, and restrict its inbound access to that proxy.

1. Copy `.env.example` to `.env` and set `ENVIRONMENT=production`,
   `DOCS_ENABLED=false`, `CORS_ORIGINS` to the exact HTTPS origin(s) that serve
   the frontend, and a strong, unique `POSTGRES_PASSWORD`.
2. Set `DATABASE_URL` to use the same database credentials as
   `POSTGRES_USER`/`POSTGRES_PASSWORD`. Set `JWT_SECRET` to at least 32 random
   characters, `GITHUB_WEBHOOK_SECRET` to a unique random secret, and
   `ENCRYPTION_KEY` to a Fernet key. Do not reuse the example placeholders.
   Generate strong JWT/webhook secrets and an encryption key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Run the random-secret command separately for `JWT_SECRET` and
`GITHUB_WEBHOOK_SECRET`; use a separate strong password for PostgreSQL.
3. Optionally set `HTTP_PORT` to change the host port published by Compose
   (default `80`), and configure your TLS proxy to forward to that port.
4. Build and start the services:

```bash
docker compose up --build -d
docker compose ps
```

Check readiness through the public proxy with
`https://your-domain/health/ready`; it returns success only when PostgreSQL and
Redis are reachable. View service logs with `docker compose logs -f`.
PostgreSQL and Redis data use named Docker volumes. Back them up regularly,
and keep the encryption key backed up with PostgreSQL data: stored integration
credentials cannot be decrypted without the original key.

To update an installation, pull the latest source and run
`docker compose up --build -d`. Back up PostgreSQL before applying updates that
may include schema migrations. Do not expose the database, Redis, API, or
frontend ports directly to the internet.

The API applies bearer authentication to workflow, execution, approval, and
integration operations. New users receive a private organization. GitHub
credentials are encrypted before storage; webhook requests are rejected
unless signature verification is configured. The API readiness endpoint
checks both PostgreSQL and Redis. Celery Beat periodically requeues executions
that remained queued for more than a minute, covering API/worker interruptions
around task publication; execution claiming is guarded by a database status
transition so duplicate deliveries do not start the same execution twice.

## Workflow nodes and operational limits

The worker supports manual, GitHub issue/PR, signed generic webhook, and
interval-scheduled triggers; rule-based text classification; conditions,
switches, merges and bounded list mapping; AI completions; GitHub comments and
labels; allowlisted HTTPS requests; read-only PostgreSQL queries; and human
approval pauses/resume. Configure node JSON in the editor. AI nodes require
`OPENAI_API_KEY`. HTTP destinations must be exact hostnames in
`HTTP_ALLOWED_HOSTS`. Database integrations require PostgreSQL hosts in
`DATABASE_ALLOWED_HOSTS`, and query transactions are forced read-only with a
10-second statement timeout and a 100-row result limit. Use a least-privilege
database role even with these controls.

Examples for the node configuration JSON editor:

- If / Else: `{"field":"input.issue.title","operator":"contains","value":"bug"}`
- Switch (route values must match outgoing edge handles):
  `{"field":"nodes.classifier.category","routes":{"bug":"bug","general":"general"}}`
- Scheduled Trigger: `{"interval_seconds":3600}`
- HTTP Request:
  `{"method":"POST","url":"https://api.example.com/events","body":{"title":"{{input.issue.title}}"}}`
- GitHub API:
  `{"action":"create_issue_comment","body":"Classified as {{nodes.classifier.category}}"}`
- Database Query:
  `{"query":"SELECT id, status FROM jobs WHERE status = :status","parameters":{"status":"queued"}}`

For switch routes and conditional branches, connect outgoing edges using the
matching source handles. Never put API keys or passwords in workflow node
configuration; GitHub and database credentials belong in the encrypted
integration forms.

GitHub webhooks at `/api/v1/webhooks/github` dispatch issue-open/reopen and
pull-request-open/reopen events to matching connected-repository workflows.
Generic webhook workflows use `/api/v1/webhooks/workflows/{workflow_id}` and
the `X-AgentOS-Signature-256` HMAC header, signed with
`GITHUB_WEBHOOK_SECRET`. Scheduled trigger configuration uses UTC intervals
and requires `interval_seconds` between 60 and 86400.

Execution checkpoints and node logs are stored in PostgreSQL. Celery retries
transient errors up to three times; Beat requeues lost queued work and stale
running work from its last node checkpoint. Delivery is at-least-once, so
external HTTP endpoints should honor the provided `Idempotency-Key`. GitHub
comments include a workflow execution marker to avoid duplicate comments on
retry.

Before unattended production use, configure external alerting for failed
executions and worker/Beat health, back up PostgreSQL and the encryption key
together, restrict secrets and deployment access, and test restore and
failure-recovery procedures. AI nodes produce completions only; they do not
have autonomous tool execution.

## Main structure

- `frontend/` — Next.js workflow editor
- `backend/` — FastAPI API and workflow engine
- `infrastructure/` — deployment and proxy configuration
- `.github/workflows/` — CI
"# AGENT-OS" 
