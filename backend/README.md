# AI FAMILY backend (early MVP)

FastAPI service for the web client, model gateway, append-only event records, and a restricted Android task queue.

## Run

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set real secrets in the host's environment; do not commit .env.
uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Health check: `GET /health`.

## Environment

- `IISHKO_API_KEY`: private model API key.
- `IISHKO_BASE_URL`: OpenAI-compatible API base.
- `IISHKO_MODEL`: model identifier.
- `ADMIN_TOKEN`: bearer token for creating device tasks and reading events.
- `DEVICE_TOKEN`: separate bearer token for the Android client.
- `ANDROID_ALLOWED_PACKAGES`: comma-separated package allowlist. Defaults to Minecraft Bedrock only.

Never put secrets in GitHub Pages or Android source code. Configure them as HOKAS server environment variables.

## Android task protocol

Admin creates only an allowlisted `launch_app` task:

`POST /api/device/tasks` with admin bearer token and JSON:
`{"device_id":"my-android","action":"launch_app","package_name":"com.mojang.minecraftpe"}`

Device polls:
`GET /api/device/tasks/next?device_id=my-android` with device bearer token.

Device reports:
`POST /api/device/tasks/{task_id}/result` with device bearer token and JSON status `succeeded`, `failed`, or `interrupted`.

This is intentionally not a remote shell. No arbitrary commands, shell execution, password capture, purchases, or destructive actions are exposed.

## Current limitations

- Chat currently calls one model as Valery; the other three agents are not yet independent model workers.
- Device task creation is admin-only and is not yet wired to natural-language agent tool calls.
- The Android client is a separate project under `android-operator/`; it requires user launch and Android permissions.
- SQLite is suitable for a prototype, not a multi-instance production deployment. Use persistent storage on HOKAS and backups.
- Add TLS (HTTPS), rotate tokens, rate limits, and stronger device enrollment before exposing this publicly.
