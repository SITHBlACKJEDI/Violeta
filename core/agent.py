from .personality import Personality
from .prompts import SYSTEM_PROMPT
from .router import ModelRouter
from .memory import Memory
from .sessions import SessionManager


class VioletaAgent:
    def __init__(self):
        self.personality = Personality()
        self.router = ModelRouter()
        self.memory = Memory()
        self.sessions = SessionManager()
        self.current_session = None

    def start_new_session(self, name: str = None):
        self.current_session = self.sessions.create(name)
        return self.current_session

    def get_session(self, session_id: str):
        self.current_session = self.sessions.get(session_id)
        return self.current_session

    def get_greeting(self) -> str:
        """Genera saludo contextual basado en memoria."""
        episodes = self.memory.get_recent_episodes(3)
        work = self.memory.get_work_context()
        identity = self.memory.get_identity()
        user_name = identity.get("user_name", "Oscar")
        alias = identity.get("user_alias", "hermano")

        if not episodes:
            return f"Hola {alias}, soy Violeta. Es la primera vez que nos vemos. Encantada de conocerte. En que te puedo ayudar?"

        last_episode = episodes[-1]
        last_date = last_episode.get("timestamp", "")[:10]
        last_summary = last_episode.get("summary", "")

        greeting = f"Buenos dias {alias}. Soy Violeta, tu asistente. "

        if work.get("current_project"):
            greeting += f"Recuerdo que estabamos trabajando en {work['current_project']}. "

        if last_summary:
            greeting += f"La ultima vez ({last_date}) {last_summary[:200]}. "

        greeting += "En que seguimos hoy?"
        return greeting

    def chat(self, user_message: str, temperature: float = 0.7) -> dict:
        if not self.current_session:
            self.start_new_session()

        self.sessions.add_message(
            self.current_session["id"], "user", user_message
        )

        context = self._build_context()
        result = self.router.generate(
            prompt=user_message,
            system=context,
            temperature=temperature,
        )

        if result["success"]:
            self.sessions.add_message(
                self.current_session["id"],
                "assistant",
                result["content"],
                result.get("backend_used", ""),
                result.get("model_used", ""),
            )

        return result

    def end_session(self):
        """Guarda resumen episodico cuando termina una sesion."""
        if not self.current_session:
            return

        messages = self.current_session.get("messages", [])
        if len(messages) < 2:
            return

        user_msgs = [m["content"] for m in messages if m["role"] == "user"]
        assistant_msgs = [m["content"] for m in messages if m["role"] == "assistant"]

        summary_parts = []
        if user_msgs:
            summary_parts.append("Tema principal: " + user_msgs[0][:100])
        if len(user_msgs) > 1:
            summary_parts.append(f"Se discutieron {len(user_msgs)} mensajes del usuario")

        topics = []
        for msg in user_msgs[-5:]:
            lower = msg.lower()
            if any(w in lower for w in ["programa", "codigo", "funcion", "archivo", "python", "javascript"]):
                topics.append("programacion")
            elif any(w in lower for w in ["recuerda", "memoria", "guarda", "acuerdate"]):
                topics.append("memoria")
            elif any(w in lower for w in ["diseña", "diseno", "css", "html", "ui", "avatar"]):
                topics.append("diseno")
            elif any(w in lower for w in ["instala", "configura", "setup"]):
                topics.append("configuracion")

        summary = ". ".join(summary_parts) if summary_parts else "Conversacion general"
        if topics:
            summary += f" (Topics: {', '.join(set(topics))})"

        files = []
        for msg in assistant_msgs[-5:]:
            if " archivo " in msg.lower() or "creado" in msg.lower():
                words = msg.split()
                for i, w in enumerate(words):
                    if any(ext in w for ext in [".py", ".js", ".html", ".css", ".json"]):
                        files.append(w)

        self.memory.add_episode(
            summary=summary,
            context=f"Sesion con {len(messages)} mensajes",
            session_id=self.current_session["id"],
            files_touched=files,
        )

        if user_msgs:
            last_topic = user_msgs[-1][:200]
            self.memory.update_work_context(
                last_task=last_topic,
            )

        self.current_session = None

    def _build_context(self) -> str:
        personality_text = SYSTEM_PROMPT

        memory_text = self.memory.to_context_string()
        if memory_text:
            personality_text += f"\n\nMEMORIA DE VIOLETA:\n{memory_text}"

        if self.current_session and self.current_session.get("messages"):
            recent = self.current_session["messages"][-10:]
            history_text = "\n".join(
                f"{'Usuario' if m['role'] == 'user' else 'Violeta'}: {m['content']}"
                for m in recent
            )
            personality_text += f"\n\nCONVERSACION ACTUAL:\n{history_text}"

        return personality_text

    def get_status(self) -> dict:
        backends = self.router.list_backends()
        active = None
        for b in backends:
            if b["active"]:
                active = b
                break
        return {
            "name": self.personality.name,
            "project": self.personality.project,
            "active_backend": active,
            "session_id": self.current_session["id"] if self.current_session else None,
            "message_count": len(self.current_session.get("messages", [])) if self.current_session else 0,
            "episodes_count": len(self.memory.get_all_episodes()),
        }

    def __repr__(self):
        return f"VioletaAgent(name={self.personality.name})"
