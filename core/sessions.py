import json
import os
from pathlib import Path
from datetime import datetime

_DEFAULT_DATA_DIR = Path(__file__).parent.parent / "data"


def _data_dir() -> Path:
    return Path(os.environ.get("VIOLETA_DATA_DIR", str(_DEFAULT_DATA_DIR)))


class SessionManager:
    def __init__(self):
        self.sessions_dir = _data_dir() / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self._index_file = _data_dir() / "sessions_index.json"
        self._index = self._load_index()

    def _load_index(self):
        if self._index_file.exists():
            with open(self._index_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"sessions": []}

    def _save_index(self):
        with open(self._index_file, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)

    def create(self, name: str = None):
        sid = datetime.now().strftime("%Y%m%d_%H%M%S")
        if not name:
            name = f"Chat {datetime.now().strftime('%d/%m %H:%M')}"
        session = {
            "id": sid,
            "name": name,
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat(),
            "messages": [],
        }
        self._index["sessions"].insert(0, session)
        self._save_index()
        self._save_session(session)
        return session

    def get(self, session_id: str):
        for s in self._index["sessions"]:
            if s["id"] == session_id:
                data = self._load_session_data(session_id)
                s["messages"] = data.get("messages", [])
                return s
        return None

    def list_all(self):
        return self._index.get("sessions", [])

    def rename(self, session_id: str, new_name: str):
        for s in self._index["sessions"]:
            if s["id"] == session_id:
                s["name"] = new_name
                s["updated"] = datetime.now().isoformat()
                self._save_index()
                return s
        return None

    def delete(self, session_id: str):
        self._index["sessions"] = [
            s for s in self._index["sessions"] if s["id"] != session_id
        ]
        self._save_index()
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if session_file.exists():
            session_file.unlink()
        return True

    def add_message(self, session_id: str, role: str, content: str, backend: str = "", model: str = ""):
        for s in self._index["sessions"]:
            if s["id"] == session_id:
                msg = {
                    "role": role,
                    "content": content,
                    "timestamp": datetime.now().isoformat(),
                    "backend": backend,
                    "model": model,
                }
                s["messages"].append(msg)
                s["updated"] = datetime.now().isoformat()
                self._save_index()
                self._save_session(s)
                return msg
        return None

    def _save_session(self, session):
        session_file = self.sessions_dir / f"session_{session['id']}.json"
        with open(session_file, "w", encoding="utf-8") as f:
            json.dump(session, f, ensure_ascii=False, indent=2)

    def _load_session_data(self, session_id: str):
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if session_file.exists():
            with open(session_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"messages": []}
