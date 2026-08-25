import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent / "data"


class Memory:
    """Memoria acumulativa de Violeta. Recuerda TODO entre sesiones."""

    def __init__(self):
        self._file = DATA_DIR / "memory.json"
        self._data = self._default()
        self.load()

    def _default(self):
        return {
            "identity": {
                "name": "Violeta",
                "project": "Escarlatia",
                "user_name": "Oscar",
                "user_alias": "hermano",
                "created": datetime.now().isoformat(),
            },
            "episodes": [],
            "facts": [],
            "decisions": [],
            "preferences": [],
            "skills": [],
            "work_context": {
                "current_project": "",
                "last_task": "",
                "last_files": [],
                "last_date": "",
            },
            "learning": [],
        }

    def load(self):
        if self._file.exists():
            try:
                with open(self._file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for key in self._data:
                    if key not in loaded:
                        loaded[key] = self._data[key]
                self._data = loaded
            except Exception:
                self._data = self._default()

    def save(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(self._file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # --- IDENTITY ---
    def get_identity(self):
        return self._data.get("identity", {})

    def update_identity(self, key: str, value: str):
        self._data["identity"][key] = value
        self.save()

    # --- EPISODES (memoria episodica) ---
    def add_episode(self, summary: str, context: str = "", session_id: str = "",
                    key_moments: list = None, files_touched: list = None):
        episode = {
            "summary": summary,
            "context": context,
            "session_id": session_id,
            "key_moments": key_moments or [],
            "files_touched": files_touched or [],
            "timestamp": datetime.now().isoformat(),
        }
        self._data["episodes"].append(episode)
        self._compact_episodes()
        self.save()
        return episode

    def get_recent_episodes(self, n: int = 5):
        return self._data.get("episodes", [])[-n:]

    def get_all_episodes(self):
        return self._data.get("episodes", [])

    def _compact_episodes(self):
        episodes = self._data.get("episodes", [])
        if len(episodes) > 50:
            old = episodes[:30]
            summaries = [e["summary"] for e in old]
            compacted = {
                "summary": f"Resumen de {len(old)} sesiones anteriores: " + "; ".join(summaries[:10]),
                "context": "auto-compactado",
                "session_id": "compacted",
                "key_moments": [],
                "files_touched": [],
                "timestamp": old[0]["timestamp"],
            }
            self._data["episodes"] = [compacted] + episodes[30:]

    # --- FACTS ---
    def add_fact(self, key: str, value: str, source: str = "chat"):
        entry = {"key": key, "value": value, "source": source, "timestamp": datetime.now().isoformat()}
        self._data["facts"].append(entry)
        self.save()
        return entry

    def get_facts(self):
        return self._data.get("facts", [])

    def delete_fact(self, index: int):
        if 0 <= index < len(self._data["facts"]):
            self._data["facts"].pop(index)
            self.save()
            return True
        return False

    # --- DECISIONS ---
    def add_decision(self, decision: str, reason: str = ""):
        entry = {"decision": decision, "reason": reason, "timestamp": datetime.now().isoformat()}
        self._data["decisions"].append(entry)
        self.save()
        return entry

    # --- PREFERENCES ---
    def add_preference(self, key: str, value: str):
        entry = {"key": key, "value": value, "timestamp": datetime.now().isoformat()}
        self._data["preferences"].append(entry)
        self.save()
        return entry

    # --- SKILLS ---
    def add_skill(self, name: str, description: str = ""):
        entry = {"name": name, "description": description, "timestamp": datetime.now().isoformat()}
        self._data["skills"].append(entry)
        self.save()
        return entry

    # --- LEARNING (aprendizaje acumulativo) ---
    def add_learning(self, topic: str, lesson: str, source: str = "oscar"):
        entry = {"topic": topic, "lesson": lesson, "source": source, "timestamp": datetime.now().isoformat()}
        self._data["learning"].append(entry)
        self.save()
        return entry

    # --- WORK CONTEXT ---
    def update_work_context(self, **kwargs):
        for key, value in kwargs.items():
            if key in self._data["work_context"]:
                self._data["work_context"][key] = value
        self._data["work_context"]["last_date"] = datetime.now().isoformat()
        self.save()

    def get_work_context(self):
        return self._data.get("work_context", {})

    # --- SEARCH ---
    def search(self, query: str):
        query_lower = query.lower()
        results = []
        for category, items in self._data.items():
            if not isinstance(items, list):
                continue
            for item in items:
                text = json.dumps(item, ensure_ascii=False).lower()
                if query_lower in text:
                    results.append({"category": category, **item})
        return results

    # --- CONTEXT STRING (para el system prompt) ---
    def to_context_string(self):
        lines = []

        identity = self._data.get("identity", {})
        if identity:
            lines.append("IDENTIDAD CONOCIDA:")
            lines.append(f"  - Mi nombre: {identity.get('name', 'Violeta')}")
            lines.append(f"  - Mi usuario: {identity.get('user_name', 'Oscar')} ({identity.get('user_alias', 'hermano')})")
            lines.append(f"  - Proyecto: {identity.get('project', 'Escarlatia')}")

        work = self._data.get("work_context", {})
        if work.get("current_project") or work.get("last_task"):
            lines.append("CONTEXTO DE TRABAJO ACTUAL:")
            if work.get("current_project"):
                lines.append(f"  - Proyecto actual: {work['current_project']}")
            if work.get("last_task"):
                lines.append(f"  - Ultima tarea: {work['last_task']}")
            if work.get("last_date"):
                lines.append(f"  - Ultima vez: {work['last_date'][:10]}")

        episodes = self._data.get("episodes", [])[-5:]
        if episodes:
            lines.append("ULTIMAS SESIONES:")
            for ep in episodes:
                lines.append(f"  - [{ep.get('timestamp', '')[:10]}] {ep['summary'][:120]}")

        facts = self._data.get("facts", [])[-15:]
        if facts:
            lines.append("HECHOS CONOCIDOS:")
            for f in facts:
                lines.append(f"  - {f['key']}: {f['value']}")

        prefs = self._data.get("preferences", [])[-10:]
        if prefs:
            lines.append("PREFERENCIAS DEL USUARIO:")
            for p in prefs:
                lines.append(f"  - {p['key']}: {p['value']}")

        learnings = self._data.get("learning", [])[-10:]
        if learnings:
            lines.append("APRENDIZAJE:")
            for l in learnings:
                lines.append(f"  - {l['topic']}: {l['lesson']}")

        skills = self._data.get("skills", [])[-10:]
        if skills:
            lines.append("HABILIDADES:")
            for s in skills:
                lines.append(f"  - {s['name']}: {s['description']}")

        return "\n".join(lines) if lines else "Sin memoria registrada aun. Esta es nuestra primera sesion."

    # --- GET ALL (para API) ---
    def get_all(self):
        return self._data.copy()
