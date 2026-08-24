import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent / "data"


class Memory:
    def __init__(self):
        self._file = DATA_DIR / "memory.json"
        self._data = {"facts": [], "decisions": [], "preferences": [], "skills": [], "episodes": []}
        self.load()

    def load(self):
        if self._file.exists():
            with open(self._file, "r", encoding="utf-8") as f:
                self._data = json.load(f)

    def save(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(self._file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def add_fact(self, key: str, value: str, source: str = "chat"):
        entry = {"key": key, "value": value, "source": source, "timestamp": datetime.now().isoformat()}
        self._data["facts"].append(entry)
        self.save()
        return entry

    def add_decision(self, decision: str, reason: str = ""):
        entry = {"decision": decision, "reason": reason, "timestamp": datetime.now().isoformat()}
        self._data["decisions"].append(entry)
        self.save()
        return entry

    def add_preference(self, key: str, value: str):
        entry = {"key": key, "value": value, "timestamp": datetime.now().isoformat()}
        self._data["preferences"].append(entry)
        self.save()
        return entry

    def add_skill(self, name: str, description: str = ""):
        entry = {"name": name, "description": description, "timestamp": datetime.now().isoformat()}
        self._data["skills"].append(entry)
        self.save()
        return entry

    def add_episode(self, summary: str, context: str = ""):
        entry = {"summary": summary, "context": context, "timestamp": datetime.now().isoformat()}
        self._data["episodes"].append(entry)
        self.save()
        return entry

    def get_all(self):
        return self._data.copy()

    def get_facts(self):
        return self._data.get("facts", [])

    def search(self, query: str):
        query_lower = query.lower()
        results = []
        for category, items in self._data.items():
            for item in items:
                text = json.dumps(item, ensure_ascii=False).lower()
                if query_lower in text:
                    results.append({"category": category, **item})
        return results

    def delete_fact(self, index: int):
        if 0 <= index < len(self._data["facts"]):
            self._data["facts"].pop(index)
            self.save()
            return True
        return False

    def to_context_string(self):
        lines = []
        if self._data["facts"]:
            lines.append("HECHOS CONOCIDOS:")
            for f in self._data["facts"][-20:]:
                lines.append(f"  - {f['key']}: {f['value']}")
        if self._data["preferences"]:
            lines.append("PREFERENCIAS:")
            for p in self._data["preferences"][-10:]:
                lines.append(f"  - {p['key']}: {p['value']}")
        if self._data["skills"]:
            lines.append("HABILIDADES:")
            for s in self._data["skills"][-10:]:
                lines.append(f"  - {s['name']}: {s['description']}")
        return "\n".join(lines) if lines else "Sin memoria registrada aun."
