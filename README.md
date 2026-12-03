# AgentOS

Build workflows that connect your tools and take care of repeatable tasks.
Design a workflow on the canvas, connect services such as GitHub, and follow
each run as it happens.

## Try it locally

```powershell
Copy-Item .env.example .env
docker compose up --build
```

- Open the app: http://localhost
- API: http://localhost/api/v1
- API docs: http://localhost/docs

On macOS or Linux, replace `Copy-Item` with `cp .env.example .env`.
The example settings are for local development only. Do not expose this setup
to the internet.

## Put it online

The Compose stack includes Caddy, which serves the app over HTTPS and renews
certificates automatically. You need a domain name pointing to your server, and
ports 80 and 443 open in its firewall. PostgreSQL, Redis, the API, and the
frontend stay private inside Docker.

1. Copy `.env.example` to `.env`.
2. Set `ENVIRONMENT=production`, `DOCS_ENABLED=false`, and `CADDY_SITE` to your
   domain (for example, `agentos.example.com`). Set `CORS_ORIGINS` to
   `https://` followed by that same domain.
3. Keep `POSTGRES_DB` and `POSTGRES_USER` consistent with the values in
   `DATABASE_URL`. Replace the sample database password in both
   `POSTGRES_PASSWORD` and `DATABASE_URL` with the same unique password of at
   least 24 characters. If it contains URL-reserved characters, percent-encode
   them in `DATABASE_URL`.
4. Create new values for `JWT_SECRET`, `GITHUB_WEBHOOK_SECRET`, and
   `ENCRYPTION_KEY`. Run the first command twice to get separate secrets:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

5. Start the stack:

```bash
docker compose up --build -d
docker compose ps
```

When the services are healthy, visit `https://your-domain`. Check
`https://your-domain/health/ready` if you want to confirm the API can reach
PostgreSQL and Redis. To troubleshoot startup, run `docker compose logs -f`.

Docker keeps database, queue, and certificate data in named volumes. Back up
PostgreSQL regularly, and store a secure copy of `ENCRYPTION_KEY` alongside
your backups; without it, saved integration credentials cannot be recovered.
For example, create a database backup from PowerShell with:

```powershell
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > agentos-backup.sql
```

Before updating, take a database backup, then run `docker compose up --build -d`.
Never publish the database, Redis, API, or frontend ports directly to the
internet.

Production startup checks reject sample secrets, weak database passwords,
HTTP/wildcard CORS origins, invalid encryption keys, and enabled API docs.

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
