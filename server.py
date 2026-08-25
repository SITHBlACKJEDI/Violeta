from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from core.agent import VioletaAgent
from backends.ollama_backend import OllamaBackend
from backends.llamacpp_backend import LlamacppBackend

app = FastAPI(title="Violeta - Escarlatia", version="0.4.0")

agent = VioletaAgent()

agent.router.register("ollama_local", OllamaBackend(model="dolphin-llama3:latest", cloud=False))
agent.router.register("ollama_cloud", OllamaBackend(model="deepseek-v4-flash:cloud", cloud=True))
agent.router.register("llamacpp", LlamacppBackend(base_url="http://localhost:8080"))
agent.router.select("ollama_local")

agent.start_session()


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


class UserSetupRequest(BaseModel):
    name: str


class ProjectAddRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    project_type: Optional[str] = ""


class LearningAddRequest(BaseModel):
    observation: str
    category: Optional[str] = "general"
    about_user: Optional[bool] = False


class PreferenceAddRequest(BaseModel):
    key: str
    value: str


class FactAddRequest(BaseModel):
    key: str
    value: str


class SkillAddRequest(BaseModel):
    name: str
    description: Optional[str] = ""


@app.get("/")
async def root():
    return FileResponse("ui/index.html")


@app.get("/api/greeting")
async def greeting():
    return agent.get_greeting()


@app.post("/api/chat")
async def chat(req: ChatRequest):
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
    session = agent.sessions.get(session_id)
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


# === USER SETUP ===
@app.get("/api/user/setup")
async def check_user_setup():
    return {"needs_name": agent.memory.needs_user_name()}


@app.post("/api/user/setup")
async def setup_user(req: UserSetupRequest):
    agent.memory.set_user_name(req.name)
    return {"success": True, "user": req.name}


@app.get("/api/user/profile")
async def get_user_profile():
    user = agent.memory.get_user_name()
    if not user:
        return None
    return agent.memory.get_user_profile(user)


@app.put("/api/user/profile")
async def update_user_profile(req: PersonalityUpdateRequest):
    user = agent.memory.get_user_name()
    if user:
        agent.memory.update_user_profile(user, req.key, req.value)
    return {"success": True}


@app.get("/api/users")
async def get_all_users():
    return agent.memory.get_all_users()


# === MEMORY ===
@app.get("/api/memory")
async def get_memory():
    return agent.memory.get_all()


@app.post("/api/memory")
async def add_memory(req: MemoryAddRequest):
    if req.category == "fact":
        entry = agent.memory.add_fact(req.key, req.value)
    elif req.category == "preference":
        entry = agent.memory.add_preference(req.key, req.value)
    elif req.category == "skill":
        entry = agent.memory.add_skill(req.name, req.value)
    elif req.category == "learning":
        entry = agent.memory.add_learning(req.value, req.category)
    else:
        raise HTTPException(status_code=400, detail=f"Categoria '{req.category}' no valida")
    return entry


@app.delete("/api/memory/{category}/{index}")
async def delete_memory(category: str, index: int):
    operations = {
        "fact": agent.memory.delete_fact,
        "preference": agent.memory.delete_preference,
        "skill": agent.memory.delete_skill,
        "learning": agent.memory.delete_learning,
        "episode": agent.memory.delete_episode,
        "project": agent.memory.delete_project,
        "daily_log": agent.memory.delete_daily_log,
    }
    if category in operations:
        operations[category](index)
    else:
        raise HTTPException(status_code=400, detail=f"Categoria '{category}' no valida")
    return {"success": True}


# === PROJECTS ===
@app.get("/api/projects")
async def get_projects():
    return agent.memory.get_projects()


@app.post("/api/projects")
async def add_project(req: ProjectAddRequest):
    return agent.memory.add_project(req.name, req.description, req.project_type)


@app.delete("/api/projects/{index}")
async def delete_project(index: int):
    agent.memory.delete_project(index)
    return {"success": True}


# === LEARNING (Diario de Violeta) ===
@app.get("/api/learning")
async def get_learning():
    return agent.memory.get_learning()


@app.post("/api/learning")
async def add_learning(req: LearningAddRequest):
    return agent.memory.add_learning(req.observation, req.category, req.about_user)


@app.delete("/api/learning/{index}")
async def delete_learning(index: int):
    agent.memory.delete_learning(index)
    return {"success": True}


# === PREFERENCES ===
@app.get("/api/preferences")
async def get_preferences():
    return agent.memory.get_preferences()


@app.post("/api/preferences")
async def add_preference(req: PreferenceAddRequest):
    return agent.memory.add_preference(req.key, req.value)


@app.delete("/api/preferences/{index}")
async def delete_preference(index: int):
    agent.memory.delete_preference(index)
    return {"success": True}


# === FACTS ===
@app.get("/api/facts")
async def get_facts():
    return agent.memory.get_facts()


@app.post("/api/facts")
async def add_fact(req: FactAddRequest):
    return agent.memory.add_fact(req.key, req.value)


@app.delete("/api/facts/{index}")
async def delete_fact(index: int):
    agent.memory.delete_fact(index)
    return {"success": True}


# === SKILLS ===
@app.get("/api/skills")
async def get_skills():
    return agent.memory.get_skills()


@app.post("/api/skills")
async def add_skill(req: SkillAddRequest):
    return agent.memory.add_skill(req.name, req.description)


@app.delete("/api/skills/{index}")
async def delete_skill(index: int):
    agent.memory.delete_skill(index)
    return {"success": True}


# === EPISODES ===
@app.get("/api/episodes")
async def get_episodes():
    return agent.memory.get_all_episodes()


@app.delete("/api/episodes/{index}")
async def delete_episode(index: int):
    agent.memory.delete_episode(index)
    return {"success": True}


# === DAILY LOG ===
@app.get("/api/daily-log")
async def get_daily_log():
    return agent.memory.get_daily_log()


@app.delete("/api/daily-log/{index}")
async def delete_daily_log(index: int):
    agent.memory.delete_daily_log(index)
    return {"success": True}


# === MEMORY SEARCH ===
@app.get("/api/memory/search")
async def search_memory(q: str = ""):
    if not q:
        return []
    return agent.memory.search(q)


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "Violeta", "version": "0.4.0"}


app.mount("/css", StaticFiles(directory="ui/css"), name="css")
app.mount("/js", StaticFiles(directory="ui/js"), name="js")
app.mount("/assets", StaticFiles(directory="ui/assets"), name="assets")
