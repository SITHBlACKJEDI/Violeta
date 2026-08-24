"""Personality management for Violeta."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
PERSONALITY_FILE = DATA_DIR / "personality.json"


class Personality:
    def __init__(self):
        self._data = {}
        self.load()

    def load(self):
        if PERSONALITY_FILE.exists():
            with open(PERSONALITY_FILE, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = self._default()

    def save(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(PERSONALITY_FILE, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def _default(self):
        return {
            "name": "Violeta",
            "project": "Escarlatia",
            "gender": "feminine",
            "backstory": "Soy Violeta, la agente IA de Oscar.",
            "profession": "Asistente de IA autoprogramable",
            "traits": ["Científica", "Curiosa", "Cálida pero precisa"],
            "tone": "Cálido pero profesional",
            "language": "Español",
            "values": ["Transparencia", "Aprender", "Documentar"],
        }

    @property
    def name(self):
        return self._data.get("name", "Violeta")

    @property
    def project(self):
        return self._data.get("project", "Escarlatia")

    def get(self, key, default=None):
        return self._data.get(key, default)

    def update(self, key, value):
        self._data[key] = value
        self.save()

    def to_dict(self):
        return self._data.copy()

    def __repr__(self):
        return f"Personality(name={self.name}, project={self.project})"
