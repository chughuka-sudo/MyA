from __future__ import annotations

import json
import os
import secrets
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("AI_FAMILY_DB", str(APP_DIR / "data" / "family.db")))
IISHKO_BASE_URL = os.getenv("IISHKO_BASE_URL", "https://api.iishko.com/v1").rstrip("/")
IISHKO_API_KEY = os.getenv("IISHKO_API_KEY", "")
IISHKO_MODEL = os.getenv("IISHKO_MODEL", "deepseek-v4.1-flash")
DEVICE_TOKEN = os.getenv("DEVICE_TOKEN", "")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
ALLOWED_PACKAGES = {
    item.strip()
    for item in os.getenv("ANDROID_ALLOWED_PACKAGES", "com.mojang.minecraftpe").split(",")
    if item.strip()
}

app = FastAPI(title="AI FAMILY Backend", version="0.1.0")


def db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL UNIQUE,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at REAL NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS device_tasks (
            task_id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            action TEXT NOT NULL,
            payload TEXT NOT NULL,
            status TEXT NOT NULL,
            result TEXT,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )""")


init_db()


def append_event(conn: sqlite3.Connection, event_type: str, actor: str, payload: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO events(event_id,event_type,actor,payload,created_at) VALUES(?,?,?,?,?)",
        (str(uuid.uuid4()), event_type, actor, json.dumps(payload, ensure_ascii=False), time.time()),
    )


def require_token(expected: str, supplied: str | None, label: str) -> None:
    if not expected:
        raise HTTPException(status_code=503, detail=f"{label} is not configured on the server")
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")


def bearer_value(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


async def require_admin(authorization: str | None = Header(default=None)) -> None:
    require_token(ADMIN_TOKEN, bearer_value(authorization), "ADMIN_TOKEN")


async def require_device(authorization: str | None = Header(default=None)) -> None:
    require_token(DEVICE_TOKEN, bearer_value(authorization), "DEVICE_TOKEN")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class DeviceTaskRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=100)
    action: str
    package_name: str | None = None


class TaskResultRequest(BaseModel):
    status: str
    result: dict[str, Any] = Field(default_factory=dict)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-family-backend", "version": app.version}


@app.post("/api/chat")
async def chat(body: ChatRequest) -> dict[str, str]:
    if not IISHKO_API_KEY:
        raise HTTPException(status_code=503, detail="IISHKO_API_KEY is not configured")
    system = (
        "Ты Валерий, координатор AI FAMILY. Отвечай по-русски. "
        "Сейчас это ранняя серверная версия: не утверждай, что Дмитрий, Диана или Александр "
        "уже запускались как отдельные модели, и не заявляй о выполнении действий на телефоне. "
        "Для действий на устройстве объясняй, что пока доступен только ограниченный allowlist "
        "команд запуска приложений. Никогда не проси присылать пароли или API-ключи в чат."
    )
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                f"{IISHKO_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {IISHKO_API_KEY}", "Content-Type": "application/json"},
                json={
                    "model": IISHKO_MODEL,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": body.message}],
                    "temperature": 0.5,
                },
            )
            response.raise_for_status()
            data = response.json()
            reply = data["choices"][0]["message"]["content"]
            if not isinstance(reply, str):
                reply = json.dumps(reply, ensure_ascii=False)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Model API returned HTTP {exc.response.status_code}") from exc
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not get a valid response from the model API") from exc

    with db() as conn:
        append_event(conn, "chat.message", "user", {"message": body.message})
        append_event(conn, "chat.reply", "valery", {"reply": reply})
    return {"reply": reply}


@app.post("/api/device/tasks", dependencies=[Depends(require_admin)])
def create_device_task(body: DeviceTaskRequest) -> dict[str, str]:
    if body.action != "launch_app":
        raise HTTPException(status_code=400, detail="Unsupported action")
    if not body.package_name or body.package_name not in ALLOWED_PACKAGES:
        raise HTTPException(status_code=403, detail="Package is not in ANDROID_ALLOWED_PACKAGES")
    task_id = str(uuid.uuid4())
    now = time.time()
    payload = {"package_name": body.package_name}
    with db() as conn:
        conn.execute(
            "INSERT INTO device_tasks(task_id,device_id,action,payload,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            (task_id, body.device_id, body.action, json.dumps(payload), "queued", now, now),
        )
        append_event(conn, "device.task.created", "admin", {"task_id": task_id, "device_id": body.device_id, "action": body.action, **payload})
    return {"task_id": task_id, "status": "queued"}


@app.get("/api/device/tasks/next", dependencies=[Depends(require_device)])
def next_device_task(device_id: str) -> dict[str, Any]:
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM device_tasks WHERE device_id=? AND status='queued' ORDER BY created_at LIMIT 1",
            (device_id,),
        ).fetchone()
        if row is None:
            return {"task": None}
        now = time.time()
        conn.execute("UPDATE device_tasks SET status='running',updated_at=? WHERE task_id=?", (now, row["task_id"]))
        append_event(conn, "device.task.started", device_id, {"task_id": row["task_id"]})
        return {"task": {"task_id": row["task_id"], "action": row["action"], "payload": json.loads(row["payload"])}}


@app.post("/api/device/tasks/{task_id}/result", dependencies=[Depends(require_device)])
def report_task_result(task_id: str, body: TaskResultRequest) -> dict[str, str]:
    if body.status not in {"succeeded", "failed", "interrupted"}:
        raise HTTPException(status_code=400, detail="Invalid task status")
    with db() as conn:
        row = conn.execute("SELECT task_id FROM device_tasks WHERE task_id=?", (task_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Task not found")
        conn.execute(
            "UPDATE device_tasks SET status=?,result=?,updated_at=? WHERE task_id=?",
            (body.status, json.dumps(body.result, ensure_ascii=False), time.time(), task_id),
        )
        append_event(conn, "device.task.finished", "android-device", {"task_id": task_id, "status": body.status, "result": body.result})
    return {"task_id": task_id, "status": body.status}


@app.get("/api/events", dependencies=[Depends(require_admin)])
def recent_events(limit: int = 50) -> dict[str, Any]:
    limit = max(1, min(limit, 200))
    with db() as conn:
        rows = conn.execute(
            "SELECT event_id,event_type,actor,payload,created_at FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"events": [
        {"event_id": r["event_id"], "type": r["event_type"], "actor": r["actor"],
         "payload": json.loads(r["payload"]), "created_at": r["created_at"]}
        for r in rows
    ]}
