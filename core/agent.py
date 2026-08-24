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

    def _build_context(self) -> str:
        personality_text = SYSTEM_PROMPT

        memory_text = self.memory.to_context_string()
        if memory_text:
            personality_text += f"\n\nMEMORIA PERSISTENTE:\n{memory_text}"

        if self.current_session and self.current_session.get("messages"):
            recent = self.current_session["messages"][-10:]
            history_text = "\n".join(
                f"{'Usuario' if m['role'] == 'user' else 'Violeta'}: {m['content']}"
                for m in recent
            )
            personality_text += f"\n\nHISTORIAL DE CHAT:\n{history_text}"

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
        }

    def __repr__(self):
        return f"VioletaAgent(name={self.personality.name})"
