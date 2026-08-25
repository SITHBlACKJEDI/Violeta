"""Violeta Agent - IA que aprende y recuerda por sí misma."""

import re
from .memory import Memory
from .sessions import SessionManager
from .personality import Personality
from .router import ModelRouter
from .prompts import build_system_prompt


class VioletaAgent:
    def __init__(self):
        self.memory = Memory()
        self.sessions = SessionManager()
        self.personality = Personality()
        self.router = ModelRouter()
        self.current_session = None

    def start_session(self, session_id: str = None):
        if session_id:
            self.current_session = self.sessions.get(session_id)
        else:
            sessions = self.sessions.list_all()
            if sessions:
                self.current_session = sessions[0]
            else:
                self.current_session = self.sessions.create("Nueva sesión")

        if self.memory.get_user_name():
            self.memory.increment_user_sessions(self.memory.get_user_name())

        return self.current_session

    def _detect_name_in_message(self, message: str) -> str:
        """Detecta si el usuario está dando su nombre."""
        lower = message.lower().strip()

        patterns = [
            r'mi nombre es (\w+)',
            r'me llamo (\w+)',
            r'soy (\w+)',
            r'puedes llamarme (\w+)',
            r'mi apodo es (\w+)',
            r'el nombre es (\w+)',
            r'nombre[:\s]+(\w+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, lower)
            if match:
                name = match.group(1).capitalize()
                if name not in ['Violeta', 'Oscar', 'Que', 'Como', 'Hola', 'Que']:
                    return name

        if len(lower.split()) <= 3 and not any(c in lower for c in ['?', '¿', '!']):
            if lower.isalpha() and len(lower) >= 3:
                return message.strip().capitalize()

        return ""

    def _detect_learning_in_message(self, message: str) -> list:
        """Detecta cosas que el usuario quiere que Violeta recuerde."""
        learnings = []
        lower = message.lower()

        patterns = [
            r'recuerda que (.+)',
            r'guarda que (.+)',
            r'aprende que (.+)',
            r'no olvides que (.+)',
            r'importante: (.+)',
            r'nota: (.+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, lower)
            if match:
                learnings.append(match.group(1).strip())

        return learnings

    def chat(self, user_message: str, temperature: float = 0.7) -> dict:
        if not self.current_session:
            self.start_session()

        self.sessions.add_message(
            self.current_session["id"], "user", user_message
        )

        user = self.memory.get_user_name()

        if self.memory.needs_user_name():
            detected_name = self._detect_name_in_message(user_message)
            if detected_name:
                self.memory.set_user_name(detected_name)
                self.memory.add_user_note(detected_name, "Nombre establecido por el usuario")
                user = detected_name

        learnings = self._detect_learning_in_message(user_message)
        for learning in learnings:
            self.memory.add_learning(learning, category="usuario_solicito", about_user=True, user=user)

        self.memory.extract_from_message(user_message, user)

        system = self._build_context()
        result = self.router.generate(user_message, system, temperature)

        if result.get("success"):
            self.sessions.add_message(
                self.current_session["id"],
                "assistant",
                result["content"],
                result.get("backend_used", ""),
                result.get("model_used", ""),
            )

        return result

    def get_greeting(self) -> dict:
        if self.memory.needs_user_name():
            return {
                "success": True,
                "content": "Hola. Soy Violeta, tu asistente de inteligencia autoprogramable. Antes de empezar, ¿cuál es tu nombre?",
                "backend_used": "local",
                "model_used": "builtin",
            }

        user = self.memory.get_user_name()
        profile = self.memory.get_user_profile(user) or {}
        recent = self.memory.get_recent_episodes(3, user)
        projects = self.memory.get_projects(user)
        daily = self.memory.get_daily_log(limit=3)

        parts = []

        session_count = profile.get("session_count", 0)
        if session_count <= 1:
            parts.append(f"Hola {user}, soy Violeta. Es la primera vez que trabajamos juntos.")
        elif session_count <= 5:
            parts.append(f"Hola {user}, soy Violeta. Ya hemos trabajado {session_count} veces juntos.")
        else:
            parts.append(f"Hola {user}, soy Violeta. Llevamos {session_count} sesiones juntos, me alegra verte de nuevo.")

        if recent:
            last = recent[-1]
            parts.append(f"La última vez ({last.get('timestamp', '')[:10]}): {last['summary'][:120]}")

        if projects:
            active = [p for p in projects if p.get("status") == "activo"]
            if active:
                names = ", ".join(p["name"] for p in active[-3:])
                parts.append(f"Tus proyectos activos: {names}")

        if daily:
            parts.append(f"Notas recientes: {daily[-1]['entry'][:100]}")

        return {
            "success": True,
            "content": " ".join(parts) if parts else f"Hola {user}, soy Violeta. ¿En qué trabajamos hoy?",
            "backend_used": "local",
            "model_used": "builtin",
        }

    def end_session(self):
        if not self.current_session:
            return

        messages = self.current_session.get("messages", [])
        if len(messages) < 2:
            return

        user = self.memory.get_user_name()
        user_msgs = [m["content"] for m in messages if m["role"] == "user"]

        summary = self._generate_summary(user_msgs)

        files = []
        projects_mentioned = []
        for msg in user_msgs:
            extracted = self.memory.extract_from_message(msg, user)
            for f in extracted.get("facts", []):
                if f[0] == "archivos_mencionados":
                    files.extend(eval(f[1]) if isinstance(f[1], str) else f[1])
            projects_mentioned.extend(extracted.get("projects", []))

        self.memory.add_episode(
            summary=summary,
            user=user,
            context=f"Sesión con {len(messages)} mensajes",
            session_id=self.current_session["id"],
            files_touched=files,
            projects_mentioned=projects_mentioned,
        )

        if projects_mentioned:
            for p_name in projects_mentioned[:3]:
                existing = self.memory.find_project(p_name)
                if not existing:
                    self.memory.add_project(
                        name=p_name[:50],
                        description=p_name,
                        user=user,
                    )

        self.memory.add_daily_log(
            f"Sesión finalizada: {summary[:100]}",
            category="sesion",
        )

        self.current_session = None

    def _generate_summary(self, user_msgs: list) -> str:
        if not user_msgs:
            return "Conversación vacía"

        first_msg = user_msgs[0][:100]
        topics = []
        for msg in user_msgs[-5:]:
            lower = msg.lower()
            if any(w in lower for w in ["programa", "código", "función", "python", "javascript"]):
                topics.append("programación")
            elif any(w in lower for w in ["recuerda", "memoria", "guarda"]):
                topics.append("memoria")
            elif any(w in lower for w in ["diseña", "diseño", "css", "html", "ui", "avatar"]):
                topics.append("diseño")
            elif any(w in lower for w in ["instala", "configura", "setup"]):
                topics.append("configuración")
            elif any(w in lower for w in ["juego", "blender", "unity", "godot"]):
                topics.append("juego")
            elif any(w in lower for w in ["idea", "proyecto", "plan"]):
                topics.append("planificación")

        summary = f"Tema: {first_msg}"
        if len(user_msgs) > 1:
            summary += f". {len(user_msgs)} mensajes"
        if topics:
            summary += f" ({', '.join(set(topics))})"

        return summary

    def _build_context(self) -> str:
        memory_text = self.memory.to_context_string()
        conversation_text = ""

        if self.current_session and self.current_session.get("messages"):
            recent = self.current_session["messages"][-10:]
            conversation_text = "\n".join(
                f"{'Usuario' if m['role'] == 'user' else 'Violeta'}: {m['content']}"
                for m in recent
            )

        return build_system_prompt(memory_text, conversation_text)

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
            "user": self.memory.get_user_name(),
            "projects_count": len(self.memory.get_projects()),
        }

    def __repr__(self):
        return f"VioletaAgent(name={self.personality.name})"
