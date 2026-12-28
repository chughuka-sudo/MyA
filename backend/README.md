# AI FAMILY backend (HOKAS)

Lightweight FastAPI backend for the AI FAMILY web client.

## HOKAS setup

1. Create a **Python** server/container in HOKAS.
2. Deploy the repository `chughuka-sudo/MyA` (or upload the contents of this folder).
3. Set the startup command to:

```sh
cd backend && pip install -r requirements.txt && uvicorn main:app --host 0.0.0.0 --port $PORT
```

If HOKAS starts in the repository root, use:

```sh
pip install -r backend/requirements.txt && cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT
```

4. Add environment variables in the HOKAS panel:
   - `IISHKO_BASE_URL=https://api.iishko.com/v1`
   - `IISHKO_API_KEY` = your private IISHKO key
   - `IISHKO_MODEL=deepseek-v4.1-flash`
5. Start the container and verify `https://YOUR-HOKAS-DOMAIN/health`.

Do not paste API keys into GitHub, frontend JavaScript, chat screenshots, or commit history.

## Endpoints

- `GET /health` — health/configuration status
- `GET /api/agents` — four configured agent profiles
- `GET /api/events` — append-only event log (latest 200)
- `POST /api/chat` — chat with an agent (defaults to Valery)
- `POST /api/family/meeting` — sequential four-agent planning meeting

Example chat body: `{"message":"Предложи новый дизайн главной страницы" }`

Example meeting body: `{"task":"Разработать новую структуру интерфейса AI FAMILY" }`

## Current scope and limitations

This is an initial backend, not the finished autonomous family system. It provides model-backed chat, a sequential multi-agent planning meeting, and an append-only SQLite event log. The meeting endpoint returns a plan only: it does **not** edit GitHub files, deploy site changes, or run tests. Those capabilities require a separate GitHub integration with branch/PR approval and a test runner.

The free HOKAS tier is resource-constrained (256 MB RAM, 0.3 vCPU, 512 MB disk per current public plan information) and requires manual uptime renewal. It is suitable for initial integration tests, not dependable unattended 24/7 operation. Upgrade or move hosts before relying on continuous background autonomy.

CORS is permissive during initial setup. Restrict allowed origins to the actual Pages and HOKAS app origins before public production use. Add authentication/rate limits before inviting other users.
