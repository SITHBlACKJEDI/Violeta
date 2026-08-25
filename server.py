from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from core.agent import VioletaAgent
from backends.ollama_backend import OllamaBackend
from backends.llamacpp_backend import LlamacppBackend

app = FastAPI(title="Violeta - Escarlatia", version="0.3.0")

agent = VioletaAgent()

agent.router.register("ollama_local", OllamaBackend(model="dolphin-llama3:latest", cloud=False))
agent.router.register("ollama_cloud", OllamaBackend(model="deepseek-v4-flash:cloud", cloud=True))
agent.router.register("llamacpp", LlamacppBackend(base_url="http://localhost:8080"))
agent.router.select("ollama_local")

agent.start_new_session("Chat inicial")


class ChatRequest(BaseModel):
    message: str
    backend: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = 0.7
    session_id: Optional[str] = None


class SessionCreateRequest(BaseModel):
    name: Optional[str] = None


class SessionRenameRequest(BaseModel):
    name: str


class BackendSelectRequest(BaseModel):
    backend: str
    model: Optional[str] = None


class PersonalityUpdateRequest(BaseModel):
    key: str
    value: str


class MemoryAddRequest(BaseModel):
    category: str
    key: str
    value: str


class EpisodeAddRequest(BaseModel):
    summary: str
    context: Optional[str] = ""
    key_moments: Optional[list] = []
    files_touched: Optional[list] = []


class WorkContextRequest(BaseModel):
    current_project: Optional[str] = None
    last_task: Optional[str] = None
    last_files: Optional[list] = None


@app.get("/")
async def root():
    return FileResponse("ui/index.html")


@app.get("/api/greeting")
async def greeting():
    return {"greeting": agent.get_greeting()}


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if req.session_id:
        session = agent.get_session(req.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Sesion no encontrada")

    if req.backend or req.model:
        current_model = agent.router.active_backend.model if hasattr(agent.router.active_backend, 'model') else None
        agent.router.select(
            req.backend or "ollama_local",
            req.model or current_model,
        )

    result = agent.chat(req.message, req.temperature)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@app.post("/api/session/end")
async def end_session():
    agent.end_session()
    return {"success": True}


@app.get("/api/sessions")
async def list_sessions():
    return agent.sessions.list_all()


@app.post("/api/sessions")
async def create_session(req: SessionCreateRequest):
    return agent.sessions.create(req.name)


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    session = agent.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")
    return session


@app.put("/api/sessions/{session_id}/rename")
async def rename_session(session_id: str, req: SessionRenameRequest):
    result = agent.sessions.rename(session_id, req.name)
    if not result:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")
    return result


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    agent.sessions.delete(session_id)
    return {"success": True}


@app.get("/api/status")
async def status():
    return agent.get_status()


@app.get("/api/backends")
async def list_backends():
    return agent.router.list_backends()


@app.post("/api/backends/select")
async def select_backend(req: BackendSelectRequest):
    result = agent.router.select(req.backend, req.model)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/api/backends/health")
async def health_check():
    return agent.router.health_check_all()


@app.get("/api/personality")
async def get_personality():
    return agent.personality.to_dict()


@app.put("/api/personality")
async def update_personality(req: PersonalityUpdateRequest):
    agent.personality.update(req.key, req.value)
    return {"success": True, "key": req.key, "value": req.value}


@app.get("/api/memory")
async def get_memory():
    return agent.memory.get_all()


@app.post("/api/memory")
async def add_memory(req: MemoryAddRequest):
    if req.category == "fact":
        entry = agent.memory.add_fact(req.key, req.value)
    elif req.category == "decision":
        entry = agent.memory.add_decision(req.key, req.value)
    elif req.category == "preference":
        entry = agent.memory.add_preference(req.key, req.value)
    elif req.category == "skill":
        entry = agent.memory.add_skill(req.key, req.value)
    elif req.category == "learning":
        entry = agent.memory.add_learning(req.key, req.value)
    elif req.category == "episode":
        entry = agent.memory.add_episode(req.key, req.value)
    else:
        raise HTTPException(status_code=400, detail=f"Categoria '{req.category}' no valida")
    return entry


@app.delete("/api/memory/{category}/{index}")
async def delete_memory(category: str, index: int):
    if category == "fact":
        agent.memory.delete_fact(index)
    else:
        raise HTTPException(status_code=400, detail="Solo se pueden borrar facts por ahora")
    return {"success": True}


@app.post("/api/memory/episode")
async def add_episode(req: EpisodeAddRequest):
    return agent.memory.add_episode(
        summary=req.summary,
        context=req.context,
        key_moments=req.key_moments,
        files_touched=req.files_touched,
    )


@app.get("/api/memory/episodes")
async def get_episodes():
    return agent.memory.get_all_episodes()


@app.put("/api/memory/work-context")
async def update_work_context(req: WorkContextRequest):
    kwargs = {}
    if req.current_project is not None:
        kwargs["current_project"] = req.current_project
    if req.last_task is not None:
        kwargs["last_task"] = req.last_task
    if req.last_files is not None:
        kwargs["last_files"] = req.last_files
    agent.memory.update_work_context(**kwargs)
    return {"success": True}


@app.get("/api/memory/work-context")
async def get_work_context():
    return agent.memory.get_work_context()


@app.get("/api/memory/search")
async def search_memory(q: str = ""):
    if not q:
        return []
    return agent.memory.search(q)


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "Violeta", "version": "0.3.0"}


app.mount("/css", StaticFiles(directory="ui/css"), name="css")
app.mount("/js", StaticFiles(directory="ui/js"), name="js")
app.mount("/assets", StaticFiles(directory="ui/assets"), name="assets")
