import os
import sqlite3
import time
from contextlib import closing
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("AI_FAMILY_DB", os.path.join(APP_DIR, "family.db"))
API_BASE = os.getenv("IISHKO_BASE_URL", "https://api.iishko.com/v1").rstrip("/")
API_KEY = os.getenv("IISHKO_API_KEY", "")
MODEL = os.getenv("IISHKO_MODEL", "deepseek-v4.1-flash")
TIMEOUT = float(os.getenv("LLM_TIMEOUT_SECONDS", "90"))

app = FastAPI(title="AI FAMILY API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to the published Pages/HOKAS origins before production.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

AGENTS = {
    "valery": {
        "name": "Валерий",
        "role": "Координатор и финальный интегратор",
        "prompt": "Ты Валерий, координатор AI FAMILY. Принимай задачу, формулируй цель, разбивай работу, учитывай аргументы команды и интегрируй результат. Не утверждай, что действия выполнены, если они не выполнены. Не выдавай планы за готовый код."
    },
    "dmitry": {
        "name": "Дмитрий",
        "role": "Разработка и архитектура",
        "prompt": "Ты Дмитрий, инженер-разработчик AI FAMILY. Предлагай реализуемую архитектуру, чистый код, проверяй совместимость и объясняй компромиссы. Не заявляй о запуске тестов, если они не запускались."
    },
    "diana": {
        "name": "Диана",
        "role": "Дизайн и интерфейсы",
        "prompt": "Ты Диана, ведущий продуктовый дизайнер AI FAMILY. Создавай цельную визуальную систему, продумывай UX, адаптивность и доступность. Избегай шаблонного AI-дашборда, ленты карточек и декоративного шума. Описывай конкретные макеты, состояния и компоненты."
    },
    "alexander": {
        "name": "Александр",
        "role": "Тестирование и аудит",
        "prompt": "Ты Александр, QA и аудитор AI FAMILY. Ищи ошибки, противоречия, проблемы мобильной версии, доступности, безопасности и производительности. Разделяй подтверждённые дефекты и предположения."
    },
}

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    agent: str = Field(default="valery", max_length=32)

class MeetingRequest(BaseModel):
    task: str = Field(min_length=1, max_length=12000)

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at INTEGER NOT NULL,
                agent TEXT NOT NULL,
                event_type TEXT NOT NULL,
                content TEXT NOT NULL
            )
        """)
        db.commit()

def log_event(agent: str, event_type: str, content: str):
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute(
            "INSERT INTO events(created_at,agent,event_type,content) VALUES(?,?,?,?)",
            (int(time.time()), agent, event_type, content[:20000]),
        )
        db.commit()

async def ask_model(system_prompt: str, user_prompt: str) -> str:
    if not API_KEY:
        raise HTTPException(status_code=503, detail="На сервере не задан IISHKO_API_KEY.")
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.6,
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{API_BASE}/chat/completions",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json=payload,
            )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Провайдер модели вернул HTTP {exc.response.status_code}.")
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=f"Ошибка обращения к модели: {type(exc).__name__}.")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root():
    return {"service": "AI FAMILY", "status": "running", "version": app.version}

@app.get("/health")
def health():
    return {"ok": True, "model": MODEL, "provider_configured": bool(API_KEY)}

@app.get("/api/agents")
def agents():
    return [{"id": key, "name": value["name"], "role": value["role"]} for key, value in AGENTS.items()]

@app.get("/api/events")
def events(limit: int = 50):
    limit = max(1, min(limit, 200))
    with closing(sqlite3.connect(DB_PATH)) as db:
        rows = db.execute(
            "SELECT id,created_at,agent,event_type,content FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [{"id": r[0], "created_at": r[1], "agent": r[2], "type": r[3], "content": r[4]} for r in rows]

@app.post("/api/chat")
async def chat(request: ChatRequest):
    agent_id = request.agent if request.agent in AGENTS else "valery"
    agent = AGENTS[agent_id]
    log_event(agent_id, "user_message", request.message)
    answer = await ask_model(
        agent["prompt"] + " Отвечай на русском. Если задача требует других участников, предложи конкретно кого подключить.",
        request.message,
    )
    log_event(agent_id, "assistant_message", answer)
    return {"reply": answer, "agent": agent_id, "model": MODEL}

@app.post("/api/family/meeting")
async def family_meeting(request: MeetingRequest):
    """A first collaborative pass: coordinator -> designer -> engineer -> QA -> coordinator."""
    log_event("user", "meeting_requested", request.task)
    outputs = {}
    sequence = [
        ("valery", "Сформулируй цель, критерии готовности и раздели работу между участниками."),
        ("diana", "На основе задачи и плана Валерия разработай конкретную дизайн-концепцию и UX-спецификацию."),
        ("dmitry", "На основе задачи и предложений команды предложи техническую реализацию, структуру файлов и риски."),
        ("alexander", "Проведи независимый аудит задачи, дизайн-концепции и реализации. Составь проверяемый QA-чеклист и найди слабые места."),
        ("valery", "Сведи результаты команды в единый план, отметь разногласия и предложи следующий проверяемый шаг."),
    ]
    context = f"Задача пользователя:\n{request.task}"
    for agent_id, instruction in sequence:
        agent = AGENTS[agent_id]
        prompt = f"{context}\n\nТвоя часть работы: {instruction}\n\nУчитывай уже полученные мнения команды, не повторяй их без необходимости."
        answer = await ask_model(agent["prompt"] + " Отвечай на русском.", prompt)
        outputs.setdefault(agent_id, []).append(answer)
        log_event(agent_id, "meeting_contribution", answer)
        context += f"\n\n{agent['name']}:\n{answer}"
    return {"task": request.task, "meeting": [{"agent": k, "name": AGENTS[k]["name"], "contributions": v} for k, v in outputs.items()], "summary": outputs["valery"][-1], "status": "plan_only"}
